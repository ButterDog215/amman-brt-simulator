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
local BusTireModel = require(Shared:WaitForChild("BusTireModel"))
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
	KneelAlpha: number,
	KneelState: BusConfig.KneelStateId,
	ReportedSpeedKmh: number,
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
	local lookVec = root.CFrame.LookVector
	local rightVec = root.CFrame.RightVector
	local kneelDropStuds = BusConfig.Kneel.DropStuds
	local brakeGain = math.min(chassisCfg.StaticHoldDamping, 0.75 / dt)
	local stictionGain = math.min(chassisCfg.LowSpeedStictionDamping, 0.85 / dt)
	local aboveCrawlSpeed = speed >= BusConfig.Tires.CrawlStictionSpeedStudsPerSec

	for _, corner in ipairs(CORNERS) do
		local rig = entry.Chassis.Wheels[corner]
		local hubPos = rig.HubAttachment.WorldPosition
		local castOrigin = hubPos + upVec * suspCfg.CastOriginUpOffsetStuds
		local freeLen = suspCfg.FreeSpringLengthStuds - (if rig.IsRight then kneelDropStuds * entry.KneelAlpha else 0)
		local result = Workspace:Raycast(castOrigin, -upVec * (freeLen + wheelR), entry.RaycastParams)
		if result then
			local gNorm = result.Normal
			local springLen = result.Distance - wheelR
			local comp = math.max(0, freeLen - springLen)
			local hubVel = root:GetVelocityAtPosition(hubPos)
			local vNorm = hubVel:Dot(gNorm)
			local k = if rig.IsFront then kFront else kRear
			local c = if rig.IsFront then cFront else cRear
			local staticF = if rig.IsFront then fFront else fRear
			local fNormal = math.clamp(k * comp - c * vNorm, 0, staticF * suspCfg.MaxWheelForceMultiplier)

			local rawFwd = lookVec - gNorm * lookVec:Dot(gNorm)
			local fwdAxis = if rawFwd.Magnitude > 1e-4 then rawFwd.Unit else lookVec
			local rawRight = fwdAxis:Cross(gNorm)
			local rightAxis = if rawRight.Magnitude > 1e-4 then rawRight.Unit else rightVec

			local mCorner = staticF / g
			local vFwd = hubVel:Dot(fwdAxis)
			local vLat = hubVel:Dot(rightAxis)
			local maxBrake = chassisCfg.StaticHoldFrictionCoeff * fNormal
			local fLong = math.clamp(mCorner * g * fwdAxis.Y - vFwd * mCorner * brakeGain, -maxBrake, maxBrake)
			local fLat = BusTireModel.ComputeLateralForce(
				rig.IsFront,
				fNormal,
				mCorner,
				vLat,
				rightAxis.Y,
				stictionGain,
				g,
				aboveCrawlSpeed,
				true
			)
			rig.ForceActuator.Force = gNorm * fNormal + fwdAxis * fLong + rightAxis * fLat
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
		entry.ReportedSpeedKmh = 0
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
	local airBar = if typeof(data.AirPressureBar) == "number"
		then math.clamp(data.AirPressureBar, 0, BusConfig.AirBrakes.MaxPressureBar)
		else nil
	local airLow = if typeof(data.AirPressureLow) == "boolean" then data.AirPressureLow else nil
	if typeof(data.SpeedKmh) == "number" and data.SpeedKmh == data.SpeedKmh then
		entry.ReportedSpeedKmh = math.max(0, data.SpeedKmh)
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
		KneelAlpha = 0,
		KneelState = "Level",
		ReportedSpeedKmh = 0,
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

	local kneelCfg = BusConfig.Kneel
	local maxDt = BusConfig.Chassis.MaxPhysicsStepDt

	RunService.PreSimulation:Connect(function(rawDt: number)
		local dt = math.min(math.max(rawDt, 1 / 240), maxDt)
		for _, entry in pairs(entries) do
			if entry.CurrentDriver == nil and not entry.Chassis.Root.Anchored then
				stepUnoccupiedEquilibrium(entry, dt)
			end
		end
	end)

	RunService.Heartbeat:Connect(function(rawDt: number)
		local dt = math.min(math.max(rawDt, 1 / 240), 0.1)
		local kneelRate = 1 / math.max(kneelCfg.KneelDuration, 0.2)
		local raiseRate = 1 / math.max(kneelCfg.RaiseDuration, 0.2)

		for _, entry in pairs(entries) do
			local state = BusStateController.GetState(entry.BusId)
			if not state then
				continue
			end

			-- Safety interlock: auto-unkneel smoothly if bus drives above AutoUnkneelSpeedKmh (6 km/h)
			local serverSpeedKmh = GameConfig.StudsPerSecToKmh(entry.Chassis.Root.AssemblyLinearVelocity.Magnitude)
			local effectiveSpeedKmh = if entry.CurrentDriver ~= nil
				then math.max(serverSpeedKmh, entry.ReportedSpeedKmh)
				else serverSpeedKmh
			if state.KneelActive and effectiveSpeedKmh > kneelCfg.AutoUnkneelSpeedKmh then
				BusStateController.SetKneelActive(entry.BusId, false)
				state = BusStateController.GetState(entry.BusId)
				if not state then
					continue
				end
			end

			-- Advance authoritative ECAS KneelAlpha & KneelState
			local targetKneel = state.KneelActive
			local nextAlpha = if targetKneel
				then math.min(1, entry.KneelAlpha + kneelRate * dt)
				else math.max(0, entry.KneelAlpha - raiseRate * dt)
			if targetKneel and nextAlpha >= 1 - 1e-4 then
				nextAlpha = 1
			elseif (not targetKneel) and nextAlpha <= 1e-4 then
				nextAlpha = 0
			end
			entry.KneelAlpha = nextAlpha

			local nextState: BusConfig.KneelStateId = if targetKneel
				then (if nextAlpha >= 1 - 1e-4 then "Kneeled" else "Kneeling")
				else (if nextAlpha <= 1e-4 then "Level" else "Raising")
			entry.KneelState = nextState

			-- Sync authoritative attributes onto Model so clients & audio stay in exact lockstep
			local model = entry.Chassis.Model
			if model:GetAttribute("KneelTarget") ~= targetKneel then
				model:SetAttribute("KneelTarget", targetKneel)
				model:SetAttribute("TargetKneel", targetKneel)
			end
			if model:GetAttribute("KneelState") ~= nextState then
				model:SetAttribute("KneelState", nextState)
			end
			local prevAttrAlpha = model:GetAttribute("KneelAlpha")
			if typeof(prevAttrAlpha) ~= "number" or math.abs(prevAttrAlpha - nextAlpha) > 0.004 or nextAlpha == 0 or nextAlpha == 1 then
				if prevAttrAlpha ~= nextAlpha then
					model:SetAttribute("KneelAlpha", nextAlpha)
				end
			end
			if model:GetAttribute("Gear") ~= state.Gear then
				model:SetAttribute("Gear", state.Gear)
			end
			if model:GetAttribute("ParkingBrakeOn") ~= state.ParkingBrakeOn then
				model:SetAttribute("ParkingBrakeOn", state.ParkingBrakeOn)
			end
			if model:GetAttribute("DoorInterlockActive") ~= state.DoorInterlockActive then
				model:SetAttribute("DoorInterlockActive", state.DoorInterlockActive)
			end
		end
	end)
end

return BusPhysicsServer
