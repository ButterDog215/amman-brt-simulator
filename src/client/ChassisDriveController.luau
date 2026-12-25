--!strict
--[[
	ChassisDriveController.luau
	Client-side 60 FPS Single-Body Raycast Air-Ride Suspension, Custom Tire Grip,
	Ackermann Steering, Rear-Wheel Diesel Drivetrain & Ground-Locked Visual Wheel Controller:
	  - Exact static corner weight calibration from AssemblyMass + AssemblyCenterOfMass
	    (zero rear sag, zero bouncy oscillation, ~0.65 critical damping ratio)
	  - PreSimulation (dt <= 1/30) 4-wheel raycast air-ride suspension with per-axle
	    anti-roll bar stabilization and smooth ~1.15-stud curbside kneeling (FR, RR)
	  - Custom lateral tire grip (mu_lat ~ 1.25), speed-sensitive Ackermann steering
	    (53 deg inner / 42 deg outer), weighty rear-wheel diesel drivetrain with 1 2 3 D N R
	    gearbox, 4-wheel service braking on S, and zero-creep static hold on 6.5% grades
	  - Ground-locked visual wheels with exact forward-distance spin and 5.5 deg dynamic
	    caster/kingpin lean around each front wheel's local forward axis
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BusConfig = require(Shared:WaitForChild("BusConfig"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local Remotes = require(Shared:WaitForChild("Remotes"))

local CameraController = require(script.Parent:WaitForChild("CameraController"))

type BusStateSnapshot = Remotes.BusStateSnapshot
type CornerId = "FL" | "FR" | "RL" | "RR"

export type TelemetryData = {
	SpeedKmh: number,
	Gear: string,
	ParkingBrakeOn: boolean,
	DoorInterlockActive: boolean,
	KneelActive: boolean,
	AirPressureBar: number,
	AirPressureLow: boolean,
	EmergencyAirLock: boolean,
	Braking: boolean,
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
	SpringLen: number,
	Compression: number,
	NormalForce: number,
	GroundNormal: Vector3,
	HubWorldPos: Vector3,
	VertOffset: number,
	SpinAngle: number,
	SteerRad: number,
}

type SuspensionCalibration = {
	Mass: number,
	Gravity: number,
	StaticFrontForce: number,
	StaticRearForce: number,
	CornerMassFront: number,
	CornerMassRear: number,
	StiffnessFront: number,
	StiffnessRear: number,
	DampingFront: number,
	DampingRear: number,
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

-- Smooth driving & pneumatic state
local currentSteerNorm = 0 -- [-1 (left), +1 (right)]
local kneelAlpha = 0
local airPressureBar = BusConfig.AirBrakes.InitialPressureBar
local emergencyAirLock = false
local wasBraking = false
local currentBraking = false
local currentThrottle = 0
local currentSpeedKmh = 0
local syncAccum = 0
local started = false

local runtime: { [CornerId]: CornerRuntime } = {
	FL = { Grounded = false, SpringLen = BusConfig.Suspension.RestSpringLengthStuds, Compression = 0, NormalForce = 0, GroundNormal = Vector3.yAxis, HubWorldPos = Vector3.zero, VertOffset = 0, SpinAngle = 0, SteerRad = 0 },
	FR = { Grounded = false, SpringLen = BusConfig.Suspension.RestSpringLengthStuds, Compression = 0, NormalForce = 0, GroundNormal = Vector3.yAxis, HubWorldPos = Vector3.zero, VertOffset = 0, SpinAngle = 0, SteerRad = 0 },
	RL = { Grounded = false, SpringLen = BusConfig.Suspension.RestSpringLengthStuds, Compression = 0, NormalForce = 0, GroundNormal = Vector3.yAxis, HubWorldPos = Vector3.zero, VertOffset = 0, SpinAngle = 0, SteerRad = 0 },
	RR = { Grounded = false, SpringLen = BusConfig.Suspension.RestSpringLengthStuds, Compression = 0, NormalForce = 0, GroundNormal = Vector3.yAxis, HubWorldPos = Vector3.zero, VertOffset = 0, SpinAngle = 0, SteerRad = 0 },
}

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
		if att and att:IsA("Attachment") then
			local vf = att:FindFirstChild(`WheelForce_{corner}`)
			if vf and vf:IsA("VectorForce") then
				local visMotor: Motor6D? = nil
				local visMount = bus:FindFirstChild(`WheelVisual{corner}`)
				if visMount then
					local m = visMount:FindFirstChild(`WheelVisualMotor_{corner}`)
					if m and m:IsA("Motor6D") then
						visMotor = m
					end
				end

				cornerRigs[corner] = {
					Corner = corner,
					IsFront = (corner == "FL" or corner == "FR"),
					IsRight = (corner == "FR" or corner == "RR"),
					HubAttachment = att,
					ForceActuator = vf,
					VisualMotor = visMotor,
				}
			end
		end
	end

	local cockpit = bus:FindFirstChild("CockpitMount")
	if cockpit then
		local sw = cockpit:FindFirstChild("SteeringWheel")
		if sw then
			local m = sw:FindFirstChild("SteeringWheelMotor")
			if m and m:IsA("Motor6D") then
				steerWheelMotor = m
			end
		end
	end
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

	local rigFL = cornerRigs.FL
	local rigRL = cornerRigs.RL
	if not rigFL or not rigRL then
		return nil
	end

	local suspCfg = BusConfig.Suspension
	local g = Workspace.Gravity
	local weight = mass * g
	local comLocal = root.CFrame:PointToObjectSpace(root.AssemblyCenterOfMass)

	local frontZ = rigFL.HubAttachment.Position.Z
	local rearZ = rigRL.HubAttachment.Position.Z
	local wheelbase = math.max(math.abs(rearZ - frontZ), 1.0)
	local dFront = math.clamp(math.abs(comLocal.Z - frontZ), 0.1, wheelbase - 0.1)
	local dRear = math.clamp(math.abs(rearZ - comLocal.Z), 0.1, wheelbase - 0.1)

	-- Exact static load per wheel for 100% dead-level equilibrium (zero rear sag)
	local fFront = (weight * (dRear / wheelbase)) * 0.5
	local fRear = (weight * (dFront / wheelbase)) * 0.5
	local mFront = fFront / g
	local mRear = fRear / g

	local targetComp = math.max(suspCfg.TargetStaticCompressionStuds, 0.1)
	local kFront = fFront / targetComp
	local kRear = fRear / targetComp
	local cFront = suspCfg.DampingRatio * 2 * math.sqrt(kFront * mFront)
	local cRear = suspCfg.DampingRatio * 2 * math.sqrt(kRear * mRear)

	local cal: SuspensionCalibration = {
		Mass = mass,
		Gravity = g,
		StaticFrontForce = fFront,
		StaticRearForce = fRear,
		CornerMassFront = mFront,
		CornerMassRear = mRear,
		StiffnessFront = kFront,
		StiffnessRear = kRear,
		DampingFront = cFront,
		DampingRear = cRear,
		ArbFront = kFront * suspCfg.AntiRollRatioFront,
		ArbRear = kRear * suspCfg.AntiRollRatioRear,
	}
	calibration = cal
	return cal
end

local function computeAckermannAnglesRad(steerNorm: number, speedKmh: number): (number, number)
	local chassisCfg = BusConfig.Chassis
	local dims = BusConfig.Dimensions

	local speedFrac = math.clamp(
		(speedKmh - chassisCfg.SteerSpeedSensitivityStartKmh)
			/ math.max(chassisCfg.SteerSpeedSensitivityMaxKmh - chassisCfg.SteerSpeedSensitivityStartKmh, 1),
		0,
		1
	)
	local maxScale = 1 - (1 - chassisCfg.SteerHighSpeedScale) * speedFrac
	local mag = math.abs(steerNorm) * maxScale
	if mag < 0.001 then
		return 0, 0
	end

	local innerRad = math.rad(mag * chassisCfg.MaxInnerSteerAngleDeg)
	local outerRad = math.min(
		math.atan(dims.WheelbaseMeters / (dims.WheelbaseMeters / math.tan(innerRad) + dims.TrackWidthMeters)),
		math.rad(chassisCfg.MaxOuterSteerAngleDeg)
	)

	-- +Y rotation: positive turns LEFT (-X), negative turns RIGHT (+X)
	if steerNorm > 0 then
		return -outerRad, -innerRad
	else
		return innerRad, outerRad
	end
end

local function readDriverInputs(): (number, number, number)
	if not isSeated or CameraController.IsFreeCam() or UserInputService:GetFocusedTextBox() ~= nil then
		return 0, 0, 0
	end

	local throttle = 0
	if UserInputService:IsKeyDown(Enum.KeyCode.W) or UserInputService:IsKeyDown(Enum.KeyCode.Up) then
		throttle = 1
	end

	-- S / Down is strictly 4-wheel service braking (NEVER auto-reverses)
	local brake = 0
	if UserInputService:IsKeyDown(Enum.KeyCode.S) or UserInputService:IsKeyDown(Enum.KeyCode.Down) then
		brake = 1
	end

	local steer = 0
	if UserInputService:IsKeyDown(Enum.KeyCode.D) or UserInputService:IsKeyDown(Enum.KeyCode.Right) then
		steer += 1
	end
	if UserInputService:IsKeyDown(Enum.KeyCode.A) or UserInputService:IsKeyDown(Enum.KeyCode.Left) then
		steer -= 1
	end

	return throttle, brake, steer
end

local function stepPreSimulation(rawDt: number)
	local root = activeRoot
	local bus = activeBus
	if not isSeated or not root or not bus then
		return
	end

	local chassisCfg = BusConfig.Chassis
	local suspCfg = BusConfig.Suspension
	local airCfg = BusConfig.AirBrakes
	local transCfg = BusConfig.Transmission
	local dims = BusConfig.Dimensions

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

	local throttleInput, brakeInput, steerInput = readDriverInputs()

	local gearId: string = if latestState then latestState.Gear else (bus:GetAttribute("Gear") :: string? or "N")
	local parkingBrakeOn: boolean = if latestState
		then latestState.ParkingBrakeOn
		else (bus:GetAttribute("ParkingBrakeOn") == true)
	local doorInterlock: boolean = if latestState
		then (latestState.FrontDoorOpen or latestState.MiddleDoorOpen)
		else (bus:GetAttribute("DoorInterlockActive") == true)
	local kneelActive: boolean = if latestState
		then latestState.KneelActive
		else (bus:GetAttribute("TargetKneel") == true)

	local rootCF = root.CFrame
	local upVec = rootCF.UpVector
	local forwardSpeedSps = rootCF.LookVector:Dot(root.AssemblyLinearVelocity)
	currentSpeedKmh = GameConfig.StudsPerSecToKmh(math.abs(forwardSpeedSps))

	-- Pneumatic air-brake tank simulation (~8.5 bar normal, drains on braking, compressor rebuilds)
	local isServiceBraking = brakeInput > 0.05
	if isServiceBraking and not wasBraking then
		airPressureBar = math.max(0, airPressureBar - airCfg.ServiceBrakeDrainPerPressBar)
	end
	if isServiceBraking then
		airPressureBar = math.max(0, airPressureBar - airCfg.ServiceBrakeDrainPerSecBar * dt)
	elseif airPressureBar < airCfg.NormalTargetBar then
		airPressureBar = math.min(airCfg.NormalTargetBar, airPressureBar + airCfg.CompressorFillRateBarPerSec * dt)
	end
	wasBraking = isServiceBraking

	if airPressureBar <= airCfg.EmergencySpringLockBar then
		emergencyAirLock = true
	elseif emergencyAirLock and airPressureBar >= airCfg.EmergencyReleaseBar then
		emergencyAirLock = false
	end

	-- Smooth steering & Ackermann angles
	local steerRate = if math.abs(steerInput) > 0.01 then chassisCfg.SteerResponseRate else chassisCfg.SteerReturnRate
	local steerAlpha = 1 - math.exp(-steerRate * dt)
	currentSteerNorm = currentSteerNorm + (steerInput - currentSteerNorm) * steerAlpha
	if math.abs(currentSteerNorm) < 0.002 and steerInput == 0 then
		currentSteerNorm = 0
	end
	local steerFL, steerFR = computeAckermannAnglesRad(currentSteerNorm, currentSpeedKmh)
	runtime.FL.SteerRad = steerFL
	runtime.FR.SteerRad = steerFR
	runtime.RL.SteerRad = 0
	runtime.RR.SteerRad = 0

	-- Smooth curbside kneeling interpolation (right-side FR & RR drop by ~1.15 studs)
	local kneelRate = 1 / math.max(suspCfg.KneelTransitionSeconds, 0.2)
	local targetKneelAlpha = if kneelActive then 1 else 0
	if kneelAlpha < targetKneelAlpha then
		kneelAlpha = math.min(targetKneelAlpha, kneelAlpha + kneelRate * dt)
	elseif kneelAlpha > targetKneelAlpha then
		kneelAlpha = math.max(targetKneelAlpha, kneelAlpha - kneelRate * dt)
	end

	-- Pass 1: 4-wheel downward raycasts & vertical air-ride spring + damping forces
	local wheelR = dims.WheelRadiusStuds
	local castUp = suspCfg.CastOriginUpOffsetStuds
	local minLen = suspCfg.MinSpringLengthStuds
	local restLen = suspCfg.RestSpringLengthStuds
	local params = raycastParams :: RaycastParams

	for _, corner in ipairs(CORNERS) do
		local rig = cornerRigs[corner]
		local rt = runtime[corner]
		if not rig then
			rt.Grounded = false
			rt.NormalForce = 0
			rt.Compression = 0
			continue
		end

		local hubPos = rig.HubAttachment.WorldPosition
		rt.HubWorldPos = hubPos

		local kneelDrop = if rig.IsRight then suspCfg.KneelDropStuds * kneelAlpha else 0
		local effectiveFreeLen = suspCfg.FreeSpringLengthStuds - kneelDrop
		local maxRayDist = effectiveFreeLen + wheelR
		local castOrigin = hubPos + upVec * castUp

		local result = Workspace:Raycast(castOrigin, -upVec * maxRayDist, params)
		if result then
			rt.Grounded = true
			rt.GroundNormal = result.Normal

			local springLen = result.Distance - wheelR
			local clampedLen = math.clamp(springLen, minLen, effectiveFreeLen)
			local compression = math.max(0, effectiveFreeLen - springLen)
			rt.SpringLen = clampedLen
			rt.Compression = compression
			rt.VertOffset = restLen - clampedLen

			local hubVel = root:GetVelocityAtPosition(hubPos)
			local vUp = hubVel:Dot(upVec)

			local k = if rig.IsFront then cal.StiffnessFront else cal.StiffnessRear
			local c = if rig.IsFront then cal.DampingFront else cal.DampingRear
			local staticF = if rig.IsFront then cal.StaticFrontForce else cal.StaticRearForce

			local fSpring = k * compression
			local fDamp = -c * vUp
			local fBump = 0
			if springLen < minLen then
				fBump = k * suspCfg.BumpStopMultiplier * (minLen - springLen)
			end

			rt.NormalForce = math.clamp(fSpring + fDamp + fBump, 0, staticF * suspCfg.MaxWheelForceMultiplier)
		else
			rt.Grounded = false
			rt.GroundNormal = upVec
			rt.SpringLen = effectiveFreeLen
			rt.Compression = 0
			rt.NormalForce = 0
			rt.VertOffset = restLen - effectiveFreeLen
		end
	end

	-- Pass 2: Per-axle anti-roll bar stabilization (authentic 2-4 deg roll, never tips, doesn't fight kneeling)
	if runtime.FL.Grounded and runtime.FR.Grounded then
		local arbF = cal.ArbFront * (runtime.FR.Compression - runtime.FL.Compression)
		runtime.FR.NormalForce = math.max(0, runtime.FR.NormalForce + arbF)
		runtime.FL.NormalForce = math.max(0, runtime.FL.NormalForce - arbF)
	end
	if runtime.RL.Grounded and runtime.RR.Grounded then
		local arbR = cal.ArbRear * (runtime.RR.Compression - runtime.RL.Compression)
		runtime.RR.NormalForce = math.max(0, runtime.RR.NormalForce + arbR)
		runtime.RL.NormalForce = math.max(0, runtime.RL.NormalForce - arbR)
	end

	-- Pass 3: Custom lateral tire grip, diesel drivetrain, 4-wheel braking, and zero-creep static hold
	local gearSpec = (transCfg.Gears :: { [string]: BusConfig.GearSpec })[gearId] or transCfg.Gears.N
	local blockedByInterlock = (chassisCfg.DoorOpenThrottleInterlock and doorInterlock) or parkingBrakeOn or emergencyAirLock
	local effectiveThrottle = if blockedByInterlock or isServiceBraking then 0 else throttleInput
	currentThrottle = effectiveThrottle
	currentBraking = isServiceBraking

	local staticHoldActive = parkingBrakeOn
		or emergencyAirLock
		or (chassisCfg.DoorOpenThrottleInterlock and doorInterlock)
		or (isServiceBraking and currentSpeedKmh < chassisCfg.StaticHoldSpeedThresholdKmh)

	local m2s = GameConfig.MetersToStuds
	local gReal = chassisCfg.RealWorldGravityMps2 * m2s
	local excessG = math.max(0, cal.Gravity - gReal)
	local latGain = math.min(chassisCfg.LateralGripStiffness, 0.82 / dt)
	local holdGain = math.min(chassisCfg.StaticHoldDamping, 0.85 / dt)
	local brakeFactor = math.clamp(airPressureBar / airCfg.NormalTargetBar, 0.45, 1.0)

	for _, corner in ipairs(CORNERS) do
		local rig = cornerRigs[corner]
		local rt = runtime[corner]
		if not rig then
			continue
		end

		if not rt.Grounded or rt.NormalForce <= 0 then
			rig.ForceActuator.Force = Vector3.zero
			continue
		end

		local wheelCF = rootCF * CFrame.Angles(0, rt.SteerRad, 0)
		local gNorm = rt.GroundNormal
		local rawFwd = wheelCF.LookVector - gNorm * wheelCF.LookVector:Dot(gNorm)
		local fwdAxis = if rawFwd.Magnitude > 1e-4 then rawFwd.Unit else wheelCF.LookVector
		local rawRight = wheelCF.RightVector - gNorm * wheelCF.RightVector:Dot(gNorm)
		local rightAxis = if rawRight.Magnitude > 1e-4 then rawRight.Unit else wheelCF.RightVector

		local hubVel = root:GetVelocityAtPosition(rt.HubWorldPos)
		local vFwd = hubVel:Dot(fwdAxis)
		local vLat = hubVel:Dot(rightAxis)

		-- Integrate exact ground-rolling spin angle for visual wheel (negative around +X rolls forward)
		rt.SpinAngle = (rt.SpinAngle - (vFwd * dt) / wheelR) % (math.pi * 2)

		local mCorner = if rig.IsFront then cal.CornerMassFront else cal.CornerMassRear
		local fLong = 0
		local fLat = 0

		if staticHoldActive then
			-- Rock-solid zero-creep hold even halfway up the 6.5% overpass
			fLong = mCorner * cal.Gravity * fwdAxis.Y - vFwd * mCorner * holdGain
			fLat = mCorner * cal.Gravity * rightAxis.Y - vLat * mCorner * holdGain

			local maxHold = chassisCfg.StaticHoldFrictionCoeff * rt.NormalForce
			local horizMag = math.sqrt(fLong * fLong + fLat * fLat)
			if horizMag > maxHold and horizMag > 1e-4 then
				local s = maxHold / horizMag
				fLong *= s
				fLat *= s
			end
		else
			-- Compensate excess Roblox gravity (196.2 vs 35.0 studs/s^2) on slopes for true 1g grade feel
			local slopeLongComp = mCorner * excessG * fwdAxis.Y
			local slopeLatComp = mCorner * excessG * rightAxis.Y

			-- Crisp lateral tire cornering force (mu_lat ~ 1.25)
			local maxLat = chassisCfg.LateralFrictionCoeff * rt.NormalForce
			fLat = math.clamp(slopeLatComp - vLat * mCorner * latGain, -maxLat, maxLat)

			-- Longitudinal braking / rear-wheel diesel drive / coasting
			local maxStopLong = (math.abs(vFwd) * mCorner / dt) * 0.85
			if isServiceBraking then
				local brakeDecelSps2 = chassisCfg.ServiceBrakeDecelMps2 * m2s * brakeInput * brakeFactor
				local brakeMag = math.min(mCorner * brakeDecelSps2, maxStopLong)
				fLong = slopeLongComp - math.sign(vFwd) * brakeMag
			elseif gearSpec.Direction == 0 then
				-- Neutral (N): free coast with gentle rolling resistance
				local rollMag = math.min(mCorner * chassisCfg.CoastDragDecelMps2 * 0.4 * m2s, maxStopLong * 0.5)
				fLong = slopeLongComp - math.sign(vFwd) * rollMag
			else
				local dir = gearSpec.Direction
				local maxSps = gearSpec.MaxSpeedStudsPerSec
				local signedSpeed = forwardSpeedSps * dir

				if effectiveThrottle > 0.01 then
					if not rig.IsFront then
						-- Rear-wheel diesel drive (split across RL and RR)
						if signedSpeed < maxSps then
							local speedRatio = math.clamp(math.max(signedSpeed, 0) / math.max(maxSps, 1), 0, 1)
							local torqueCurve = chassisCfg.LowEndTorqueBoost
								- (chassisCfg.LowEndTorqueBoost - chassisCfg.HighSpeedTorqueFloor) * speedRatio
							local govFactor = if speedRatio > 0.92 then math.clamp((1 - speedRatio) / 0.08, 0, 1) else 1
							local driveAccelSps2 = chassisCfg.BaseDriveAccelMps2
								* m2s
								* gearSpec.TorqueMultiplier
								* torqueCurve
								* effectiveThrottle
								* govFactor
							fLong = slopeLongComp + 0.5 * cal.Mass * driveAccelSps2 * dir
						else
							local overSps = signedSpeed - maxSps
							local govBrake = math.min(mCorner * overSps * 4.0, maxStopLong)
							fLong = slopeLongComp - dir * govBrake
						end
					else
						-- Front wheels free-roll under acceleration
						local rollMag = math.min(mCorner * chassisCfg.CoastDragDecelMps2 * 0.25 * m2s, maxStopLong * 0.3)
						fLong = slopeLongComp - math.sign(vFwd) * rollMag
					end
				elseif signedSpeed > maxSps and (gearId == "1" or gearId == "2" or gearId == "3") and not rig.IsFront then
					-- Downhill engine braking in low gears (1, 2, 3)
					local engBrakeMag = math.min(
						mCorner * chassisCfg.EngineBrakeDecelMps2 * gearSpec.TorqueMultiplier * m2s,
						maxStopLong
					)
					fLong = slopeLongComp - dir * engBrakeMag
				else
					-- Smooth diesel coasting drag
					local coastMag = math.min(mCorner * chassisCfg.CoastDragDecelMps2 * m2s, maxStopLong * 0.5)
					fLong = slopeLongComp - math.sign(vFwd) * coastMag
				end
			end

			local maxLong = chassisCfg.LongitudinalFrictionCoeff * rt.NormalForce
			fLong = math.clamp(fLong, -maxLong, maxLong)
		end

		rig.ForceActuator.Force = upVec * rt.NormalForce + fwdAxis * fLong + rightAxis * fLat
	end

	-- Throttled telemetry sync to server (brake lights, kneel auto-cancel, air pressure)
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

	local chassisCfg = BusConfig.Chassis
	-- Dynamic caster/kingpin lean around wheel's local forward axis (+Z back):
	-- Turning LEFT (steerNorm < 0) -> positive Z roll tilts top of tire LEFT (into the turn)
	-- Turning RIGHT (steerNorm > 0) -> negative Z roll tilts top of tire RIGHT (into the turn)
	local casterLeanRad = -currentSteerNorm * math.rad(chassisCfg.MaxDynamicCasterLeanDeg)

	for _, corner in ipairs(CORNERS) do
		local rig = cornerRigs[corner]
		local rt = runtime[corner]
		if rig and rig.VisualMotor then
			if rig.IsFront then
				rig.VisualMotor.Transform = CFrame.new(0, rt.VertOffset, 0)
					* CFrame.Angles(0, rt.SteerRad, 0)
					* CFrame.Angles(0, 0, casterLeanRad)
					* CFrame.Angles(rt.SpinAngle, 0, 0)
			else
				rig.VisualMotor.Transform = CFrame.new(0, rt.VertOffset, 0)
					* CFrame.Angles(rt.SpinAngle, 0, 0)
			end
		end
	end

	-- Smoothly rotate 3D steering wheel in sync with steering input
	if steerWheelMotor then
		local wheelRotRad = -currentSteerNorm * math.rad(chassisCfg.SteeringWheelMaxDeg)
		steerWheelMotor.Transform = CFrame.Angles(wheelRotRad, 0, 0)
	end
end

function ChassisDriveController.GetTelemetry(): TelemetryData
	local gear = if latestState then latestState.Gear else "N"
	local park = if latestState then latestState.ParkingBrakeOn else true
	local doorLock = if latestState then (latestState.FrontDoorOpen or latestState.MiddleDoorOpen) else false
	local kneel = if latestState then latestState.KneelActive else false

	return {
		SpeedKmh = currentSpeedKmh,
		Gear = gear,
		ParkingBrakeOn = park,
		DoorInterlockActive = doorLock,
		KneelActive = kneel,
		AirPressureBar = airPressureBar,
		AirPressureLow = airPressureBar < BusConfig.AirBrakes.LowPressureWarningBar,
		EmergencyAirLock = emergencyAirLock,
		Braking = currentBraking,
	}
end

function ChassisDriveController.OnSeatedChanged(seated: boolean, bus: Model?)
	if not seated then
		zeroAllWheelForces()
	end

	isSeated = seated
	activeBus = bus
	activeBusId = if bus then (bus:GetAttribute("BusId") :: string?) else nil
	activeRoot = if bus then (bus.PrimaryPart or (bus:FindFirstChild("ChassisRoot") :: BasePart?)) else nil
	resolveBindings(bus)
	rebuildRaycastParams(bus)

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
		currentSteerNorm = 0
		currentBraking = false
		currentThrottle = 0
		wasBraking = false
	end
end

function ChassisDriveController.Start()
	if started then
		return
	end
	started = true

	Remotes.GetEvent("BusStateSync").OnClientEvent:Connect(function(snapshot: unknown)
		if typeof(snapshot) ~= "table" then
			return
		end
		local snap = snapshot :: BusStateSnapshot
		if activeBusId == nil or snap.BusId == activeBusId then
			latestState = snap
		end
	end)

	RunService.PreSimulation:Connect(stepPreSimulation)
	RunService.RenderStepped:Connect(updateVisualRig)
end

return ChassisDriveController
