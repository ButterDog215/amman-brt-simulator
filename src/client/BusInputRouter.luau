--!strict
--[[
	BusInputRouter.luau
	Unified client input router & driver seated pose/visibility manager.
	Routes both 3D cockpit button clicks and customizable keybinds through a single
	TriggerAction handler reading defaults from BusConfig.Keybinds.
	Blocks all bus driving/indicator/switch keybinds while FreeCam is active.
	Hides local driver in DriverPOV (no 1st-person hands) and applies a tucked-arm,
	accessory-clamped seated pose in ExteriorOrbit / FreeCam.
]]

local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BusConfig = require(Shared:WaitForChild("BusConfig"))
local Remotes = require(Shared:WaitForChild("Remotes"))

type BusActionId = BusConfig.BusActionId
type CameraModeId = BusConfig.CameraModeId

export type SeatedCallback = (seated: boolean, bus: Model?, seat: BasePart?) -> ()

local SERVER_ACTIONS: { [string]: boolean } = {
	ToggleFrontDoor = true,
	ToggleMiddleDoor = true,
	ToggleHeadlights = true,
	ToggleInteriorLights = true,
	ToggleHazards = true,
	LeftIndicator = true,
	RightIndicator = true,
	ToggleParkingBrake = true,
	ToggleKneel = true,
	ToggleWipers = true,
	Horn = true,
	Gear1 = true,
	Gear2 = true,
	Gear3 = true,
	GearD = true,
	GearN = true,
	GearR = true,
}

local FREECAM_ALLOWED_ACTIONS: { [string]: boolean } = {
	CycleCamera = true,
	ToggleFreeCam = true,
}

local KEYCODE_SHORT_LABELS: { [Enum.KeyCode]: string } = {
	[Enum.KeyCode.One] = "1",
	[Enum.KeyCode.Two] = "2",
	[Enum.KeyCode.Three] = "3",
	[Enum.KeyCode.Four] = "4",
	[Enum.KeyCode.Five] = "5",
	[Enum.KeyCode.Six] = "6",
	[Enum.KeyCode.Seven] = "7",
	[Enum.KeyCode.Eight] = "8",
	[Enum.KeyCode.Nine] = "9",
	[Enum.KeyCode.Zero] = "0",
}

local BusInputRouter = {}

local localPlayer = Players.LocalPlayer
local keyOverrides: { [string]: Enum.KeyCode } = {}
local clientHandlers: { [string]: () -> () } = {}
local holdHandlers: { [string]: (pressed: boolean) -> () } = {}
local activeHolds: { [string]: boolean } = {}
local seatedCallbacks: { SeatedCallback } = {}

local isSeated = false
local activeBus: Model? = nil
local activeBusId: string? = nil
local activeSeat: BasePart? = nil
local currentCameraMode: CameraModeId = BusConfig.Camera.DefaultMode
local isFreeCamFn: (() -> boolean)? = nil

local started = false
local characterConn: RBXScriptConnection? = nil
local seatedConn: RBXScriptConnection? = nil

local function resolveBusFromSeat(seat: BasePart): (Model?, string?)
	local current: Instance? = seat.Parent
	while current and current ~= workspace do
		if current:IsA("Model") then
			local attr = current:GetAttribute("BusId")
			if typeof(attr) == "string" then
				return current, attr
			end
		end
		current = current.Parent
	end
	local fallbackModel = seat:FindFirstAncestorOfClass("Model")
	if fallbackModel then
		local attr = seat:GetAttribute("BusId")
		return fallbackModel, if typeof(attr) == "string" then attr else nil
	end
	return nil, nil
end

local function isBusDriverSeat(seat: BasePart?): boolean
	if not seat then
		return false
	end
	if seat:GetAttribute("IsBusDriverSeat") == true then
		return true
	end
	return seat.Name == "DriverSeat"
end

local function restoreCharacterVisuals(character: Model?)
	if not character then
		return
	end
	for _, desc in ipairs(character:GetDescendants()) do
		if desc:IsA("BasePart") then
			desc.LocalTransparencyModifier = 0
		elseif desc:IsA("Decal") then
			desc.Transparency = 0
		end
	end
end

local function applyDriverPoseAndVisibility()
	local character = localPlayer.Character
	if not character then
		return
	end

	local hideDriver = isSeated and currentCameraMode == "DriverPOV"
	local hrp = character:FindFirstChild("HumanoidRootPart") :: BasePart?

	for _, desc in ipairs(character:GetDescendants()) do
		if desc:IsA("BasePart") then
			if hideDriver then
				desc.LocalTransparencyModifier = 1
			else
				-- In ExteriorOrbit / FreeCam, clamp oversized/protruding accessories so they don't poke through windows
				local accessory = desc:FindFirstAncestorOfClass("Accessory")
				if isSeated and accessory and hrp then
					local localPos = hrp.CFrame:PointToObjectSpace(desc.Position)
					local protrudesSide = math.abs(localPos.X) > 1.35 or desc.Size.Magnitude > 2.8
					desc.LocalTransparencyModifier = if protrudesSide then 1 else 0
				else
					desc.LocalTransparencyModifier = 0
				end
			end
		end
	end

	-- Lightweight tucked-arm seated pose when visible in ExteriorOrbit / FreeCam
	if isSeated and not hideDriver then
		-- R15 joints
		local rightShoulder = character:FindFirstChild("RightShoulder", true)
		local leftShoulder = character:FindFirstChild("LeftShoulder", true)
		local rightElbow = character:FindFirstChild("RightElbow", true)
		local leftElbow = character:FindFirstChild("LeftElbow", true)

		if rightShoulder and rightShoulder:IsA("Motor6D") then
			rightShoulder.Transform = CFrame.Angles(math.rad(42), math.rad(-18), math.rad(-12))
		end
		if leftShoulder and leftShoulder:IsA("Motor6D") then
			leftShoulder.Transform = CFrame.Angles(math.rad(42), math.rad(18), math.rad(12))
		end
		if rightElbow and rightElbow:IsA("Motor6D") then
			rightElbow.Transform = CFrame.Angles(math.rad(28), 0, 0)
		end
		if leftElbow and leftElbow:IsA("Motor6D") then
			leftElbow.Transform = CFrame.Angles(math.rad(28), 0, 0)
		end

		-- R6 fallback joints
		local torso = character:FindFirstChild("Torso")
		if torso then
			local r6Right = torso:FindFirstChild("Right Shoulder")
			local r6Left = torso:FindFirstChild("Left Shoulder")
			if r6Right and r6Right:IsA("Motor6D") then
				r6Right.Transform = CFrame.Angles(0, 0, math.rad(46)) * CFrame.Angles(0, math.rad(-16), 0)
			end
			if r6Left and r6Left:IsA("Motor6D") then
				r6Left.Transform = CFrame.Angles(0, 0, math.rad(-46)) * CFrame.Angles(0, math.rad(16), 0)
			end
		end
	end
end

local function updateSeatedState(seated: boolean, seatPart: BasePart?)
	local validBusSeat = seated and isBusDriverSeat(seatPart)
	if validBusSeat and seatPart then
		local bus, busId = resolveBusFromSeat(seatPart)
		isSeated = true
		activeBus = bus
		activeBusId = busId
		activeSeat = seatPart
		ProximityPromptService.Enabled = false
	else
		ProximityPromptService.Enabled = true
		if not isSeated then
			return
		end
		isSeated = false
		activeBus = nil
		activeBusId = nil
		activeSeat = nil
		restoreCharacterVisuals(localPlayer.Character)
	end

	for _, cb in ipairs(seatedCallbacks) do
		task.spawn(cb, isSeated, activeBus, activeSeat)
	end
end

local function bindCharacter(character: Model)
	if seatedConn then
		seatedConn:Disconnect()
		seatedConn = nil
	end

	local humanoid = character:WaitForChild("Humanoid", 10)
	if not humanoid or not humanoid:IsA("Humanoid") then
		return
	end

	seatedConn = humanoid.Seated:Connect(function(active: boolean, seatPart: BasePart?)
		updateSeatedState(active, seatPart)
	end)

	if humanoid.SeatPart then
		updateSeatedState(true, humanoid.SeatPart)
	else
		updateSeatedState(false, nil)
	end
end

function BusInputRouter.GetKeyForAction(actionId: BusActionId): Enum.KeyCode?
	local override = keyOverrides[actionId]
	if override then
		return override
	end
	local entry = (BusConfig.Keybinds :: any)[actionId]
	if entry then
		return entry.DefaultKey
	end
	return nil
end

function BusInputRouter.GetKeyLabelForAction(actionId: BusActionId): string
	local keyCode = BusInputRouter.GetKeyForAction(actionId)
	if not keyCode then
		return ""
	end
	return KEYCODE_SHORT_LABELS[keyCode] or keyCode.Name
end

function BusInputRouter.GetDisplayNameForAction(actionId: BusActionId): string
	local entry = (BusConfig.Keybinds :: any)[actionId]
	if entry then
		return entry.DisplayName
	end
	return actionId
end

function BusInputRouter.SetKeybindOverride(actionId: BusActionId, keyCode: Enum.KeyCode)
	keyOverrides[actionId] = keyCode
end

function BusInputRouter.ClearKeybindOverride(actionId: BusActionId)
	keyOverrides[actionId] = nil
end

function BusInputRouter.RegisterClientHandler(actionId: BusActionId, handler: () -> ())
	clientHandlers[actionId] = handler
end

function BusInputRouter.RegisterHoldHandler(actionId: BusActionId, handler: (pressed: boolean) -> ())
	holdHandlers[actionId] = handler
end

local function releaseAllHolds()
	for actionId, held in pairs(activeHolds) do
		if held then
			activeHolds[actionId] = false
			local fn = holdHandlers[actionId]
			if fn then
				fn(false)
			end
		end
	end
end

function BusInputRouter.SetFreeCamCheck(fn: () -> boolean)
	isFreeCamFn = fn
end

function BusInputRouter.SetCameraMode(mode: CameraModeId)
	currentCameraMode = mode
	if mode == "FreeCam" then
		releaseAllHolds()
	end
	if isSeated then
		applyDriverPoseAndVisibility()
	end
end

function BusInputRouter.IsSeatedInBus(): boolean
	return isSeated
end

function BusInputRouter.GetActiveBus(): Model?
	return activeBus
end

function BusInputRouter.GetActiveSeat(): BasePart?
	return activeSeat
end

function BusInputRouter.OnSeatedChanged(callback: SeatedCallback)
	table.insert(seatedCallbacks, callback)
	if isSeated then
		task.defer(callback, true, activeBus, activeSeat)
	end
end

function BusInputRouter.SendServerAction(actionId: BusActionId)
	if not isSeated then
		return
	end
	if SERVER_ACTIONS[actionId] then
		local remote = Remotes.GetEvent("BusActionRequest")
		remote:FireServer(actionId, activeBusId)
	end
end

function BusInputRouter.TriggerAction(actionId: BusActionId)
	if not isSeated then
		return
	end

	local clientFn = clientHandlers[actionId]
	if clientFn then
		clientFn()
		return
	end

	BusInputRouter.SendServerAction(actionId)
end

local function findActionForKey(keyCode: Enum.KeyCode): BusActionId?
	for actionId, entry in pairs(BusConfig.Keybinds :: { [string]: BusConfig.KeybindEntry }) do
		local boundKey = keyOverrides[actionId] or entry.DefaultKey
		if boundKey == keyCode then
			return actionId :: BusActionId
		end
	end
	return nil
end

local function applyTriggerDeadzone(raw: number, deadzone: number): number
	if raw <= deadzone then
		return 0
	end
	return math.clamp((raw - deadzone) / math.max(1 - deadzone, 1e-4), 0, 1)
end

local function applyStickCurve(rawX: number, deadzone: number, exponent: number): number
	local absX = math.abs(rawX)
	if absX <= deadzone then
		return 0
	end
	local norm = math.clamp((absX - deadzone) / math.max(1 - deadzone, 1e-4), 0, 1)
	return math.sign(rawX) * (norm ^ exponent)
end

function BusInputRouter.ReadGamepadAxes(): (number, number, number)
	if not UserInputService:GetGamepadConnected(Enum.UserInputType.Gamepad1) then
		return 0, 0, 0
	end

	local gpCfg = BusConfig.Gamepad
	local ok, states = pcall(function()
		return UserInputService:GetGamepadState(Enum.UserInputType.Gamepad1)
	end)
	if not ok or typeof(states) ~= "table" then
		return 0, 0, 0
	end

	local throttle = 0
	local brake = 0
	local steer = 0

	for _, inputObj in ipairs(states) do
		local kc = inputObj.KeyCode
		if kc == Enum.KeyCode.ButtonR2 then
			throttle = applyTriggerDeadzone(inputObj.Position.Z, gpCfg.TriggerDeadzone)
		elseif kc == Enum.KeyCode.ButtonL2 then
			brake = applyTriggerDeadzone(inputObj.Position.Z, gpCfg.TriggerDeadzone)
		elseif kc == Enum.KeyCode.Thumbstick1 then
			steer = applyStickCurve(inputObj.Position.X, gpCfg.ThumbstickDeadzone, gpCfg.ThumbstickCurveExponent)
		end
	end

	return throttle, brake, steer
end

function BusInputRouter.Start()
	if started then
		return
	end
	started = true

	characterConn = localPlayer.CharacterAdded:Connect(bindCharacter)
	if localPlayer.Character then
		task.spawn(bindCharacter, localPlayer.Character)
	end

	UserInputService.InputBegan:Connect(function(input: InputObject, gameProcessed: boolean)
		if gameProcessed or not isSeated then
			return
		end

		local inFreeCam = if isFreeCamFn then isFreeCamFn() else false

		if input.UserInputType == Enum.UserInputType.Gamepad1 then
			if inFreeCam then
				return
			end
			local gpAction = (BusConfig.Gamepad.Bindings :: { [Enum.KeyCode]: BusActionId })[input.KeyCode]
			if gpAction then
				BusInputRouter.TriggerAction(gpAction)
			end
			return
		end

		if input.UserInputType ~= Enum.UserInputType.Keyboard then
			return
		end

		local actionId = findActionForKey(input.KeyCode)
		if not actionId then
			return
		end

		-- Block all bus driving/indicator/switch keybinds while FreeCam is active
		if inFreeCam and not FREECAM_ALLOWED_ACTIONS[actionId] then
			return
		end

		local holdFn = holdHandlers[actionId]
		if holdFn then
			if not activeHolds[actionId] then
				activeHolds[actionId] = true
				holdFn(true)
			end
			return
		end

		BusInputRouter.TriggerAction(actionId)
	end)

	UserInputService.InputEnded:Connect(function(input: InputObject)
		if input.UserInputType ~= Enum.UserInputType.Keyboard then
			return
		end
		local actionId = findActionForKey(input.KeyCode)
		if actionId and activeHolds[actionId] then
			activeHolds[actionId] = false
			local holdFn = holdHandlers[actionId]
			if holdFn then
				holdFn(false)
			end
		end
	end)

	-- Maintain local visibility & tucked-arm pose after Roblox's default animator updates
	RunService:BindToRenderStep("AmmanBRT_DriverPose", Enum.RenderPriority.Character.Value + 5, function()
		if isSeated then
			applyDriverPoseAndVisibility()
		end
	end)
end

return BusInputRouter
