--!strict
--[[
	CockpitInteract.luau
	MSFS-style 3D cockpit switch clicking & toggleable UiTheme tooltips in DriverPOV.
	- Raycasts from the free mouse cursor onto CollectionService-tagged "CockpitSwitch" buttons
	- Applies a subtle Highlight on hover and fires BusInputRouter.TriggerAction(actionId) on Left-Click
	- Displays a sleek UiTheme tooltip (e.g., "Front Door [Click / F]")
	- Toggleable via H key or unobtrusive UiTheme HUD status pill while seated
]]

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BusConfig = require(Shared:WaitForChild("BusConfig"))

local UiTheme = require(script.Parent:WaitForChild("UiTheme"))
local BusInputRouter = require(script.Parent:WaitForChild("BusInputRouter"))
local CameraController = require(script.Parent:WaitForChild("CameraController"))
local ChassisDriveController = require(script.Parent:WaitForChild("ChassisDriveController"))

type BusActionId = BusConfig.BusActionId
type CameraModeId = BusConfig.CameraModeId
type MirrorModeId = BusConfig.MirrorModeId
type KneelStateId = BusConfig.KneelStateId

local CockpitInteract = {}

local localPlayer = Players.LocalPlayer
local tooltipsEnabled = true
local hoveredSwitch: BasePart? = nil
local hoveredActionId: BusActionId? = nil

local highlight: Highlight? = nil
local screenGui: ScreenGui? = nil
local tooltipFrame: Frame? = nil
local tooltipTitleLabel: TextLabel? = nil
local tooltipKeycapLabel: TextLabel? = nil

local statusBar: Frame? = nil
local camModeLabel: TextLabel? = nil
local mirrorModeLabel: TextLabel? = nil
local kneelButton: TextButton? = nil
local seatAdjustButton: TextButton? = nil
local tooltipToggleButton: TextButton? = nil
local noticeFrame: Frame? = nil
local noticeLabel: TextLabel? = nil
local noticeToken = 0

local currentCameraMode: CameraModeId = BusConfig.Camera.DefaultMode
local currentMirrorMode: MirrorModeId = BusConfig.Mirrors.DefaultMode
local currentKneelState: KneelStateId = "Level"
local started = false

local function updateStatusBarVisuals()
	if not statusBar then
		return
	end
	statusBar.Visible = BusInputRouter.IsSeatedInBus()

	if camModeLabel then
		local camKey = BusInputRouter.GetKeyLabelForAction("CycleCamera")
		camModeLabel.Text = `CAM: {currentCameraMode} [{camKey}]`
	end
	if mirrorModeLabel then
		local mirKey = BusInputRouter.GetKeyLabelForAction("CycleMirrors")
		mirrorModeLabel.Text = `MIR: {currentMirrorMode} [{mirKey}]`
	end
	if kneelButton then
		local kneelKey = BusInputRouter.GetKeyLabelForAction("ToggleKneel")
		local isActive = currentKneelState ~= "Level"
		kneelButton.Text = `KNEEL [{kneelKey}]`
		kneelButton.Font = if isActive then Enum.Font.GothamBold else Enum.Font.GothamMedium
		kneelButton.TextColor3 = if isActive
			then UiTheme.Colors.KentkartTeal
			else UiTheme.Colors.TextDark
	end
	if seatAdjustButton then
		local seatKey = BusInputRouter.GetKeyLabelForAction("ToggleSeatAdjust")
		seatAdjustButton.Text = `SEAT [{seatKey}]`
		seatAdjustButton.TextColor3 = if currentCameraMode == "DriverPOV"
			then UiTheme.Colors.TextDark
			else UiTheme.Colors.FrostedMutedText
	end
	if tooltipToggleButton then
		local tipKey = BusInputRouter.GetKeyLabelForAction("ToggleTooltips")
		tooltipToggleButton.Text = if tooltipsEnabled
			then `TIPS: ON [{tipKey}]`
			else `TIPS: OFF [{tipKey}]`
		tooltipToggleButton.TextColor3 = if tooltipsEnabled
			then UiTheme.Colors.TextDark
			else UiTheme.Colors.FrostedMutedText
	end
end

local function buildUi()
	local playerGui = localPlayer:WaitForChild("PlayerGui")

	local existing = playerGui:FindFirstChild("CockpitInteractGui")
	if existing then
		existing:Destroy()
	end

	local gui = Instance.new("ScreenGui")
	gui.Name = "CockpitInteractGui"
	gui.ResetOnSpawn = false
	gui.IgnoreGuiInset = true
	gui.DisplayOrder = 15
	gui.Parent = playerGui
	screenGui = gui

	-- Hover tooltip card (frosted-white translucent surface, very thin border, crisp black text)
	local tip = Instance.new("Frame")
	tip.Name = "SwitchTooltip"
	tip.Visible = false
	tip.AutomaticSize = Enum.AutomaticSize.XY
	tip.Size = UDim2.fromOffset(0, 28)
	tip.ZIndex = 20
	UiTheme.StyleFrostedCard(tip, {
		CornerRadius = 5,
		Padding = 6,
		StrokeThickness = 1,
	})
	tip.Parent = gui
	tooltipFrame = tip

	local tipLayout = Instance.new("UIListLayout")
	tipLayout.FillDirection = Enum.FillDirection.Horizontal
	tipLayout.VerticalAlignment = Enum.VerticalAlignment.Center
	tipLayout.Padding = UDim.new(0, 6)
	tipLayout.SortOrder = Enum.SortOrder.LayoutOrder
	tipLayout.Parent = tip

	local titleLbl = Instance.new("TextLabel")
	titleLbl.Name = "ActionName"
	titleLbl.BackgroundTransparency = 1
	titleLbl.AutomaticSize = Enum.AutomaticSize.XY
	titleLbl.Size = UDim2.fromOffset(0, 18)
	titleLbl.LayoutOrder = 1
	titleLbl.Text = ""
	UiTheme.ApplyTextStyle(titleLbl, UiTheme.Typography.Body)
	titleLbl.TextSize = 13
	titleLbl.TextColor3 = UiTheme.Colors.TextDark
	titleLbl.Parent = tip
	tooltipTitleLabel = titleLbl

	local keyBadge = Instance.new("TextLabel")
	keyBadge.Name = "KeyHint"
	keyBadge.BackgroundColor3 = UiTheme.Colors.FrostedBadge
	keyBadge.BackgroundTransparency = 0.12
	keyBadge.BorderSizePixel = 0
	keyBadge.AutomaticSize = Enum.AutomaticSize.XY
	keyBadge.Size = UDim2.fromOffset(0, 18)
	keyBadge.LayoutOrder = 2
	keyBadge.Text = ""
	UiTheme.ApplyTextStyle(keyBadge, UiTheme.Typography.Keycap)
	keyBadge.TextSize = 11
	keyBadge.TextColor3 = UiTheme.Colors.TextDark
	keyBadge.Parent = tip
	tooltipKeycapLabel = keyBadge

	local badgeCorner = Instance.new("UICorner")
	badgeCorner.CornerRadius = UDim.new(0, 4)
	badgeCorner.Parent = keyBadge

	local badgeStroke = Instance.new("UIStroke")
	badgeStroke.Color = UiTheme.Colors.FrostedBorder
	badgeStroke.Thickness = 1
	badgeStroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	badgeStroke.Parent = keyBadge

	local badgePad = Instance.new("UIPadding")
	badgePad.PaddingLeft = UDim.new(0, 5)
	badgePad.PaddingRight = UDim.new(0, 5)
	badgePad.PaddingTop = UDim.new(0, 2)
	badgePad.PaddingBottom = UDim.new(0, 2)
	badgePad.Parent = keyBadge

	-- Unobtrusive bottom-right frosted-white cockpit status & tooltip toggle strip (visible only while seated)
	local bar = Instance.new("Frame")
	bar.Name = "CockpitStatusStrip"
	bar.Visible = false
	bar.AnchorPoint = Vector2.new(1, 1)
	bar.Position = UDim2.new(1, -14, 1, -14)
	bar.AutomaticSize = Enum.AutomaticSize.XY
	bar.Size = UDim2.fromOffset(0, 26)
	UiTheme.StyleFrostedCard(bar, {
		CornerRadius = 5,
		Padding = 6,
		StrokeThickness = 1,
	})
	bar.Parent = gui
	statusBar = bar

	local barLayout = Instance.new("UIListLayout")
	barLayout.FillDirection = Enum.FillDirection.Horizontal
	barLayout.VerticalAlignment = Enum.VerticalAlignment.Center
	barLayout.Padding = UDim.new(0, 10)
	barLayout.SortOrder = Enum.SortOrder.LayoutOrder
	barLayout.Parent = bar

	local camLbl = Instance.new("TextLabel")
	camLbl.Name = "CamMode"
	camLbl.BackgroundTransparency = 1
	camLbl.AutomaticSize = Enum.AutomaticSize.XY
	camLbl.Size = UDim2.fromOffset(0, 16)
	camLbl.LayoutOrder = 1
	UiTheme.ApplyTextStyle(camLbl, UiTheme.Typography.Caption)
	camLbl.Font = Enum.Font.GothamMedium
	camLbl.TextColor3 = UiTheme.Colors.TextDark
	camLbl.Parent = bar
	camModeLabel = camLbl

	local mirLbl = Instance.new("TextLabel")
	mirLbl.Name = "MirrorMode"
	mirLbl.BackgroundTransparency = 1
	mirLbl.AutomaticSize = Enum.AutomaticSize.XY
	mirLbl.Size = UDim2.fromOffset(0, 16)
	mirLbl.LayoutOrder = 2
	UiTheme.ApplyTextStyle(mirLbl, UiTheme.Typography.Caption)
	mirLbl.Font = Enum.Font.GothamMedium
	mirLbl.TextColor3 = UiTheme.Colors.TextDark
	mirLbl.Parent = bar
	mirrorModeLabel = mirLbl

	local kneelBtn = Instance.new("TextButton")
	kneelBtn.Name = "KneelToggle"
	kneelBtn.BackgroundTransparency = 1
	kneelBtn.AutoButtonColor = false
	kneelBtn.AutomaticSize = Enum.AutomaticSize.XY
	kneelBtn.Size = UDim2.fromOffset(0, 16)
	kneelBtn.LayoutOrder = 3
	UiTheme.ApplyTextStyle(kneelBtn, UiTheme.Typography.Caption)
	kneelBtn.Font = Enum.Font.GothamMedium
	kneelBtn.TextColor3 = UiTheme.Colors.TextDark
	kneelBtn.Parent = bar
	kneelButton = kneelBtn

	kneelBtn.Activated:Connect(function()
		BusInputRouter.TriggerAction("ToggleKneel")
	end)

	local seatBtn = Instance.new("TextButton")
	seatBtn.Name = "SeatAdjustHint"
	seatBtn.BackgroundTransparency = 1
	seatBtn.AutoButtonColor = false
	seatBtn.AutomaticSize = Enum.AutomaticSize.XY
	seatBtn.Size = UDim2.fromOffset(0, 16)
	seatBtn.LayoutOrder = 4
	UiTheme.ApplyTextStyle(seatBtn, UiTheme.Typography.Caption)
	seatBtn.Font = Enum.Font.GothamMedium
	seatBtn.TextColor3 = UiTheme.Colors.TextDark
	seatBtn.Parent = bar
	seatAdjustButton = seatBtn

	seatBtn.Activated:Connect(function()
		BusInputRouter.TriggerAction("ToggleSeatAdjust")
	end)

	local tipBtn = Instance.new("TextButton")
	tipBtn.Name = "TooltipToggle"
	tipBtn.BackgroundTransparency = 1
	tipBtn.AutoButtonColor = false
	tipBtn.AutomaticSize = Enum.AutomaticSize.XY
	tipBtn.Size = UDim2.fromOffset(0, 16)
	tipBtn.LayoutOrder = 5
	UiTheme.ApplyTextStyle(tipBtn, UiTheme.Typography.Caption)
	tipBtn.Font = Enum.Font.GothamBold
	tipBtn.TextColor3 = UiTheme.Colors.TextDark
	tipBtn.Parent = bar
	tooltipToggleButton = tipBtn

	tipBtn.Activated:Connect(function()
		CockpitInteract.ToggleTooltips()
	end)

	-- Brief subtle frosted-white status notice above the bottom-right strip (e.g. "Stop to kneel")
	local notice = Instance.new("Frame")
	notice.Name = "CockpitNoticeTooltip"
	notice.Visible = false
	notice.AnchorPoint = Vector2.new(1, 1)
	notice.Position = UDim2.new(1, -14, 1, -46)
	notice.AutomaticSize = Enum.AutomaticSize.XY
	notice.Size = UDim2.fromOffset(0, 24)
	notice.ZIndex = 18
	UiTheme.StyleFrostedCard(notice, {
		CornerRadius = 5,
		Padding = 6,
		StrokeThickness = 1,
	})
	notice.Parent = gui
	noticeFrame = notice

	local noticeLbl = Instance.new("TextLabel")
	noticeLbl.Name = "NoticeText"
	noticeLbl.BackgroundTransparency = 1
	noticeLbl.AutomaticSize = Enum.AutomaticSize.XY
	noticeLbl.Size = UDim2.fromOffset(0, 16)
	noticeLbl.Text = ""
	UiTheme.ApplyTextStyle(noticeLbl, UiTheme.Typography.Caption)
	noticeLbl.Font = Enum.Font.GothamMedium
	noticeLbl.TextColor3 = UiTheme.Colors.TextDark
	noticeLbl.Parent = notice
	noticeLabel = noticeLbl

	-- Shared subtle hover Highlight
	local hl = Instance.new("Highlight")
	hl.Name = "CockpitSwitchHighlight"
	hl.FillColor = UiTheme.Colors.AmberLed
	hl.FillTransparency = 0.72
	hl.OutlineColor = UiTheme.Colors.LimestoneWhite
	hl.OutlineTransparency = 0.15
	hl.DepthMode = Enum.HighlightDepthMode.Occluded
	hl.Enabled = false
	hl.Parent = Workspace
	highlight = hl

	updateStatusBarVisuals()
end

local function clearHover()
	hoveredSwitch = nil
	hoveredActionId = nil
	if highlight then
		highlight.Adornee = nil
		highlight.Enabled = false
	end
	if tooltipFrame then
		tooltipFrame.Visible = false
	end
end

local function updateHoverRaycast()
	if
		not BusInputRouter.IsSeatedInBus()
		or CameraController.GetMode() ~= "DriverPOV"
		or CameraController.IsRightClickLooking()
	then
		clearHover()
		return
	end

	local camera = Workspace.CurrentCamera
	if not camera then
		clearHover()
		return
	end

	local taggedSwitches = CollectionService:GetTagged(BusConfig.Cockpit.SwitchTag)
	if #taggedSwitches == 0 then
		clearHover()
		return
	end

	local mousePos = UserInputService:GetMouseLocation()
	local unitRay = camera:ViewportPointToRay(mousePos.X, mousePos.Y)

	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = taggedSwitches
	params.IgnoreWater = true

	local result = Workspace:Raycast(unitRay.Origin, unitRay.Direction * BusConfig.Cockpit.MaxInteractDistanceStuds, params)
	if not result or not result.Instance or not result.Instance:IsA("BasePart") then
		clearHover()
		return
	end

	local target = result.Instance
	local actionAttr = target:GetAttribute(BusConfig.Cockpit.ActionAttribute)
	if typeof(actionAttr) ~= "string" then
		clearHover()
		return
	end

	local actionId = actionAttr :: BusActionId
	hoveredSwitch = target
	hoveredActionId = actionId

	if highlight then
		highlight.Adornee = target
		highlight.Enabled = true
	end

	if tooltipFrame and tooltipTitleLabel and tooltipKeycapLabel then
		if tooltipsEnabled then
			local displayName = BusInputRouter.GetDisplayNameForAction(actionId)
			local keyLabel = BusInputRouter.GetKeyLabelForAction(actionId)
			tooltipTitleLabel.Text = displayName
			tooltipKeycapLabel.Text = if keyLabel ~= "" then `Click / {keyLabel}` else "Click"

			local viewport = camera.ViewportSize
			local xPos = math.clamp(mousePos.X + 18, 12, math.max(12, viewport.X - 240))
			local yPos = math.clamp(mousePos.Y + 18, 12, math.max(12, viewport.Y - 60))
			tooltipFrame.Position = UDim2.fromOffset(xPos, yPos)
			tooltipFrame.Visible = true
		else
			tooltipFrame.Visible = false
		end
	end
end

function CockpitInteract.ToggleTooltips()
	tooltipsEnabled = not tooltipsEnabled
	if not tooltipsEnabled and tooltipFrame then
		tooltipFrame.Visible = false
	end
	updateStatusBarVisuals()
end

function CockpitInteract.SetCameraMode(mode: CameraModeId)
	currentCameraMode = mode
	if mode ~= "DriverPOV" then
		clearHover()
	end
	updateStatusBarVisuals()
end

function CockpitInteract.SetMirrorMode(mode: MirrorModeId)
	currentMirrorMode = mode
	updateStatusBarVisuals()
end

function CockpitInteract.ShowBriefNotice(message: string, durationSec: number?)
	if not noticeFrame or not noticeLabel then
		return
	end
	noticeToken += 1
	local myToken = noticeToken
	noticeLabel.Text = message
	noticeFrame.Visible = true
	task.delay(durationSec or 1.8, function()
		if noticeToken == myToken and noticeFrame then
			noticeFrame.Visible = false
		end
	end)
end

function CockpitInteract.OnSeatedChanged(_seated: boolean)
	clearHover()
	currentKneelState = "Level"
	if noticeFrame then
		noticeFrame.Visible = false
	end
	updateStatusBarVisuals()
end

function CockpitInteract.Start()
	if started then
		return
	end
	started = true

	buildUi()

	UserInputService.InputBegan:Connect(function(input: InputObject, gameProcessed: boolean)
		if gameProcessed then
			return
		end
		if input.UserInputType == Enum.UserInputType.MouseButton1 then
			if
				hoveredActionId
				and BusInputRouter.IsSeatedInBus()
				and CameraController.GetMode() == "DriverPOV"
				and not CameraController.IsRightClickLooking()
			then
				BusInputRouter.TriggerAction(hoveredActionId)
			end
		end
	end)

	RunService.RenderStepped:Connect(function()
		updateHoverRaycast()
		if BusInputRouter.IsSeatedInBus() then
			local nextKneelState = ChassisDriveController.GetTelemetry().KneelState
			if nextKneelState ~= currentKneelState then
				currentKneelState = nextKneelState
				updateStatusBarVisuals()
			end
		end
	end)
end

return CockpitInteract
