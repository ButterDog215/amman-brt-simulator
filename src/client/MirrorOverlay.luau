--!strict
--[[
	MirrorOverlay.luau
	ETS2-style 30 FPS side mirror ViewportFrame overlays for DriverPOV.
	- Press M to cycle modes: Both -> RightOnly -> Off
	- Renders crisp top-left and top-right UiTheme-styled mirror frames with L/R badges
	- Clones lightweight proxy geometry of the Proving Ground and bus side flank into
	  ViewportFrame WorldModels and updates both backward-facing mirror cameras
	  strictly throttled to 30 FPS (1/30 sec accumulator) from LeftMirrorAnchor / RightMirrorAnchor.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BusConfig = require(Shared:WaitForChild("BusConfig"))

local UiTheme = require(script.Parent:WaitForChild("UiTheme"))

type CameraModeId = BusConfig.CameraModeId
type MirrorModeId = BusConfig.MirrorModeId

type ProxyPartBinding = {
	Clone: BasePart,
	LocalOffset: CFrame,
}

type MirrorRig = {
	Container: Frame,
	Viewport: ViewportFrame,
	WorldModel: WorldModel,
	Camera: Camera,
	BusProxyBindings: { ProxyPartBinding },
}

export type MirrorModeCallback = (mode: MirrorModeId) -> ()

local PROVING_GROUND_NAME = "KentCProvingGround"

local MirrorOverlay = {}

local localPlayer = Players.LocalPlayer
local modeCallbacks: { MirrorModeCallback } = {}

local currentMode: MirrorModeId = BusConfig.Mirrors.DefaultMode
local isSeated = false
local currentCameraMode: CameraModeId = BusConfig.Camera.DefaultMode
local activeBus: Model? = nil

local screenGui: ScreenGui? = nil
local leftRig: MirrorRig? = nil
local rightRig: MirrorRig? = nil
local refreshAccum = 0
local started = false

local function notifyModeChanged()
	for _, cb in ipairs(modeCallbacks) do
		task.spawn(cb, currentMode)
	end
end

local function cloneLightweightPart(source: BasePart, parent: Instance): BasePart
	local clone = Instance.new("Part")
	clone.Name = source.Name
	if source:IsA("Part") then
		clone.Shape = source.Shape
	end
	clone.Size = source.Size
	clone.CFrame = source.CFrame
	clone.Color = source.Color
	clone.Material = source.Material
	clone.Transparency = source.Transparency
	clone.Anchored = true
	clone.CanCollide = false
	clone.CastShadow = false
	clone.TopSurface = Enum.SurfaceType.Smooth
	clone.BottomSurface = Enum.SurfaceType.Smooth
	clone.Parent = parent
	return clone
end

local function populateStaticEnvironment(worldModel: WorldModel)
	local existingEnv = worldModel:FindFirstChild("StaticEnvProxy")
	if existingEnv then
		existingEnv:Destroy()
	end

	local envFolder = Instance.new("Folder")
	envFolder.Name = "StaticEnvProxy"
	envFolder.Parent = worldModel

	local provingGround = Workspace:FindFirstChild(PROVING_GROUND_NAME)
	if not provingGround then
		return
	end

	-- Clone key Proving Ground landmarks (asphalt, red lane, station curb/canopy, overpass)
	local targetFolders = { "DrivingYard", "MockBrtStation", "GradeTestOverpass_6_5_Percent" }
	for _, folderName in ipairs(targetFolders) do
		local srcFolder = provingGround:FindFirstChild(folderName)
		if srcFolder then
			for _, child in ipairs(srcFolder:GetChildren()) do
				if child:IsA("BasePart") and child.Transparency < 1 then
					cloneLightweightPart(child, envFolder)
				end
			end
		end
	end
end

local function populateBusFlankProxy(rig: MirrorRig, bus: Model?)
	local existingBus = rig.WorldModel:FindFirstChild("BusFlankProxy")
	if existingBus then
		existingBus:Destroy()
	end
	table.clear(rig.BusProxyBindings)

	if not bus then
		return
	end

	local root = bus.PrimaryPart or (bus:FindFirstChild("ChassisRoot") :: BasePart?)
	if not root then
		return
	end

	local busFolder = Instance.new("Folder")
	busFolder.Name = "BusFlankProxy"
	busFolder.Parent = rig.WorldModel

	local exterior = bus:FindFirstChild("ExteriorShell")
	if not exterior then
		return
	end

	local rootInv = root.CFrame:Inverse()
	for _, child in ipairs(exterior:GetChildren()) do
		if child:IsA("BasePart") and child.Transparency < 0.95 then
			local cloned = cloneLightweightPart(child, busFolder)
			table.insert(rig.BusProxyBindings, {
				Clone = cloned,
				LocalOffset = rootInv * child.CFrame,
			})
		end
	end
end

local function syncBusFlankTransform(rig: MirrorRig, rootCF: CFrame)
	for _, binding in ipairs(rig.BusProxyBindings) do
		binding.Clone.CFrame = rootCF * binding.LocalOffset
	end
end

local function createMirrorRig(
	parent: ScreenGui,
	name: string,
	badgeText: string,
	position: UDim2,
	anchorPoint: Vector2,
	fov: number
): MirrorRig
	local cfg = BusConfig.Mirrors

	local container = Instance.new("Frame")
	container.Name = name
	container.AnchorPoint = anchorPoint
	container.Position = position
	container.Size = UDim2.fromOffset(cfg.OverlayWidthPx, cfg.OverlayHeightPx)
	container.Visible = false
	UiTheme.StyleCard(container, {
		BackgroundColor3 = UiTheme.Colors.CockpitCharcoal,
		BackgroundTransparency = 0.04,
		BorderColor3 = UiTheme.Colors.BorderSubtle,
		CornerRadius = 8,
		Padding = 4,
		StrokeThickness = 1.5,
	})
	container.Parent = parent

	local viewport = Instance.new("ViewportFrame")
	viewport.Name = "MirrorViewport"
	viewport.Size = UDim2.fromScale(1, 1)
	viewport.BackgroundColor3 = Color3.fromRGB(162, 198, 228) -- Daylight sky backdrop
	viewport.BorderSizePixel = 0
	viewport.Ambient = Color3.fromRGB(175, 180, 190)
	viewport.LightColor = Color3.fromRGB(255, 250, 240)
	viewport.LightDirection = Vector3.new(-0.4, -1, -0.3)
	viewport.Parent = container

	local vpCorner = Instance.new("UICorner")
	vpCorner.CornerRadius = UDim.new(0, 5)
	vpCorner.Parent = viewport

	local worldModel = Instance.new("WorldModel")
	worldModel.Name = "MirrorWorld"
	worldModel.Parent = viewport

	local cam = Instance.new("Camera")
	cam.Name = `{name}_Camera`
	cam.FieldOfView = fov
	cam.Parent = viewport
	viewport.CurrentCamera = cam

	-- Subtle L / R badge in top corner
	local badge = Instance.new("TextLabel")
	badge.Name = "SideBadge"
	badge.AnchorPoint = Vector2.new(0, 0)
	badge.Position = UDim2.fromOffset(6, 6)
	badge.Size = UDim2.fromOffset(22, 20)
	badge.BackgroundColor3 = UiTheme.Colors.CockpitCharcoal
	badge.BackgroundTransparency = 0.15
	badge.BorderSizePixel = 0
	badge.Text = badgeText
	badge.ZIndex = 5
	UiTheme.ApplyTextStyle(badge, UiTheme.Typography.Keycap)
	badge.TextColor3 = UiTheme.Colors.AmberLed
	badge.Parent = container

	local badgeCorner = Instance.new("UICorner")
	badgeCorner.CornerRadius = UDim.new(0, 4)
	badgeCorner.Parent = badge

	local badgeStroke = Instance.new("UIStroke")
	badgeStroke.Color = UiTheme.Colors.BrtCrimson
	badgeStroke.Thickness = 1
	badgeStroke.Parent = badge

	populateStaticEnvironment(worldModel)

	return {
		Container = container,
		Viewport = viewport,
		WorldModel = worldModel,
		Camera = cam,
		BusProxyBindings = {},
	}
end

local function updateVisibility()
	local showInPov = isSeated and currentCameraMode == "DriverPOV"
	if leftRig then
		leftRig.Container.Visible = showInPov and currentMode == "Both"
	end
	if rightRig then
		rightRig.Container.Visible = showInPov and (currentMode == "Both" or currentMode == "RightOnly")
	end
end

local function updateMirrorCameras()
	if not isSeated or currentCameraMode ~= "DriverPOV" or currentMode == "Off" then
		return
	end
	local bus = activeBus
	if not bus then
		return
	end
	local root = bus.PrimaryPart or (bus:FindFirstChild("ChassisRoot") :: BasePart?)
	if not root then
		return
	end

	local cfg = BusConfig.Mirrors
	local rootCF = root.CFrame

	if leftRig and leftRig.Container.Visible then
		local leftAnchor = root:FindFirstChild("LeftMirrorAnchor")
		local anchorCF = if leftAnchor and leftAnchor:IsA("Attachment")
			then leftAnchor.WorldCFrame
			else rootCF * CFrame.new(cfg.LeftAnchorOffset)
		leftRig.Camera.CFrame = anchorCF
			* CFrame.Angles(0, math.rad(cfg.LeftCameraYawDeg), 0)
			* CFrame.Angles(math.rad(cfg.LeftCameraPitchDeg), 0, 0)
		syncBusFlankTransform(leftRig, rootCF)
	end

	if rightRig and rightRig.Container.Visible then
		local rightAnchor = root:FindFirstChild("RightMirrorAnchor")
		local anchorCF = if rightAnchor and rightAnchor:IsA("Attachment")
			then rightAnchor.WorldCFrame
			else rootCF * CFrame.new(cfg.RightAnchorOffset)
		rightRig.Camera.CFrame = anchorCF
			* CFrame.Angles(0, math.rad(cfg.RightCameraYawDeg), 0)
			* CFrame.Angles(math.rad(cfg.RightCameraPitchDeg), 0, 0)
		syncBusFlankTransform(rightRig, rootCF)
	end
end

function MirrorOverlay.GetMode(): MirrorModeId
	return currentMode
end

function MirrorOverlay.CycleMode()
	if not isSeated then
		return
	end
	local order = BusConfig.Mirrors.ModeOrder
	local idx = 1
	for i, modeId in ipairs(order) do
		if modeId == currentMode then
			idx = i
			break
		end
	end
	currentMode = order[(idx % #order) + 1]
	updateVisibility()
	updateMirrorCameras()
	notifyModeChanged()
end

function MirrorOverlay.OnModeChanged(callback: MirrorModeCallback)
	table.insert(modeCallbacks, callback)
end

function MirrorOverlay.SetCameraMode(mode: CameraModeId)
	currentCameraMode = mode
	updateVisibility()
	if mode == "DriverPOV" then
		updateMirrorCameras()
	end
end

function MirrorOverlay.OnSeatedChanged(seated: boolean, bus: Model?)
	isSeated = seated
	activeBus = bus

	if seated and leftRig and rightRig then
		populateStaticEnvironment(leftRig.WorldModel)
		populateStaticEnvironment(rightRig.WorldModel)
		populateBusFlankProxy(leftRig, bus)
		populateBusFlankProxy(rightRig, bus)
	end

	updateVisibility()
	if seated then
		updateMirrorCameras()
	end
end

function MirrorOverlay.Start()
	if started then
		return
	end
	started = true

	local playerGui = localPlayer:WaitForChild("PlayerGui")
	local existing = playerGui:FindFirstChild("MirrorOverlayGui")
	if existing then
		existing:Destroy()
	end

	local gui = Instance.new("ScreenGui")
	gui.Name = "MirrorOverlayGui"
	gui.ResetOnSpawn = false
	gui.IgnoreGuiInset = true
	gui.DisplayOrder = 10
	gui.Parent = playerGui
	screenGui = gui

	leftRig = createMirrorRig(
		gui,
		"LeftMirrorOverlay",
		"L",
		UDim2.new(0, 16, 0, 56),
		Vector2.new(0, 0),
		BusConfig.Mirrors.LeftFov
	)
	rightRig = createMirrorRig(
		gui,
		"RightMirrorOverlay",
		"R",
		UDim2.new(1, -16, 0, 56),
		Vector2.new(1, 0),
		BusConfig.Mirrors.RightFov
	)

	updateVisibility()

	-- Strictly throttled 30 FPS mirror camera & proxy refresh loop
	local interval = BusConfig.Mirrors.RefreshInterval
	RunService.RenderStepped:Connect(function(dt: number)
		if not isSeated or currentCameraMode ~= "DriverPOV" or currentMode == "Off" then
			return
		end
		refreshAccum += dt
		if refreshAccum >= interval then
			refreshAccum %= interval
			updateMirrorCameras()
		end
	end)
end

return MirrorOverlay
