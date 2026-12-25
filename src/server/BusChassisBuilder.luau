--!strict
--[[
	BusChassisBuilder.luau
	Builds the unanchored 1:1 Otokar Kent C invisible monocoque physics chassis:
	  - Flat stepless low-floor ChassisRoot pan with overpass-safe ground clearance
	  - Weighted ballast blocks (low-floor pan, rear-left engine tower, roof AC pod)
	  - 4-wheel custom PrismaticConstraint + SpringConstraint + HingeConstraint suspension rig
	  - Independent front steering servos for true Ackermann geometry (53 deg inner / 42 deg outer)
	  - Upright 0 deg static-camber invisible physics tire cylinders in dedicated BusWheels CollisionGroup
	  - Clean named mount folders/parts (ExteriorMount, InteriorMount, CockpitMount, DoorsMount,
	    WheelVisualFL, WheelVisualFR, WheelVisualRL, WheelVisualRR) for massless welded visuals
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
	Knuckle: Part,
	SteerHub: Part?,
	SteerServo: HingeConstraint?,
	PhysicsWheel: Part,
	WheelMotor: HingeConstraint,
	Spring: SpringConstraint,
	Prismatic: PrismaticConstraint,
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

local BUS_MODEL_NAME = "OtokarKentC_Bus"
local DEFAULT_BUS_ID = "KentC_Test_01"

local BusChassisBuilder = {}

local function makeFolder(name: string, parent: Instance): Folder
	local f = Instance.new("Folder")
	f.Name = name
	f.Parent = parent
	return f
end

local function makeAttachment(
	name: string,
	parent: BasePart,
	pos: Vector3,
	axis: Vector3?,
	secondaryAxis: Vector3?
): Attachment
	local att = Instance.new("Attachment")
	att.Name = name
	att.Position = pos
	if axis then
		att.Axis = axis
	end
	if secondaryAxis then
		att.SecondaryAxis = secondaryAxis
	end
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
	collisionGroup: string
): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Size = size
	part.CFrame = cframe
	part.Transparency = 1
	part.Anchored = false
	part.CanCollide = canCollide
	part.CastShadow = false
	part.CollisionGroup = collisionGroup
	part.CustomPhysicalProperties = PhysicalProperties.new(density, 0.25, 0.0, 1.0, 1.0)
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	part.Parent = parent
	return part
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
	chassisFolder: Folder,
	model: Model
): WheelCornerRig
	local dims = BusConfig.Dimensions
	local chassisCfg = BusConfig.Chassis
	local suspCfg = BusConfig.Suspension
	local wheelGroup = GameConfig.CollisionGroups.BusWheels

	local wheelR = dims.WheelRadiusStuds
	local wheelDia = dims.TireDiameterStuds
	local wheelW = dims.TireWidthStuds
	local topMountLocalY = suspCfg.TopMountOffsetYStuds - sillY

	-- Upper suspension attachment on ChassisRoot (Axis = -Y so positive extension moves wheel downward)
	local topAtt = makeAttachment(
		`SuspTop_{corner}`,
		chassisRoot,
		Vector3.new(localX, topMountLocalY, localZ),
		Vector3.new(0, -1, 0),
		Vector3.new(1, 0, 0)
	)

	-- Unsprung suspension carrier knuckle
	local wheelCenterCF = groundCF * CFrame.new(localX, wheelR, localZ)
	local knuckle = makePhysicsBox(
		`Knuckle_{corner}`,
		Vector3.new(0.6, 0.6, 0.6),
		wheelCenterCF,
		chassisFolder,
		0.55,
		false,
		wheelGroup
	)
	local knuckleSuspAtt = makeAttachment(
		`SuspBottom_{corner}`,
		knuckle,
		Vector3.zero,
		Vector3.new(0, -1, 0),
		Vector3.new(1, 0, 0)
	)

	-- Vertical suspension guide (PrismaticConstraint)
	local prismatic = Instance.new("PrismaticConstraint")
	prismatic.Name = `SuspGuide_{corner}`
	prismatic.Attachment0 = topAtt
	prismatic.Attachment1 = knuckleSuspAtt
	prismatic.LimitsEnabled = true
	prismatic.LowerLimit = suspCfg.MinLengthStuds
	prismatic.UpperLimit = suspCfg.MaxLengthStuds
	prismatic.Parent = chassisFolder

	-- Air-ride suspension spring (SpringConstraint)
	local spring = Instance.new("SpringConstraint")
	spring.Name = `Spring_{corner}`
	spring.Attachment0 = topAtt
	spring.Attachment1 = knuckleSuspAtt
	spring.FreeLength = suspCfg.FreeLengthStuds
	spring.Stiffness = if isFront then suspCfg.StiffnessFront else suspCfg.StiffnessRear
	spring.Damping = if isFront then suspCfg.DampingFront else suspCfg.DampingRear
	spring.MaxForce = suspCfg.MaxForce
	spring.LimitsEnabled = true
	spring.MinLength = suspCfg.MinLengthStuds
	spring.MaxLength = suspCfg.MaxLengthStuds
	spring.Visible = false
	spring.Parent = chassisFolder

	-- Front steering servo hub (independent per front wheel for Ackermann geometry)
	local wheelHost: Part = knuckle
	local steerHub: Part? = nil
	local steerServo: HingeConstraint? = nil

	if isFront then
		local hub = makePhysicsBox(
			`SteerHub_{corner}`,
			Vector3.new(0.5, 0.5, 0.5),
			wheelCenterCF,
			chassisFolder,
			0.45,
			false,
			wheelGroup
		)
		local steerAtt0 = makeAttachment(
			`SteerAxis0_{corner}`,
			knuckle,
			Vector3.zero,
			Vector3.new(0, 1, 0),
			Vector3.new(1, 0, 0)
		)
		local steerAtt1 = makeAttachment(
			`SteerAxis1_{corner}`,
			hub,
			Vector3.zero,
			Vector3.new(0, 1, 0),
			Vector3.new(1, 0, 0)
		)

		local servo = Instance.new("HingeConstraint")
		servo.Name = `SteerServo_{corner}`
		servo.Attachment0 = steerAtt0
		servo.Attachment1 = steerAtt1
		servo.ActuatorType = Enum.ActuatorType.Servo
		servo.AngularSpeed = chassisCfg.SteerServoAngularSpeed
		servo.ServoMaxTorque = chassisCfg.SteerServoMaxTorque
		servo.TargetAngle = 0
		servo.LimitsEnabled = true
		servo.LowerAngle = -60
		servo.UpperAngle = 60
		servo.Parent = chassisFolder

		wheelHost = hub
		steerHub = hub
		steerServo = servo
	end

	-- Invisible upright 0 deg static-camber physics tire cylinder (275/70 R22.5)
	local physWheel = Instance.new("Part")
	physWheel.Name = `WheelPhys_{corner}`
	physWheel.Shape = Enum.PartType.Cylinder
	physWheel.Size = Vector3.new(wheelW, wheelDia, wheelDia)
	physWheel.CFrame = wheelCenterCF
	physWheel.Transparency = 1
	physWheel.Anchored = false
	physWheel.CanCollide = true
	physWheel.CastShadow = false
	physWheel.CollisionGroup = wheelGroup
	physWheel.CustomPhysicalProperties = PhysicalProperties.new(
		chassisCfg.TireDensity,
		chassisCfg.TireFriction,
		0.0,
		chassisCfg.TireFrictionWeight,
		1.0
	)
	physWheel.Parent = chassisFolder

	local axleAtt0 = makeAttachment(
		`AxleHost_{corner}`,
		wheelHost,
		Vector3.zero,
		Vector3.new(1, 0, 0),
		Vector3.new(0, 1, 0)
	)
	local axleAtt1 = makeAttachment(
		`AxleWheel_{corner}`,
		physWheel,
		Vector3.zero,
		Vector3.new(1, 0, 0),
		Vector3.new(0, 1, 0)
	)

	local wheelMotor = Instance.new("HingeConstraint")
	wheelMotor.Name = `WheelMotor_{corner}`
	wheelMotor.Attachment0 = axleAtt0
	wheelMotor.Attachment1 = axleAtt1
	wheelMotor.ActuatorType = Enum.ActuatorType.Motor
	wheelMotor.MotorMaxTorque = 0
	wheelMotor.AngularVelocity = 0
	wheelMotor.Parent = chassisFolder

	-- Massless visual wheel mount animated at 60 FPS (spin + dynamic caster/kingpin lean on front wheels)
	local visualMount = Instance.new("Part")
	visualMount.Name = `WheelVisual{corner}`
	visualMount.Size = Vector3.new(0.4, 0.4, 0.4)
	visualMount.CFrame = wheelCenterCF
	visualMount.Transparency = 1
	visualMount.Anchored = false
	visualMount.CanCollide = false
	visualMount.Massless = true
	visualMount.CastShadow = false
	visualMount.CollisionGroup = wheelGroup
	visualMount.Parent = model

	local visualMotor = Instance.new("Motor6D")
	visualMotor.Name = `WheelVisualMotor_{corner}`
	visualMotor.Part0 = wheelHost
	visualMotor.Part1 = visualMount
	visualMotor.C0 = CFrame.identity
	visualMotor.C1 = CFrame.identity
	visualMotor.Parent = visualMount

	return {
		Corner = corner,
		IsFront = isFront,
		IsRight = isRight,
		Knuckle = knuckle,
		SteerHub = steerHub,
		SteerServo = steerServo,
		PhysicsWheel = physWheel,
		WheelMotor = wheelMotor,
		Spring = spring,
		Prismatic = prismatic,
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
	local existing = Workspace:FindFirstChild(BUS_MODEL_NAME)
	if existing then
		existing:Destroy()
	end

	local dims = BusConfig.Dimensions
	local chassisCfg = BusConfig.Chassis
	local L, W, H = dims.LengthStuds, dims.WidthStuds, dims.HeightStuds
	local halfL, halfW = L / 2, W / 2
	local sillY = dims.LowFloorSillHeightStuds
	local chassisGroup = GameConfig.CollisionGroups.BusChassis

	-- Park cleanly in the red BRT lane beside the mock station curb (curb at Z = m2s(7.7))
	local origin = GameConfig.World.ProvingGroundOrigin
	local curbZ = m2s(10.0 - 2.3)
	local groundPos = origin + Vector3.new(0, 0.06, curbZ - halfW - m2s(0.18))
	-- Face +X so local +X (curbside doors) faces +Z (the station platform)
	local groundCF = CFrame.lookAt(groundPos, groundPos + Vector3.xAxis)

	local model = Instance.new("Model")
	model.Name = BUS_MODEL_NAME
	model:SetAttribute("BusId", resolvedBusId)
	model:SetAttribute("TargetKneel", false)
	model:SetAttribute("Gear", BusConfig.Transmission.DefaultGear)
	model:SetAttribute("ParkingBrakeOn", true)
	model:SetAttribute("DoorInterlockActive", true)
	model.Parent = Workspace

	local chassisFolder = makeFolder("ChassisPhysics", model)
	local exteriorMount = makeFolder("ExteriorMount", model)
	local interiorMount = makeFolder("InteriorMount", model)
	local cockpitMount = makeFolder("CockpitMount", model)
	local doorsMount = makeFolder("DoorsMount", model)

	-- Invisible flat stepless low-floor monocoque physics base (bottom at ~0.25m for 6.5% overpass clearance)
	local panSize = Vector3.new(W - m2s(0.42), m2s(0.14), L - m2s(0.68))
	local chassisRoot = makePhysicsBox(
		"ChassisRoot",
		panSize,
		groundCF * CFrame.new(0, sillY, 0),
		model,
		chassisCfg.TargetChassisDensity,
		true,
		chassisGroup
	)
	model.PrimaryPart = chassisRoot

	-- Named mount anchor attachments on ChassisRoot for future Blender swap-ins
	makeAttachment("ExteriorMount", chassisRoot, Vector3.zero)
	makeAttachment("InteriorMount", chassisRoot, Vector3.zero)
	makeAttachment("CockpitMount", chassisRoot, Vector3.zero)
	makeAttachment("DoorsMount", chassisRoot, Vector3.zero)

	-- Weighted ballast blocks matching real Otokar Kent C mass distribution:
	-- 1. Low-floor axle/battery pan ballast (low CG)
	local floorBallast = makePhysicsBox(
		"Ballast_FloorPan",
		Vector3.new(m2s(1.90), m2s(0.16), m2s(5.40)),
		groundCF * CFrame.new(0, m2s(0.30), m2s(0.20)),
		chassisFolder,
		chassisCfg.FloorBallastDensity,
		false,
		chassisGroup
	)
	weldParts(chassisRoot, floorBallast)

	-- 2. Rear-left vertical engine tower ballast (authentic rear-drive hill traction)
	local engineBallast = makePhysicsBox(
		"Ballast_RearLeftEngine",
		Vector3.new(m2s(0.85), m2s(1.15), m2s(1.80)),
		groundCF * CFrame.new(-m2s(0.62), m2s(0.85), halfL - m2s(1.35)),
		chassisFolder,
		chassisCfg.EngineBallastDensity,
		false,
		chassisGroup
	)
	weldParts(chassisRoot, engineBallast)

	-- 3. Roof-center AC pod ballast (authentic gentle corner body roll)
	local roofBallast = makePhysicsBox(
		"Ballast_RoofACPod",
		Vector3.new(m2s(1.60), m2s(0.24), m2s(2.80)),
		groundCF * CFrame.new(0, H + m2s(0.12), m2s(0.40)),
		chassisFolder,
		chassisCfg.RoofAcBallastDensity,
		false,
		chassisGroup
	)
	weldParts(chassisRoot, roofBallast)

	-- 4-wheel exact Kent C axle geometry:
	-- Front overhang = 2.74m, Wheelbase = 5.64m, Rear overhang = 3.62m, Track = 2.10m
	local halfTrack = dims.TrackWidthStuds / 2
	local frontZ = -halfL + dims.FrontOverhangStuds
	local rearZ = frontZ + dims.WheelbaseStuds

	local wheels: { [CornerId]: WheelCornerRig } = {
		FL = buildWheelCorner("FL", true, false, -halfTrack, frontZ, groundCF, chassisRoot, sillY, chassisFolder, model),
		FR = buildWheelCorner("FR", true, true, halfTrack, frontZ, groundCF, chassisRoot, sillY, chassisFolder, model),
		RL = buildWheelCorner("RL", false, false, -halfTrack, rearZ, groundCF, chassisRoot, sillY, chassisFolder, model),
		RR = buildWheelCorner("RR", false, true, halfTrack, rearZ, groundCF, chassisRoot, sillY, chassisFolder, model),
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
