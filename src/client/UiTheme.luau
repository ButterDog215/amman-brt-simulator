--!strict
--[[
	UiTheme.luau
	Locked Amman BRT visual theme: color palette, typography presets,
	card styling helpers, and flat 2D keycap helpers.
	All HUDs, prompts, menus, and toasts MUST use this module.
]]

export type TextPreset = {
	Font: Enum.Font,
	TextSize: number,
	TextColor3: Color3,
}

export type CardOptions = {
	BackgroundColor3: Color3?,
	BackgroundTransparency: number?,
	BorderColor3: Color3?,
	CornerRadius: number?,
	Padding: number?,
	StrokeThickness: number?,
}

export type KeycapOptions = {
	Size: UDim2?,
	BackgroundColor3: Color3?,
	TextColor3: Color3?,
	BorderColor3: Color3?,
	TextSize: number?,
}

local Colors = table.freeze({
	-- Core Amman BRT palette
	BrtCrimson = Color3.fromRGB(196, 30, 58),
	BrtCrimsonDark = Color3.fromRGB(142, 18, 39),
	LimestoneWhite = Color3.fromRGB(244, 241, 234),
	CockpitCharcoal = Color3.fromRGB(22, 25, 30),
	CockpitSurface = Color3.fromRGB(33, 37, 44),
	CockpitElevated = Color3.fromRGB(45, 50, 59),

	-- Functional accents
	AmberLed = Color3.fromRGB(255, 176, 32),
	KentkartTeal = Color3.fromRGB(0, 168, 150),
	SafetyYellow = Color3.fromRGB(245, 197, 24),

	-- Semantic & text
	TextPrimary = Color3.fromRGB(244, 241, 234),
	TextSecondary = Color3.fromRGB(174, 179, 188),
	TextDark = Color3.fromRGB(18, 20, 24),
	BorderSubtle = Color3.fromRGB(66, 72, 84),
	SuccessGreen = Color3.fromRGB(46, 196, 118),
	DangerRed = Color3.fromRGB(224, 62, 62),

	-- Frosted-white translucent minimal popup/tooltip surface
	FrostedSurface = Color3.fromRGB(248, 249, 252),
	FrostedBadge = Color3.fromRGB(232, 236, 242),
	FrostedBorder = Color3.fromRGB(182, 188, 198),
	FrostedMutedText = Color3.fromRGB(82, 88, 98),
})

local Typography = table.freeze({
	Title = table.freeze({
		Font = Enum.Font.GothamBold,
		TextSize = 22,
		TextColor3 = Colors.LimestoneWhite,
	}) :: TextPreset,
	Heading = table.freeze({
		Font = Enum.Font.GothamBold,
		TextSize = 16,
		TextColor3 = Colors.LimestoneWhite,
	}) :: TextPreset,
	Body = table.freeze({
		Font = Enum.Font.GothamMedium,
		TextSize = 14,
		TextColor3 = Colors.TextPrimary,
	}) :: TextPreset,
	Caption = table.freeze({
		Font = Enum.Font.Gotham,
		TextSize = 12,
		TextColor3 = Colors.TextSecondary,
	}) :: TextPreset,
	MonoLed = table.freeze({
		Font = Enum.Font.RobotoMono,
		TextSize = 16,
		TextColor3 = Colors.AmberLed,
	}) :: TextPreset,
	Keycap = table.freeze({
		Font = Enum.Font.GothamBold,
		TextSize = 12,
		TextColor3 = Colors.LimestoneWhite,
	}) :: TextPreset,
})

local Metrics = table.freeze({
	CardCornerRadius = 8,
	KeycapCornerRadius = 5,
	CardPadding = 12,
	StrokeThickness = 1,
	KeycapHeight = 24,
	KeycapMinWidth = 26,
})

local UiTheme = {
	Colors = Colors,
	Typography = Typography,
	Metrics = Metrics,
}

function UiTheme.ApplyTextStyle(label: TextLabel | TextButton | TextBox, preset: TextPreset)
	label.Font = preset.Font
	label.TextSize = preset.TextSize
	label.TextColor3 = preset.TextColor3
end

function UiTheme.StyleCard(frame: Frame, options: CardOptions?): Frame
	local opts = options or ({} :: CardOptions)

	frame.BackgroundColor3 = opts.BackgroundColor3 or Colors.CockpitCharcoal
	frame.BackgroundTransparency = if opts.BackgroundTransparency ~= nil then opts.BackgroundTransparency else 0.08
	frame.BorderSizePixel = 0

	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0, opts.CornerRadius or Metrics.CardCornerRadius)
	corner.Parent = frame

	local stroke = Instance.new("UIStroke")
	stroke.Color = opts.BorderColor3 or Colors.BorderSubtle
	stroke.Thickness = opts.StrokeThickness or Metrics.StrokeThickness
	stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	stroke.Parent = frame

	local pad = opts.Padding
	if pad == nil then
		pad = Metrics.CardPadding
	end
	if pad > 0 then
		local uiPadding = Instance.new("UIPadding")
		uiPadding.PaddingTop = UDim.new(0, pad)
		uiPadding.PaddingBottom = UDim.new(0, pad)
		uiPadding.PaddingLeft = UDim.new(0, pad)
		uiPadding.PaddingRight = UDim.new(0, pad)
		uiPadding.Parent = frame
	end

	return frame
end

function UiTheme.StyleFrostedCard(frame: Frame, options: CardOptions?): Frame
	local opts = options or ({} :: CardOptions)
	return UiTheme.StyleCard(frame, {
		BackgroundColor3 = opts.BackgroundColor3 or Colors.FrostedSurface,
		BackgroundTransparency = if opts.BackgroundTransparency ~= nil then opts.BackgroundTransparency else 0.16,
		BorderColor3 = opts.BorderColor3 or Colors.FrostedBorder,
		CornerRadius = opts.CornerRadius or 5,
		Padding = if opts.Padding ~= nil then opts.Padding else 6,
		StrokeThickness = opts.StrokeThickness or 1,
	})
end

function UiTheme.CreateKeycap(keyText: string, parent: Instance?, options: KeycapOptions?): Frame
	local opts = options or ({} :: KeycapOptions)

	local cap = Instance.new("Frame")
	cap.Name = `Keycap_{keyText}`
	cap.BackgroundColor3 = opts.BackgroundColor3 or Colors.CockpitElevated
	cap.BorderSizePixel = 0
	cap.AutomaticSize = if opts.Size == nil then Enum.AutomaticSize.X else Enum.AutomaticSize.None
	cap.Size = opts.Size or UDim2.fromOffset(Metrics.KeycapMinWidth, Metrics.KeycapHeight)

	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0, Metrics.KeycapCornerRadius)
	corner.Parent = cap

	local stroke = Instance.new("UIStroke")
	stroke.Color = opts.BorderColor3 or Colors.BorderSubtle
	stroke.Thickness = 1.5
	stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	stroke.Parent = cap

	local padding = Instance.new("UIPadding")
	padding.PaddingLeft = UDim.new(0, 7)
	padding.PaddingRight = UDim.new(0, 7)
	padding.Parent = cap

	local label = Instance.new("TextLabel")
	label.Name = "KeyLabel"
	label.BackgroundTransparency = 1
	label.Size = UDim2.fromScale(1, 1)
	label.Text = keyText
	label.Font = Typography.Keycap.Font
	label.TextSize = opts.TextSize or Typography.Keycap.TextSize
	label.TextColor3 = opts.TextColor3 or Typography.Keycap.TextColor3
	label.TextXAlignment = Enum.TextXAlignment.Center
	label.TextYAlignment = Enum.TextYAlignment.Center
	label.Parent = cap

	if parent then
		cap.Parent = parent
	end

	return cap
end

function UiTheme.CreateKeycapHint(keyText: string, actionText: string, parent: Instance?): Frame
	local row = Instance.new("Frame")
	row.Name = `KeyHint_{keyText}`
	row.BackgroundTransparency = 1
	row.AutomaticSize = Enum.AutomaticSize.XY
	row.Size = UDim2.fromOffset(0, Metrics.KeycapHeight)

	local layout = Instance.new("UIListLayout")
	layout.FillDirection = Enum.FillDirection.Horizontal
	layout.VerticalAlignment = Enum.VerticalAlignment.Center
	layout.Padding = UDim.new(0, 8)
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Parent = row

	local keycap = UiTheme.CreateKeycap(keyText, row)
	keycap.LayoutOrder = 1

	local actionLabel = Instance.new("TextLabel")
	actionLabel.Name = "ActionLabel"
	actionLabel.BackgroundTransparency = 1
	actionLabel.AutomaticSize = Enum.AutomaticSize.XY
	actionLabel.Size = UDim2.fromOffset(0, Metrics.KeycapHeight)
	actionLabel.Text = actionText
	actionLabel.TextXAlignment = Enum.TextXAlignment.Left
	actionLabel.LayoutOrder = 2
	UiTheme.ApplyTextStyle(actionLabel, Typography.Body)
	actionLabel.Parent = row

	if parent then
		row.Parent = parent
	end

	return row
end

return table.freeze(UiTheme)
