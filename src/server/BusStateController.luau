--!strict
--[[
	BusStateController.luau
	Authoritative server-side bus state controller for the drivable Otokar Kent C bus.
	Validates driver actions from BusActionRequest, animates moving-bus Weld door leaves,
	drives headlights/taillights/brake lights/reverse lamps/interior lights,
	drives Left/Right Indicators and 4-corner Hazards from ONE single shared server flash clock,
	updates lit 3D dashboard switches, and replicates BusStateSnapshot.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BusConfig = require(Shared:WaitForChild("BusConfig"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local GrayboxBusBuilder = require(script.Parent:WaitForChild("GrayboxBusBuilder"))

type GrayboxBusHandle = GrayboxBusBuilder.GrayboxBusHandle
type DoorLeafPair = GrayboxBusBuilder.DoorLeafPair
type BusStateSnapshot = Remotes.BusStateSnapshot

type ManagedBus = {
	Handle: GrayboxBusHandle,
	State: BusStateSnapshot,
	FrontDoorAnimGen: number,
	MidDoorAnimGen: number,
}

-- Visual lamp & switch colors
local COLOR_LAMP_OFF = Color3.fromRGB(64, 66, 70)
local COLOR_HEADLIGHT_ON = Color3.fromRGB(255, 246, 224)
local COLOR_TAILLIGHT_ON = Color3.fromRGB(190, 24, 34)
local COLOR_BRAKE_ON = Color3.fromRGB(255, 34, 42)
local COLOR_REVERSE_ON = Color3.fromRGB(246, 248, 252)
local COLOR_AMBER_ON = Color3.fromRGB(255, 176, 28)
local COLOR_INTERIOR_ON = Color3.fromRGB(238, 228, 208) -- Glare-free warm strip
local COLOR_TELLTALE_GREEN = Color3.fromRGB(46, 214, 112)

local COLOR_SWITCH_OFF = Color3.fromRGB(50, 55, 64)
local COLOR_SWITCH_ACTIVE_TEAL = Color3.fromRGB(0, 168, 150)
local COLOR_SWITCH_ACTIVE_AMBER = Color3.fromRGB(245, 166, 28)
local COLOR_SWITCH_ACTIVE_CRIMSON = Color3.fromRGB(196, 30, 58)
local COLOR_SWITCH_ACTIVE_GREEN = Color3.fromRGB(46, 196, 118)

local GEAR_ACTION_MAP: { [string]: BusConfig.GearId } = {
	Gear1 = "1",
	Gear2 = "2",
	Gear3 = "3",
	GearD = "D",
	GearN = "N",
	GearR = "R",
}

local BusStateController = {}

local buses: { [string]: ManagedBus } = {}
local defaultBusId: string? = nil
local started = false

-- ONE single shared server flash clock/phase synced to Workspace:GetServerTimeNow()
local sharedBlinkPhase = false

local function setLampVisual(part: Part, isOn: boolean, onColor: Color3, useNeon: boolean?)
	part.Color = if isOn then onColor else COLOR_LAMP_OFF
	local neon = if useNeon ~= nil then useNeon else true
	part.Material = if isOn and neon then Enum.Material.Neon else Enum.Material.SmoothPlastic
end

local function setSwitchVisual(switches: { [string]: Part }, actionId: string, isOn: boolean, onColor: Color3)
	local btn = switches[actionId]
	if not btn then
		return
	end
	btn.Color = if isOn then onColor else COLOR_SWITCH_OFF
	btn.Material = Enum.Material.SmoothPlastic
end

local function animateDoorPair(pair: DoorLeafPair, open: boolean, duration: number)
	local tweenInfo = TweenInfo.new(duration, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
	local targetL = if open then pair.LeftOpenC0 else pair.LeftClosedC0
	local targetR = if open then pair.RightOpenC0 else pair.RightClosedC0

	local collide = (not open) and BusConfig.ShowGrayboxBody
	pair.Left.CanCollide = collide
	pair.Right.CanCollide = collide

	TweenService:Create(pair.LeftWeld, tweenInfo, { C0 = targetL }):Play()
	TweenService:Create(pair.RightWeld, tweenInfo, { C0 = targetR }):Play()
end

local function scheduleDoorAnimation(managed: ManagedBus, isFront: boolean, open: boolean)
	local doorCfg = BusConfig.Doors
	local pair = if isFront then managed.Handle.FrontDoor else managed.Handle.MiddleDoor
	local duration = if isFront
		then (if open then doorCfg.FrontDoorOpenSeconds else doorCfg.FrontDoorCloseSeconds)
		else (if open then doorCfg.MiddleDoorOpenSeconds else doorCfg.MiddleDoorCloseSeconds)
	local delaySec = if (not isFront and not open)
		then doorCfg.CloseWarningChimeLeadSeconds
		else doorCfg.ValveDelaySeconds

	local nextGen: number
	if isFront then
		managed.FrontDoorAnimGen += 1
		nextGen = managed.FrontDoorAnimGen
	else
		managed.MidDoorAnimGen += 1
		nextGen = managed.MidDoorAnimGen
	end

	task.delay(delaySec, function()
		local currentGen = if isFront then managed.FrontDoorAnimGen else managed.MidDoorAnimGen
		if currentGen ~= nextGen then
			return
		end
		animateDoorPair(pair, open, duration)
	end)
end

local function applyBlinkVisuals(managed: ManagedBus)
	local handle = managed.Handle
	local state = managed.State
	local anyActive = state.HazardsOn or state.LeftIndicatorOn or state.RightIndicatorOn
	local blink = anyActive and sharedBlinkPhase
	state.BlinkPhase = blink

	local leftLit = blink and (state.HazardsOn or state.LeftIndicatorOn)
	local rightLit = blink and (state.HazardsOn or state.RightIndicatorOn)

	for _, lamp in ipairs(handle.LeftIndicators) do
		setLampVisual(lamp, leftLit, COLOR_AMBER_ON, true)
	end
	for _, lamp in ipairs(handle.RightIndicators) do
		setLampVisual(lamp, rightLit, COLOR_AMBER_ON, true)
	end

	setLampVisual(handle.DashTellTaleL, leftLit, COLOR_TELLTALE_GREEN, false)
	setLampVisual(handle.DashTellTaleR, rightLit, COLOR_TELLTALE_GREEN, false)

	local hazardBtnLit = state.HazardsOn and sharedBlinkPhase
	setSwitchVisual(handle.Switches, "ToggleHazards", hazardBtnLit, COLOR_SWITCH_ACTIVE_CRIMSON)
end

local function applyAllVisuals(managed: ManagedBus, instantDoors: boolean?)
	local handle = managed.Handle
	local state = managed.State

	for _, hl in ipairs(handle.Headlights) do
		setLampVisual(hl, state.HeadlightsOn, COLOR_HEADLIGHT_ON, true)
	end
	for _, spot in ipairs(handle.HeadlightSpotLights) do
		spot.Enabled = state.HeadlightsOn
	end
	for _, tl in ipairs(handle.Taillights) do
		setLampVisual(tl, state.HeadlightsOn, COLOR_TAILLIGHT_ON, true)
	end
	for _, bl in ipairs(handle.BrakeLights) do
		setLampVisual(bl, state.Braking or state.ParkingBrakeOn, COLOR_BRAKE_ON, true)
	end
	for _, rl in ipairs(handle.ReverseLights) do
		setLampVisual(rl, state.ReverseLightsOn, COLOR_REVERSE_ON, true)
	end
	-- Glare-free interior strips: SmoothPlastic (never Neon) + soft warm PointLights
	for _, strip in ipairs(handle.InteriorLights) do
		setLampVisual(strip, state.InteriorLightsOn, COLOR_INTERIOR_ON, false)
	end
	for _, pl in ipairs(handle.InteriorPointLights) do
		pl.Enabled = state.InteriorLightsOn
	end

	-- Switch lighting
	setSwitchVisual(handle.Switches, "ToggleFrontDoor", state.FrontDoorOpen, COLOR_SWITCH_ACTIVE_TEAL)
	setSwitchVisual(handle.Switches, "ToggleMiddleDoor", state.MiddleDoorOpen, COLOR_SWITCH_ACTIVE_TEAL)
	setSwitchVisual(handle.Switches, "ToggleHeadlights", state.HeadlightsOn, COLOR_SWITCH_ACTIVE_GREEN)
	setSwitchVisual(handle.Switches, "ToggleInteriorLights", state.InteriorLightsOn, COLOR_SWITCH_ACTIVE_AMBER)
	setSwitchVisual(handle.Switches, "ToggleParkingBrake", state.ParkingBrakeOn, COLOR_SWITCH_ACTIVE_CRIMSON)
	setSwitchVisual(handle.Switches, "ToggleKneel", state.KneelActive, COLOR_SWITCH_ACTIVE_AMBER)

	for gearAction, gearId in pairs(GEAR_ACTION_MAP) do
		local isSelected = state.Gear == gearId
		local gearColor = if gearId == "R"
			then COLOR_SWITCH_ACTIVE_CRIMSON
			elseif gearId == "N" then COLOR_SWITCH_ACTIVE_AMBER
			else COLOR_SWITCH_ACTIVE_TEAL
		setSwitchVisual(handle.Switches, gearAction, isSelected, gearColor)
	end

	if instantDoors then
		local frontCollide = (not state.FrontDoorOpen) and BusConfig.ShowGrayboxBody
		handle.FrontDoor.LeftWeld.C0 = if state.FrontDoorOpen
			then handle.FrontDoor.LeftOpenC0
			else handle.FrontDoor.LeftClosedC0
		handle.FrontDoor.RightWeld.C0 = if state.FrontDoorOpen
			then handle.FrontDoor.RightOpenC0
			else handle.FrontDoor.RightClosedC0
		handle.FrontDoor.Left.CanCollide = frontCollide
		handle.FrontDoor.Right.CanCollide = frontCollide

		local midCollide = (not state.MiddleDoorOpen) and BusConfig.ShowGrayboxBody
		handle.MiddleDoor.LeftWeld.C0 = if state.MiddleDoorOpen
			then handle.MiddleDoor.LeftOpenC0
			else handle.MiddleDoor.LeftClosedC0
		handle.MiddleDoor.RightWeld.C0 = if state.MiddleDoorOpen
			then handle.MiddleDoor.RightOpenC0
			else handle.MiddleDoor.RightClosedC0
		handle.MiddleDoor.Left.CanCollide = midCollide
		handle.MiddleDoor.Right.CanCollide = midCollide
	end

	-- Exterior front-door prompt label reflects current state
	handle.FrontDoorExteriorPrompt.ActionText = if state.FrontDoorOpen
		then "Close Front Door"
		else "Open Front Door"

	applyBlinkVisuals(managed)
end

local function cloneSnapshot(state: BusStateSnapshot): BusStateSnapshot
	return table.clone(state)
end

local function broadcastState(managed: ManagedBus)
	local syncEvent = Remotes.GetEvent("BusStateSync")
	syncEvent:FireAllClients(cloneSnapshot(managed.State))
end

local function isPlayerDriverOfBus(player: Player, managed: ManagedBus): boolean
	local character = player.Character
	if not character then
		return false
	end
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	if not humanoid then
		return false
	end
	return managed.Handle.DriverSeat.Occupant == humanoid
end

local function getBusSpeedKmh(managed: ManagedBus): number
	return GameConfig.StudsPerSecToKmh(managed.Handle.Root.AssemblyLinearVelocity.Magnitude)
end

local function handleBusAction(player: Player, actionId: unknown, requestedBusId: unknown)
	if typeof(actionId) ~= "string" then
		return
	end

	local targetBusId = if typeof(requestedBusId) == "string" then requestedBusId else defaultBusId
	if not targetBusId then
		return
	end

	local managed = buses[targetBusId]
	if not managed then
		return
	end

	if not isPlayerDriverOfBus(player, managed) then
		return
	end

	local state = managed.State
	local changed = false

	if actionId == "ToggleFrontDoor" then
		if state.FrontDoorOpen or getBusSpeedKmh(managed) <= BusConfig.Doors.MaxSpeedToOpenKmh then
			state.FrontDoorOpen = not state.FrontDoorOpen
			state.DoorInterlockActive = state.FrontDoorOpen or state.MiddleDoorOpen
			scheduleDoorAnimation(managed, true, state.FrontDoorOpen)
			changed = true
		end
	elseif actionId == "ToggleMiddleDoor" then
		if state.MiddleDoorOpen or getBusSpeedKmh(managed) <= BusConfig.Doors.MaxSpeedToOpenKmh then
			state.MiddleDoorOpen = not state.MiddleDoorOpen
			state.DoorInterlockActive = state.FrontDoorOpen or state.MiddleDoorOpen
			scheduleDoorAnimation(managed, false, state.MiddleDoorOpen)
			changed = true
		end
	elseif actionId == "ToggleHeadlights" then
		state.HeadlightsOn = not state.HeadlightsOn
		changed = true
	elseif actionId == "ToggleInteriorLights" then
		state.InteriorLightsOn = not state.InteriorLightsOn
		changed = true
	elseif actionId == "ToggleHazards" then
		state.HazardsOn = not state.HazardsOn
		changed = true
	elseif actionId == "LeftIndicator" then
		state.LeftIndicatorOn = not state.LeftIndicatorOn
		if state.LeftIndicatorOn then
			state.RightIndicatorOn = false
		end
		changed = true
	elseif actionId == "RightIndicator" then
		state.RightIndicatorOn = not state.RightIndicatorOn
		if state.RightIndicatorOn then
			state.LeftIndicatorOn = false
		end
		changed = true
	elseif actionId == "ToggleParkingBrake" then
		state.ParkingBrakeOn = not state.ParkingBrakeOn
		changed = true
	elseif actionId == "ToggleKneel" then
		if state.KneelActive then
			state.KneelActive = false
			changed = true
		elseif getBusSpeedKmh(managed) <= BusConfig.Kneel.MaxActivateSpeedKmh then
			state.KneelActive = true
			changed = true
		end
	elseif GEAR_ACTION_MAP[actionId] ~= nil then
		local nextGear = GEAR_ACTION_MAP[actionId]
		if state.Gear ~= nextGear then
			local canShift = true
			if nextGear == "R" then
				local forwardVel = managed.Handle.Root.CFrame.LookVector:Dot(managed.Handle.Root.AssemblyLinearVelocity)
				if GameConfig.StudsPerSecToKmh(forwardVel) > BusConfig.Transmission.MaxShiftSpeedToReverseKmh then
					canShift = false
				end
			end
			if canShift then
				state.Gear = nextGear
				state.ReverseLightsOn = nextGear == "R"
				changed = true
			end
		end
	end

	if changed then
		applyAllVisuals(managed, false)
		broadcastState(managed)
	end
end

function BusStateController.GetState(busId: string): BusStateSnapshot?
	local managed = buses[busId]
	if not managed then
		return nil
	end
	return managed.State
end

function BusStateController.SetKneelActive(busId: string, active: boolean)
	local managed = buses[busId]
	if not managed or managed.State.KneelActive == active then
		return
	end
	managed.State.KneelActive = active
	applyAllVisuals(managed, false)
	broadcastState(managed)
end

function BusStateController.SetDriveTelemetry(
	busId: string,
	braking: boolean,
	airPressureBar: number?,
	airPressureLow: boolean?
)
	local managed = buses[busId]
	if not managed then
		return
	end
	local state = managed.State
	local brakeChanged = state.Braking ~= braking
	state.Braking = braking
	if airPressureBar ~= nil then
		state.AirPressureBar = airPressureBar
	end
	if airPressureLow ~= nil then
		state.AirPressureLow = airPressureLow
	end

	if brakeChanged then
		for _, bl in ipairs(managed.Handle.BrakeLights) do
			setLampVisual(bl, state.Braking or state.ParkingBrakeOn, COLOR_BRAKE_ON, true)
		end
	end
end

function BusStateController.RegisterBus(handle: GrayboxBusHandle)
	local initialState: BusStateSnapshot = {
		BusId = handle.BusId,
		FrontDoorOpen = true, -- Open on spawn so driver can walk right in from the mock station
		MiddleDoorOpen = false,
		HeadlightsOn = false,
		InteriorLightsOn = true,
		HazardsOn = false,
		LeftIndicatorOn = false,
		RightIndicatorOn = false,
		ParkingBrakeOn = true,
		KneelActive = false,
		Gear = BusConfig.Transmission.DefaultGear,
		BlinkPhase = false,
		Braking = false,
		ReverseLightsOn = false,
		DoorInterlockActive = true,
		AirPressureBar = BusConfig.AirBrakes.InitialPressureBar,
		AirPressureLow = false,
	}

	local managed: ManagedBus = {
		Handle = handle,
		State = initialState,
		FrontDoorAnimGen = 0,
		MidDoorAnimGen = 0,
	}

	buses[handle.BusId] = managed
	if defaultBusId == nil then
		defaultBusId = handle.BusId
	end

	-- Exterior front door button prompt (usable by any nearby player when bus is stopped)
	handle.FrontDoorExteriorPrompt.Triggered:Connect(function()
		local state = managed.State
		if state.FrontDoorOpen or getBusSpeedKmh(managed) <= BusConfig.Doors.MaxSpeedToOpenKmh then
			state.FrontDoorOpen = not state.FrontDoorOpen
			state.DoorInterlockActive = state.FrontDoorOpen or state.MiddleDoorOpen
			scheduleDoorAnimation(managed, true, state.FrontDoorOpen)
			applyAllVisuals(managed, false)
			broadcastState(managed)
		end
	end)

	-- Unobstructed driver seat prompt (auto-hides while occupied)
	local seat = handle.DriverSeat
	local seatPrompt = handle.DriverSeatPrompt
	seatPrompt.Enabled = seat.Occupant == nil
	seat:GetPropertyChangedSignal("Occupant"):Connect(function()
		seatPrompt.Enabled = seat.Occupant == nil
	end)
	seatPrompt.Triggered:Connect(function(player: Player)
		if seat.Occupant ~= nil then
			return
		end
		local character = player.Character
		if not character then
			return
		end
		local humanoid = character:FindFirstChildOfClass("Humanoid")
		if humanoid and humanoid.Health > 0 then
			seat:Sit(humanoid)
		end
	end)

	applyAllVisuals(managed, true)
	broadcastState(managed)
end

function BusStateController.Start()
	if started then
		return
	end
	started = true

	local actionEvent = Remotes.GetEvent("BusActionRequest")
	actionEvent.OnServerEvent:Connect(handleBusAction)

	local getBusStateFunc = Remotes.GetFunction("GetBusState")
	getBusStateFunc.OnServerInvoke = function(_player: Player, requestedBusId: unknown): BusStateSnapshot?
		local targetBusId = if typeof(requestedBusId) == "string" then requestedBusId else defaultBusId
		if not targetBusId then
			return nil
		end
		local managed = buses[targetBusId]
		if not managed then
			return nil
		end
		return cloneSnapshot(managed.State)
	end

	-- Single shared deterministic 50/50 flash clock (Workspace:GetServerTimeNow) in exact lockstep with client audio relay
	local blinkHz = BusConfig.Cockpit.IndicatorBlinkHz
	RunService.Heartbeat:Connect(function()
		local halfCycle = math.floor(workspace:GetServerTimeNow() * blinkHz * 2)
		local nextPhase = (halfCycle % 2) == 0
		if nextPhase ~= sharedBlinkPhase then
			sharedBlinkPhase = nextPhase
			for _, managed in pairs(buses) do
				applyBlinkVisuals(managed)
			end
		end
	end)
end

return BusStateController
