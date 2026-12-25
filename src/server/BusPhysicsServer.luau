--!strict
--[[
	BusPhysicsServer.luau
	Server-side physics authority for Single-Body Raycast Air-Ride Otokar Kent C buses:
	  - Keeps unoccupied buses dead-level and rock-solid (anchored when stopped;
	    lightweight server raycast equilibrium + braking hold if exited while rolling)
	  - Releases anchor & assigns vehicle network ownership cleanly to the seated driver
	  - Enforces curbside kneeling rules (only when stopped; auto-relevels before moving)
	  - Receives throttled BusDriveInput telemetry from seated driver for authoritative
	    brake lights, reverse lights, air-brake state, and kneel auto-cancel
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BusConfig = require(Shared:WaitForChild("BusConfig"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local Remotes = require(Shared:WaitForChild("Remotes"))

local BusChassisBuilder = require(script.Parent:WaitForChild("BusChassisBuilder"))
local GrayboxBusBuilder = require(script.Parent:WaitForChild("GrayboxBusBuilder"))
local BusStateController = require(script.Parent:WaitForChild("BusStateController"))

type ChassisHandle = BusChassisBuilder.ChassisHandle
type CornerId = BusChassisBuilder.CornerId
type GrayboxBusHandle = GrayboxBusBuilder.GrayboxBusHandle

type PhysicsBusEntry = {
	BusId: string,
	Chassis: ChassisHandle,
	VisualHandle: GrayboxBusHandle,
	CurrentDriver: Player?,
	SeatedCharacter: Model?,
	SavedMassless: { [BasePart]: boolean },
	SeatedDescendantConn: RBXScriptConnection?,
	RaycastParams: RaycastParams,
}

local CORNERS: { CornerId } = { "FL", "FR", "RL", "RR" }
local UNOCCUPIED_ANCHOR_SPEED_SPS = 1.5

local BusPhysicsServer = {}

local entries: { [string]: PhysicsBusEntry } = {}
local started = false

local function zeroWheelForces(chassis: ChassisHandle)
	for _, corner in ipairs(CORNERS) do
		chassis.Wheels[corner].ForceActuator.Force = Vector3.zero
	end
end

local function setNetworkOwnerSafe(part: BasePart, owner: Player?)
	pcall(function()
		if not part.Anchored and part:CanSetNetworkOwnership() then
			part:SetNetworkOwner(owner)
		end
	end)
end

local function anchorDeadLevel(chassis: ChassisHandle)
	zeroWheelForces(chassis)
	chassis.Root.AssemblyLinearVelocity = Vector3.zero
	chassis.Root.AssemblyAngularVelocity = Vector3.zero
	chassis.Root.Anchored = true
end

local function stepUnoccupiedEquilibrium(entry: PhysicsBusEntry, dt: number)
	local root = entry.Chassis.Root
	if root.Anchored then
		return
	end

	local speed = root.AssemblyLinearVelocity.Magnitude
	local angSpeed = root.AssemblyAngularVelocity.Magnitude
	if speed < UNOCCUPIED_ANCHOR_SPEED_SPS and angSpeed < 0.25 then
		anchorDeadLevel(entry.Chassis)
		return
	end

	local mass = root.AssemblyMass
	if mass <= 0 or mass >= 1e9 or mass ~= mass then
		return
	end

	local suspCfg = BusConfig.Suspension
	local chassisCfg = BusConfig.Chassis
	local wheelR = BusConfig.Dimensions.WheelRadiusStuds
	local g = Workspace.Gravity
	local weight = mass * g
	local comLocal = root.CFrame:PointToObjectSpace(root.AssemblyCenterOfMass)
	local frontZ = entry.Chassis.Wheels.FL.LocalZ
	local rearZ = entry.Chassis.Wheels.RL.LocalZ
	local wheelbase = math.max(math.abs(rearZ - frontZ), 1.0)
	local dFront = math.clamp(math.abs(comLocal.Z - frontZ), 0.1, wheelbase - 0.1)
	local dRear = math.clamp(math.abs(rearZ - comLocal.Z), 0.1, wheelbase - 0.1)

	local fFront = (weight * (dRear / wheelbase)) * 0.5
	local fRear = (weight * (dFront / wheelbase)) * 0.5
	local kFront = fFront / suspCfg.TargetStaticCompressionStuds
	local kRear = fRear / suspCfg.TargetStaticCompressionStuds
	local cFront = suspCfg.DampingRatio * 2 * math.sqrt(kFront * (fFront / g))
	local cRear = suspCfg.DampingRatio * 2 * math.sqrt(kRear * (fRear / g))

	local upVec = root.CFrame.UpVector
	local maxRayDist = suspCfg.FreeSpringLengthStuds + wheelR
	local brakeGain = math.min(chassisCfg.StaticHoldDamping, 0.75 / dt)

	for _, corner in ipairs(CORNERS) do
		local rig = entry.Chassis.Wheels[corner]
		local hubPos = rig.HubAttachment.WorldPosition
		local castOrigin = hubPos + upVec * suspCfg.CastOriginUpOffsetStuds
		local result = Workspace:Raycast(castOrigin, -upVec * maxRayDist, entry.RaycastParams)
		if result then
			local springLen = result.Distance - wheelR
			local comp = math.max(0, suspCfg.FreeSpringLengthStuds - springLen)
			local hubVel = root:GetVelocityAtPosition(hubPos)
			local vUp = hubVel:Dot(upVec)
			local k = if rig.IsFront then kFront else kRear
			local c = if rig.IsFront then cFront else cRear
			local staticF = if rig.IsFront then fFront else fRear
			local fNormal = math.clamp(k * comp - c * vUp, 0, staticF * suspCfg.MaxWheelForceMultiplier)

			local mCorner = staticF / g
			local horizVel = hubVel - upVec * vUp
			local fBrake = -horizVel * mCorner * brakeGain
			local maxBrake = chassisCfg.StaticHoldFrictionCoeff * fNormal
			if fBrake.Magnitude > maxBrake and fBrake.Magnitude > 1e-4 then
				fBrake = fBrake.Unit * maxBrake
			end
			rig.ForceActuator.Force = upVec * fNormal + fBrake
		else
			rig.ForceActuator.Force = Vector3.zero
		end
	end
end

local function restoreSeatedCharacterMass(entry: PhysicsBusEntry)
	if entry.SeatedDescendantConn then
		entry.SeatedDescendantConn:Disconnect()
		entry.SeatedDescendantConn = nil
	end

	for part, wasMassless in pairs(entry.SavedMassless) do
		if part.Parent ~= nil then
			part.Massless = wasMassless
		end
	end
	table.clear(entry.SavedMassless)
	entry.SeatedCharacter = nil
end

local function applySeatedCharacterMassless(entry: PhysicsBusEntry, character: Model)
	if entry.SeatedCharacter == character then
		return
	end
	restoreSeatedCharacterMass(entry)
	entry.SeatedCharacter = character

	for _, desc in ipairs(character:GetDescendants()) do
		if desc:IsA("BasePart") then
			entry.SavedMassless[desc] = desc.Massless
			desc.Massless = true
		end
	end

	entry.SeatedDescendantConn = character.DescendantAdded:Connect(function(desc: Instance)
		if desc:IsA("BasePart") and entry.SavedMassless[desc] == nil then
			entry.SavedMassless[desc] = desc.Massless
			desc.Massless = true
		end
	end)
end

local function onSeatOccupantChanged(entry: PhysicsBusEntry)
	local seat = entry.VisualHandle.DriverSeat
	local occupant = seat.Occupant
	local newDriver: Player? = nil
	local occupantChar: Model? = nil

	if occupant then
		local character = occupant.Parent
		if character and character:IsA("Model") then
			occupantChar = character
			newDriver = Players:GetPlayerFromCharacter(character)
		end
	end

	if occupantChar then
		applySeatedCharacterMassless(entry, occupantChar)
	else
		restoreSeatedCharacterMass(entry)
	end

	entry.CurrentDriver = newDriver

	if newDriver then
		-- Release anchor and hand network ownership cleanly to the seated driver
		entry.Chassis.Root.Anchored = false
		setNetworkOwnerSafe(entry.Chassis.Root, newDriver)
	else
		-- Clear service brake flag and take server ownership; anchor immediately if stopped
		BusStateController.SetDriveTelemetry(entry.BusId, false, nil, nil)
		setNetworkOwnerSafe(entry.Chassis.Root, nil)
		if entry.Chassis.Root.AssemblyLinearVelocity.Magnitude < UNOCCUPIED_ANCHOR_SPEED_SPS then
			anchorDeadLevel(entry.Chassis)
		end
	end
end

local function handleDriveInput(player: Player, busId: unknown, payload: unknown)
	if typeof(busId) ~= "string" or typeof(payload) ~= "table" then
		return
	end
	local entry = entries[busId]
	if not entry or entry.CurrentDriver ~= player then
		return
	end

	local data = payload :: { [string]: any }
	local braking = data.Braking == true
	local throttle = if typeof(data.Throttle) == "number" then math.clamp(data.Throttle, 0, 1) else 0
	local airBar = if typeof(data.AirPressureBar) == "number"
		then math.clamp(data.AirPressureBar, 0, BusConfig.AirBrakes.MaxPressureBar)
		else nil
	local airLow = if typeof(data.AirPressureLow) == "boolean" then data.AirPressureLow else nil

	-- Auto-relevel curbside kneeling when driver applies throttle to move
	if throttle > 0.08 then
		local state = BusStateController.GetState(busId)
		if
			state
			and state.KneelActive
			and not state.ParkingBrakeOn
			and not state.FrontDoorOpen
			and not state.MiddleDoorOpen
			and state.Gear ~= "N"
		then
			BusStateController.SetKneelActive(busId, false)
		end
	end

	BusStateController.SetDriveTelemetry(busId, braking, airBar, airLow)
end

function BusPhysicsServer.RegisterBus(chassis: ChassisHandle, visualHandle: GrayboxBusHandle)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.IgnoreWater = true
	params.FilterDescendantsInstances = { chassis.Model }

	local entry: PhysicsBusEntry = {
		BusId = chassis.BusId,
		Chassis = chassis,
		VisualHandle = visualHandle,
		CurrentDriver = nil,
		SeatedCharacter = nil,
		SavedMassless = {},
		SeatedDescendantConn = nil,
		RaycastParams = params,
	}
	entries[chassis.BusId] = entry

	-- Guarantee the left-hand driver seat itself adds zero lateral mass bias
	visualHandle.DriverSeat.Massless = true

	-- Start anchored dead-level until a driver sits in the DriverSeat
	anchorDeadLevel(chassis)

	visualHandle.DriverSeat:GetPropertyChangedSignal("Occupant"):Connect(function()
		onSeatOccupantChanged(entry)
	end)
end

function BusPhysicsServer.Start()
	if started then
		return
	end
	started = true

	local driveInputEvent = Remotes.GetEvent("BusDriveInput")
	driveInputEvent.OnServerEvent:Connect(handleDriveInput)

	local suspCfg = BusConfig.Suspension
	local maxDt = BusConfig.Chassis.MaxPhysicsStepDt

	RunService.PreSimulation:Connect(function(rawDt: number)
		local dt = math.min(math.max(rawDt, 1 / 240), maxDt)
		for _, entry in pairs(entries) do
			if entry.CurrentDriver == nil and not entry.Chassis.Root.Anchored then
				stepUnoccupiedEquilibrium(entry, dt)
			end
		end
	end)

	RunService.Heartbeat:Connect(function()
		for _, entry in pairs(entries) do
			local state = BusStateController.GetState(entry.BusId)
			if not state then
				continue
			end

			-- Auto-cancel kneel if the bus starts moving above kneel speed threshold
			local speedKmh = GameConfig.StudsPerSecToKmh(entry.Chassis.Root.AssemblyLinearVelocity.Magnitude)
			if state.KneelActive and speedKmh > suspCfg.KneelMaxSpeedKmh then
				BusStateController.SetKneelActive(entry.BusId, false)
				state = BusStateController.GetState(entry.BusId)
				if not state then
					continue
				end
			end

			-- Sync authoritative attributes onto Model so owning client stays in exact lockstep
			local model = entry.Chassis.Model
			model:SetAttribute("TargetKneel", state.KneelActive)
			model:SetAttribute("Gear", state.Gear)
			model:SetAttribute("ParkingBrakeOn", state.ParkingBrakeOn)
			model:SetAttribute("DoorInterlockActive", state.DoorInterlockActive)
		end
	end)
end

return BusPhysicsServer
