--!strict
--[[
	GrayboxBusBuilder.luau
	Attaches the 1:1 Otokar Kent C graybox placeholder body, low-floor cabin,
	2-2-0 inward-gliding doors, left-hand-drive VehicleSeat, exterior/interior lights,
	reverse lamps, A-pillar mirror anchors, leveled steering wheel, and driver-facing
	3D "CockpitSwitch" dashboard onto an unanchored BusChassisBuilder chassis.
	All visual parts are Massless = true and welded to ChassisRoot / WheelVisual mounts
	so future Blender meshes swap straight in without altering physics.
]]

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local BusConfig = require(Shared:WaitForChild("BusConfig"))
local BusChassisBuilder = require(script.Parent:WaitForChild("BusChassisBuilder"))

local m2s = GameConfig.MetersToStuds

type ChassisHandle = BusChassisBuilder.ChassisHandle
type CornerId = BusChassisBuilder.CornerId

export type DoorLeafPair = {
	Left: Part,
	Right: Part,
	LeftWeld: Weld,
	RightWeld: Weld,
	LeftClosedC0: CFrame,
	RightClosedC0: CFrame,
	LeftOpenC0: CFrame,
	RightOpenC0: CFrame,
}

export type GrayboxBusHandle = {
	BusId: string,
	Model: Model,
	Root: Part,
	DriverSeat: VehicleSeat,
	DriverSeatPrompt: ProximityPrompt,
	FrontDoorExteriorPrompt: ProximityPrompt,
	SteeringWheelMotor: Motor6D,
	FrontDoor: DoorLeafPair,
	MiddleDoor: DoorLeafPair,
	Headlights: { Part },
	HeadlightSpotLights: { SpotLight },
	Taillights: { Part },
	BrakeLights: { Part },
	ReverseLights: { Part },
	LeftIndicators: { Part },
	RightIndicators: { Part },
	InteriorLights: { Part },
	InteriorPointLights: { PointLight },
	DashTellTaleL: Part,
	DashTellTaleR: Part,
	Switches: { [string]: Part },
}

-- Glare-free matte/smooth palette (no blinding Neon on structural white panels)
local COLOR_BODY_WHITE = Color3.fromRGB(224, 220, 212)
local COLOR_BRT_CRIMSON = Color3.fromRGB(196, 30, 58)
local COLOR_CHARCOAL = Color3.fromRGB(34, 38, 44)
local COLOR_DASH_DARK = Color3.fromRGB(24, 27, 32)
local COLOR_CABIN_FLOOR = Color3.fromRGB(58, 62, 68)
local COLOR_SEAT_FABRIC = Color3.fromRGB(48, 72, 92)
local COLOR_GLASS = Color3.fromRGB(132, 166, 188)
local COLOR_TIRE = Color3.fromRGB(26, 28, 30)
local COLOR_RIM = Color3.fromRGB(175, 180, 186)
local COLOR_RIM_HUB = Color3.fromRGB(44, 48, 54)
local COLOR_LAMP_OFF = Color3.fromRGB(64, 66, 70)
local COLOR_SWITCH_OFF = Color3.fromRGB(50, 55, 64)

local GrayboxBusBuilder = {}

local function makeFolder(name: string, parent: Instance): Folder
	local f = Instance.new("Folder")
	f.Name = name
	f.Parent = parent
	return f
end

local function weldTo(host: BasePart, part: BasePart)
	local w = Instance.new("WeldConstraint")
	w.Name = `Weld_{part.Name}`
	w.Part0 = host
	w.Part1 = part
	w.Parent = part
end

local function makeWeldedPart(
	name: string,
	size: Vector3,
	localCF: CFrame,
	groundCF: CFrame,
	weldHost: BasePart,
	color: Color3,
	material: Enum.Material,
	parent: Instance,
	canCollide: boolean?,
	transparency: number?,
	isOuterBodyPanel: boolean?
): Part
	local hideBody = (isOuterBodyPanel == true) and (not BusConfig.ShowGrayboxBody)
	local part = Instance.new("Part")
	part.Name = name
	part.Size = size
	part.CFrame = groundCF * localCF
	part.Color = color
	part.Material = material
	part.Anchored = false
	part.Massless = true
	part.CanCollide = if hideBody then false elseif canCollide ~= nil then canCollide else false
	part.Transparency = if hideBody then 1 else (transparency or 0)
	part.CollisionGroup = if canCollide == true then GameConfig.CollisionGroups.BusInterior else GameConfig.CollisionGroups.BusChassis
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	part.Parent = parent
	weldTo(weldHost, part)
	return part
end

local function addSwitchLabel(button: Part, labelText: string)
	local gui = Instance.new("SurfaceGui")
	gui.Name = "SwitchFace"
	gui.Face = Enum.NormalId.Top
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = 120
	gui.AlwaysOnTop = false
	gui.LightInfluence = 0.35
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
	groundCF: CFrame,
	weldHost: BasePart,
	parent: Instance
): Part
	-- Rotate switch part +90 deg around local Y (swapping X/Z dimensions) so Top SurfaceGui
	-- reads cleanly left-to-right from DriverPOV with native aspect ratio and identical footprint
	local orientedSize = Vector3.new(size.Z, size.Y, size.X)
	local orientedCF = localCF * CFrame.Angles(0, math.rad(90), 0)
	local btn = makeWeldedPart(
		`Switch_{actionId}`,
		orientedSize,
		orientedCF,
		groundCF,
		weldHost,
		COLOR_SWITCH_OFF,
		Enum.Material.SmoothPlastic,
		parent,
		false,
		0,
		false
	)
	btn:SetAttribute(BusConfig.Cockpit.ActionAttribute, actionId)
	btn:SetAttribute("SwitchLabel", shortLabel)
	CollectionService:AddTag(btn, BusConfig.Cockpit.SwitchTag)
	addSwitchLabel(btn, shortLabel)
	return btn
end

local function buildVisualWheels(chassis: ChassisHandle)
	local dims = BusConfig.Dimensions
	local wheelDia = dims.TireDiameterStuds
	local singleW = dims.TireWidthStuds
	local dualSpacing = dims.RearDualSpacingStuds
	local rearTotalW = dims.RearDualTireWidthStuds
	local wheelGroup = GameConfig.CollisionGroups.BusWheels

	local function makeTireCylinder(name: string, width: number, cf: CFrame, parent: BasePart)
		local tire = Instance.new("Part")
		tire.Name = name
		tire.Shape = Enum.PartType.Cylinder
		tire.Size = Vector3.new(width, wheelDia, wheelDia)
		tire.CFrame = cf
		tire.Color = COLOR_TIRE
		tire.Material = Enum.Material.Rubber
		tire.Anchored = false
		tire.Massless = true
		tire.CanCollide = false
		tire.CollisionGroup = wheelGroup
		tire.Parent = parent
		weldTo(parent, tire)
	end

	for _, corner in ipairs({ "FL", "FR", "RL", "RR" } :: { CornerId }) do
		local rig = chassis.Wheels[corner]
		local mount = rig.VisualMount
		local meshCF = mount.CFrame
		local rimW = if rig.IsFront then singleW else rearTotalW

		if rig.IsFront then
			makeTireCylinder(`TireMesh_{corner}`, singleW, meshCF, mount)
		else
			-- True dual-rear tires spaced by RearDualSpacingStuds (0.31m) around the 1.860m rear track centerline
			local halfGap = dualSpacing * 0.5
			makeTireCylinder(`TireMesh_{corner}_Inner`, singleW, meshCF * CFrame.new(-halfGap, 0, 0), mount)
			makeTireCylinder(`TireMesh_{corner}_Outer`, singleW, meshCF * CFrame.new(halfGap, 0, 0), mount)
		end

		local rim = Instance.new("Part")
		rim.Name = `RimMesh_{corner}`
		rim.Shape = Enum.PartType.Cylinder
		rim.Size = Vector3.new(rimW + 0.04, wheelDia * 0.58, wheelDia * 0.58)
		rim.CFrame = meshCF
		rim.Color = COLOR_RIM
		rim.Material = Enum.Material.Metal
		rim.Anchored = false
		rim.Massless = true
		rim.CanCollide = false
		rim.CollisionGroup = wheelGroup
		rim.Parent = mount
		weldTo(mount, rim)

		-- Visual spoke bar so wheel rotation & dynamic caster lean are immediately legible
		local spoke = Instance.new("Part")
		spoke.Name = `RimSpoke_{corner}`
		spoke.Size = Vector3.new(rimW + 0.07, wheelDia * 0.44, 0.16)
		spoke.CFrame = meshCF
		spoke.Color = COLOR_RIM_HUB
		spoke.Material = Enum.Material.Metal
		spoke.Anchored = false
		spoke.Massless = true
		spoke.CanCollide = false
		spoke.CollisionGroup = wheelGroup
		spoke.Parent = mount
		weldTo(mount, spoke)
	end
end

local function buildDoorPair(
	prefix: string,
	zCenter: number,
	doorWidth: number,
	sillY: number,
	doorHeight: number,
	halfW: number,
	groundCF: CFrame,
	chassisRoot: Part,
	parent: Instance
): DoorLeafPair
	local leafThick = m2s(0.08)
	local leafWidth = (doorWidth / 2) - 0.04
	local yCenter = sillY + doorHeight / 2
	local closedX = halfW - leafThick / 2

	-- Convert ground-relative local CFrames into ChassisRoot-relative C0 offsets for moving-bus Welds
	local rootOffsetY = sillY
	local leftClosedC0 = CFrame.new(closedX, yCenter - rootOffsetY, zCenter - doorWidth / 4)
	local rightClosedC0 = CFrame.new(closedX, yCenter - rootOffsetY, zCenter + doorWidth / 4)
	local glideIn = m2s(0.24)
	local slideOut = doorWidth * 0.44
	local leftOpenC0 = CFrame.new(closedX - glideIn, yCenter - rootOffsetY, zCenter - doorWidth / 4 - slideOut)
	local rightOpenC0 = CFrame.new(closedX - glideIn, yCenter - rootOffsetY, zCenter + doorWidth / 4 + slideOut)

	local leafSize = Vector3.new(leafThick, doorHeight, leafWidth)
	local hideBody = not BusConfig.ShowGrayboxBody

	local function makeDoorLeaf(name: string, c0: CFrame): (Part, Weld)
		local leaf = Instance.new("Part")
		leaf.Name = name
		leaf.Size = leafSize
		leaf.CFrame = chassisRoot.CFrame * c0
		leaf.Color = COLOR_GLASS
		leaf.Material = Enum.Material.Glass
		leaf.Anchored = false
		leaf.Massless = true
		leaf.CanCollide = false
		leaf.Transparency = if hideBody then 1 else 0.45
		leaf.CollisionGroup = GameConfig.CollisionGroups.BusInterior
		leaf.TopSurface = Enum.SurfaceType.Smooth
		leaf.BottomSurface = Enum.SurfaceType.Smooth
		leaf.Parent = parent

		local weld = Instance.new("Weld")
		weld.Name = `{name}_SlideWeld`
		weld.Part0 = chassisRoot
		weld.Part1 = leaf
		weld.C0 = c0
		weld.C1 = CFrame.identity
		weld.Parent = leaf

		return leaf, weld
	end

	local leftLeaf, leftWeld = makeDoorLeaf(`{prefix}LeafL`, leftClosedC0)
	local rightLeaf, rightWeld = makeDoorLeaf(`{prefix}LeafR`, rightClosedC0)

	return {
		Left = leftLeaf,
		Right = rightLeaf,
		LeftWeld = leftWeld,
		RightWeld = rightWeld,
		LeftClosedC0 = leftClosedC0,
		RightClosedC0 = rightClosedC0,
		LeftOpenC0 = leftOpenC0,
		RightOpenC0 = rightOpenC0,
	}
end

function GrayboxBusBuilder.AttachToChassis(chassis: ChassisHandle): GrayboxBusHandle
	local dims = BusConfig.Dimensions
	local anchors = BusConfig.Anchors
	local L, W = dims.LengthStuds, dims.WidthStuds
	local H = dims.RoofCrownHeightStuds
	local acPodH = dims.AcPodHeightStuds
	local halfL, halfW = L / 2, W / 2
	local skirtY = dims.GroundClearanceStuds
	local sillY = chassis.SillOffsetY
	local wallT = m2s(0.11)
	local groundCF = chassis.GroundCFrame
	local root = chassis.Root

	local exteriorFolder = chassis.ExteriorMount
	local cabinFolder = chassis.InteriorMount
	local dashFolder = chassis.CockpitMount
	local doorsFolder = chassis.DoorsMount
	local lightsFolder = makeFolder("Lights", exteriorFolder)

	-- Clean flat low-entry walkable deck: top at LowFloorSillHeight (0.34m), underside at GroundClearance (0.30m)
	local floorThick = math.max(sillY - skirtY, m2s(0.04))
	local roofThick = m2s(0.16)
	makeWeldedPart("LowFloorDeck", Vector3.new(W - wallT * 0.4, floorThick, L - wallT), CFrame.new(0, sillY - floorThick / 2, 0), groundCF, root, COLOR_CABIN_FLOOR, Enum.Material.SmoothPlastic, cabinFolder, true, 0, false)

	-- Outer body shell panels (Massless = true, CanCollide = false; roof crown 2.86m + AC pod to 3.09m)
	makeWeldedPart("RoofSlab", Vector3.new(W, roofThick, L), CFrame.new(0, H - roofThick / 2, 0), groundCF, root, COLOR_BODY_WHITE, Enum.Material.SmoothPlastic, exteriorFolder, false, 0, true)
	makeWeldedPart("RoofAcPod", Vector3.new(W - m2s(0.55), acPodH, m2s(3.60)), CFrame.new(0, H + acPodH / 2, -m2s(0.40)), groundCF, root, COLOR_BODY_WHITE, Enum.Material.SmoothPlastic, exteriorFolder, false, 0, true)
	makeWeldedPart("RoofCrimsonStripeL", Vector3.new(0.08, m2s(0.24), L), CFrame.new(-halfW - 0.02, H - m2s(0.22), 0), groundCF, root, COLOR_BRT_CRIMSON, Enum.Material.SmoothPlastic, exteriorFolder, false, 0, true)
	makeWeldedPart("RoofCrimsonStripeR", Vector3.new(0.08, m2s(0.24), L), CFrame.new(halfW + 0.02, H - m2s(0.22), 0), groundCF, root, COLOR_BRT_CRIMSON, Enum.Material.SmoothPlastic, exteriorFolder, false, 0, true)

	-- Left wall (-X, driver side) & Right wall (+X, curbside) with clean wheel-arch cutouts
	local lowerH, windowH = m2s(0.95), m2s(1.30)
	local headerH = math.max(H - skirtY - lowerH - windowH - roofThick, 0.35)
	local lowerTopY = skirtY + lowerH
	local lowerY = skirtY + lowerH / 2
	local windowY = lowerTopY + windowH / 2
	local headerY = lowerTopY + windowH + headerH / 2

	local frontAxleZ = -dims.FrontAxleFromCenterStuds
	local rearAxleZ = -dims.RearAxleFromCenterStuds
	local archHalfLen = dims.WheelRadiusStuds + m2s(0.14)
	local archTopY = math.min(dims.TireDiameterStuds + m2s(0.08), lowerTopY - m2s(0.08))
	local archHeaderH = math.max(lowerTopY - archTopY, m2s(0.08))
	local archHeaderY = archTopY + archHeaderH / 2
	local wheelArches = {
		{ Z1 = frontAxleZ - archHalfLen, Z2 = frontAxleZ + archHalfLen },
		{ Z1 = rearAxleZ - archHalfLen, Z2 = rearAxleZ + archHalfLen },
	}

	local function buildLowerWallSpan(prefix: string, zStart: number, zEnd: number, wallX: number, skirtX: number)
		local cursor = zStart
		local segIdx = 0
		for _, arch in ipairs(wheelArches) do
			if arch.Z2 <= zStart or arch.Z1 >= zEnd then
				continue
			end
			local cutStart = math.max(arch.Z1, zStart)
			local cutEnd = math.min(arch.Z2, zEnd)
			if cutStart - cursor > 0.05 then
				segIdx += 1
				local segLen = cutStart - cursor
				local segZ = (cursor + cutStart) * 0.5
				makeWeldedPart(`{prefix}_Lower_{segIdx}`, Vector3.new(wallT, lowerH, segLen), CFrame.new(wallX, lowerY, segZ), groundCF, root, COLOR_BODY_WHITE, Enum.Material.SmoothPlastic, exteriorFolder, false, 0, true)
				makeWeldedPart(`{prefix}_Skirt_{segIdx}`, Vector3.new(0.06, m2s(0.28), segLen), CFrame.new(skirtX, skirtY + m2s(0.16), segZ), groundCF, root, COLOR_BRT_CRIMSON, Enum.Material.SmoothPlastic, exteriorFolder, false, 0, true)
			end
			if cutEnd - cutStart > 0.05 then
				segIdx += 1
				local archLen = cutEnd - cutStart
				local archZ = (cutStart + cutEnd) * 0.5
				makeWeldedPart(`{prefix}_ArchHeader_{segIdx}`, Vector3.new(wallT, archHeaderH, archLen), CFrame.new(wallX, archHeaderY, archZ), groundCF, root, COLOR_BODY_WHITE, Enum.Material.SmoothPlastic, exteriorFolder, false, 0, true)
			end
			cursor = math.max(cursor, cutEnd)
		end
		if zEnd - cursor > 0.05 then
			segIdx += 1
			local segLen = zEnd - cursor
			local segZ = (cursor + zEnd) * 0.5
			makeWeldedPart(`{prefix}_Lower_{segIdx}`, Vector3.new(wallT, lowerH, segLen), CFrame.new(wallX, lowerY, segZ), groundCF, root, COLOR_BODY_WHITE, Enum.Material.SmoothPlastic, exteriorFolder, false, 0, true)
			makeWeldedPart(`{prefix}_Skirt_{segIdx}`, Vector3.new(0.06, m2s(0.28), segLen), CFrame.new(skirtX, skirtY + m2s(0.16), segZ), groundCF, root, COLOR_BRT_CRIMSON, Enum.Material.SmoothPlastic, exteriorFolder, false, 0, true)
		end
	end

	buildLowerWallSpan("LeftWall", -halfL, halfL, -halfW + wallT / 2, -halfW - 0.01)
	makeWeldedPart("LeftWindowGlass", Vector3.new(wallT * 0.6, windowH, L - m2s(0.6)), CFrame.new(-halfW + wallT / 2, windowY, 0), groundCF, root, COLOR_GLASS, Enum.Material.Glass, exteriorFolder, false, 0.72, true)
	makeWeldedPart("LeftUpperHeader", Vector3.new(wallT, headerH, L), CFrame.new(-halfW + wallT / 2, headerY, 0), groundCF, root, COLOR_BODY_WHITE, Enum.Material.SmoothPlastic, exteriorFolder, false, 0, true)

	-- Right wall (+X, curbside) segmented around locked 2-2-0 door openings (Front +4.35..+5.60m, Mid -0.48..+0.77m)
	local doorH = dims.DoorHeightStuds
	local frontDoorW, midDoorW = dims.FrontDoorWidthStuds, dims.MidDoorWidthStuds
	local frontDoorZ, midDoorZ = -dims.FrontDoorCenterFromCenterStuds, -dims.MidDoorCenterFromCenterStuds

	for _, seg in ipairs({
		{ Name = "RightFrontPillar", Z1 = -halfL, Z2 = frontDoorZ - frontDoorW / 2 },
		{ Name = "RightMidSection", Z1 = frontDoorZ + frontDoorW / 2, Z2 = midDoorZ - midDoorW / 2 },
		{ Name = "RightRearSection", Z1 = midDoorZ + midDoorW / 2, Z2 = halfL },
	}) do
		local segLen = seg.Z2 - seg.Z1
		local segZ = (seg.Z1 + seg.Z2) / 2
		buildLowerWallSpan(seg.Name, seg.Z1, seg.Z2, halfW - wallT / 2, halfW + 0.01)
		makeWeldedPart(`{seg.Name}_Glass`, Vector3.new(wallT * 0.6, windowH, segLen), CFrame.new(halfW - wallT / 2, windowY, segZ), groundCF, root, COLOR_GLASS, Enum.Material.Glass, exteriorFolder, false, 0.72, true)
	end

	local doorHeaderH = math.max(H - sillY - doorH - roofThick, 0.35)
	makeWeldedPart("RightUpperHeader", Vector3.new(wallT, doorHeaderH, L), CFrame.new(halfW - wallT / 2, sillY + doorH + doorHeaderH / 2, 0), groundCF, root, COLOR_BODY_WHITE, Enum.Material.SmoothPlastic, exteriorFolder, false, 0, true)

	-- Front wall (-Z) & Rear wall (+Z) starting at exact GroundClearance (0.30m)
	local frontMaskH, windshieldH = m2s(0.88), m2s(1.38)
	local destBoxH = math.max(H - skirtY - frontMaskH - windshieldH - roofThick, 0.4)
	makeWeldedPart("FrontLowerMask", Vector3.new(W, frontMaskH, wallT), CFrame.new(0, skirtY + frontMaskH / 2, -halfL + wallT / 2), groundCF, root, COLOR_BODY_WHITE, Enum.Material.SmoothPlastic, exteriorFolder, false, 0, true)
	makeWeldedPart("FrontBumper", Vector3.new(W + 0.08, m2s(0.32), m2s(0.18)), CFrame.new(0, skirtY + m2s(0.16), -halfL - m2s(0.04)), groundCF, root, COLOR_BRT_CRIMSON, Enum.Material.SmoothPlastic, exteriorFolder, false, 0, true)
	makeWeldedPart("FrontWindshield", Vector3.new(W - wallT * 2, windshieldH, wallT * 0.5), CFrame.new(0, skirtY + frontMaskH + windshieldH / 2, -halfL + wallT / 2), groundCF, root, COLOR_GLASS, Enum.Material.Glass, exteriorFolder, false, 0.80, true)
	makeWeldedPart("FrontDestHeader", Vector3.new(W, destBoxH, wallT), CFrame.new(0, skirtY + frontMaskH + windshieldH + destBoxH / 2, -halfL + wallT / 2), groundCF, root, COLOR_CHARCOAL, Enum.Material.SmoothPlastic, exteriorFolder, false, 0, true)

	local rearLowerH = m2s(1.50)
	local rearHeaderH = m2s(0.20)
	local rearGlassH = math.max(H - skirtY - rearLowerH - roofThick - rearHeaderH, 0.7)
	makeWeldedPart("RearEnginePanel", Vector3.new(W, rearLowerH, wallT), CFrame.new(0, skirtY + rearLowerH / 2, halfL - wallT / 2), groundCF, root, COLOR_BODY_WHITE, Enum.Material.SmoothPlastic, exteriorFolder, false, 0, true)
	makeWeldedPart("RearWindowGlass", Vector3.new(W - wallT * 2, rearGlassH, wallT * 0.5), CFrame.new(0, skirtY + rearLowerH + rearGlassH / 2, halfL - wallT / 2), groundCF, root, COLOR_GLASS, Enum.Material.Glass, exteriorFolder, false, 0.68, true)
	makeWeldedPart("RearUpperHeader", Vector3.new(W, rearHeaderH, wallT), CFrame.new(0, skirtY + rearLowerH + rearGlassH + rearHeaderH / 2, halfL - wallT / 2), groundCF, root, COLOR_BODY_WHITE, Enum.Material.SmoothPlastic, exteriorFolder, false, 0, true)

	-- Visual placeholder tires & rims welded onto WheelVisualFL/FR/RL/RR
	buildVisualWheels(chassis)

	-- Movable inward-gliding doors (Weld C0 tweened relative to ChassisRoot)
	local frontDoor = buildDoorPair("FrontDoor", frontDoorZ, frontDoorW, sillY, doorH, halfW, groundCF, root, doorsFolder)
	local middleDoor = buildDoorPair("MiddleDoor", midDoorZ, midDoorW, sillY, doorH, halfW, groundCF, root, doorsFolder)

	-- Exterior front-door button beside the front doorway so players can open/close from outside
	local extDoorBtn = makeWeldedPart(
		"FrontDoorExteriorButton",
		Vector3.new(0.08, m2s(0.18), m2s(0.14)),
		CFrame.new(halfW + 0.03, sillY + m2s(1.05), frontDoorZ - frontDoorW / 2 - m2s(0.22)),
		groundCF,
		root,
		COLOR_BRT_CRIMSON,
		Enum.Material.SmoothPlastic,
		doorsFolder,
		false,
		0,
		false
	)
	local frontDoorExteriorPrompt = Instance.new("ProximityPrompt")
	frontDoorExteriorPrompt.Name = "FrontDoorExteriorPrompt"
	frontDoorExteriorPrompt.ActionText = "Close Front Door"
	frontDoorExteriorPrompt.ObjectText = "Front Door"
	frontDoorExteriorPrompt.HoldDuration = 0
	frontDoorExteriorPrompt.MaxActivationDistance = 6.5
	frontDoorExteriorPrompt.RequiresLineOfSight = false
	frontDoorExteriorPrompt.KeyboardKeyCode = Enum.KeyCode.F
	frontDoorExteriorPrompt.Parent = extDoorBtn

	-- A-pillar mirror anchors + housings
	local leftMirrorOffset = BusConfig.Mirrors.LeftAnchorOffset
	local rightMirrorOffset = BusConfig.Mirrors.RightAnchorOffset
	local leftMirrorAnchor = Instance.new("Attachment")
	leftMirrorAnchor.Name = "LeftMirrorAnchor"
	leftMirrorAnchor.Position = leftMirrorOffset - Vector3.new(0, sillY, 0)
	leftMirrorAnchor.Parent = root

	local rightMirrorAnchor = Instance.new("Attachment")
	rightMirrorAnchor.Name = "RightMirrorAnchor"
	rightMirrorAnchor.Position = rightMirrorOffset - Vector3.new(0, sillY, 0)
	rightMirrorAnchor.Parent = root

	local mirrorSize = Vector3.new(m2s(0.16), m2s(0.40), m2s(0.14))
	makeWeldedPart("LeftMirrorHousing", mirrorSize, CFrame.new(leftMirrorOffset), groundCF, root, COLOR_CHARCOAL, Enum.Material.SmoothPlastic, exteriorFolder, false, 0, true)
	makeWeldedPart("RightMirrorHousing", mirrorSize, CFrame.new(rightMirrorOffset), groundCF, root, COLOR_CHARCOAL, Enum.Material.SmoothPlastic, exteriorFolder, false, 0, true)

	-- Cabin interior placeholders + Driver VehicleSeat driven by active vehicle preset
	local seatPos = anchors.DriverSeatOffset
	local driverX = seatPos.X
	local seatZ = seatPos.Z
	makeWeldedPart("DriverPartition", Vector3.new(m2s(0.95), m2s(1.75), m2s(0.08)), CFrame.new(driverX + m2s(0.04), sillY + m2s(0.88), seatZ + m2s(0.68)), groundCF, root, COLOR_CHARCOAL, Enum.Material.SmoothPlastic, cabinFolder, false, 0, true)
	for i = 0, 4 do
		makeWeldedPart(`LeftSeatBlock_{i + 1}`, Vector3.new(m2s(0.82), m2s(0.46), m2s(0.55)), CFrame.new(-halfW + m2s(0.54), sillY + m2s(0.23), -m2s(2.4) + i * m2s(1.65)), groundCF, root, COLOR_SEAT_FABRIC, Enum.Material.Fabric, cabinFolder, false, 0, true)
	end

	local driverSeat = Instance.new("VehicleSeat")
	driverSeat.Name = "DriverSeat"
	driverSeat.Size = Vector3.new(m2s(0.56), m2s(0.18), m2s(0.56))
	driverSeat.CFrame = groundCF * CFrame.new(seatPos)
	driverSeat.Color = COLOR_CHARCOAL
	driverSeat.Material = Enum.Material.Fabric
	driverSeat.Anchored = false
	driverSeat.Massless = true
	driverSeat.CanCollide = true
	driverSeat.CollisionGroup = GameConfig.CollisionGroups.BusInterior
	driverSeat.MaxSpeed = 0
	driverSeat.Torque = 0
	driverSeat.TurnSpeed = 0
	driverSeat.HeadsUpDisplay = false
	driverSeat:SetAttribute("IsBusDriverSeat", true)
	driverSeat:SetAttribute("BusId", chassis.BusId)
	driverSeat.Parent = cabinFolder
	weldTo(root, driverSeat)

	local driverSeatPrompt = Instance.new("ProximityPrompt")
	driverSeatPrompt.Name = "DriverSeatPrompt"
	driverSeatPrompt.ActionText = "Sit in Driver Seat"
	driverSeatPrompt.ObjectText = BusConfig.ActiveVehicle.DisplayName
	driverSeatPrompt.HoldDuration = 0
	driverSeatPrompt.MaxActivationDistance = 9
	driverSeatPrompt.RequiresLineOfSight = false
	driverSeatPrompt.KeyboardKeyCode = Enum.KeyCode.E
	driverSeatPrompt.Parent = driverSeat

	makeWeldedPart("DriverSeatBase", Vector3.new(m2s(0.44), m2s(0.45), m2s(0.44)), CFrame.new(anchors.DriverSeatBaseOffset), groundCF, root, COLOR_CHARCOAL, Enum.Material.Metal, cabinFolder, false, 0, false)

	-- Exterior Lights, Reverse Lamps & 4-Corner Indicators driven by active vehicle preset
	local headlights: { Part }, headlightSpots: { SpotLight } = {}, {}
	local taillights: { Part }, brakeLights: { Part }, reverseLights: { Part } = {}, {}, {}
	local leftIndicators: { Part }, rightIndicators: { Part } = {}, {}

	local lampX, indX = anchors.HeadlightXStuds, anchors.IndicatorXStuds
	local frontLampY, rearLampY = anchors.FrontLampYStuds, anchors.RearLampYStuds

	for _, side in ipairs({ { Name = "L", Sign = -1 }, { Name = "R", Sign = 1 } }) do
		local hl = makeWeldedPart(`Headlight{side.Name}`, Vector3.new(m2s(0.32), m2s(0.16), 0.1), CFrame.new(side.Sign * lampX, frontLampY, -halfL - 0.02), groundCF, root, COLOR_LAMP_OFF, Enum.Material.SmoothPlastic, lightsFolder, false, 0, false)
		local spot = Instance.new("SpotLight")
		spot.Face = Enum.NormalId.Front
		spot.Angle = 55
		spot.Range = 55
		spot.Brightness = 2.8
		spot.Color = Color3.fromRGB(255, 246, 224)
		spot.Enabled = false
		spot.Parent = hl
		table.insert(headlights, hl)
		table.insert(headlightSpots, spot)

		table.insert(taillights, makeWeldedPart(`Taillight{side.Name}`, Vector3.new(m2s(0.24), m2s(0.14), 0.1), CFrame.new(side.Sign * lampX, rearLampY, halfL + 0.02), groundCF, root, COLOR_LAMP_OFF, Enum.Material.SmoothPlastic, lightsFolder, false, 0, false))
		table.insert(brakeLights, makeWeldedPart(`BrakeLight{side.Name}`, Vector3.new(m2s(0.24), m2s(0.16), 0.1), CFrame.new(side.Sign * lampX, rearLampY + m2s(0.20), halfL + 0.02), groundCF, root, COLOR_LAMP_OFF, Enum.Material.SmoothPlastic, lightsFolder, false, 0, false))
		table.insert(reverseLights, makeWeldedPart(`ReverseLight{side.Name}`, Vector3.new(m2s(0.18), m2s(0.13), 0.1), CFrame.new(side.Sign * (lampX - m2s(0.28)), rearLampY, halfL + 0.02), groundCF, root, COLOR_LAMP_OFF, Enum.Material.SmoothPlastic, lightsFolder, false, 0, false))

		local indF = makeWeldedPart(`IndicatorF{side.Name}`, Vector3.new(m2s(0.16), m2s(0.14), 0.12), CFrame.new(side.Sign * indX, frontLampY + m2s(0.18), -halfL - 0.02), groundCF, root, COLOR_LAMP_OFF, Enum.Material.SmoothPlastic, lightsFolder, false, 0, false)
		local indR = makeWeldedPart(`IndicatorR{side.Name}`, Vector3.new(m2s(0.16), m2s(0.16), 0.12), CFrame.new(side.Sign * indX, rearLampY + m2s(0.40), halfL + 0.02), groundCF, root, COLOR_LAMP_OFF, Enum.Material.SmoothPlastic, lightsFolder, false, 0, false)
		local bucket = if side.Sign == -1 then leftIndicators else rightIndicators
		table.insert(bucket, indF)
		table.insert(bucket, indR)
	end

	-- Interior Cabin Lights (glare-free warm overhead illumination, toned down to realistic levels)
	local interiorLights: { Part }, interiorPointLights: { PointLight } = {}, {}
	for i = 1, 4 do
		local zPos = -halfL + m2s(2.4) + (i - 1) * m2s(2.5)
		local strip = makeWeldedPart(`InteriorLight_{i}`, Vector3.new(m2s(0.18), 0.08, m2s(1.4)), CFrame.new(0, H - roofThick - 0.05, zPos), groundCF, root, COLOR_LAMP_OFF, Enum.Material.SmoothPlastic, lightsFolder, false, 0, true)
		local pl = Instance.new("PointLight")
		pl.Range = 16
		pl.Brightness = 0.55
		pl.Color = Color3.fromRGB(255, 240, 214)
		pl.Enabled = false
		pl.Parent = strip
		table.insert(interiorLights, strip)
		table.insert(interiorPointLights, pl)
	end

	-- 3D Clickable Dashboard Console driven by active vehicle preset (tilted +34 deg toward driver)
	local panelCF = CFrame.new(anchors.DashCenterOffset) * CFrame.Angles(math.rad(34), 0, 0)

	makeWeldedPart("DashMainBody", Vector3.new(m2s(1.38), m2s(0.50), m2s(0.52)), CFrame.new(anchors.DashBodyOffset), groundCF, root, COLOR_DASH_DARK, Enum.Material.SmoothPlastic, dashFolder, false, 0, false)
	makeWeldedPart("DashSwitchDeck", Vector3.new(m2s(1.32), 0.08, m2s(0.46)), panelCF, groundCF, root, COLOR_CHARCOAL, Enum.Material.SmoothPlastic, dashFolder, false, 0, false)

	-- Lowered & leveled city-bus steering column & rotating 3D steering wheel (clear of DriverPOV windshield)
	local steerCol = makeWeldedPart(
		"SteeringColumn",
		Vector3.new(m2s(0.10), m2s(0.28), m2s(0.10)),
		CFrame.new(anchors.SteeringColumnOffset) * CFrame.Angles(math.rad(22), 0, 0),
		groundCF,
		root,
		COLOR_CHARCOAL,
		Enum.Material.Metal,
		dashFolder,
		false,
		0,
		false
	)

	local wheel = Instance.new("Part")
	wheel.Name = "SteeringWheel"
	wheel.Shape = Enum.PartType.Cylinder
	wheel.Size = Vector3.new(m2s(0.055), m2s(0.42), m2s(0.42))
	wheel.Color = COLOR_DASH_DARK
	wheel.Material = Enum.Material.Rubber
	wheel.Anchored = false
	wheel.Massless = true
	wheel.CanCollide = false
	wheel.CollisionGroup = GameConfig.CollisionGroups.BusChassis
	wheel.Parent = dashFolder

	-- Motor6D aligns cylinder axis (local X) with column up (+Y) so Transform = CFrame.Angles(angle, 0, 0) spins wheel cleanly
	local wheelMotor = Instance.new("Motor6D")
	wheelMotor.Name = "SteeringWheelMotor"
	wheelMotor.Part0 = steerCol
	wheelMotor.Part1 = wheel
	wheelMotor.C0 = CFrame.new(0, m2s(0.16), 0) * CFrame.Angles(0, 0, math.pi / 2)
	wheelMotor.C1 = CFrame.identity
	wheelMotor.Parent = wheel

	-- Steering wheel spoke bar so rotation is visibly legible in DriverPOV
	local wheelSpoke = Instance.new("Part")
	wheelSpoke.Name = "SteeringWheelSpoke"
	wheelSpoke.Size = Vector3.new(m2s(0.065), m2s(0.045), m2s(0.36))
	wheelSpoke.CFrame = steerCol.CFrame * wheelMotor.C0
	wheelSpoke.Color = COLOR_CHARCOAL
	wheelSpoke.Material = Enum.Material.SmoothPlastic
	wheelSpoke.Anchored = false
	wheelSpoke.Massless = true
	wheelSpoke.CanCollide = false
	wheelSpoke.CollisionGroup = GameConfig.CollisionGroups.BusChassis
	wheelSpoke.Parent = dashFolder
	weldTo(wheel, wheelSpoke)

	local tellTaleL = makeWeldedPart("DashTellTaleL", Vector3.new(0.16, 0.06, 0.10), panelCF * CFrame.new(-m2s(0.42), 0.06, -m2s(0.14)), groundCF, root, COLOR_LAMP_OFF, Enum.Material.SmoothPlastic, dashFolder, false, 0, false)
	local tellTaleR = makeWeldedPart("DashTellTaleR", Vector3.new(0.16, 0.06, 0.10), panelCF * CFrame.new(-m2s(0.22), 0.06, -m2s(0.14)), groundCF, root, COLOR_LAMP_OFF, Enum.Material.SmoothPlastic, dashFolder, false, 0, false)

	-- Physical 3D CockpitSwitch buttons + 1 2 3 D N R Gear Keypad (facing driver seat)
	local switches: { [string]: Part } = {}
	local btnSize, gearBtnSize = Vector3.new(0.32, 0.10, 0.24), Vector3.new(0.24, 0.10, 0.22)

	local topRow: { { Action: BusConfig.BusActionId, Label: string } } = {
		{ Action = "ToggleFrontDoor", Label = "DR 1" },
		{ Action = "ToggleMiddleDoor", Label = "DR 2" },
		{ Action = "ToggleHeadlights", Label = "LAMP" },
		{ Action = "ToggleInteriorLights", Label = "CAB" },
	}
	for i, def in ipairs(topRow) do
		switches[def.Action] = createSwitchButton(def.Action, def.Label, btnSize, panelCF * CFrame.new(m2s(-0.02) + (i - 1) * 0.40, 0.08, -0.34), groundCF, root, dashFolder)
	end

	local midRow: { { Action: BusConfig.BusActionId, Label: string } } = {
		{ Action = "ToggleHazards", Label = "HAZ" },
		{ Action = "ToggleParkingBrake", Label = "PARK" },
		{ Action = "ToggleKneel", Label = "KNEEL" },
	}
	for i, def in ipairs(midRow) do
		switches[def.Action] = createSwitchButton(def.Action, def.Label, btnSize, panelCF * CFrame.new(m2s(-0.02) + (i - 1) * 0.40, 0.08, 0.0), groundCF, root, dashFolder)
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
		switches[def.Action] = createSwitchButton(def.Action, def.Label, gearBtnSize, panelCF * CFrame.new(m2s(-0.04) + (i - 1) * 0.29, 0.08, 0.34), groundCF, root, dashFolder)
	end

	return {
		BusId = chassis.BusId,
		Model = chassis.Model,
		Root = root,
		DriverSeat = driverSeat,
		DriverSeatPrompt = driverSeatPrompt,
		FrontDoorExteriorPrompt = frontDoorExteriorPrompt,
		SteeringWheelMotor = wheelMotor,
		FrontDoor = frontDoor,
		MiddleDoor = middleDoor,
		Headlights = headlights,
		HeadlightSpotLights = headlightSpots,
		Taillights = taillights,
		BrakeLights = brakeLights,
		ReverseLights = reverseLights,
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
