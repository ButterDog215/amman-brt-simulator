--!strict
--[[
	BusPhysicsServer.luau
	Server-side physics authority for drivable Otokar Kent C buses:
	  - Assigns vehicle network ownership cleanly to the seated driver for zero-lag controls
	  - Holds bus stationary with parking brake when unoccupied
	  - Enforces curbside kneeling rules (only when stopped; auto-relevels before moving)
	  - Receives throttled BusDriveInput telemetry from seated driver for authoritative
	    brake lights, reverse lights, air-brake state, and kneel auto-cancel
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BusConfig = require(Shared:WaitForChild("BusConfig"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local Remotes = require(Shared:WaitForChild("Remotes"))

local BusChassisBuilder = require(script.Parent:WaitForChild("BusChassisBuilder"))
local GrayboxBusBuilder = require(script.Parent:WaitForChild("GrayboxBusBuilder"))
local BusStateController = require(script.Parent:WaitForChild("BusStateController"))

type ChassisHandle = BusChassisBuilder.ChassisHandle
type GrayboxBusHandle = GrayboxBusBuilder.GrayboxBusHandle

type PhysicsBusEntry = {
	BusId: string,
	Chassis: ChassisHandle,
	VisualHandle: GrayboxBusHandle,
	CurrentDriver: Player?,
	KneelAlpha: number,
}

local BusPhysicsServer = {}

local entries: { [string]: PhysicsBusEntry } = {}
local started = false

local function setWheelHoldBrakes(chassis: ChassisHandle, holdTorque: number)
	for _, rig in pairs(chassis.Wheels) do
		rig.WheelMotor.AngularVelocity = 0
		rig.WheelMotor.MotorMaxTorque = holdTorque
	end
end

local function setNetworkOwnerSafe(part: BasePart, owner: Player?)
	pcall(function()
		if part:CanSetNetworkOwnership() then
			part:SetNetworkOwner(owner)
		end
	end)
end

local function onSeatOccupantChanged(entry: PhysicsBusEntry)
	local seat = entry.VisualHandle.DriverSeat
	local occupant = seat.Occupant
	local newDriver: Player? = nil

	if occupant then
		local character = occupant.Parent
		if character then
			newDriver = Players:GetPlayerFromCharacter(character)
		end
	end

	entry.CurrentDriver = newDriver
	setNetworkOwnerSafe(entry.Chassis.Root, newDriver)

	if not newDriver then
		-- Clear service brake flag and hold firmly with parking brake while unoccupied
		BusStateController.SetDriveTelemetry(entry.BusId, false, nil, nil)
		local state = BusStateController.GetState(entry.BusId)
		local holdTorque = if state and state.ParkingBrakeOn
			then BusConfig.AirBrakes.ParkingBrakeTorque
			else BusConfig.Chassis.CoastDragTorque
		setWheelHoldBrakes(entry.Chassis, holdTorque)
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

	-- Auto-relevel curbside kneeling when driver applies throttle to move (doors closed, park brake off, drive/reverse gear)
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
	local entry: PhysicsBusEntry = {
		BusId = chassis.BusId,
		Chassis = chassis,
		VisualHandle = visualHandle,
		CurrentDriver = nil,
		KneelAlpha = 0,
	}
	entries[chassis.BusId] = entry

	-- Start server-owned with parking brake engaged
	setNetworkOwnerSafe(chassis.Root, nil)
	setWheelHoldBrakes(chassis, BusConfig.AirBrakes.ParkingBrakeTorque)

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
	local kneelRate = 1 / math.max(suspCfg.KneelTransitionSeconds, 0.2)

	RunService.Heartbeat:Connect(function(dt: number)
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

			-- When unoccupied (server-owned), smoothly drive curbside kneeling springs & hold brakes here
			if entry.CurrentDriver == nil then
				local targetAlpha = if state.KneelActive then 1 else 0
				if entry.KneelAlpha < targetAlpha then
					entry.KneelAlpha = math.min(targetAlpha, entry.KneelAlpha + kneelRate * dt)
				elseif entry.KneelAlpha > targetAlpha then
					entry.KneelAlpha = math.max(targetAlpha, entry.KneelAlpha - kneelRate * dt)
				end

				local rightFreeLen = suspCfg.FreeLengthStuds - suspCfg.KneelSpringDropStuds * entry.KneelAlpha
				entry.Chassis.Wheels.FR.Spring.FreeLength = rightFreeLen
				entry.Chassis.Wheels.RR.Spring.FreeLength = rightFreeLen
				entry.Chassis.Wheels.FL.Spring.FreeLength = suspCfg.FreeLengthStuds
				entry.Chassis.Wheels.RL.Spring.FreeLength = suspCfg.FreeLengthStuds

				local holdTorque = if state.ParkingBrakeOn or state.DoorInterlockActive
					then BusConfig.AirBrakes.ParkingBrakeTorque
					else BusConfig.Chassis.CoastDragTorque
				setWheelHoldBrakes(entry.Chassis, holdTorque)
			end
		end
	end)
end

return BusPhysicsServer
