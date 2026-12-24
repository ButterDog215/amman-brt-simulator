--!strict
--[[
	BusStateController.luau
	Authoritative server-side bus state controller for the Otokar Kent C graybox bus.
	Validates driver actions from BusActionRequest, updates door animations,
	headlights/taillights/brake lights, interior cabin lights, synchronized blinking
	indicators/hazards, lit 3D dashboard switches, and replicates BusStateSnapshot.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BusConfig = require(Shared:WaitForChild("BusConfig"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local GrayboxBusBuilder = require(script.Parent:WaitForChild("GrayboxBusBuilder"))

type GrayboxBusHandle = GrayboxBusBuilder.GrayboxBusHandle
type DoorLeafPair = GrayboxBusBuilder.DoorLeafPair
type BusStateSnapshot = Remotes.BusStateSnapshot

type ManagedBus = {
	Handle: GrayboxBusHandle,
	State: BusStateSnapshot,
	BlinkAccum: number,
}

-- Visual lamp & switch colors
local COLOR_LAMP_OFF = Color3.fromRGB(64, 66, 70)
local COLOR_HEADLIGHT_ON = Color3.fromRGB(255, 248, 224)
local COLOR_TAILLIGHT_ON = Color3.fromRGB(190, 24, 34)
local COLOR_BRAKE_ON = Color3.fromRGB(255, 34, 42)
local COLOR_AMBER_ON = Color3.fromRGB(255, 176, 28)
local COLOR_INTERIOR_ON = Color3.fromRGB(255, 248, 232)
local COLOR_TELLTALE_GREEN = Color3.fromRGB(46, 214, 112)

local COLOR_SWITCH_OFF = Color3.fromRGB(50, 55, 64)
local COLOR_SWITCH_ACTIVE_TEAL = Color3.fromRGB(0, 168, 150)
local COLOR_SWITCH_ACTIVE_AMBER = Color3.fromRGB(255, 176, 32)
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

local function setLampVisual(part: Part, isOn: boolean, onColor: Color3)
	part.Color = if isOn then onColor else COLOR_LAMP_OFF
	part.Material = if isOn then Enum.Material.Neon else Enum.Material.SmoothPlastic
end

local function setSwitchVisual(switches: { [string]: Part }, actionId: string, isOn: boolean, onColor: Color3)
	local btn = switches[actionId]
	if not btn then
		return
	end
	btn.Color = if isOn then onColor else COLOR_SWITCH_OFF
	btn.Material = if isOn then Enum.Material.Neon else Enum.Material.SmoothPlastic
end

local function animateDoorPair(pair: DoorLeafPair, open: boolean, duration: number)
	local tweenInfo = TweenInfo.new(duration, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
	local targetL = if open then pair.LeftOpenCF else pair.LeftClosedCF
	local targetR = if open then pair.RightOpenCF else pair.RightClosedCF

	pair.Left.CanCollide = not open
	pair.Right.CanCollide = not open

	TweenService:Create(pair.Left, tweenInfo, { CFrame = targetL }):Play()
	TweenService:Create(pair.Right, tweenInfo, { CFrame = targetR }):Play()
end

local function applyBlinkVisuals(managed: ManagedBus)
	local handle = managed.Handle
	local state = managed.State
	local blink = state.BlinkPhase

	local leftLit = blink and (state.HazardsOn or state.LeftIndicatorOn)
	local rightLit = blink and (state.HazardsOn or state.RightIndicatorOn)

	for _, lamp in ipairs(handle.LeftIndicators) do
		setLampVisual(lamp, leftLit, COLOR_AMBER_ON)
	end
	for _, lamp in ipairs(handle.RightIndicators) do
		setLampVisual(lamp, rightLit, COLOR_AMBER_ON)
	end

	setLampVisual(handle.DashTellTaleL, leftLit, COLOR_TELLTALE_GREEN)
	setLampVisual(handle.DashTellTaleR, rightLit, COLOR_TELLTALE_GREEN)

	local hazardBtnLit = state.HazardsOn and blink
	setSwitchVisual(handle.Switches, "ToggleHazards", hazardBtnLit, COLOR_SWITCH_ACTIVE_CRIMSON)
end

local function applyAllVisuals(managed: ManagedBus, instantDoors: boolean?)
	local handle = managed.Handle
	local state = managed.State

	for _, hl in ipairs(handle.Headlights) do
		setLampVisual(hl, state.HeadlightsOn, COLOR_HEADLIGHT_ON)
	end
	for _, spot in ipairs(handle.HeadlightSpotLights) do
		spot.Enabled = state.HeadlightsOn
	end
	for _, tl in ipairs(handle.Taillights) do
		setLampVisual(tl, state.HeadlightsOn, COLOR_TAILLIGHT_ON)
	end
	for _, bl in ipairs(handle.BrakeLights) do
		setLampVisual(bl, state.ParkingBrakeOn, COLOR_BRAKE_ON)
	end
	for _, strip in ipairs(handle.InteriorLights) do
		setLampVisual(strip, state.InteriorLightsOn, COLOR_INTERIOR_ON)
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
		handle.FrontDoor.Left.CFrame = if state.FrontDoorOpen
			then handle.FrontDoor.LeftOpenCF
			else handle.FrontDoor.LeftClosedCF
		handle.FrontDoor.Right.CFrame = if state.FrontDoorOpen
			then handle.FrontDoor.RightOpenCF
			else handle.FrontDoor.RightClosedCF
		handle.FrontDoor.Left.CanCollide = not state.FrontDoorOpen
		handle.FrontDoor.Right.CanCollide = not state.FrontDoorOpen

		handle.MiddleDoor.Left.CFrame = if state.MiddleDoorOpen
			then handle.MiddleDoor.LeftOpenCF
			else handle.MiddleDoor.LeftClosedCF
		handle.MiddleDoor.Right.CFrame = if state.MiddleDoorOpen
			then handle.MiddleDoor.RightOpenCF
			else handle.MiddleDoor.RightClosedCF
		handle.MiddleDoor.Left.CanCollide = not state.MiddleDoorOpen
		handle.MiddleDoor.Right.CanCollide = not state.MiddleDoorOpen
	end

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
		state.FrontDoorOpen = not state.FrontDoorOpen
		animateDoorPair(
			managed.Handle.FrontDoor,
			state.FrontDoorOpen,
			if state.FrontDoorOpen
				then BusConfig.Doors.FrontDoorOpenSeconds * 0.45
				else BusConfig.Doors.FrontDoorCloseSeconds * 0.45
		)
		changed = true
	elseif actionId == "ToggleMiddleDoor" then
		state.MiddleDoorOpen = not state.MiddleDoorOpen
		animateDoorPair(
			managed.Handle.MiddleDoor,
			state.MiddleDoorOpen,
			if state.MiddleDoorOpen
				then BusConfig.Doors.MiddleDoorOpenSeconds * 0.45
				else BusConfig.Doors.MiddleDoorCloseSeconds * 0.45
		)
		changed = true
	elseif actionId == "ToggleHeadlights" then
		state.HeadlightsOn = not state.HeadlightsOn
		changed = true
	elseif actionId == "ToggleInteriorLights" then
		state.InteriorLightsOn = not state.InteriorLightsOn
		changed = true
	elseif actionId == "ToggleHazards" then
		state.HazardsOn = not state.HazardsOn
		managed.BlinkAccum = 0
		state.BlinkPhase = state.HazardsOn or state.LeftIndicatorOn or state.RightIndicatorOn
		changed = true
	elseif actionId == "LeftIndicator" then
		state.LeftIndicatorOn = not state.LeftIndicatorOn
		if state.LeftIndicatorOn then
			state.RightIndicatorOn = false
		end
		managed.BlinkAccum = 0
		state.BlinkPhase = state.HazardsOn or state.LeftIndicatorOn or state.RightIndicatorOn
		changed = true
	elseif actionId == "RightIndicator" then
		state.RightIndicatorOn = not state.RightIndicatorOn
		if state.RightIndicatorOn then
			state.LeftIndicatorOn = false
		end
		managed.BlinkAccum = 0
		state.BlinkPhase = state.HazardsOn or state.LeftIndicatorOn or state.RightIndicatorOn
		changed = true
	elseif actionId == "ToggleParkingBrake" then
		state.ParkingBrakeOn = not state.ParkingBrakeOn
		changed = true
	elseif actionId == "ToggleKneel" then
		state.KneelActive = not state.KneelActive
		changed = true
	elseif GEAR_ACTION_MAP[actionId] ~= nil then
		local nextGear = GEAR_ACTION_MAP[actionId]
		if state.Gear ~= nextGear then
			state.Gear = nextGear
			changed = true
		end
	end

	if changed then
		applyAllVisuals(managed, false)
		broadcastState(managed)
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
	}

	local managed: ManagedBus = {
		Handle = handle,
		State = initialState,
		BlinkAccum = 0,
	}

	buses[handle.BusId] = managed
	if defaultBusId == nil then
		defaultBusId = handle.BusId
	end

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

	local halfPeriod = 0.5 / BusConfig.Cockpit.IndicatorBlinkHz
	RunService.Heartbeat:Connect(function(dt: number)
		for _, managed in pairs(buses) do
			local state = managed.State
			local blinkingActive = state.HazardsOn or state.LeftIndicatorOn or state.RightIndicatorOn
			if blinkingActive then
				managed.BlinkAccum += dt
				if managed.BlinkAccum >= halfPeriod then
					managed.BlinkAccum -= halfPeriod
					state.BlinkPhase = not state.BlinkPhase
					applyBlinkVisuals(managed)
				end
			elseif state.BlinkPhase then
				state.BlinkPhase = false
				managed.BlinkAccum = 0
				applyBlinkVisuals(managed)
			end
		end
	end)
end

return BusStateController
