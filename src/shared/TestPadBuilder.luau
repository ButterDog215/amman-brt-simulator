--!strict
--[[
	TestPadBuilder.luau
	Procedurally builds the Kent C Proving Ground centered near (0, 0, 0)
	when GameConfig.UseFlatTestPad is true:
	  - Wide flat asphalt driving yard + SpawnLocation near the station
	  - 1:1 mock Amman BRT station platform matched to Kent C low-floor sill height
	  - Drivable 6.5% incline and decline test overpass
	  - Painted 12m turning-radius test circle
	  - Rounded urban speedbump test lane
]]

local CollectionService = game:GetService("CollectionService")
local Workspace = game:GetService("Workspace")

local GameConfig = require(script.Parent.GameConfig)
local BusConfig = require(script.Parent.BusConfig)

local m2s = GameConfig.MetersToStuds

local PROVING_GROUND_NAME = "KentCProvingGround"

-- Amman BRT Proving Ground surface palette
local COLOR_ASPHALT = Color3.fromRGB(48, 50, 54)
local COLOR_BRT_RED_LANE = Color3.fromRGB(168, 42, 48)
local COLOR_LIMESTONE = Color3.fromRGB(228, 222, 210)
local COLOR_CONCRETE = Color3.fromRGB(145, 145, 142)
local COLOR_SAFETY_YELLOW = Color3.fromRGB(235, 190, 28)
local COLOR_PAINT_WHITE = Color3.fromRGB(236, 236, 232)
local COLOR_BRT_CRIMSON = Color3.fromRGB(196, 30, 58)
local COLOR_CHARCOAL = Color3.fromRGB(42, 46, 52)

local TestPadBuilder = {}

local function createPart(
	name: string,
	size: Vector3,
	cframe: CFrame,
	color: Color3,
	material: Enum.Material,
	parent: Instance,
	canCollide: boolean?
): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Size = size
	part.CFrame = cframe
	part.Color = color
	part.Material = material
	part.Anchored = true
	part.CanCollide = if canCollide ~= nil then canCollide else true
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	part.Parent = parent
	return part
end

local function buildDrivingYard(root: Folder, origin: Vector3)
	local yardFolder = Instance.new("Folder")
	yardFolder.Name = "DrivingYard"
	yardFolder.Parent = root

	local yardLengthX = m2s(320)
	local yardWidthZ = m2s(240)
	local slabThickness = m2s(1.2)

	-- Top surface sits flush at origin.Y (Y = 0)
	createPart(
		"AsphaltSlab",
		Vector3.new(yardLengthX, slabThickness, yardWidthZ),
		CFrame.new(origin + Vector3.new(0, -slabThickness / 2, 0)),
		COLOR_ASPHALT,
		Enum.Material.Asphalt,
		yardFolder,
		true
	)

	-- Low perimeter concrete curbs so test vehicles stay inside the yard
	local curbHeight = m2s(0.6)
	local curbThickness = m2s(0.8)
	local halfX = yardLengthX / 2
	local halfZ = yardWidthZ / 2

	createPart(
		"PerimeterNorth",
		Vector3.new(yardLengthX, curbHeight, curbThickness),
		CFrame.new(origin + Vector3.new(0, curbHeight / 2, -halfZ + curbThickness / 2)),
		COLOR_CONCRETE,
		Enum.Material.Concrete,
		yardFolder,
		true
	)
	createPart(
		"PerimeterSouth",
		Vector3.new(yardLengthX, curbHeight, curbThickness),
		CFrame.new(origin + Vector3.new(0, curbHeight / 2, halfZ - curbThickness / 2)),
		COLOR_CONCRETE,
		Enum.Material.Concrete,
		yardFolder,
		true
	)
	createPart(
		"PerimeterWest",
		Vector3.new(curbThickness, curbHeight, yardWidthZ),
		CFrame.new(origin + Vector3.new(-halfX + curbThickness / 2, curbHeight / 2, 0)),
		COLOR_CONCRETE,
		Enum.Material.Concrete,
		yardFolder,
		true
	)
	createPart(
		"PerimeterEast",
		Vector3.new(curbThickness, curbHeight, yardWidthZ),
		CFrame.new(origin + Vector3.new(halfX - curbThickness / 2, curbHeight / 2, 0)),
		COLOR_CONCRETE,
		Enum.Material.Concrete,
		yardFolder,
		true
	)
end

local function buildMockBrtStation(root: Folder, origin: Vector3)
	local stationFolder = Instance.new("Folder")
	stationFolder.Name = "MockBrtStation"
	stationFolder.Parent = root

	-- Platform height matched to Otokar Kent C low-floor sill height (0.32m)
	local curbHeight = BusConfig.Dimensions.LowFloorSillHeightStuds
	local platformLength = m2s(22.0)
	local platformWidth = m2s(4.6)
	local stationCenter = origin + Vector3.new(0, 0, m2s(10.0))

	-- Main limestone platform deck
	createPart(
		"PlatformDeck",
		Vector3.new(platformLength, curbHeight, platformWidth),
		CFrame.new(stationCenter + Vector3.new(0, curbHeight / 2, 0)),
		COLOR_LIMESTONE,
		Enum.Material.Concrete,
		stationFolder,
		true
	)

	-- Yellow tactile warning strip along the boarding curb edge (facing -Z bus lane)
	local tactileWidth = m2s(0.42)
	local tactileThickness = 0.04
	createPart(
		"TactileWarningStrip",
		Vector3.new(platformLength, tactileThickness, tactileWidth),
		CFrame.new(
			stationCenter
				+ Vector3.new(0, curbHeight + tactileThickness / 2, -platformWidth / 2 + tactileWidth / 2 + m2s(0.15))
		),
		COLOR_SAFETY_YELLOW,
		Enum.Material.SmoothPlastic,
		stationFolder,
		false
	)

	-- BRT crimson curb fascia trim
	createPart(
		"CurbFasciaTrim",
		Vector3.new(platformLength, m2s(0.08), 0.08),
		CFrame.new(stationCenter + Vector3.new(0, curbHeight - m2s(0.04), -platformWidth / 2 - 0.04)),
		COLOR_BRT_CRIMSON,
		Enum.Material.SmoothPlastic,
		stationFolder,
		false
	)

	-- Simple Amman BRT shelter canopy & steel columns
	local canopyHeight = m2s(3.4)
	local canopyLength = m2s(15.0)
	local canopyWidth = m2s(3.4)
	local columnSize = m2s(0.22)
	local columnOffsets = { -m2s(6.0), 0, m2s(6.0) }

	for index, xOffset in ipairs(columnOffsets) do
		createPart(
			`ShelterColumn_{index}`,
			Vector3.new(columnSize, canopyHeight, columnSize),
			CFrame.new(stationCenter + Vector3.new(xOffset, curbHeight + canopyHeight / 2, m2s(0.9))),
			COLOR_CHARCOAL,
			Enum.Material.Metal,
			stationFolder,
			true
		)
	end

	createPart(
		"ShelterCanopy",
		Vector3.new(canopyLength, m2s(0.18), canopyWidth),
		CFrame.new(stationCenter + Vector3.new(0, curbHeight + canopyHeight + m2s(0.09), m2s(0.2))),
		COLOR_LIMESTONE,
		Enum.Material.Metal,
		stationFolder,
		true
	)

	createPart(
		"ShelterCrimsonBand",
		Vector3.new(canopyLength + 0.04, m2s(0.22), m2s(0.12)),
		CFrame.new(stationCenter + Vector3.new(0, curbHeight + canopyHeight + m2s(0.09), m2s(0.2) - canopyWidth / 2)),
		COLOR_BRT_CRIMSON,
		Enum.Material.SmoothPlastic,
		stationFolder,
		false
	)

	-- Red dedicated BRT lane raised cleanly above asphalt to eliminate z-fighting/bleed
	local laneLength = m2s(95.0)
	local laneWidth = m2s(3.8)
	local laneCenterZ = stationCenter.Z - platformWidth / 2 - laneWidth / 2 - m2s(0.12)
	local laneThickness = 0.08
	local lineThickness = laneThickness + 0.015

	createPart(
		"RedBrtLane",
		Vector3.new(laneLength, laneThickness, laneWidth),
		CFrame.new(Vector3.new(origin.X, origin.Y + laneThickness / 2, laneCenterZ)),
		COLOR_BRT_RED_LANE,
		Enum.Material.Asphalt,
		stationFolder,
		false
	)

	-- White lane edge lines
	local lineWidth = m2s(0.16)
	createPart(
		"BrtLaneOuterLine",
		Vector3.new(laneLength, lineThickness, lineWidth),
		CFrame.new(Vector3.new(origin.X, origin.Y + lineThickness / 2, laneCenterZ - laneWidth / 2)),
		COLOR_PAINT_WHITE,
		Enum.Material.SmoothPlastic,
		stationFolder,
		false
	)

	-- 12m Kent C stopping bay front & rear alignment bars
	local busLength = BusConfig.Dimensions.LengthStuds
	for _, sign in ipairs({ -1, 1 }) do
		createPart(
			if sign == -1 then "StopBayRearMarker" else "StopBayFrontMarker",
			Vector3.new(m2s(0.25), lineThickness, laneWidth - m2s(0.3)),
			CFrame.new(Vector3.new(origin.X + sign * (busLength / 2), origin.Y + lineThickness / 2, laneCenterZ)),
			COLOR_SAFETY_YELLOW,
			Enum.Material.SmoothPlastic,
			stationFolder,
			false
		)
	end

	-- SpawnLocation on the station platform facing the BRT lane
	local spawnLocation = Instance.new("SpawnLocation")
	spawnLocation.Name = "ProvingGroundSpawn"
	spawnLocation.Size = Vector3.new(m2s(2.0), 0.2, m2s(2.0))
	spawnLocation.CFrame = CFrame.new(stationCenter + Vector3.new(-m2s(4.0), curbHeight + 0.1, 0))
	spawnLocation.Anchored = true
	spawnLocation.CanCollide = false
	spawnLocation.Transparency = 1
	spawnLocation.Duration = 0
	spawnLocation.Neutral = true
	spawnLocation.Parent = stationFolder
end

local function buildGradeOverpass(root: Folder, origin: Vector3)
	local overpassFolder = Instance.new("Folder")
	overpassFolder.Name = "GradeTestOverpass_6_5_Percent"
	overpassFolder.Parent = root

	-- Exact 6.5% grade: rise / run = 4.55m / 70.0m = 0.065
	local runMeters = 70.0
	local riseMeters = 4.55
	local topDeckLengthMeters = 26.0
	local roadWidthMeters = 8.4
	local slabThicknessMeters = 0.45

	local runStuds = m2s(runMeters)
	local riseStuds = m2s(riseMeters)
	local slopeLengthStuds = math.sqrt(runStuds * runStuds + riseStuds * riseStuds)
	local topDeckLengthStuds = m2s(topDeckLengthMeters)
	local roadWidthStuds = m2s(roadWidthMeters)
	local slabThicknessStuds = m2s(slabThicknessMeters)
	local zCenter = origin.Z - m2s(52.0)

	local halfDeck = topDeckLengthStuds / 2
	local xUpStart = origin.X - halfDeck - runStuds
	local xUpEnd = origin.X - halfDeck
	local xDownStart = origin.X + halfDeck
	local xDownEnd = origin.X + halfDeck + runStuds

	-- Uphill ramp (+6.5% along +X), mathematically flush with Y = 0 and Y = riseStuds
	local upDir = Vector3.new(runStuds, riseStuds, 0).Unit
	local upNormal = Vector3.new(-riseStuds, runStuds, 0).Unit
	local upTopCenter = Vector3.new((xUpStart + xUpEnd) / 2, origin.Y + riseStuds / 2, zCenter)
	local upCFrame = CFrame.fromMatrix(upTopCenter - upNormal * (slabThicknessStuds / 2), upDir, upNormal, Vector3.zAxis)

	createPart(
		"UphillRamp_6_5Pct",
		Vector3.new(slopeLengthStuds, slabThicknessStuds, roadWidthStuds),
		upCFrame,
		COLOR_ASPHALT,
		Enum.Material.Asphalt,
		overpassFolder,
		true
	)

	-- Flat top deck
	createPart(
		"TopDeck",
		Vector3.new(topDeckLengthStuds, slabThicknessStuds, roadWidthStuds),
		CFrame.new(Vector3.new(origin.X, origin.Y + riseStuds - slabThicknessStuds / 2, zCenter)),
		COLOR_ASPHALT,
		Enum.Material.Asphalt,
		overpassFolder,
		true
	)

	-- Downhill ramp (-6.5% along +X), mathematically flush with Y = riseStuds and Y = 0
	local downDir = Vector3.new(runStuds, -riseStuds, 0).Unit
	local downNormal = Vector3.new(riseStuds, runStuds, 0).Unit
	local downTopCenter = Vector3.new((xDownStart + xDownEnd) / 2, origin.Y + riseStuds / 2, zCenter)
	local downCFrame = CFrame.fromMatrix(downTopCenter - downNormal * (slabThicknessStuds / 2), downDir, downNormal, Vector3.zAxis)

	createPart(
		"DownhillRamp_6_5Pct",
		Vector3.new(slopeLengthStuds, slabThicknessStuds, roadWidthStuds),
		downCFrame,
		COLOR_ASPHALT,
		Enum.Material.Asphalt,
		overpassFolder,
		true
	)

	-- Concrete support piers under the flat top deck
	local pierHeight = riseStuds - slabThicknessStuds
	local pierSize = m2s(1.2)
	for _, xOffset in ipairs({ -halfDeck + m2s(1.5), halfDeck - m2s(1.5) }) do
		for _, zOffset in ipairs({ -roadWidthStuds / 2 + m2s(1.2), roadWidthStuds / 2 - m2s(1.2) }) do
			createPart(
				"OverpassPier",
				Vector3.new(pierSize, pierHeight, pierSize),
				CFrame.new(Vector3.new(origin.X + xOffset, origin.Y + pierHeight / 2, zCenter + zOffset)),
				COLOR_CONCRETE,
				Enum.Material.Concrete,
				overpassFolder,
				true
			)
		end
	end

	-- Low side guardrails along the flat top deck
	local railHeight = m2s(0.85)
	local railThickness = m2s(0.32)
	for _, zSign in ipairs({ -1, 1 }) do
		local railZ = zCenter + zSign * (roadWidthStuds / 2 - railThickness / 2)
		createPart(
			"TopDeckGuardrail",
			Vector3.new(topDeckLengthStuds, railHeight, railThickness),
			CFrame.new(Vector3.new(origin.X, origin.Y + riseStuds + railHeight / 2, railZ)),
			COLOR_CONCRETE,
			Enum.Material.Concrete,
			overpassFolder,
			true
		)
	end
end

local function buildTurningCircle(root: Folder, origin: Vector3)
	local circleFolder = Instance.new("Folder")
	circleFolder.Name = "TurningRadiusCircle_12m"
	circleFolder.Parent = root

	local center = origin + Vector3.new(-m2s(52.0), 0, m2s(52.0))
	-- True 12.0m radius (24.0m / ~85.7 studs diameter) so the 12m Kent C can test full-lock turns cleanly inside
	local outerRadius = BusConfig.Dimensions.TurningRadiusStuds
	local innerRadius = m2s(5.6)
	local paintThickness = 0.03
	local lineWidth = m2s(0.24)
	local segments = 48

	local function paintRing(prefix: string, radius: number, color: Color3)
		local chord = 2 * radius * math.sin(math.pi / segments) + lineWidth * 0.25
		for i = 1, segments do
			local angle = (i - 0.5) * (2 * math.pi / segments)
			local px = center.X + math.cos(angle) * radius
			local pz = center.Z + math.sin(angle) * radius
			local cf = CFrame.new(px, origin.Y + paintThickness / 2, pz) * CFrame.Angles(0, -angle, 0)
			createPart(
				`{prefix}_{i}`,
				Vector3.new(lineWidth, paintThickness, chord),
				cf,
				color,
				Enum.Material.SmoothPlastic,
				circleFolder,
				false
			)
		end
	end

	paintRing("Outer12mRing", outerRadius, COLOR_SAFETY_YELLOW)
	paintRing("InnerSweptRing", innerRadius, COLOR_PAINT_WHITE)

	-- Center crosshair
	local crossLen = m2s(2.4)
	createPart(
		"CenterCrossX",
		Vector3.new(crossLen, paintThickness, lineWidth),
		CFrame.new(center + Vector3.new(0, paintThickness / 2, 0)),
		COLOR_BRT_CRIMSON,
		Enum.Material.SmoothPlastic,
		circleFolder,
		false
	)
	createPart(
		"CenterCrossZ",
		Vector3.new(lineWidth, paintThickness, crossLen),
		CFrame.new(center + Vector3.new(0, paintThickness / 2, 0)),
		COLOR_BRT_CRIMSON,
		Enum.Material.SmoothPlastic,
		circleFolder,
		false
	)
end

local function buildSpeedbumpTestLane(root: Folder, origin: Vector3)
	local laneFolder = Instance.new("Folder")
	laneFolder.Name = "SpeedbumpTestLane"
	laneFolder.Parent = root

	-- 5 real rounded urban speedbumps spaced 25 studs apart (> 20.14-stud Kent C wheelbase)
	-- Cylindrical arch geometry: crown h = 0.40 studs (~11.2 cm), footprint w = 2.80 studs (~0.78 m)
	-- Radius R = ((w/2)^2 + h^2) / (2h) = (1.40^2 + 0.40^2) / 0.80 = 2.65 studs (D = 5.30 studs)
	local startX = origin.X + m2s(20.0)
	local laneZ = origin.Z + m2s(52.0)
	local bumpWidth = m2s(4.6)
	local bumpCount = 5
	local spacingStuds = 25.0
	local crownHeight = 0.40
	local halfFootprint = 1.40
	local cylRadius = (halfFootprint * halfFootprint + crownHeight * crownHeight) / (2 * crownHeight)
	local cylDiameter = cylRadius * 2
	local centerY = origin.Y + crownHeight - cylRadius

	-- Alternating yellow-and-black coaxial segments across the lane width (zero z-fighting, smooth curve)
	local segmentCount = 7
	local segWidth = bumpWidth / segmentCount

	for i = 1, bumpCount do
		local xPos = startX + (i - 1) * spacingStuds
		local bumpModel = Instance.new("Model")
		bumpModel.Name = `RoundedSpeedbump_{i}`
		bumpModel.Parent = laneFolder

		for seg = 1, segmentCount do
			local zOffset = -bumpWidth / 2 + (seg - 0.5) * segWidth
			local isYellow = (seg % 2 == 1)

			local part = Instance.new("Part")
			part.Name = `Segment_{seg}`
			part.Shape = Enum.PartType.Cylinder
			-- Cylinder length is along local X; rotate 90 deg around Y so it spans Z across the lane
			part.Size = Vector3.new(segWidth, cylDiameter, cylDiameter)
			part.CFrame = CFrame.new(xPos, centerY, laneZ + zOffset) * CFrame.Angles(0, math.pi / 2, 0)
			part.Color = if isYellow then COLOR_SAFETY_YELLOW else COLOR_CHARCOAL
			part.Material = if isYellow then Enum.Material.SmoothPlastic else Enum.Material.Asphalt
			part.Anchored = true
			part.CanCollide = true
			part.TopSurface = Enum.SurfaceType.Smooth
			part.BottomSurface = Enum.SurfaceType.Smooth
			part.Parent = bumpModel
		end
	end
end

local function buildAcousticTunnel(root: Folder, origin: Vector3)
	local tunnelFolder = Instance.new("Folder")
	tunnelFolder.Name = "AcousticTestTunnel_130m"
	tunnelFolder.Parent = root

	-- 130 m (~464 studs) long x 12 m (~43 studs) interior width x 5.5 m (~19.6 studs) interior clearance
	-- Positioned along open south straightaway (Z = +92 m, X = -65 m .. +65 m) with 95 m open approaches at both ends
	local len = m2s(130.0)
	local innerW = m2s(12.0)
	local innerH = m2s(5.5)
	local wallT = m2s(0.65)
	local roofT = m2s(0.75)
	local centerX = origin.X
	local centerZ = origin.Z + m2s(92.0)

	-- Concrete sidewalls
	for _, zSign in ipairs({ -1, 1 }) do
		local wallZ = centerZ + zSign * (innerW / 2 + wallT / 2)
		createPart(
			if zSign == -1 then "TunnelWallNorth" else "TunnelWallSouth",
			Vector3.new(len, innerH + roofT, wallT),
			CFrame.new(centerX, origin.Y + (innerH + roofT) / 2, wallZ),
			COLOR_CONCRETE,
			Enum.Material.Concrete,
			tunnelFolder,
			true
		)
		-- Narrow raised concrete side curbs inside the tunnel
		local curbW = m2s(0.55)
		local curbH = m2s(0.22)
		createPart(
			if zSign == -1 then "TunnelCurbNorth" else "TunnelCurbSouth",
			Vector3.new(len, curbH, curbW),
			CFrame.new(centerX, origin.Y + curbH / 2, centerZ + zSign * (innerW / 2 - curbW / 2)),
			COLOR_LIMESTONE,
			Enum.Material.Concrete,
			tunnelFolder,
			true
		)
	end

	-- Concrete roof slab
	createPart(
		"TunnelRoof",
		Vector3.new(len, roofT, innerW + wallT * 2),
		CFrame.new(centerX, origin.Y + innerH + roofT / 2, centerZ),
		COLOR_CONCRETE,
		Enum.Material.Concrete,
		tunnelFolder,
		true
	)

	-- Portal entrance & exit frames at X = -65 m and X = +65 m
	local portalDepth = m2s(1.1)
	local portalTopH = m2s(1.3)
	for _, xSign in ipairs({ -1, 1 }) do
		local px = centerX + xSign * (len / 2)
		local tag = if xSign == -1 then "West" else "East"
		createPart(
			`PortalHeader_{tag}`,
			Vector3.new(portalDepth, portalTopH, innerW + wallT * 2 + m2s(0.6)),
			CFrame.new(px, origin.Y + innerH + portalTopH / 2, centerZ),
			COLOR_LIMESTONE,
			Enum.Material.Concrete,
			tunnelFolder,
			true
		)
		createPart(
			`PortalCrimsonBand_{tag}`,
			Vector3.new(portalDepth + 0.08, m2s(0.24), innerW + wallT * 2 + m2s(0.64)),
			CFrame.new(px, origin.Y + innerH + m2s(0.18), centerZ),
			COLOR_BRT_CRIMSON,
			Enum.Material.SmoothPlastic,
			tunnelFolder,
			false
		)
	end

	-- Evenly spaced overhead warm-white LED ceiling light strips (10 fixtures along 130 m)
	local warmLed = Color3.fromRGB(255, 244, 218)
	local lightCount = 10
	for i = 1, lightCount do
		local lx = centerX - len / 2 + (i - 0.5) * (len / lightCount)
		local strip = createPart(
			`TunnelLedStrip_{i}`,
			Vector3.new(m2s(3.2), 0.14, m2s(0.36)),
			CFrame.new(lx, origin.Y + innerH - 0.07, centerZ),
			warmLed,
			Enum.Material.Neon,
			tunnelFolder,
			false
		)
		if i % 2 == 1 then
			local pl = Instance.new("PointLight")
			pl.Color = warmLed
			pl.Brightness = 1.15
			pl.Range = m2s(16.0)
			pl.Shadows = false
			pl.Parent = strip
		end
	end

	-- Invisible non-collidable AcousticZone spanning tunnel interior
	local zone = createPart(
		"TunnelAcousticZone",
		Vector3.new(len, innerH, innerW),
		CFrame.new(centerX, origin.Y + innerH / 2, centerZ),
		COLOR_CONCRETE,
		Enum.Material.SmoothPlastic,
		tunnelFolder,
		false
	)
	zone.Transparency = 1
	zone.CanQuery = true
	zone.CastShadow = false
	zone:SetAttribute("AcousticPreset", "Tunnel")
	CollectionService:AddTag(zone, "AcousticZone")
end

function TestPadBuilder.Build(): Folder?
	if not GameConfig.UseFlatTestPad then
		return nil
	end

	local existing = Workspace:FindFirstChild(PROVING_GROUND_NAME)
	if existing then
		existing:Destroy()
	end

	local root = Instance.new("Folder")
	root.Name = PROVING_GROUND_NAME
	root.Parent = Workspace

	local origin = GameConfig.World.ProvingGroundOrigin

	buildDrivingYard(root, origin)
	buildMockBrtStation(root, origin)
	buildGradeOverpass(root, origin)
	buildTurningCircle(root, origin)
	buildSpeedbumpTestLane(root, origin)
	buildAcousticTunnel(root, origin)

	return root
end

return TestPadBuilder
