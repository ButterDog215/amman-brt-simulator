--!strict
--[[
	ChassisDriveController.luau
	Client-side 60 FPS Single-Body Raycast Air-Ride Suspension (true bump-coupled
	compression velocity + asymmetric damping), Custom Tire Grip, Speed-Dependent
	Ackermann Steering (via BusSteeringSim), Rear-Wheel Diesel Drivetrain & Ground-Locked Wheels.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BusConfig = require(Shared:WaitForChild("BusConfig"))
local BusTireModel = require(Shared:WaitForChild("BusTireModel"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local Remotes = require(Shared:WaitForChild("Remotes"))

local BusInputRouter = require(script.Parent:WaitForChild("BusInputRouter"))
local CameraController = require(script.Parent:WaitForChild("CameraController"))
local BusDrivetrainSim = require(script.Parent:WaitForChild("BusDrivetrainSim"))
local BusSteeringSim = require(script.Parent:WaitForChild("BusSteeringSim"))

type BusStateSnapshot = Remotes.BusStateSnapshot
type CornerId = "FL" | "FR" | "RL" | "RR"

export type TelemetryData = {
	SpeedKmh: number,
	SteerPos: number,
	Gear: string,
	GearDisplay: string,
	Rpm: number,
	ParkingBrakeOn: boolean,
	DoorInterlockActive: boolean,
	KneelActive: boolean,
	KneelAlpha: number,
	KneelState: BusConfig.KneelStateId,
	AirPressureBar: number,
	AirPressureLow: boolean,
	EmergencyAirLock: boolean,
	Braking: boolean,
}

export type AudioTelemetry = {
	Rpm: number,
	ThrottleLoad: number,
	SpeedKmh: number,
	BrakePressure: number,
	ShiftPulse: number,
	BumpImpulse: number,
	AutoGear: number,
	Gear: string,
	IsSeated: boolean,
}

type CornerRig = {
	Corner: CornerId,
	IsFront: boolean,
	IsRight: boolean,
	HubAttachment: Attachment,
	ForceActuator: VectorForce,
	VisualMotor: Motor6D?,
}

type CornerRuntime = {
	Grounded: boolean,
	WasGrounded: boolean,
	SpringLen: number,
	PrevSpringLen: number,
	Deflection: number,
	PrevCompression: number,
	NormalForce: number,
	GroundNormal: Vector3,
	HubWorldPos: Vector3,
	FwdAxis: Vector3,
	RightAxis: Vector3,
	LongForce: number,
	LatForce: number,
	VertOffset: number,
	SpinAngle: number,
	SteerRad: number,
}

type SuspensionCalibration = {
	Mass: number,
	Gravity: number,
	Wheelbase: number,
	StaticFrontForce: number,
	StaticRearForce: number,
	CornerMassFront: number,
	CornerMassRear: number,
	StiffnessFront: number,
	StiffnessRear: number,
	CompDampingFront: number,
	CompDampingRear: number,
	RebDampingFront: number,
	RebDampingRear: number,
	ArbFront: number,
	ArbRear: number,
}

local CORNERS: { CornerId } = { "FL", "FR", "RL", "RR" }
local ChassisDriveController = {}

local isSeated = false
local activeBus: Model? = nil
local activeBusId: string? = nil
local activeRoot: BasePart? = nil
local cornerRigs: { [CornerId]: CornerRig } = {}
local steerWheelMotor: Motor6D? = nil
local calibration: SuspensionCalibration? = nil
local raycastParams: RaycastParams? = nil
local filterRefreshAccum = 0
local latestState: BusStateSnapshot? = nil

local kneelAlpha = 0
local kneelState: BusConfig.KneelStateId = "Level"
local airPressureBar = BusConfig.AirBrakes.InitialPressureBar
local emergencyAirLock = false
local wasBraking = false
local currentBraking = false
local currentSpeedKmh = 0
local audioBumpImpulse = 0
local stictionAnchorPos: Vector3? = nil
local arrowKeysSuppressed = false
local drivetrainState = BusDrivetrainSim.CreateState()
local steeringState = BusSteeringSim.CreateState()
local syncAccum = 0
local started = false

local runtime: { [CornerId]: CornerRuntime } = {} :: any
for _, corner in ipairs(CORNERS) do
	runtime[corner] = {
		Grounded = false,
		WasGrounded = false,
		SpringLen = BusConfig.Suspension.RestSpringLengthStuds,
		PrevSpringLen = BusConfig.Suspension.RestSpringLengthStuds,
		Deflection = 0,
		PrevCompression = 0,
		NormalForce = 0,
		GroundNormal = Vector3.yAxis,
		HubWorldPos = Vector3.zero,
		FwdAxis = -Vector3.zAxis,
		RightAxis = Vector3.xAxis,
		LongForce = 0,
		LatForce = 0,
		VertOffset = 0,
		SpinAngle = 0,
		SteerRad = 0,
	}
end

local function rebuildRaycastParams(bus: Model?)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.IgnoreWater = true
	local ignoreList: { Instance } = {}
	if bus then
		table.insert(ignoreList, bus)
	end
	for _, player in ipairs(Players:GetPlayers()) do
		if player.Character then
			table.insert(ignoreList, player.Character)
		end
	end
	params.FilterDescendantsInstances = ignoreList
	raycastParams = params
end

local function zeroAllWheelForces()
	for _, corner in ipairs(CORNERS) do
		local rig = cornerRigs[corner]
		if rig then
			rig.ForceActuator.Force = Vector3.zero
		end
	end
end

local function resolveBindings(bus: Model?)
	table.clear(cornerRigs)
	steerWheelMotor = nil
	calibration = nil
	if not bus then
		return
	end
	local root = bus.PrimaryPart or bus:FindFirstChild("ChassisRoot")
	if not root or not root:IsA("BasePart") then
		return
	end

	for _, corner in ipairs(CORNERS) do
		local att = root:FindFirstChild(`WheelHub{corner}`)
		local vf = if att and att:IsA("Attachment") then att:FindFirstChild(`WheelForce_{corner}`) else nil
		if att and att:IsA("Attachment") and vf and vf:IsA("VectorForce") then
			local visMount = bus:FindFirstChild(`WheelVisual{corner}`)
			local m = if visMount then visMount:FindFirstChild(`WheelVisualMotor_{corner}`) else nil
			cornerRigs[corner] = {
				Corner = corner,
				IsFront = (corner == "FL" or corner == "FR"),
				IsRight = (corner == "FR" or corner == "RR"),
				HubAttachment = att,
				ForceActuator = vf,
				VisualMotor = if m and m:IsA("Motor6D") then m else nil,
			}
		end
	end

	local cockpit = bus:FindFirstChild("CockpitMount")
	local sw = if cockpit then cockpit:FindFirstChild("SteeringWheel") else nil
	local swm = if sw then sw:FindFirstChild("SteeringWheelMotor") else nil
	steerWheelMotor = if swm and swm:IsA("Motor6D") then swm else nil
end

local function ensureCalibration(root: BasePart): SuspensionCalibration?
	if root.Anchored then
		return nil
	end
	local mass = root.AssemblyMass
	if mass <= 0 or mass >= 1e9 or mass ~= mass then
		return nil
	end

	local existing = calibration
	if existing and math.abs(existing.Mass - mass) < 0.05 and math.abs(existing.Gravity - Workspace.Gravity) < 0.05 then
		return existing
	end
	local rigFL, rigRL = cornerRigs.FL, cornerRigs.RL
	if not rigFL or not rigRL then
		return nil
	end

	local suspCfg = BusConfig.Suspension
	local g = Workspace.Gravity
	local weight = mass * g
	local comLocal = root.CFrame:PointToObjectSpace(root.AssemblyCenterOfMass)
	local frontZ, rearZ = rigFL.HubAttachment.Position.Z, rigRL.HubAttachment.Position.Z
	local wheelbase = math.max(math.abs(rearZ - frontZ), 1.0)
	local dFront = math.clamp(math.abs(comLocal.Z - frontZ), 0.1, wheelbase - 0.1)
	local dRear = math.clamp(math.abs(rearZ - comLocal.Z), 0.1, wheelbase - 0.1)

	local fFront = (weight * (dRear / wheelbase)) * 0.5
	local fRear = (weight * (dFront / wheelbase)) * 0.5
	local mFront, mRear = fFront / g, fRear / g
	local omega = 2 * math.pi * suspCfg.NaturalFrequencyHz
	local kFront, kRear = mFront * omega * omega, mRear * omega * omega
	local cCritFront, cCritRear = 2 * math.sqrt(kFront * mFront), 2 * math.sqrt(kRear * mRear)

	local cal: SuspensionCalibration = {
		Mass = mass,
		Gravity = g,
		Wheelbase = wheelbase,
		StaticFrontForce = fFront,
		StaticRearForce = fRear,
		CornerMassFront = mFront,
		CornerMassRear = mRear,
		StiffnessFront = kFront,
		StiffnessRear = kRear,
		CompDampingFront = suspCfg.CompressionDampingRatio * cCritFront,
		CompDampingRear = suspCfg.CompressionDampingRatio * cCritRear,
		RebDampingFront = suspCfg.ReboundDampingRatio * cCritFront,
		RebDampingRear = suspCfg.ReboundDampingRatio * cCritRear,
		ArbFront = kFront * suspCfg.AntiRollRatioFront,
		ArbRear = kRear * suspCfg.AntiRollRatioRear,
	}
	calibration = cal
	return cal
end

local function readDriverInputs(): (number, boolean, number, number, number)
	if not isSeated or CameraController.IsFreeCam() or UserInputService:GetFocusedTextBox() ~= nil then
		return 0, false, 0, 0, 0
	end
	local allowArrows = not arrowKeysSuppressed
	local kbThrottle = if UserInputService:IsKeyDown(Enum.KeyCode.W)
			or (allowArrows and UserInputService:IsKeyDown(Enum.KeyCode.Up))
		then 1
		else 0
	-- S / Down is strictly 4-wheel service braking (NEVER auto-reverses)
	local kbBrakePressed = UserInputService:IsKeyDown(Enum.KeyCode.S)
		or (allowArrows and UserInputService:IsKeyDown(Enum.KeyCode.Down))
	local kbSteer = (
		if UserInputService:IsKeyDown(Enum.KeyCode.D)
			or (allowArrows and UserInputService:IsKeyDown(Enum.KeyCode.Right))
		then 1
		else 0
	) - (
		if UserInputService:IsKeyDown(Enum.KeyCode.A)
			or (allowArrows and UserInputService:IsKeyDown(Enum.KeyCode.Left))
		then 1
		else 0
	)

	local gpThrottle, gpBrake, gpSteer = BusInputRouter.ReadGamepadAxes()
	local throttle = math.max(kbThrottle, gpThrottle)
	return throttle, kbBrakePressed, gpBrake, kbSteer, gpSteer
end

local function stepAirPressure(
	brakePressure: number,
	isServiceBraking: boolean,
	isKneelRaising: boolean,
	raiseDeltaAlpha: number,
	dt: number
)
	local airCfg = BusConfig.AirBrakes
	local kneelCfg = BusConfig.Kneel
	if isServiceBraking and not wasBraking then
		airPressureBar = math.max(0, airPressureBar - airCfg.ServiceBrakeDrainPerPressBar * brakePressure)
	end
	if isServiceBraking then
		airPressureBar = math.max(0, airPressureBar - airCfg.ServiceBrakeDrainPerSecBar * brakePressure * dt)
	end
	if isKneelRaising and raiseDeltaAlpha > 0 then
		airPressureBar = math.max(0, airPressureBar - kneelCfg.AirPressureCostBar * raiseDeltaAlpha)
	end
	if not isServiceBraking and not isKneelRaising and airPressureBar < airCfg.NormalTargetBar then
		airPressureBar = math.min(airCfg.NormalTargetBar, airPressureBar + airCfg.CompressorFillRateBarPerSec * dt)
	end
	wasBraking = isServiceBraking
	if airPressureBar <= airCfg.EmergencySpringLockBar then
		emergencyAirLock = true
	elseif emergencyAirLock and airPressureBar >= airCfg.EmergencyReleaseBar then
		emergencyAirLock = false
	end
end

local function stepPreSimulation(rawDt: number)
	local root, bus = activeRoot, activeBus
	if not isSeated or not root or not bus then
		return
	end

	local chassisCfg, suspCfg, airCfg, dims = BusConfig.Chassis, BusConfig.Suspension, BusConfig.AirBrakes, BusConfig.Dimensions
	local dt = math.min(math.max(rawDt, 1 / 240), chassisCfg.MaxPhysicsStepDt)

	filterRefreshAccum += dt
	if not raycastParams or filterRefreshAccum >= 1.0 then
		filterRefreshAccum = 0
		rebuildRaycastParams(bus)
	end

	local cal = ensureCalibration(root)
	if not cal then
		zeroAllWheelForces()
		return
	end

	local throttleInput, kbBrakePressed, analogBrakeInput, kbSteerInput, analogSteerInput = readDriverInputs()
	local gearId: string = if latestState then latestState.Gear else (bus:GetAttribute("Gear") :: string? or "N")
	local parkingBrakeOn: boolean = if latestState then latestState.ParkingBrakeOn else (bus:GetAttribute("ParkingBrakeOn") == true)
	local doorInterlock: boolean = if latestState then (latestState.FrontDoorOpen or latestState.MiddleDoorOpen) else (bus:GetAttribute("DoorInterlockActive") == true)
	local kneelCfg = BusConfig.Kneel
	local kneelTarget: boolean = if latestState then latestState.KneelActive else (bus:GetAttribute("KneelTarget") == true)

	local rootCF = root.CFrame
	local upVec = rootCF.UpVector
	local metersPerStud = GameConfig.METERS_PER_STUD
	local speedMps = rootCF.LookVector:Dot(root.AssemblyLinearVelocity) * metersPerStud
	local forwardSpeedKmh = speedMps * 3.6
	currentSpeedKmh = math.abs(forwardSpeedKmh)

	-- Mirror safety interlock immediately on client while server confirms auto-unkneel above 6 km/h
	if kneelTarget and currentSpeedKmh > kneelCfg.AutoUnkneelSpeedKmh then
		kneelTarget = false
	end

	local prevKneelAlpha = kneelAlpha
	if kneelTarget then
		kneelAlpha = math.min(1, kneelAlpha + dt / math.max(kneelCfg.KneelDuration, 0.2))
		if kneelAlpha >= 1 - 1e-4 then
			kneelAlpha = 1
		end
	else
		kneelAlpha = math.max(0, kneelAlpha - dt / math.max(kneelCfg.RaiseDuration, 0.2))
		if kneelAlpha <= 1e-4 then
			kneelAlpha = 0
		end
	end

	kneelState = if kneelTarget
		then (if kneelAlpha >= 1 - 1e-4 then "Kneeled" else "Kneeling")
		else (if kneelAlpha <= 1e-4 then "Level" else "Raising")
	local raiseDeltaAlpha = math.max(0, prevKneelAlpha - kneelAlpha)

	local brakePressure = BusDrivetrainSim.StepBrakePressure(drivetrainState, kbBrakePressed, analogBrakeInput, dt)
	local isServiceBraking = brakePressure > airCfg.BrakeLampThreshold
	stepAirPressure(brakePressure, isServiceBraking, kneelState == "Raising", raiseDeltaAlpha, dt)

	BusSteeringSim.Step(steeringState, {
		Dt = dt,
		SteerInput = kbSteerInput,
		AnalogSteerTarget = analogSteerInput,
		ForwardSpeedKmh = forwardSpeedKmh,
	})
	runtime.FL.SteerRad, runtime.FR.SteerRad, runtime.RL.SteerRad, runtime.RR.SteerRad = steeringState.SteerFLRad, steeringState.SteerFRRad, 0, 0

	-- Pass 1: 4-wheel downward raycasts & true bump-coupled compression-velocity air-ride damping
	local wheelR = dims.WheelRadiusStuds
	local castUp, minLen, restLen = suspCfg.CastOriginUpOffsetStuds, suspCfg.MinSpringLengthStuds, suspCfg.RestSpringLengthStuds
	local maxDroop, droopTaperFrac, maxCompVel = suspCfg.MaxDroopTravelStuds, suspCfg.DroopTaperFrac, suspCfg.MaxCompressionVelocityStudsPerSec
	local kneelDropStuds = kneelCfg.DropStuds
	local params = raycastParams :: RaycastParams
	local peakCompVel = 0

	for _, corner in ipairs(CORNERS) do
		local rig, rt = cornerRigs[corner], runtime[corner]
		if not rig then
			rt.Grounded, rt.WasGrounded, rt.NormalForce, rt.Deflection = false, false, 0, 0
			continue
		end

		local hubPos = rig.HubAttachment.WorldPosition
		rt.HubWorldPos = hubPos
		local targetRestLen = restLen - (if rig.IsRight then kneelDropStuds * kneelAlpha else 0)
		local effectiveFreeLen = targetRestLen + maxDroop
		local result = Workspace:Raycast(hubPos + upVec * castUp, -upVec * (effectiveFreeLen + wheelR), params)

		if result then
			rt.Grounded = true
			rt.GroundNormal = result.Normal
			local springLen = result.Distance - wheelR
			local clampedLen = math.clamp(springLen, minLen, effectiveFreeLen)
			local compression = targetRestLen - springLen
			rt.SpringLen, rt.Deflection, rt.VertOffset = clampedLen, compression, restLen - clampedLen

			-- True physical damper velocity (-d(springLen)/dt) so ECAS rest-length shifts never inject artificial step impulses
			local rawCompVel = if rt.WasGrounded
				then -(springLen - rt.PrevSpringLen) / dt
				else -root:GetVelocityAtPosition(hubPos):Dot(upVec)
			local compVel = math.clamp(rawCompVel, -maxCompVel, maxCompVel)
			if compVel > peakCompVel then
				peakCompVel = compVel
			end
			rt.PrevSpringLen, rt.PrevCompression, rt.WasGrounded = springLen, compression, true

			local k = if rig.IsFront then cal.StiffnessFront else cal.StiffnessRear
			local staticF = if rig.IsFront then cal.StaticFrontForce else cal.StaticRearForce
			local c = if compVel >= 0
				then (if rig.IsFront then cal.CompDampingFront else cal.CompDampingRear)
				else (if rig.IsFront then cal.RebDampingFront else cal.RebDampingRear)

			local fSpring = staticF + k * compression
			if compression < 0 then
				local droopFrac = math.clamp((effectiveFreeLen - springLen) / math.max(maxDroop, 0.05), 0, 1)
				if droopFrac < droopTaperFrac then
					local t = droopFrac / math.max(droopTaperFrac, 0.01)
					fSpring *= t * t * (3 - 2 * t)
				end
			end

			local bumpStartLen = math.min(targetRestLen - 0.15, restLen - suspCfg.MaxBumpTravelStuds)
			local fBump = 0
			if springLen < bumpStartLen then
				local bumpPen = bumpStartLen - springLen
				fBump = k * suspCfg.BumpStopMultiplier * bumpPen * (1 + (bumpPen / math.max(bumpStartLen - minLen, 0.15)) * 2.5)
			end
			rt.NormalForce = math.clamp(fSpring + c * compVel + fBump, 0, staticF * suspCfg.MaxWheelForceMultiplier)
		else
			rt.Grounded, rt.WasGrounded, rt.GroundNormal = false, false, upVec
			rt.SpringLen, rt.PrevSpringLen, rt.Deflection, rt.PrevCompression = effectiveFreeLen, effectiveFreeLen, -maxDroop, -maxDroop
			rt.NormalForce, rt.VertOffset = 0, restLen - effectiveFreeLen
		end
	end

	-- Pass 2: Per-axle anti-roll bar stabilization (composed M1.4 cornering, never fights kneeling)
	audioBumpImpulse = math.max(audioBumpImpulse * math.exp(-12 * dt), peakCompVel)
	if runtime.FL.Grounded and runtime.FR.Grounded then
		local arbF = cal.ArbFront * (runtime.FR.Deflection - runtime.FL.Deflection)
		runtime.FR.NormalForce = math.max(0, runtime.FR.NormalForce + arbF)
		runtime.FL.NormalForce = math.max(0, runtime.FL.NormalForce - arbF)
	end
	if runtime.RL.Grounded and runtime.RR.Grounded then
		local arbR = cal.ArbRear * (runtime.RR.Deflection - runtime.RL.Deflection)
		runtime.RR.NormalForce = math.max(0, runtime.RR.NormalForce + arbR)
		runtime.RL.NormalForce = math.max(0, runtime.RL.NormalForce - arbR)
	end

	-- Pass 3: Custom lateral tire grip, 6-speed diesel drivetrain, Earth-grade slope normalization & static hold
	local blockedByInterlock = (chassisCfg.DoorOpenThrottleInterlock and doorInterlock) or parkingBrakeOn or emergencyAirLock
	local effectiveThrottle = if blockedByInterlock or isServiceBraking then 0 else throttleInput
	currentBraking = isServiceBraking

	local hardHoldActive = parkingBrakeOn or emergencyAirLock or (chassisCfg.DoorOpenThrottleInterlock and doorInterlock)
	local gentleBrakeHold = not hardHoldActive and isServiceBraking and currentSpeedKmh < chassisCfg.StaticHoldSpeedThresholdKmh
	local staticHoldActive = hardHoldActive or gentleBrakeHold

	local groundedCount, groundedRearCount, groundedMass, groundedHubSum = 0, 0, 0, Vector3.zero
	for _, corner in ipairs(CORNERS) do
		local rig, rt = cornerRigs[corner], runtime[corner]
		if rig and rt.Grounded and rt.NormalForce > 0 then
			groundedCount += 1
			groundedHubSum += rt.HubWorldPos
			if not rig.IsFront then
				groundedRearCount += 1
			end
			groundedMass += if rig.IsFront then cal.CornerMassFront else cal.CornerMassRear
		end
	end

	local kneelEngaged = kneelTarget or kneelAlpha > 0.01
	local rootSpeedSps = root.AssemblyLinearVelocity.Magnitude
	local aboveCrawlSpeed = rootSpeedSps >= BusConfig.Tires.CrawlStictionSpeedStudsPerSec
	local crawlStictionActive = groundedCount > 0 and effectiveThrottle <= 0.01 and not aboveCrawlSpeed and math.abs(root.AssemblyAngularVelocity.Y) < 0.18
	local hubCenter = if groundedCount > 0 then groundedHubSum / groundedCount else root.Position
	stictionAnchorPos = if crawlStictionActive then (stictionAnchorPos or hubCenter) else nil
	local anchorErr = if stictionAnchorPos then (hubCenter - stictionAnchorPos) else Vector3.zero

	local earthGStuds = chassisCfg.EarthGravityStudsPerSec2
	local slopeCompTotal = if groundedCount >= 2 then cal.Mass * (cal.Gravity - earthGStuds) * rootCF.LookVector.Y else 0

	local driveOut = BusDrivetrainSim.Step(drivetrainState, {
		Dt = dt,
		GearId = gearId,
		ThrottleInput = throttleInput,
		EffectiveThrottle = effectiveThrottle,
		BlockedByInterlock = blockedByInterlock,
		StaticHoldActive = staticHoldActive,
		IsServiceBraking = isServiceBraking,
		SpeedMps = speedMps,
		LookVectorY = rootCF.LookVector.Y,
		AssemblyMass = cal.Mass,
		GroundedRearCount = groundedRearCount,
	})
	local latGain = math.min(chassisCfg.LateralGripStiffness, 0.82 / dt)
	local holdGain = math.min(chassisCfg.StaticHoldDamping, 0.85 / dt)
	local stictionGain = math.min(chassisCfg.LowSpeedStictionDamping, 0.85 / dt)
	local stictionSpring = chassisCfg.LowSpeedStictionSpring
	local maxStictionErr = chassisCfg.LowSpeedStictionMaxErrorStuds
	local brakeFactor = math.clamp(airPressureBar / airCfg.NormalTargetBar, 0.45, 1.0)

	local totalDynamicLongForce, totalDynamicLatForce = 0, 0
	for _, corner in ipairs(CORNERS) do
		local rig, rt = cornerRigs[corner], runtime[corner]
		if not rig then
			continue
		end
		if not rt.Grounded or rt.NormalForce <= 0 then
			rt.LongForce, rt.LatForce, rig.ForceActuator.Force = 0, 0, Vector3.zero
			continue
		end

		local wheelCF = rootCF * CFrame.Angles(0, rt.SteerRad, 0)
		local gNorm = rt.GroundNormal
		local rawFwd = wheelCF.LookVector - gNorm * wheelCF.LookVector:Dot(gNorm)
		local fwdAxis = if rawFwd.Magnitude > 1e-4 then rawFwd.Unit else wheelCF.LookVector
		local rawRight = fwdAxis:Cross(gNorm)
		local rightAxis = if rawRight.Magnitude > 1e-4 then rawRight.Unit else wheelCF.RightVector
		rt.FwdAxis, rt.RightAxis = fwdAxis, rightAxis

		local hubVel = root:GetVelocityAtPosition(rt.HubWorldPos)
		local vFwd, vLat = hubVel:Dot(fwdAxis), hubVel:Dot(rightAxis)
		rt.SpinAngle = (rt.SpinAngle - (vFwd * dt) / wheelR) % (math.pi * 2)

		local mCorner = if rig.IsFront then cal.CornerMassFront else cal.CornerMassRear
		local massShare = if groundedMass > 1e-4 then (mCorner / groundedMass) else 0.25
		local fLong, fLat = 0, 0

		if staticHoldActive then
			local activeHoldGain = if gentleBrakeHold
				then math.min(airCfg.GentleStopHoldDamping * math.clamp(brakePressure / 0.45, 0.35, 1.0), holdGain)
				else holdGain
			local latErr = if crawlStictionActive then math.clamp(anchorErr:Dot(rightAxis), -maxStictionErr, maxStictionErr) else 0
			local longErr = if hardHoldActive and crawlStictionActive then math.clamp(anchorErr:Dot(fwdAxis), -maxStictionErr, maxStictionErr) else 0
			fLong = mCorner * cal.Gravity * fwdAxis.Y - vFwd * mCorner * activeHoldGain - longErr * mCorner * stictionSpring
			fLat = mCorner * cal.Gravity * rightAxis.Y - vLat * mCorner * stictionGain - latErr * mCorner * stictionSpring
			local maxHold = chassisCfg.StaticHoldFrictionCoeff * rt.NormalForce
			local horizMag = math.sqrt(fLong * fLong + fLat * fLat)
			if horizMag > maxHold and horizMag > 1e-4 then
				local s = maxHold / horizMag
				fLong, fLat = fLong * s, fLat * s
			end
		else
			local slopeLatComp = 0
			if crawlStictionActive then
				local maxLat = chassisCfg.StaticHoldFrictionCoeff * rt.NormalForce
				local latErr = math.clamp(anchorErr:Dot(rightAxis), -maxStictionErr, maxStictionErr)
				fLat = math.clamp(mCorner * cal.Gravity * rightAxis.Y - vLat * mCorner * stictionGain - latErr * mCorner * stictionSpring, -maxLat, maxLat)
			else
				fLat, slopeLatComp = BusTireModel.ComputeLateralForce(rig.IsFront, rt.NormalForce, mCorner, vLat, rightAxis.Y, latGain, cal.Gravity, aboveCrawlSpeed)
			end

			local slopeLongComp = slopeCompTotal * massShare
			local maxStopLong = (math.abs(vFwd) * mCorner / dt) * 0.85
			if isServiceBraking then
				local brakeDecelStuds = (chassisCfg.ServiceBrakeDecelMps2 / metersPerStud) * brakePressure * brakeFactor
				fLong = slopeLongComp - math.sign(vFwd) * math.min(mCorner * brakeDecelStuds, maxStopLong)
			elseif crawlStictionActive and (kneelEngaged or gearId == "N") then
				local longErr = math.clamp(anchorErr:Dot(fwdAxis), -maxStictionErr, maxStictionErr)
				fLong = mCorner * cal.Gravity * fwdAxis.Y - vFwd * mCorner * stictionGain - longErr * mCorner * stictionSpring
			else
				fLong = slopeLongComp - math.sign(vFwd) * math.min(mCorner * driveOut.DragDecelStuds, maxStopLong * 0.5)
				if not rig.IsFront then
					fLong += driveOut.RearDriveForcePerWheel + driveOut.RearGovBrakeForcePerWheel
				end
			end

			local maxLong = (if crawlStictionActive then chassisCfg.StaticHoldFrictionCoeff else chassisCfg.LongitudinalFrictionCoeff) * rt.NormalForce
			fLong = math.clamp(fLong, -maxLong, maxLong)
			totalDynamicLongForce += (fLong - slopeLongComp)
			totalDynamicLatForce += (fLat - slopeLatComp)
		end

		rt.LongForce, rt.LatForce = fLong, fLat
	end

	-- Pass 4: Subtle longitudinal pitch couple (brake dive / accel squat) & roll-center compensation
	if not staticHoldActive and groundedCount == 4 then
		local maxFrontF, maxRearF = cal.StaticFrontForce * suspCfg.MaxWheelForceMultiplier, cal.StaticRearForce * suspCfg.MaxWheelForceMultiplier
		local maxCouple = cal.StaticFrontForce * 0.30

		if math.abs(totalDynamicLongForce) > 1e-3 then
			local pitchScale = if isServiceBraking then suspCfg.BrakePitchTransferScale else suspCfg.AccelPitchTransferScale
			local transfer = math.clamp((totalDynamicLongForce * suspCfg.PitchTransferLeverArmStuds * pitchScale) / (2 * cal.Wheelbase), -maxCouple, maxCouple)
			runtime.FL.NormalForce = math.clamp(runtime.FL.NormalForce + transfer, 0, maxFrontF)
			runtime.FR.NormalForce = math.clamp(runtime.FR.NormalForce + transfer, 0, maxFrontF)
			runtime.RL.NormalForce = math.clamp(runtime.RL.NormalForce - transfer, 0, maxRearF)
			runtime.RR.NormalForce = math.clamp(runtime.RR.NormalForce - transfer, 0, maxRearF)
		end

		local rollReduce = 1 - suspCfg.LateralRollMomentScale
		if rollReduce > 1e-3 and math.abs(totalDynamicLatForce) > 1e-3 then
			local avgTrackStuds = (dims.FrontTrackWidthStuds + dims.RearTrackWidthStuds) * 0.5
			local rollComp = math.clamp((-totalDynamicLatForce * suspCfg.PitchTransferLeverArmStuds * rollReduce) / (2 * avgTrackStuds), -maxCouple, maxCouple)
			runtime.FL.NormalForce = math.clamp(runtime.FL.NormalForce - rollComp, 0, maxFrontF)
			runtime.FR.NormalForce = math.clamp(runtime.FR.NormalForce + rollComp, 0, maxFrontF)
			runtime.RL.NormalForce = math.clamp(runtime.RL.NormalForce - rollComp, 0, maxRearF)
			runtime.RR.NormalForce = math.clamp(runtime.RR.NormalForce + rollComp, 0, maxRearF)
		end
	end

	for _, corner in ipairs(CORNERS) do
		local rig, rt = cornerRigs[corner], runtime[corner]
		if rig and rt.Grounded and rt.NormalForce > 0 then
			rig.ForceActuator.Force = rt.GroundNormal * rt.NormalForce + rt.FwdAxis * rt.LongForce + rt.RightAxis * rt.LatForce
		end
	end

	syncAccum += dt
	if syncAccum >= 0.08 or (isServiceBraking ~= (latestState ~= nil and latestState.Braking)) then
		syncAccum = 0
		if activeBusId then
			Remotes.GetEvent("BusDriveInput"):FireServer(activeBusId, {
				Braking = isServiceBraking,
				Throttle = throttleInput,
				AirPressureBar = airPressureBar,
				AirPressureLow = airPressureBar < airCfg.LowPressureWarningBar,
				SpeedKmh = currentSpeedKmh,
			})
		end
	end
end

local function updateVisualRig()
	if not isSeated or not activeRoot then
		return
	end
	local casterLeanRad = steeringState.CasterLeanRad
	for _, corner in ipairs(CORNERS) do
		local rig, rt = cornerRigs[corner], runtime[corner]
		if rig and rig.VisualMotor then
			if rig.IsFront then
				rig.VisualMotor.Transform = CFrame.new(0, rt.VertOffset, 0)
					* CFrame.Angles(0, rt.SteerRad, 0)
					* CFrame.Angles(0, 0, casterLeanRad)
					* CFrame.Angles(rt.SpinAngle, 0, 0)
			else
				rig.VisualMotor.Transform = CFrame.new(0, rt.VertOffset, 0) * CFrame.Angles(rt.SpinAngle, 0, 0)
			end
		end
	end
	if steerWheelMotor then
		steerWheelMotor.Transform = CFrame.Angles(steeringState.SteeringWheelRad, 0, 0)
	end
end

function ChassisDriveController.SetArrowKeysSuppressed(suppressed: boolean)
	arrowKeysSuppressed = suppressed
end

function ChassisDriveController.RequestCenterSteering()
	if isSeated and not CameraController.IsFreeCam() then
		BusSteeringSim.RequestCenter(steeringState)
	end
end

function ChassisDriveController.GetTelemetry(): TelemetryData
	return {
		SpeedKmh = currentSpeedKmh,
		SteerPos = steeringState.SteerPos,
		Gear = if latestState then latestState.Gear else "N",
		GearDisplay = drivetrainState.GearDisplay,
		Rpm = drivetrainState.SimulatedRpm,
		ParkingBrakeOn = if latestState then latestState.ParkingBrakeOn else true,
		DoorInterlockActive = if latestState then (latestState.FrontDoorOpen or latestState.MiddleDoorOpen) else false,
		KneelActive = if latestState then latestState.KneelActive else false,
		KneelAlpha = kneelAlpha,
		KneelState = kneelState,
		AirPressureBar = airPressureBar,
		AirPressureLow = airPressureBar < BusConfig.AirBrakes.LowPressureWarningBar,
		EmergencyAirLock = emergencyAirLock,
		Braking = currentBraking,
	}
end

function ChassisDriveController.GetAudioTelemetry(): AudioTelemetry
	local shiftPulse = if drivetrainState.ShiftBlendDuration > 1e-4
		then math.clamp(drivetrainState.ShiftBlendRemaining / drivetrainState.ShiftBlendDuration, 0, 1)
		else 0
	return {
		Rpm = drivetrainState.SimulatedRpm,
		ThrottleLoad = drivetrainState.ThrottleSpool,
		SpeedKmh = currentSpeedKmh,
		BrakePressure = drivetrainState.BrakePressure,
		ShiftPulse = shiftPulse,
		BumpImpulse = audioBumpImpulse,
		AutoGear = drivetrainState.AutoGear,
		Gear = if latestState then latestState.Gear else "N",
		IsSeated = isSeated,
	}
end

function ChassisDriveController.OnSeatedChanged(seated: boolean, bus: Model?)
	if not seated then
		zeroAllWheelForces()
	end
	isSeated = seated
	activeBus = bus
	stictionAnchorPos = nil
	activeBusId = if bus then (bus:GetAttribute("BusId") :: string?) else nil
	activeRoot = if bus then (bus.PrimaryPart or (bus:FindFirstChild("ChassisRoot") :: BasePart?)) else nil
	resolveBindings(bus)
	rebuildRaycastParams(bus)
	for _, corner in ipairs(CORNERS) do
		runtime[corner].WasGrounded, runtime[corner].PrevCompression = false, 0
		runtime[corner].PrevSpringLen = BusConfig.Suspension.RestSpringLengthStuds
	end

	if seated and bus then
		local attrAlpha = bus:GetAttribute("KneelAlpha")
		kneelAlpha = if typeof(attrAlpha) == "number" then math.clamp(attrAlpha, 0, 1) else 0
		local attrState = bus:GetAttribute("KneelState")
		if attrState == "Level" or attrState == "Kneeling" or attrState == "Kneeled" or attrState == "Raising" then
			kneelState = attrState
		else
			kneelState = "Level"
		end
	end

	if seated and activeBusId then
		task.spawn(function()
			local ok, snap = pcall(function()
				return Remotes.GetFunction("GetBusState"):InvokeServer(activeBusId)
			end)
			if ok and typeof(snap) == "table" then
				latestState = snap :: BusStateSnapshot
				if latestState and typeof(latestState.AirPressureBar) == "number" then
					airPressureBar = latestState.AirPressureBar
				end
			end
		end)
	else
		currentBraking, wasBraking = false, false
		audioBumpImpulse = 0
		BusSteeringSim.ResetState(steeringState)
		BusDrivetrainSim.ResetState(drivetrainState)
	end
end

function ChassisDriveController.Start()
	if started then
		return
	end
	started = true
	Remotes.GetEvent("BusStateSync").OnClientEvent:Connect(function(snapshot: unknown)
		if typeof(snapshot) == "table" then
			local snap = snapshot :: BusStateSnapshot
			if activeBusId == nil or snap.BusId == activeBusId then
				latestState = snap
			end
		end
	end)
	RunService.PreSimulation:Connect(stepPreSimulation)
	RunService.RenderStepped:Connect(updateVisualRig)
end

return ChassisDriveController
