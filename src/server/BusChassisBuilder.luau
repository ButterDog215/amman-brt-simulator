--!strict
--[[
	BusChassisBuilder.luau
	Builds the Single-Body Raycast Air-Ride 1:1 Otokar Kent C physics chassis:
	  - ONE solid rigid ChassisRoot assembly with clean low-friction UnderbodyCollider
	    positioned well above the axle plane with beveled front/rear overhang clearance
	    (zero scraping entering or cresting the 6.5% overpass)
	  - Weighted Kent C ballast distribution (~40% front / ~60% rear, low CoM below floor)
	  - 4 exact wheel hub Attachments (WheelHubFL, WheelHubFR, WheelHubRL, WheelHubRR)
	    at Kent C coordinates (20.14-stud wheelbase, 7.50-stud track width), each with a
	    World-space VectorForce (ApplyAtCenterOfMass = false)
	  - Clean named mount folders/parts (ExteriorMount, InteriorMount, CockpitMount,
	    DoorsMount, WheelVisualFL/FR/RL/RR via Motor6D) for massless welded visuals
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local BusConfig = require(Shared:WaitForChild("BusConfig"))

local m2s = GameConfig.MetersToStuds

export type CornerId = "FL" | "FR" | "RL" | "RR"

export type WheelCornerRig = {
	Corner: CornerId,
	IsFront: boolean,
	IsRight: boolean,
	LocalX: number,
	LocalZ: number,
	HubAttachment: Attachment,
	ForceActuator: VectorForce,
	VisualMount: Part,
	VisualMotor: Motor6D,
}

export type ChassisHandle = {
	BusId: string,
	Model: Model,
	Root: Part,
	GroundCFrame: CFrame,
	SillOffsetY: number,
	ExteriorMount: Folder,
	InteriorMount: Folder,
	CockpitMount: Folder,
	DoorsMount: Folder,
	Wheels: { [CornerId]: WheelCornerRig },
}

local BUS_MODEL_NAME = BusConfig.ActiveVehicle.ModelName
local DEFAULT_BUS_ID = BusConfig.ActiveVehicle.DefaultBusId

local BusChassisBuilder = {}

local function makeFolder(name: string, parent: Instance): Folder
	local f = Instance.new("Folder")
	f.Name = name
	f.Parent = parent
	return f
end

local function makeAttachment(name: string, parent: BasePart, pos: Vector3): Attachment
	local att = Instance.new("Attachment")
	att.Name = name
	att.Position = pos
	att.Parent = parent
	return att
end

local function weldParts(part0: BasePart, part1: BasePart, name: string?): WeldConstraint
	local weld = Instance.new("WeldConstraint")
	weld.Name = name or `Weld_{part1.Name}`
	weld.Part0 = part0
	weld.Part1 = part1
	weld.Parent = part1
	return weld
end

local function makePhysicsBox(
	name: string,
	size: Vector3,
	cframe: CFrame,
	parent: Instance,
	density: number,
	canCollide: boolean,
	massless: boolean,
	friction: number,
	collisionGroup: string
): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Size = size
	part.CFrame = cframe
	part.Transparency = 1
	part.Anchored = false
	part.Massless = massless
	part.CanCollide = canCollide
	part.CastShadow = false
	part.CollisionGroup = collisionGroup
	part.CustomPhysicalProperties = PhysicalProperties.new(density, friction, 0.0, 1.0, 1.0)
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	part.Parent = parent
	return part
end

local function makeBevelWedge(
	name: string,
	size: Vector3,
	cframe: CFrame,
	parent: Instance,
	friction: number,
	collisionGroup: string
): WedgePart
	local wedge = Instance.new("WedgePart")
	wedge.Name = name
	wedge.Size = size
	wedge.CFrame = cframe
	wedge.Transparency = 1
	wedge.Anchored = false
	wedge.Massless = true
	wedge.CanCollide = true
	wedge.CastShadow = false
	wedge.CollisionGroup = collisionGroup
	wedge.CustomPhysicalProperties = PhysicalProperties.new(0.1, friction, 0.0, 1.0, 1.0)
	wedge.TopSurface = Enum.SurfaceType.Smooth
	wedge.BottomSurface = Enum.SurfaceType.Smooth
	wedge.Parent = parent
	return wedge
end

local function buildWheelCorner(
	corner: CornerId,
	isFront: boolean,
	isRight: boolean,
	localX: number,
	localZ: number,
	groundCF: CFrame,
	chassisRoot: Part,
	sillY: number,
	model: Model
): WheelCornerRig
	local dims = BusConfig.Dimensions
	local suspCfg = BusConfig.Suspension
	local wheelGroup = GameConfig.CollisionGroups.BusWheels

	local wheelR = dims.WheelRadiusStuds
	local wheelCenterLocalY = wheelR - sillY

	-- Exact wheel hub Attachment on ChassisRoot for raycast & World-space VectorForce
	local hubAtt = makeAttachment(
		`WheelHub{corner}`,
		chassisRoot,
		Vector3.new(localX, suspCfg.HubForceOffsetYStuds, localZ)
	)

	local vectorForce = Instance.new("VectorForce")
	vectorForce.Name = `WheelForce_{corner}`
	vectorForce.Attachment0 = hubAtt
	vectorForce.RelativeTo = Enum.ActuatorRelativeTo.World
	vectorForce.ApplyAtCenterOfMass = false
	vectorForce.Force = Vector3.zero
	vectorForce.Enabled = true
	vectorForce.Parent = hubAtt

	-- Massless visual wheel mount attached directly to ChassisRoot via Motor6D
	local visualMount = Instance.new("Part")
	visualMount.Name = `WheelVisual{corner}`
	visualMount.Size = Vector3.new(0.4, 0.4, 0.4)
	visualMount.CFrame = groundCF * CFrame.new(localX, wheelR, localZ)
	visualMount.Transparency = 1
	visualMount.Anchored = false
	visualMount.CanCollide = false
	visualMount.Massless = true
	visualMount.CastShadow = false
	visualMount.CollisionGroup = wheelGroup
	visualMount.Parent = model

	local visualMotor = Instance.new("Motor6D")
	visualMotor.Name = `WheelVisualMotor_{corner}`
	visualMotor.Part0 = chassisRoot
	visualMotor.Part1 = visualMount
	visualMotor.C0 = CFrame.new(localX, wheelCenterLocalY, localZ)
	visualMotor.C1 = CFrame.identity
	visualMotor.Parent = visualMount

	return {
		Corner = corner,
		IsFront = isFront,
		IsRight = isRight,
		LocalX = localX,
		LocalZ = localZ,
		HubAttachment = hubAtt,
		ForceActuator = vectorForce,
		VisualMount = visualMount,
		VisualMotor = visualMotor,
	}
end

function BusChassisBuilder.Build(busId: string?): ChassisHandle
	local resolvedBusId = busId or DEFAULT_BUS_ID

	local existingOld = Workspace:FindFirstChild("OtokarKentC_Graybox")
	if existingOld then
		existingOld:Destroy()
	end
	local existingLegacy = Workspace:FindFirstChild("OtokarKentC_Bus")
	if existingLegacy then
		existingLegacy:Destroy()
	end
	local existing = Workspace:FindFirstChild(BUS_MODEL_NAME)
	if existing then
		existing:Destroy()
	end

	local dims = BusConfig.Dimensions
	local anchors = BusConfig.Anchors
	local chassisCfg = BusConfig.Chassis
	local L, W, H = dims.LengthStuds, dims.WidthStuds, dims.RoofCrownHeightStuds
	local halfL, halfW = L / 2, W / 2
	local sillY = dims.LowFloorSillHeightStuds
	local chassisColliderGroup = GameConfig.CollisionGroups.BusChassisCollider

	-- Park cleanly at exact Y = 0 ground contact in the red BRT lane beside the mock station curb
	local origin = GameConfig.World.ProvingGroundOrigin
	local curbZ = m2s(10.0 - 2.3)
	local groundPos = origin + Vector3.new(0, 0, curbZ - halfW - m2s(0.18))
	-- Face +X so local +X (curbside doors) faces +Z (the station platform)
	local groundCF = CFrame.lookAt(groundPos, groundPos + Vector3.xAxis)

	local model = Instance.new("Model")
	model.Name = BUS_MODEL_NAME
	model:SetAttribute("BusId", resolvedBusId)
	model:SetAttribute("VehicleId", BusConfig.ActiveVehicleId)
	model:SetAttribute("KneelTarget", false)
	model:SetAttribute("TargetKneel", false)
	model:SetAttribute("KneelAlpha", 0)
	model:SetAttribute("KneelState", "Level")
	model:SetAttribute("Gear", BusConfig.Transmission.DefaultGear)
	model:SetAttribute("ParkingBrakeOn", true)
	model:SetAttribute("DoorInterlockActive", true)
	model.Parent = Workspace

	local chassisFolder = makeFolder("ChassisPhysics", model)
	local exteriorMount = makeFolder("ExteriorMount", model)
	local interiorMount = makeFolder("InteriorMount", model)
	local cockpitMount = makeFolder("CockpitMount", model)
	local doorsMount = makeFolder("DoorsMount", model)

	-- ONE solid rigid core (ChassisRoot); world collision is delegated to elevated UnderbodyCollider
	local rootSize = Vector3.new(W - m2s(0.45), m2s(0.13), L - m2s(1.80))
	local chassisRoot = makePhysicsBox(
		"ChassisRoot",
		rootSize,
		groundCF * CFrame.new(0, sillY, 0),
		model,
		chassisCfg.TargetChassisDensity,
		false,
		false,
		chassisCfg.UnderbodyFriction,
		chassisColliderGroup
	)
	-- Start anchored dead-level until a driver sits in the DriverSeat
	chassisRoot.Anchored = true
	model.PrimaryPart = chassisRoot

	-- Named mount anchor attachments on ChassisRoot for future Blender swap-ins
	makeAttachment("ExteriorMount", chassisRoot, Vector3.zero)
	makeAttachment("InteriorMount", chassisRoot, Vector3.zero)
	makeAttachment("CockpitMount", chassisRoot, Vector3.zero)
	makeAttachment("DoorsMount", chassisRoot, Vector3.zero)

	-- 3D spatial audio anchors on ChassisRoot driven by active vehicle preset
	makeAttachment("EngineAudioAnchor", chassisRoot, anchors.Audio.Engine)
	makeAttachment("CabinAudioAnchor", chassisRoot, anchors.Audio.Cabin)
	makeAttachment("BrakeAudioAnchor", chassisRoot, anchors.Audio.Brake)
	makeAttachment("KneelAudioAnchor", chassisRoot, anchors.Audio.KneelRight)
	makeAttachment("FrontDoorAudioAnchor", chassisRoot, anchors.Audio.FrontDoor)
	makeAttachment("MidDoorAudioAnchor", chassisRoot, anchors.Audio.MidDoor)
	makeAttachment("CockpitAudioAnchor", chassisRoot, anchors.Audio.Cockpit)

	-- Clean low-friction UnderbodyCollider positioned well above the axle contact plane (~2.0 studs)
	-- with beveled front/rear overhang clearance so it never scrapes entering or cresting the 6.5% overpass
	local colliderWidth = W - m2s(0.40)
	local colliderHeight = m2s(0.60)
	local colliderY = m2s(0.95) -- Bottom at ~0.65m (~2.32 studs), safely above axle center (1.71 studs)
	local mainColliderLen = dims.WheelbaseStuds + m2s(1.60)
	local underbody = makePhysicsBox(
		"UnderbodyCollider",
		Vector3.new(colliderWidth, colliderHeight, mainColliderLen),
		groundCF * CFrame.new(0, colliderY, -m2s(0.45)),
		chassisFolder,
		0.1,
		true,
		true,
		chassisCfg.UnderbodyFriction,
		chassisColliderGroup
	)
	weldParts(chassisRoot, underbody)

	-- Beveled front & rear overhang skids (angled upward so steep approach/departure ramps never snag)
	local bevelLen = m2s(2.40)
	local bevelHeight = m2s(0.48)
	local frontBevel = makeBevelWedge(
		"UnderbodyFrontBevel",
		Vector3.new(colliderWidth, bevelHeight, bevelLen),
		groundCF * CFrame.new(0, colliderY + m2s(0.20), -halfL + m2s(1.60)) * CFrame.Angles(0, 0, math.pi),
		chassisFolder,
		chassisCfg.UnderbodyFriction,
		chassisColliderGroup
	)
	weldParts(chassisRoot, frontBevel)

	local rearBevel = makeBevelWedge(
		"UnderbodyRearBevel",
		Vector3.new(colliderWidth, bevelHeight, bevelLen),
		groundCF * CFrame.new(0, colliderY + m2s(0.20), halfL - m2s(1.75)) * CFrame.Angles(0, math.pi, math.pi),
		chassisFolder,
		chassisCfg.UnderbodyFriction,
		chassisColliderGroup
	)
	weldParts(chassisRoot, rearBevel)

	-- Upper body collision envelope (high above road, prevents clipping through walls/bridges)
	local upperHull = makePhysicsBox(
		"UpperBodyCollider",
		Vector3.new(W - m2s(0.18), H - m2s(1.45), L - m2s(0.40)),
		groundCF * CFrame.new(0, m2s(1.30) + (H - m2s(1.45)) * 0.5, 0),
		chassisFolder,
		0.1,
		true,
		true,
		chassisCfg.UnderbodyFriction,
		chassisColliderGroup
	)
	weldParts(chassisRoot, upperHull)

	-- Weighted Kent C ballast blocks (~40% front / ~60% rear weight bias, realistic ~4.0-stud CoM height, X = 0 for dead-level roll)
	local floorBallast = makePhysicsBox(
		"Ballast_FloorPan",
		Vector3.new(m2s(1.90), m2s(0.15), m2s(5.32)),
		groundCF * CFrame.new(0, m2s(0.75), -m2s(0.22)),
		chassisFolder,
		chassisCfg.FloorBallastDensity,
		false,
		false,
		0.2,
		chassisColliderGroup
	)
	weldParts(chassisRoot, floorBallast)

	local engineBallast = makePhysicsBox(
		"Ballast_RearEngine",
		Vector3.new(m2s(1.35), m2s(0.20), m2s(1.75)),
		groundCF * CFrame.new(0, m2s(0.95), halfL - m2s(3.35)),
		chassisFolder,
		chassisCfg.EngineBallastDensity,
		false,
		false,
		0.2,
		chassisColliderGroup
	)
	weldParts(chassisRoot, engineBallast)

	local upperBodyBallast = makePhysicsBox(
		"Ballast_UpperBody",
		Vector3.new(m2s(1.90), m2s(0.22), m2s(7.00)),
		groundCF * CFrame.new(0, m2s(2.15), 0),
		chassisFolder,
		chassisCfg.UpperBodyBallastDensity,
		false,
		false,
		0.2,
		chassisColliderGroup
	)
	weldParts(chassisRoot, upperBodyBallast)

	-- 4-wheel exact factory axle & track geometry from active vehicle preset:
	-- Front axle at -FrontAxleFromCenterStuds (-3.32m / -11.86 studs), track 2.102m (+/-1.051m)
	-- Rear axle at -RearAxleFromCenterStuds (+2.68m / +9.57 studs), dual-wheel track 1.860m (+/-0.930m)
	local frontHalfTrack = dims.FrontTrackWidthStuds * 0.5
	local rearHalfTrack = dims.RearTrackWidthStuds * 0.5
	local frontZ = -dims.FrontAxleFromCenterStuds
	local rearZ = -dims.RearAxleFromCenterStuds

	local wheels: { [CornerId]: WheelCornerRig } = {
		FL = buildWheelCorner("FL", true, false, -frontHalfTrack, frontZ, groundCF, chassisRoot, sillY, model),
		FR = buildWheelCorner("FR", true, true, frontHalfTrack, frontZ, groundCF, chassisRoot, sillY, model),
		RL = buildWheelCorner("RL", false, false, -rearHalfTrack, rearZ, groundCF, chassisRoot, sillY, model),
		RR = buildWheelCorner("RR", false, true, rearHalfTrack, rearZ, groundCF, chassisRoot, sillY, model),
	}

	return {
		BusId = resolvedBusId,
		Model = model,
		Root = chassisRoot,
		GroundCFrame = groundCF,
		SillOffsetY = sillY,
		ExteriorMount = exteriorMount,
		InteriorMount = interiorMount,
		CockpitMount = cockpitMount,
		DoorsMount = doorsMount,
		Wheels = wheels,
	}
end

return BusChassisBuilder
