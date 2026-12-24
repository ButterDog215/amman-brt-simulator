--!strict
--[[
	GrayboxBusBuilder.luau
	Spawns a 1:1 stationary (anchored) Otokar Kent C 12m graybox test bus
	parked cleanly in the Proving Ground red BRT lane beside the mock station curb.
	Includes hollow low-floor cabin, front/middle door cutouts & toggling leaves,
	driver VehicleSeat, exterior/interior lighting, A-pillar mirror anchors,
	and a 3D MSFS-style clickable dashboard tagged with "CockpitSwitch".
]]

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local BusConfig = require(Shared:WaitForChild("BusConfig"))

local m2s = GameConfig.MetersToStuds

export type DoorLeafPair = {
	Left: Part,
	Right: Part,
	LeftClosedCF: CFrame,
	RightClosedCF: CFrame,
	LeftOpenCF: CFrame,
	RightOpenCF: CFrame,
}

export type GrayboxBusHandle = {
	BusId: string,
	Model: Model,
	Root: Part,
	DriverSeat: VehicleSeat,
	FrontDoor: DoorLeafPair,
	MiddleDoor: DoorLeafPair,
	Headlights: { Part },
	HeadlightSpotLights: { SpotLight },
	Taillights: { Part },
	BrakeLights: { Part },
	LeftIndicators: { Part },
	RightIndicators: { Part },
	InteriorLights: { Part },
	InteriorPointLights: { PointLight },
	DashTellTaleL: Part,
	DashTellTaleR: Part,
	Switches: { [string]: Part },
}

local BUS_MODEL_NAME = "OtokarKentC_Graybox"
local DEFAULT_BUS_ID = "KentC_Test_01"

local COLOR_BODY_WHITE = Color3.fromRGB(238, 235, 228)
local COLOR_BRT_CRIMSON = Color3.fromRGB(196, 30, 58)
local COLOR_CHARCOAL = Color3.fromRGB(34, 38, 44)
local COLOR_DASH_DARK = Color3.fromRGB(24, 27, 32)
local COLOR_CABIN_FLOOR = Color3.fromRGB(58, 62, 68)
local COLOR_SEAT_FABRIC = Color3.fromRGB(48, 72, 92)
local COLOR_GLASS = Color3.fromRGB(140, 175, 195)
local COLOR_TIRE = Color3.fromRGB(26, 28, 30)
local COLOR_RIM = Color3.fromRGB(175, 180, 186)
local COLOR_LAMP_OFF = Color3.fromRGB(64, 66, 70)
local COLOR_SWITCH_OFF = Color3.fromRGB(50, 55, 64)

local GrayboxBusBuilder = {}

local function makePart(
	name: string,
	size: Vector3,
	localCF: CFrame,
	rootCF: CFrame,
	color: Color3,
	material: Enum.Material,
	parent: Instance,
	canCollide: boolean?,
	transparency: number?
): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Size = size
	part.CFrame = rootCF * localCF
	part.Color = color
	part.Material = material
	part.Anchored = true
	part.CanCollide = if canCollide ~= nil then canCollide else true
	part.Transparency = transparency or 0
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	part.Parent = parent
	return part
end

local function makeFolder(name: string, parent: Instance): Folder
	local f = Instance.new("Folder")
	f.Name = name
	f.Parent = parent
	return f
end

local function addSwitchLabel(button: Part, labelText: string)
	local gui = Instance.new("SurfaceGui")
	gui.Name = "SwitchFace"
	gui.Face = Enum.NormalId.Top
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = 120
	gui.AlwaysOnTop = false
	gui.Parent = button

	local txt = Instance.new("TextLabel")
	txt.Name = "Label"
	txt.BackgroundTransparency = 1
	txt.Size = UDim2.fromScale(1, 1)
	txt.Text = labelText
	txt.Font = Enum.Font.GothamBold
	txt.TextScaled = true
	txt.TextColor3 = Color3.fromRGB(244, 241, 234)
	txt.Parent = gui
end

local function createSwitchButton(
	actionId: BusConfig.BusActionId,
	shortLabel: string,
	size: Vector3,
	localCF: CFrame,
	rootCF: CFrame,
	parent: Instance
): Part
	local btn = makePart(`Switch_{actionId}`, size, localCF, rootCF, COLOR_SWITCH_OFF, Enum.Material.SmoothPlastic, parent, false, 0)
	btn:SetAttribute(BusConfig.Cockpit.ActionAttribute, actionId)
	btn:SetAttribute("SwitchLabel", shortLabel)
	CollectionService:AddTag(btn, BusConfig.Cockpit.SwitchTag)
	addSwitchLabel(btn, shortLabel)
	return btn
end

local function buildWheels(parent: Instance, rootCF: CFrame)
	local dims = BusConfig.Dimensions
	local halfL = dims.LengthStuds / 2
	local halfTrack = dims.TrackWidthStuds / 2
	local wheelR = dims.WheelRadiusStuds
	local wheelW = m2s(0.32)
	local frontZ = -halfL + dims.FrontOverhangStuds
	local rearZ = frontZ + dims.WheelbaseStuds

	for _, spec in ipairs({
		{ Name = "WheelFL", X = -halfTrack, Z = frontZ },
		{ Name = "WheelFR", X = halfTrack, Z = frontZ },
		{ Name = "WheelRL", X = -halfTrack, Z = rearZ },
		{ Name = "WheelRR", X = halfTrack, Z = rearZ },
	}) do
		local tire = Instance.new("Part")
		tire.Name = spec.Name
		tire.Shape = Enum.PartType.Cylinder
		tire.Size = Vector3.new(wheelW, wheelR * 2, wheelR * 2)
		tire.CFrame = rootCF * CFrame.new(spec.X, wheelR, spec.Z)
		tire.Color = COLOR_TIRE
		tire.Material = Enum.Material.Rubber
		tire.Anchored = true
		tire.CanCollide = true
		tire.Parent = parent

		local rim = Instance.new("Part")
		rim.Name = `{spec.Name}_Rim`
		rim.Shape = Enum.PartType.Cylinder
		rim.Size = Vector3.new(wheelW + 0.04, wheelR * 1.15, wheelR * 1.15)
		rim.CFrame = tire.CFrame
		rim.Color = COLOR_RIM
		rim.Material = Enum.Material.Metal
		rim.Anchored = true
		rim.CanCollide = false
		rim.Parent = parent
	end
end

local function buildDoorPair(
	prefix: string,
	zCenter: number,
	doorWidth: number,
	sillY: number,
	doorHeight: number,
	halfW: number,
	rootCF: CFrame,
	parent: Instance
): DoorLeafPair
	local leafThick = m2s(0.08)
	local leafWidth = (doorWidth / 2) - 0.04
	local yCenter = sillY + doorHeight / 2
	local closedX = halfW - leafThick / 2

	local leftClosedLocal = CFrame.new(closedX, yCenter, zCenter - doorWidth / 4)
	local rightClosedLocal = CFrame.new(closedX, yCenter, zCenter + doorWidth / 4)
	local glideIn = m2s(0.24)
	local slideOut = doorWidth * 0.44
	local leftOpenLocal = CFrame.new(closedX - glideIn, yCenter, zCenter - doorWidth / 4 - slideOut)
	local rightOpenLocal = CFrame.new(closedX - glideIn, yCenter, zCenter + doorWidth / 4 + slideOut)

	local leafSize = Vector3.new(leafThick, doorHeight, leafWidth)
	local leftLeaf = makePart(`{prefix}LeafL`, leafSize, leftClosedLocal, rootCF, COLOR_GLASS, Enum.Material.Glass, parent, true, 0.45)
	local rightLeaf = makePart(`{prefix}LeafR`, leafSize, rightClosedLocal, rootCF, COLOR_GLASS, Enum.Material.Glass, parent, true, 0.45)

	return {
		Left = leftLeaf,
		Right = rightLeaf,
		LeftClosedCF = rootCF * leftClosedLocal,
		RightClosedCF = rootCF * rightClosedLocal,
		LeftOpenCF = rootCF * leftOpenLocal,
		RightOpenCF = rootCF * rightOpenLocal,
	}
end

function GrayboxBusBuilder.Build(busId: string?): GrayboxBusHandle
	local resolvedBusId = busId or DEFAULT_BUS_ID
	local existing = Workspace:FindFirstChild(BUS_MODEL_NAME)
	if existing then
		existing:Destroy()
	end

	local dims = BusConfig.Dimensions
	local L, W, H = dims.LengthStuds, dims.WidthStuds, dims.HeightStuds
	local halfL, halfW = L / 2, W / 2
	local sillY = dims.LowFloorSillHeightStuds
	local wallT = m2s(0.11)

	-- Park cleanly in the red BRT lane beside the mock station curb (curb at Z = m2s(7.7))
	local origin = GameConfig.World.ProvingGroundOrigin
	local curbZ = m2s(10.0 - 2.3)
	local rootPos = origin + Vector3.new(0, 0.08, curbZ - halfW - m2s(0.14))
	-- Face +X so local +X (right/curbside doors) faces +Z (the station platform)
	local rootCF = CFrame.lookAt(rootPos, rootPos + Vector3.xAxis)

	local model = Instance.new("Model")
	model.Name = BUS_MODEL_NAME
	model:SetAttribute("BusId", resolvedBusId)
	model.Parent = Workspace

	local exteriorFolder = makeFolder("ExteriorShell", model)
	local cabinFolder = makeFolder("CabinInterior", model)
	local doorsFolder = makeFolder("Doors", model)
	local lightsFolder = makeFolder("Lights", model)
	local dashFolder = makeFolder("Dashboard", model)

	local root = makePart("ChassisRoot", Vector3.new(W * 0.8, 0.4, L * 0.8), CFrame.new(0, sillY - 0.4, 0), rootCF, COLOR_CHARCOAL, Enum.Material.Metal, model, false, 1)
	model.PrimaryPart = root

	-- Floor deck & roof slab + BRT crimson bands
	local floorThick, roofThick = m2s(0.14), m2s(0.16)
	makePart("LowFloorDeck", Vector3.new(W - wallT, floorThick, L - wallT), CFrame.new(0, sillY - floorThick / 2, 0), rootCF, COLOR_CABIN_FLOOR, Enum.Material.SmoothPlastic, exteriorFolder, true)
	makePart("RoofSlab", Vector3.new(W, roofThick, L), CFrame.new(0, H - roofThick / 2, 0), rootCF, COLOR_BODY_WHITE, Enum.Material.SmoothPlastic, exteriorFolder, true)
	makePart("RoofCrimsonStripeL", Vector3.new(0.08, m2s(0.24), L), CFrame.new(-halfW - 0.02, H - m2s(0.22), 0), rootCF, COLOR_BRT_CRIMSON, Enum.Material.SmoothPlastic, exteriorFolder, false)
	makePart("RoofCrimsonStripeR", Vector3.new(0.08, m2s(0.24), L), CFrame.new(halfW + 0.02, H - m2s(0.22), 0), rootCF, COLOR_BRT_CRIMSON, Enum.Material.SmoothPlastic, exteriorFolder, false)

	-- Left wall (-X, driver side)
	local lowerH, windowH = m2s(0.95), m2s(1.38)
	local headerH = H - sillY - lowerH - windowH - roofThick
	local lowerY = sillY + lowerH / 2
	local windowY = sillY + lowerH + windowH / 2
	local headerY = sillY + lowerH + windowH + headerH / 2

	makePart("LeftLowerWall", Vector3.new(wallT, lowerH, L), CFrame.new(-halfW + wallT / 2, lowerY, 0), rootCF, COLOR_BODY_WHITE, Enum.Material.SmoothPlastic, exteriorFolder, true)
	makePart("LeftSkirtCrimson", Vector3.new(0.06, m2s(0.28), L), CFrame.new(-halfW - 0.01, sillY + m2s(0.20), 0), rootCF, COLOR_BRT_CRIMSON, Enum.Material.SmoothPlastic, exteriorFolder, false)
	makePart("LeftWindowGlass", Vector3.new(wallT * 0.6, windowH, L - m2s(0.6)), CFrame.new(-halfW + wallT / 2, windowY, 0), rootCF, COLOR_GLASS, Enum.Material.Glass, exteriorFolder, true, 0.72)
	makePart("LeftUpperHeader", Vector3.new(wallT, headerH, L), CFrame.new(-halfW + wallT / 2, headerY, 0), rootCF, COLOR_BODY_WHITE, Enum.Material.SmoothPlastic, exteriorFolder, true)

	-- Right wall (+X, curbside) segmented around Front Door & Middle Door cutouts
	local doorH = m2s(2.15)
	local frontDoorW, midDoorW = m2s(1.30), m2s(1.30)
	local frontDoorZ, midDoorZ = -halfL + m2s(1.22), m2s(0.15)

	for _, seg in ipairs({
		{ Name = "RightFrontPillar", Z1 = -halfL, Z2 = frontDoorZ - frontDoorW / 2 },
		{ Name = "RightMidSection", Z1 = frontDoorZ + frontDoorW / 2, Z2 = midDoorZ - midDoorW / 2 },
		{ Name = "RightRearSection", Z1 = midDoorZ + midDoorW / 2, Z2 = halfL },
	}) do
		local segLen = seg.Z2 - seg.Z1
		local segZ = (seg.Z1 + seg.Z2) / 2
		makePart(`{seg.Name}_Lower`, Vector3.new(wallT, lowerH, segLen), CFrame.new(halfW - wallT / 2, lowerY, segZ), rootCF, COLOR_BODY_WHITE, Enum.Material.SmoothPlastic, exteriorFolder, true)
		makePart(`{seg.Name}_Glass`, Vector3.new(wallT * 0.6, windowH, segLen), CFrame.new(halfW - wallT / 2, windowY, segZ), rootCF, COLOR_GLASS, Enum.Material.Glass, exteriorFolder, true, 0.72)
		makePart(`{seg.Name}_Skirt`, Vector3.new(0.06, m2s(0.28), segLen), CFrame.new(halfW + 0.01, sillY + m2s(0.20), segZ), rootCF, COLOR_BRT_CRIMSON, Enum.Material.SmoothPlastic, exteriorFolder, false)
	end

	local doorHeaderH = math.max(H - sillY - doorH - roofThick, 0.4)
	makePart("RightUpperHeader", Vector3.new(wallT, doorHeaderH, L), CFrame.new(halfW - wallT / 2, sillY + doorH + doorHeaderH / 2, 0), rootCF, COLOR_BODY_WHITE, Enum.Material.SmoothPlastic, exteriorFolder, true)

	-- Front wall (-Z) & Rear wall (+Z)
	local frontMaskH, windshieldH = m2s(0.88), m2s(1.48)
	local destBoxH = math.max(H - sillY - frontMaskH - windshieldH - roofThick, 0.5)
	makePart("FrontLowerMask", Vector3.new(W, frontMaskH, wallT), CFrame.new(0, sillY + frontMaskH / 2, -halfL + wallT / 2), rootCF, COLOR_BODY_WHITE, Enum.Material.SmoothPlastic, exteriorFolder, true)
	makePart("FrontBumper", Vector3.new(W + 0.08, m2s(0.32), m2s(0.18)), CFrame.new(0, sillY + m2s(0.12), -halfL - m2s(0.04)), rootCF, COLOR_BRT_CRIMSON, Enum.Material.SmoothPlastic, exteriorFolder, true)
	makePart("FrontWindshield", Vector3.new(W - wallT * 2, windshieldH, wallT * 0.5), CFrame.new(0, sillY + frontMaskH + windshieldH / 2, -halfL + wallT / 2), rootCF, COLOR_GLASS, Enum.Material.Glass, exteriorFolder, true, 0.78)
	makePart("FrontDestHeader", Vector3.new(W, destBoxH, wallT), CFrame.new(0, sillY + frontMaskH + windshieldH + destBoxH / 2, -halfL + wallT / 2), rootCF, COLOR_CHARCOAL, Enum.Material.SmoothPlastic, exteriorFolder, true)

	local rearLowerH = m2s(1.55)
	local rearGlassH = math.max(H - sillY - rearLowerH - roofThick - m2s(0.25), 0.8)
	makePart("RearEnginePanel", Vector3.new(W, rearLowerH, wallT), CFrame.new(0, sillY + rearLowerH / 2, halfL - wallT / 2), rootCF, COLOR_BODY_WHITE, Enum.Material.SmoothPlastic, exteriorFolder, true)
	makePart("RearWindowGlass", Vector3.new(W - wallT * 2, rearGlassH, wallT * 0.5), CFrame.new(0, sillY + rearLowerH + rearGlassH / 2, halfL - wallT / 2), rootCF, COLOR_GLASS, Enum.Material.Glass, exteriorFolder, true, 0.68)

	buildWheels(exteriorFolder, rootCF)
	local frontDoor = buildDoorPair("FrontDoor", frontDoorZ, frontDoorW, sillY, doorH, halfW, rootCF, doorsFolder)
	local middleDoor = buildDoorPair("MiddleDoor", midDoorZ, midDoorW, sillY, doorH, halfW, rootCF, doorsFolder)

	-- A-pillar mirror anchors + housings
	local leftMirrorOffset = BusConfig.Mirrors.LeftAnchorOffset
	local rightMirrorOffset = BusConfig.Mirrors.RightAnchorOffset
	local leftMirrorAnchor = Instance.new("Attachment")
	leftMirrorAnchor.Name = "LeftMirrorAnchor"
	leftMirrorAnchor.Position = leftMirrorOffset - Vector3.new(0, sillY - 0.4, 0)
	leftMirrorAnchor.Parent = root

	local rightMirrorAnchor = Instance.new("Attachment")
	rightMirrorAnchor.Name = "RightMirrorAnchor"
	rightMirrorAnchor.Position = rightMirrorOffset - Vector3.new(0, sillY - 0.4, 0)
	rightMirrorAnchor.Parent = root

	local mirrorSize = Vector3.new(m2s(0.18), m2s(0.38), m2s(0.14))
	makePart("LeftMirrorHousing", mirrorSize, CFrame.new(leftMirrorOffset), rootCF, COLOR_CHARCOAL, Enum.Material.SmoothPlastic, exteriorFolder, false)
	makePart("RightMirrorHousing", mirrorSize, CFrame.new(rightMirrorOffset), rootCF, COLOR_CHARCOAL, Enum.Material.SmoothPlastic, exteriorFolder, false)

	-- Cabin interior placeholders + working Driver VehicleSeat
	local driverX = -m2s(0.72)
	local seatZ = -halfL + m2s(1.52)
	makePart("DriverPartition", Vector3.new(m2s(0.95), m2s(1.75), m2s(0.08)), CFrame.new(driverX + m2s(0.04), sillY + m2s(0.88), seatZ + m2s(0.68)), rootCF, COLOR_CHARCOAL, Enum.Material.SmoothPlastic, cabinFolder, true)
	for i = 0, 4 do
		makePart(`LeftSeatBlock_{i + 1}`, Vector3.new(m2s(0.82), m2s(0.46), m2s(0.55)), CFrame.new(-halfW + m2s(0.54), sillY + m2s(0.23), -m2s(2.4) + i * m2s(1.65)), rootCF, COLOR_SEAT_FABRIC, Enum.Material.Fabric, cabinFolder, true)
	end

	local driverSeat = Instance.new("VehicleSeat")
	driverSeat.Name = "DriverSeat"
	driverSeat.Size = Vector3.new(m2s(0.56), m2s(0.18), m2s(0.56))
	driverSeat.CFrame = rootCF * CFrame.new(driverX, sillY + m2s(0.54), seatZ)
	driverSeat.Color = COLOR_CHARCOAL
	driverSeat.Material = Enum.Material.Fabric
	driverSeat.Anchored = true
	driverSeat.CanCollide = true
	driverSeat.MaxSpeed = 0
	driverSeat.Torque = 0
	driverSeat.TurnSpeed = 0
	driverSeat.HeadsUpDisplay = false
	driverSeat:SetAttribute("IsBusDriverSeat", true)
	driverSeat:SetAttribute("BusId", resolvedBusId)
	driverSeat.Parent = cabinFolder

	makePart("DriverSeatBase", Vector3.new(m2s(0.44), m2s(0.45), m2s(0.44)), CFrame.new(driverX, sillY + m2s(0.225), seatZ), rootCF, COLOR_CHARCOAL, Enum.Material.Metal, cabinFolder, false)

	-- Exterior Lights & Indicators
	local headlights: { Part }, headlightSpots: { SpotLight } = {}, {}
	local taillights: { Part }, brakeLights: { Part } = {}, {}
	local leftIndicators: { Part }, rightIndicators: { Part } = {}, {}

	local lampX, indX = halfW - m2s(0.38), halfW - m2s(0.16)
	local frontLampY, rearLampY = sillY + m2s(0.46), sillY + m2s(0.62)

	for _, side in ipairs({ { Name = "L", Sign = -1 }, { Name = "R", Sign = 1 } }) do
		local hl = makePart(`Headlight{side.Name}`, Vector3.new(m2s(0.32), m2s(0.16), 0.1), CFrame.new(side.Sign * lampX, frontLampY, -halfL - 0.02), rootCF, COLOR_LAMP_OFF, Enum.Material.SmoothPlastic, lightsFolder, false)
		local spot = Instance.new("SpotLight")
		spot.Face = Enum.NormalId.Front
		spot.Angle = 55
		spot.Range = 55
		spot.Brightness = 3.2
		spot.Color = Color3.fromRGB(255, 248, 226)
		spot.Enabled = false
		spot.Parent = hl
		table.insert(headlights, hl)
		table.insert(headlightSpots, spot)

		table.insert(taillights, makePart(`Taillight{side.Name}`, Vector3.new(m2s(0.24), m2s(0.14), 0.1), CFrame.new(side.Sign * lampX, rearLampY, halfL + 0.02), rootCF, COLOR_LAMP_OFF, Enum.Material.SmoothPlastic, lightsFolder, false))
		table.insert(brakeLights, makePart(`BrakeLight{side.Name}`, Vector3.new(m2s(0.24), m2s(0.16), 0.1), CFrame.new(side.Sign * lampX, rearLampY + m2s(0.20), halfL + 0.02), rootCF, COLOR_LAMP_OFF, Enum.Material.SmoothPlastic, lightsFolder, false))

		local indF = makePart(`IndicatorF{side.Name}`, Vector3.new(m2s(0.16), m2s(0.14), 0.12), CFrame.new(side.Sign * indX, frontLampY + m2s(0.18), -halfL - 0.02), rootCF, COLOR_LAMP_OFF, Enum.Material.SmoothPlastic, lightsFolder, false)
		local indR = makePart(`IndicatorR{side.Name}`, Vector3.new(m2s(0.16), m2s(0.16), 0.12), CFrame.new(side.Sign * indX, rearLampY + m2s(0.40), halfL + 0.02), rootCF, COLOR_LAMP_OFF, Enum.Material.SmoothPlastic, lightsFolder, false)
		local bucket = if side.Sign == -1 then leftIndicators else rightIndicators
		table.insert(bucket, indF)
		table.insert(bucket, indR)
	end

	-- Interior Cabin Lights (4 overhead strips)
	local interiorLights: { Part }, interiorPointLights: { PointLight } = {}, {}
	for i = 1, 4 do
		local zPos = -halfL + m2s(2.4) + (i - 1) * m2s(2.5)
		local strip = makePart(`InteriorLight_{i}`, Vector3.new(m2s(0.18), 0.08, m2s(1.4)), CFrame.new(0, H - roofThick - 0.05, zPos), rootCF, COLOR_LAMP_OFF, Enum.Material.SmoothPlastic, lightsFolder, false)
		local pl = Instance.new("PointLight")
		pl.Range = 22
		pl.Brightness = 1.6
		pl.Color = Color3.fromRGB(255, 246, 232)
		pl.Enabled = false
		pl.Parent = strip
		table.insert(interiorLights, strip)
		table.insert(interiorPointLights, pl)
	end

	-- 3D Clickable Dashboard Console
	local dashZ = seatZ - m2s(0.76)
	local dashY = sillY + m2s(0.84)
	local panelCF = CFrame.new(driverX + m2s(0.24), dashY, dashZ) * CFrame.Angles(math.rad(-26), 0, 0)

	makePart("DashMainBody", Vector3.new(m2s(1.38), m2s(0.56), m2s(0.54)), CFrame.new(driverX + m2s(0.24), sillY + m2s(0.52), dashZ - m2s(0.06)), rootCF, COLOR_DASH_DARK, Enum.Material.SmoothPlastic, dashFolder, true)
	makePart("DashSwitchDeck", Vector3.new(m2s(1.32), 0.08, m2s(0.46)), panelCF, rootCF, COLOR_CHARCOAL, Enum.Material.SmoothPlastic, dashFolder, false)

	local steerCol = makePart("SteeringColumn", Vector3.new(m2s(0.12), m2s(0.12), m2s(0.32)), CFrame.new(driverX, dashY - m2s(0.06), dashZ + m2s(0.18)) * CFrame.Angles(math.rad(-22), 0, 0), rootCF, COLOR_CHARCOAL, Enum.Material.Metal, dashFolder, false)
	local wheel = Instance.new("Part")
	wheel.Name = "SteeringWheel"
	wheel.Shape = Enum.PartType.Cylinder
	wheel.Size = Vector3.new(m2s(0.06), m2s(0.42), m2s(0.42))
	wheel.CFrame = steerCol.CFrame * CFrame.new(0, 0, m2s(0.18)) * CFrame.Angles(0, math.pi / 2, 0)
	wheel.Color = COLOR_DASH_DARK
	wheel.Material = Enum.Material.Rubber
	wheel.Anchored = true
	wheel.CanCollide = false
	wheel.Parent = dashFolder

	local tellTaleL = makePart("DashTellTaleL", Vector3.new(0.16, 0.06, 0.10), panelCF * CFrame.new(-m2s(0.42), 0.06, -m2s(0.14)), rootCF, COLOR_LAMP_OFF, Enum.Material.SmoothPlastic, dashFolder, false)
	local tellTaleR = makePart("DashTellTaleR", Vector3.new(0.16, 0.06, 0.10), panelCF * CFrame.new(-m2s(0.22), 0.06, -m2s(0.14)), rootCF, COLOR_LAMP_OFF, Enum.Material.SmoothPlastic, dashFolder, false)

	-- Physical 3D CockpitSwitch buttons + 1 2 3 D N R Gear Keypad
	local switches: { [string]: Part } = {}
	local btnSize, gearBtnSize = Vector3.new(0.32, 0.10, 0.24), Vector3.new(0.24, 0.10, 0.22)

	local topRow: { { Action: BusConfig.BusActionId, Label: string } } = {
		{ Action = "ToggleFrontDoor", Label = "DR 1" },
		{ Action = "ToggleMiddleDoor", Label = "DR 2" },
		{ Action = "ToggleHeadlights", Label = "LAMP" },
		{ Action = "ToggleInteriorLights", Label = "CAB" },
	}
	for i, def in ipairs(topRow) do
		switches[def.Action] = createSwitchButton(def.Action, def.Label, btnSize, panelCF * CFrame.new(m2s(-0.02) + (i - 1) * 0.40, 0.08, -0.34), rootCF, dashFolder)
	end

	local midRow: { { Action: BusConfig.BusActionId, Label: string } } = {
		{ Action = "ToggleHazards", Label = "HAZ" },
		{ Action = "ToggleParkingBrake", Label = "PARK" },
		{ Action = "ToggleKneel", Label = "KNL" },
	}
	for i, def in ipairs(midRow) do
		switches[def.Action] = createSwitchButton(def.Action, def.Label, btnSize, panelCF * CFrame.new(m2s(-0.02) + (i - 1) * 0.40, 0.08, 0.0), rootCF, dashFolder)
	end

	local gearRow: { { Action: BusConfig.BusActionId, Label: string } } = {
		{ Action = "Gear1", Label = "1" },
		{ Action = "Gear2", Label = "2" },
		{ Action = "Gear3", Label = "3" },
		{ Action = "GearD", Label = "D" },
		{ Action = "GearN", Label = "N" },
		{ Action = "GearR", Label = "R" },
	}
	for i, def in ipairs(gearRow) do
		switches[def.Action] = createSwitchButton(def.Action, def.Label, gearBtnSize, panelCF * CFrame.new(m2s(-0.04) + (i - 1) * 0.29, 0.08, 0.34), rootCF, dashFolder)
	end

	return {
		BusId = resolvedBusId,
		Model = model,
		Root = root,
		DriverSeat = driverSeat,
		FrontDoor = frontDoor,
		MiddleDoor = middleDoor,
		Headlights = headlights,
		HeadlightSpotLights = headlightSpots,
		Taillights = taillights,
		BrakeLights = brakeLights,
		LeftIndicators = leftIndicators,
		RightIndicators = rightIndicators,
		InteriorLights = interiorLights,
		InteriorPointLights = interiorPointLights,
		DashTellTaleL = tellTaleL,
		DashTellTaleR = tellTaleR,
		Switches = switches,
	}
end

return GrayboxBusBuilder
