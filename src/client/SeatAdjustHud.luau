--!strict
--[[
	SeatAdjustHud.luau
	Minimal ETS2/OMSI-style frosted-white DriverPOV seat height (Y) & slide (Z) adjuster.
	Toggled via BusConfig.Keybinds.ToggleSeatAdjust (default O) while seated in DriverPOV.
	Supports click buttons, Reset to Default, and Up/Down/Left/Right arrow keys while open.
	Auto-hides on seat exit or switching out of DriverPOV, and persists via Remotes.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BusConfig = require(Shared:WaitForChild("BusConfig"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local Remotes = require(Shared:WaitForChild("Remotes"))

local UiTheme = require(script.Parent:WaitForChild("UiTheme"))
local BusInputRouter = require(script.Parent:WaitForChild("BusInputRouter"))
local CameraController = require(script.Parent:WaitForChild("CameraController"))

type CameraModeId = BusConfig.CameraModeId
type PlayerSettingsData = Remotes.PlayerSettingsData

export type OpenStateCallback = (isOpen: boolean) -> ()

local SeatAdjustHud = {}

local localPlayer = Players.LocalPlayer
local isOpen = false
local isSeated = false
local currentMode: CameraModeId = BusConfig.Camera.DefaultMode
local seatY = BusConfig.Camera.SeatAdjust.DefaultYStuds
local seatZ = BusConfig.Camera.SeatAdjust.DefaultZStuds

local panelFrame: Frame? = nil
local heightValueLabel: TextLabel? = nil
local slideValueLabel: TextLabel? = nil
local headerHintLabel: TextLabel? = nil
local openStateCallbacks: { OpenStateCallback } = {}
local started = false

local function formatCm(studs: number): string
	local cm = math.round(studs * GameConfig.METERS_PER_STUD * 100)
	if cm > 0 then
		return `+{cm} cm`
	end
	return `{cm} cm`
end

local function notifyOpenState()
	for _, cb in ipairs(openStateCallbacks) do
		task.spawn(cb, isOpen)
	end
end

local function setPanelOpen(nextOpen: boolean)
	if isOpen == nextOpen then
		return
	end
	isOpen = nextOpen
	if panelFrame then
		panelFrame.Visible = isOpen
	end
	notifyOpenState()
end

local function refreshReadouts()
	if heightValueLabel then
		heightValueLabel.Text = formatCm(seatY)
	end
	if slideValueLabel then
		slideValueLabel.Text = formatCm(seatZ)
	end
	if headerHintLabel then
		local keyLabel = BusInputRouter.GetKeyLabelForAction("ToggleSeatAdjust")
		headerHintLabel.Text = if keyLabel ~= "" then `[{keyLabel}]` else ""
	end
end

local function applyAndSync(nextY: number, nextZ: number, syncServer: boolean)
	local bounds = BusConfig.Camera.SeatAdjust
	seatY = math.clamp(nextY, bounds.MinYStuds, bounds.MaxYStuds)
	seatZ = math.clamp(nextZ, bounds.MinZStuds, bounds.MaxZStuds)
	CameraController.SetSeatOffset(seatY, seatZ)
	refreshReadouts()

	if syncServer then
		Remotes.GetEvent("PlayerSettingsUpdate"):FireServer({
			seatY = seatY,
			seatZ = seatZ,
		})
	end
end

local function createControlButton(text: string, width: number, parent: Instance, order: number, onClick: () -> ()): TextButton
	local btn = Instance.new("TextButton")
	btn.Name = `Btn_{text}`
	btn.BackgroundColor3 = UiTheme.Colors.FrostedBadge
	btn.BackgroundTransparency = 0.08
	btn.BorderSizePixel = 0
	btn.Size = UDim2.fromOffset(width, 22)
	btn.LayoutOrder = order
	btn.Text = text
	UiTheme.ApplyTextStyle(btn, UiTheme.Typography.Caption)
	btn.Font = Enum.Font.GothamBold
	btn.TextColor3 = UiTheme.Colors.TextDark
	btn.Parent = parent

	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0, 4)
	corner.Parent = btn

	local stroke = Instance.new("UIStroke")
	stroke.Color = UiTheme.Colors.FrostedBorder
	stroke.Thickness = 1
	stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	stroke.Parent = btn

	btn.Activated:Connect(onClick)
	return btn
end

local function buildUi()
	local playerGui = localPlayer:WaitForChild("PlayerGui")
	local existing = playerGui:FindFirstChild("SeatAdjustGui")
	if existing then
		existing:Destroy()
	end

	local gui = Instance.new("ScreenGui")
	gui.Name = "SeatAdjustGui"
	gui.ResetOnSpawn = false
	gui.IgnoreGuiInset = true
	gui.DisplayOrder = 16
	gui.Parent = playerGui

	local panel = Instance.new("Frame")
	panel.Name = "SeatAdjustPanel"
	panel.Visible = false
	panel.AnchorPoint = Vector2.new(1, 1)
	panel.Position = UDim2.new(1, -14, 1, -50)
	panel.AutomaticSize = Enum.AutomaticSize.Y
	panel.Size = UDim2.fromOffset(252, 0)
	UiTheme.StyleFrostedCard(panel, {
		CornerRadius = 6,
		Padding = 10,
		StrokeThickness = 1,
	})
	panel.Parent = gui
	panelFrame = panel

	local rootLayout = Instance.new("UIListLayout")
	rootLayout.FillDirection = Enum.FillDirection.Vertical
	rootLayout.Padding = UDim.new(0, 8)
	rootLayout.SortOrder = Enum.SortOrder.LayoutOrder
	rootLayout.Parent = panel

	-- Header row
	local header = Instance.new("Frame")
	header.Name = "Header"
	header.BackgroundTransparency = 1
	header.Size = UDim2.new(1, 0, 0, 18)
	header.LayoutOrder = 1
	header.Parent = panel

	local title = Instance.new("TextLabel")
	title.Name = "Title"
	title.BackgroundTransparency = 1
	title.Size = UDim2.new(1, -34, 1, 0)
	title.Text = "DRIVER SEAT"
	title.TextXAlignment = Enum.TextXAlignment.Left
	UiTheme.ApplyTextStyle(title, UiTheme.Typography.Caption)
	title.Font = Enum.Font.GothamBold
	title.TextColor3 = UiTheme.Colors.TextDark
	title.Parent = header

	local closeHint = Instance.new("TextLabel")
	closeHint.Name = "CloseHint"
	closeHint.BackgroundTransparency = 1
	closeHint.AnchorPoint = Vector2.new(1, 0)
	closeHint.Position = UDim2.fromScale(1, 0)
	closeHint.Size = UDim2.fromOffset(32, 18)
	closeHint.Text = "[O]"
	closeHint.TextXAlignment = Enum.TextXAlignment.Right
	UiTheme.ApplyTextStyle(closeHint, UiTheme.Typography.Caption)
	closeHint.TextColor3 = UiTheme.Colors.FrostedMutedText
	closeHint.Parent = header
	headerHintLabel = closeHint

	local step = BusConfig.Camera.SeatAdjust.StepStuds

	-- Height (Y) row
	local rowY = Instance.new("Frame")
	rowY.Name = "HeightRow"
	rowY.BackgroundTransparency = 1
	rowY.Size = UDim2.new(1, 0, 0, 24)
	rowY.LayoutOrder = 2
	rowY.Parent = panel

	local rowYLayout = Instance.new("UIListLayout")
	rowYLayout.FillDirection = Enum.FillDirection.Horizontal
	rowYLayout.VerticalAlignment = Enum.VerticalAlignment.Center
	rowYLayout.Padding = UDim.new(0, 6)
	rowYLayout.SortOrder = Enum.SortOrder.LayoutOrder
	rowYLayout.Parent = rowY

	local lblY = Instance.new("TextLabel")
	lblY.Name = "Label"
	lblY.BackgroundTransparency = 1
	lblY.Size = UDim2.fromOffset(66, 22)
	lblY.LayoutOrder = 1
	lblY.Text = "Height (Y)"
	lblY.TextXAlignment = Enum.TextXAlignment.Left
	UiTheme.ApplyTextStyle(lblY, UiTheme.Typography.Caption)
	lblY.Font = Enum.Font.GothamMedium
	lblY.TextColor3 = UiTheme.Colors.TextDark
	lblY.Parent = rowY

	createControlButton("-", 28, rowY, 2, function()
		applyAndSync(seatY - step, seatZ, true)
	end)

	local valY = Instance.new("TextLabel")
	valY.Name = "Value"
	valY.BackgroundTransparency = 1
	valY.Size = UDim2.fromOffset(56, 22)
	valY.LayoutOrder = 3
	valY.Text = "0 cm"
	valY.TextXAlignment = Enum.TextXAlignment.Center
	UiTheme.ApplyTextStyle(valY, UiTheme.Typography.Caption)
	valY.Font = Enum.Font.RobotoMono
	valY.TextColor3 = UiTheme.Colors.TextDark
	valY.Parent = rowY
	heightValueLabel = valY

	createControlButton("+", 28, rowY, 4, function()
		applyAndSync(seatY + step, seatZ, true)
	end)

	-- Slide (Z) row
	local rowZ = Instance.new("Frame")
	rowZ.Name = "SlideRow"
	rowZ.BackgroundTransparency = 1
	rowZ.Size = UDim2.new(1, 0, 0, 24)
	rowZ.LayoutOrder = 3
	rowZ.Parent = panel

	local rowZLayout = Instance.new("UIListLayout")
	rowZLayout.FillDirection = Enum.FillDirection.Horizontal
	rowZLayout.VerticalAlignment = Enum.VerticalAlignment.Center
	rowZLayout.Padding = UDim.new(0, 6)
	rowZLayout.SortOrder = Enum.SortOrder.LayoutOrder
	rowZLayout.Parent = rowZ

	local lblZ = Instance.new("TextLabel")
	lblZ.Name = "Label"
	lblZ.BackgroundTransparency = 1
	lblZ.Size = UDim2.fromOffset(56, 22)
	lblZ.LayoutOrder = 1
	lblZ.Text = "Slide (Z)"
	lblZ.TextXAlignment = Enum.TextXAlignment.Left
	UiTheme.ApplyTextStyle(lblZ, UiTheme.Typography.Caption)
	lblZ.Font = Enum.Font.GothamMedium
	lblZ.TextColor3 = UiTheme.Colors.TextDark
	lblZ.Parent = rowZ

	createControlButton("Back", 42, rowZ, 2, function()
		applyAndSync(seatY, seatZ - step, true)
	end)

	local valZ = Instance.new("TextLabel")
	valZ.Name = "Value"
	valZ.BackgroundTransparency = 1
	valZ.Size = UDim2.fromOffset(50, 22)
	valZ.LayoutOrder = 3
	valZ.Text = "0 cm"
	valZ.TextXAlignment = Enum.TextXAlignment.Center
	UiTheme.ApplyTextStyle(valZ, UiTheme.Typography.Caption)
	valZ.Font = Enum.Font.RobotoMono
	valZ.TextColor3 = UiTheme.Colors.TextDark
	valZ.Parent = rowZ
	slideValueLabel = valZ

	createControlButton("Forward", 56, rowZ, 4, function()
		applyAndSync(seatY, seatZ + step, true)
	end)

	-- Reset button
	local resetBtn = createControlButton("Reset to Default", 232, panel, 4, function()
		local bounds = BusConfig.Camera.SeatAdjust
		applyAndSync(bounds.DefaultYStuds, bounds.DefaultZStuds, true)
	end)
	resetBtn.Size = UDim2.new(1, 0, 0, 24)

	-- Arrow key hint
	local hint = Instance.new("TextLabel")
	hint.Name = "ArrowHint"
	hint.BackgroundTransparency = 1
	hint.Size = UDim2.new(1, 0, 0, 14)
	hint.LayoutOrder = 5
	hint.Text = "Arrows: Up/Down Height  |  Left/Right Slide"
	hint.TextXAlignment = Enum.TextXAlignment.Center
	UiTheme.ApplyTextStyle(hint, UiTheme.Typography.Caption)
	hint.TextSize = 10
	hint.TextColor3 = UiTheme.Colors.FrostedMutedText
	hint.Parent = panel

	refreshReadouts()
end

function SeatAdjustHud.IsOpen(): boolean
	return isOpen
end

function SeatAdjustHud.OnOpenStateChanged(callback: OpenStateCallback)
	table.insert(openStateCallbacks, callback)
end

function SeatAdjustHud.Toggle()
	if not isSeated or currentMode ~= "DriverPOV" then
		setPanelOpen(false)
		return
	end
	refreshReadouts()
	setPanelOpen(not isOpen)
end

function SeatAdjustHud.OnSeatedChanged(seated: boolean)
	isSeated = seated
	if not seated then
		setPanelOpen(false)
	end
end

function SeatAdjustHud.SetCameraMode(mode: CameraModeId)
	currentMode = mode
	if mode ~= "DriverPOV" then
		setPanelOpen(false)
	end
end

function SeatAdjustHud.Start()
	if started then
		return
	end
	started = true

	buildUi()

	-- Load persisted seat settings asynchronously on startup
	task.spawn(function()
		local ok, saved = pcall(function()
			return Remotes.GetFunction("GetPlayerSettings"):InvokeServer()
		end)
		if ok and typeof(saved) == "table" then
			local data = saved :: PlayerSettingsData
			if typeof(data.seatY) == "number" and typeof(data.seatZ) == "number" then
				applyAndSync(data.seatY, data.seatZ, false)
			end
		end
	end)

	UserInputService.InputBegan:Connect(function(input: InputObject, gameProcessed: boolean)
		if gameProcessed or not isOpen then
			return
		end
		if input.UserInputType ~= Enum.UserInputType.Keyboard then
			return
		end

		local step = BusConfig.Camera.SeatAdjust.StepStuds
		if input.KeyCode == Enum.KeyCode.Up then
			applyAndSync(seatY + step, seatZ, true)
		elseif input.KeyCode == Enum.KeyCode.Down then
			applyAndSync(seatY - step, seatZ, true)
		elseif input.KeyCode == Enum.KeyCode.Right then
			applyAndSync(seatY, seatZ + step, true)
		elseif input.KeyCode == Enum.KeyCode.Left then
			applyAndSync(seatY, seatZ - step, true)
		end
	end)
end

return SeatAdjustHud
