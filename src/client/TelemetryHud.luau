--!strict
--[[
	TelemetryHud.luau
	Compact, unobtrusive frosted-white corner telemetry strip (visible only while seated).
	Displays live speed (km/h), gear (1 2 3 D N R), parking brake, door interlock,
	kneel state, and pneumatic air pressure (bar) using UiTheme.StyleFrostedCard.
]]

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local UiTheme = require(script.Parent:WaitForChild("UiTheme"))
local ChassisDriveController = require(script.Parent:WaitForChild("ChassisDriveController"))

local TelemetryHud = {}

local localPlayer = Players.LocalPlayer
local isSeated = false
local started = false

local container: Frame? = nil
local speedLabel: TextLabel? = nil
local gearLabel: TextLabel? = nil
local rpmLabel: TextLabel? = nil
local airLabel: TextLabel? = nil
local parkBadge: TextLabel? = nil
local doorBadge: TextLabel? = nil
local kneelBadge: TextLabel? = nil

local function makeMetricLabel(name: string, parent: Instance, order: number, bold: boolean): TextLabel
	local lbl = Instance.new("TextLabel")
	lbl.Name = name
	lbl.BackgroundTransparency = 1
	lbl.AutomaticSize = Enum.AutomaticSize.XY
	lbl.Size = UDim2.fromOffset(0, 18)
	lbl.LayoutOrder = order
	lbl.Font = if bold then Enum.Font.GothamBold else Enum.Font.GothamMedium
	lbl.TextSize = 12
	lbl.TextColor3 = UiTheme.Colors.TextDark
	lbl.Text = ""
	lbl.Parent = parent
	return lbl
end

local function makePill(name: string, text: string, parent: Instance, order: number): TextLabel
	local pill = Instance.new("TextLabel")
	pill.Name = name
	pill.BackgroundColor3 = UiTheme.Colors.FrostedBadge
	pill.BackgroundTransparency = 0.08
	pill.BorderSizePixel = 0
	pill.AutomaticSize = Enum.AutomaticSize.XY
	pill.Size = UDim2.fromOffset(0, 18)
	pill.LayoutOrder = order
	pill.Font = Enum.Font.GothamBold
	pill.TextSize = 11
	pill.TextColor3 = UiTheme.Colors.TextDark
	pill.Text = text
	pill.Parent = parent

	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0, 4)
	corner.Parent = pill

	local stroke = Instance.new("UIStroke")
	stroke.Color = UiTheme.Colors.FrostedBorder
	stroke.Thickness = 1
	stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	stroke.Parent = pill

	local pad = Instance.new("UIPadding")
	pad.PaddingLeft = UDim.new(0, 5)
	pad.PaddingRight = UDim.new(0, 5)
	pad.PaddingTop = UDim.new(0, 1)
	pad.PaddingBottom = UDim.new(0, 1)
	pad.Parent = pill

	return pill
end

local function buildUi()
	local playerGui = localPlayer:WaitForChild("PlayerGui")
	local existing = playerGui:FindFirstChild("TelemetryHudGui")
	if existing then
		existing:Destroy()
	end

	local gui = Instance.new("ScreenGui")
	gui.Name = "TelemetryHudGui"
	gui.ResetOnSpawn = false
	gui.IgnoreGuiInset = true
	gui.DisplayOrder = 14
	gui.Parent = playerGui

	local strip = Instance.new("Frame")
	strip.Name = "TelemetryStrip"
	strip.Visible = false
	strip.AnchorPoint = Vector2.new(0, 1)
	strip.Position = UDim2.new(0, 14, 1, -14)
	strip.AutomaticSize = Enum.AutomaticSize.XY
	strip.Size = UDim2.fromOffset(0, 26)
	UiTheme.StyleFrostedCard(strip, {
		CornerRadius = 5,
		Padding = 6,
		StrokeThickness = 1,
	})
	strip.Parent = gui
	container = strip

	local layout = Instance.new("UIListLayout")
	layout.FillDirection = Enum.FillDirection.Horizontal
	layout.VerticalAlignment = Enum.VerticalAlignment.Center
	layout.Padding = UDim.new(0, 8)
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Parent = strip

	speedLabel = makeMetricLabel("Speed", strip, 1, true)
	gearLabel = makePill("Gear", "N", strip, 2)
	rpmLabel = makeMetricLabel("Rpm", strip, 3, false)
	airLabel = makeMetricLabel("AirPressure", strip, 4, false)
	parkBadge = makePill("ParkBadge", "PARK", strip, 5)
	doorBadge = makePill("DoorBadge", "DOOR LOCK", strip, 6)
	kneelBadge = makePill("KneelBadge", "KNEEL", strip, 7)
end

local function refresh()
	if not container then
		return
	end
	container.Visible = isSeated
	if not isSeated then
		return
	end

	local data = ChassisDriveController.GetTelemetry()
	if speedLabel then
		speedLabel.Text = `{math.floor(data.SpeedKmh + 0.5)} km/h`
	end
	if gearLabel then
		gearLabel.Text = data.GearDisplay
		gearLabel.TextColor3 = if data.Gear == "R"
			then UiTheme.Colors.BrtCrimson
			else UiTheme.Colors.TextDark
	end
	if rpmLabel then
		local roundedRpm = math.floor(data.Rpm / 10 + 0.5) * 10
		rpmLabel.Text = `{roundedRpm} RPM`
		rpmLabel.TextColor3 = if roundedRpm >= 2050
			then UiTheme.Colors.BrtCrimson
			else UiTheme.Colors.TextDark
	end
	if airLabel then
		airLabel.Text = string.format("%.1f bar", data.AirPressureBar)
		airLabel.TextColor3 = if data.AirPressureLow or data.EmergencyAirLock
			then UiTheme.Colors.BrtCrimson
			else UiTheme.Colors.TextDark
	end
	if parkBadge then
		parkBadge.Visible = data.ParkingBrakeOn
		parkBadge.TextColor3 = UiTheme.Colors.BrtCrimson
	end
	if doorBadge then
		doorBadge.Visible = data.DoorInterlockActive
		doorBadge.TextColor3 = UiTheme.Colors.BrtCrimson
	end
	if kneelBadge then
		kneelBadge.Visible = data.KneelActive
		kneelBadge.TextColor3 = UiTheme.Colors.KentkartTeal
	end
end

function TelemetryHud.OnSeatedChanged(seated: boolean)
	isSeated = seated
	refresh()
end

function TelemetryHud.Start()
	if started then
		return
	end
	started = true

	buildUi()
	RunService.RenderStepped:Connect(refresh)
end

return TelemetryHud
