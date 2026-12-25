--!strict
--[[
	ChassisDriveController.luau
	Client-side 60 FPS driving physics & visual rig controller for the Otokar Kent C:
	  - True Ackermann steering (53 deg inner / 42 deg outer) with speed-sensitive smoothing
	  - Rear-engine diesel drivetrain & 1 2 3 D N R gearbox (S = service brake only, never auto-reverses)
	  - Door-open throttle interlock, parking brake hill hold, and curbside kneeling spring sync
	  - Basic pneumatic air-brake pressure simulation (~8.5 bar tank, compressor rebuild, low warning)
	  - 60 FPS visual wheel spin + proportional dynamic caster/kingpin lean (5.5 deg) & compression camber
	  - 60 FPS 3D steering wheel rotation synced to steering angle
	  - Cleanly pauses driving inputs while FreeCam is active without snapping the bus
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BusConfig = require(Shared:WaitForChild("BusConfig"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local Remotes = require(Shared:WaitForChild("Remotes"))

local CameraController = require(script.Parent:WaitForChild("CameraController"))

type BusStateSnapshot = Remotes.BusStateSnapshot
type GearId = BusConfig.GearId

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

type WheelBindings = {
	MotorFL: HingeConstraint?,
	MotorFR: HingeConstraint?,
	MotorRL: HingeConstraint?,
	MotorRR: HingeConstraint?,
	SteerFL: HingeConstraint?,
	SteerFR: HingeConstraint?,
	SpringFL: SpringConstraint?,
	SpringFR: SpringConstraint?,
	SpringRL: SpringConstraint?,
	SpringRR: SpringConstraint?,
	PhysFL: BasePart?,
	PhysFR: BasePart?,
	PhysRL: BasePart?,
	PhysRR: BasePart?,
	VisMotorFL: Motor6D?,
	VisMotorFR: Motor6D?,
	VisMotorRL: Motor6D?,
	VisMotorRR: Motor6D?,
	SteerWheelMotor: Motor6D?,
}

local ChassisDriveController = {}

local isSeated = false
local activeBus: Model? = nil
local activeBusId: string? = nil
local activeRoot: BasePart? = nil
local bindings: WheelBindings = {}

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

-- Visual wheel spin accumulators (radians)
local spinAngles = { FL = 0, FR = 0, RL = 0, RR = 0 }
local syncAccum = 0
local started = false

local function resolveBindings(bus: Model?): WheelBindings
	if not bus then
		return {}
	end
	local phys = bus:FindFirstChild("ChassisPhysics")
	local cockpit = bus:FindFirstChild("CockpitMount")

	local function getConstraint(name: string): HingeConstraint?
		if not phys then
			return nil
		end
		local inst = phys:FindFirstChild(name)
		return if inst and inst:IsA("HingeConstraint") then inst else nil
	end

	local function getSpring(name: string): SpringConstraint?
		if not phys then
			return nil
		end
		local inst = phys:FindFirstChild(name)
		return if inst and inst:IsA("SpringConstraint") then inst else nil
	end

	local function getPart(name: string): BasePart?
		if not phys then
			return nil
		end
		local inst = phys:FindFirstChild(name)
		return if inst and inst:IsA("BasePart") then inst else nil
	end

	local function getVisualMotor(mountName: string, motorName: string): Motor6D?
		local mount = bus:FindFirstChild(mountName)
		if not mount then
			return nil
		end
		local m = mount:FindFirstChild(motorName)
		return if m and m:IsA("Motor6D") then m else nil
	end

	local steerWheelMotor: Motor6D? = nil
	if cockpit then
		local sw = cockpit:FindFirstChild("SteeringWheel")
		if sw then
			local m = sw:FindFirstChild("SteeringWheelMotor")
			if m and m:IsA("Motor6D") then
				steerWheelMotor = m
			end
		end
	end

	return {
		MotorFL = getConstraint("WheelMotor_FL"),
		MotorFR = getConstraint("WheelMotor_FR"),
		MotorRL = getConstraint("WheelMotor_RL"),
		MotorRR = getConstraint("WheelMotor_RR"),
		SteerFL = getConstraint("SteerServo_FL"),
		SteerFR = getConstraint("SteerServo_FR"),
		SpringFL = getSpring("Spring_FL"),
		SpringFR = getSpring("Spring_FR"),
		SpringRL = getSpring("Spring_RL"),
		SpringRR = getSpring("Spring_RR"),
		PhysFL = getPart("WheelPhys_FL"),
		PhysFR = getPart("WheelPhys_FR"),
		PhysRL = getPart("WheelPhys_RL"),
		PhysRR = getPart("WheelPhys_RR"),
		VisMotorFL = getVisualMotor("WheelVisualFL", "WheelVisualMotor_FL"),
		VisMotorFR = getVisualMotor("WheelVisualFR", "WheelVisualMotor_FR"),
		VisMotorRL = getVisualMotor("WheelVisualRL", "WheelVisualMotor_RL"),
		VisMotorRR = getVisualMotor("WheelVisualRR", "WheelVisualMotor_RR"),
		SteerWheelMotor = steerWheelMotor,
	}
end

local function computeAckermannAnglesDeg(steerNorm: number, speedKmh: number): (number, number)
	local chassisCfg = BusConfig.Chassis
	local dims = BusConfig.Dimensions

	-- Speed-sensitive steering limit so highway driving stays stable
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

	local innerDeg = mag * chassisCfg.MaxInnerSteerAngleDeg
	local innerRad = math.rad(innerDeg)
	local tanInner = math.tan(innerRad)

	-- Exact Ackermann outer angle: atan(L / (L / tan(inner) + Track))
	local outerRad = math.atan(dims.WheelbaseMeters / (dims.WheelbaseMeters / tanInner + dims.TrackWidthMeters))
	local outerDeg = math.min(math.deg(outerRad), chassisCfg.MaxOuterSteerAngleDeg)

	-- Hinge axis = +Y: positive TargetAngle turns LEFT (-X), negative TargetAngle turns RIGHT (+X)
	if steerNorm > 0 then
		-- Turning RIGHT: FR is inner, FL is outer
		return -outerDeg, -innerDeg
	else
		-- Turning LEFT: FL is inner, FR is outer
		return innerDeg, outerDeg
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

	-- S / Down is strictly service braking (NEVER auto-reverses)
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

local function stepPhysics(dt: number)
	local root = activeRoot
	local bus = activeBus
	if not isSeated or not root or not bus then
		return
	end

	local dims = BusConfig.Dimensions
	local chassisCfg = BusConfig.Chassis
	local suspCfg = BusConfig.Suspension
	local airCfg = BusConfig.AirBrakes
	local transCfg = BusConfig.Transmission

	local throttleInput, brakeInput, steerInput = readDriverInputs()

	-- Authoritative states (from latest replicated snapshot with model attribute fallback)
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

	local forwardSpeedSps = root.CFrame.LookVector:Dot(root.AssemblyLinearVelocity)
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

	-- Smooth steering & Ackermann servo actuation
	local steerRate = if math.abs(steerInput) > 0.01 then chassisCfg.SteerResponseRate else chassisCfg.SteerReturnRate
	local steerAlpha = 1 - math.exp(-steerRate * dt)
	currentSteerNorm = currentSteerNorm + (steerInput - currentSteerNorm) * steerAlpha
	if math.abs(currentSteerNorm) < 0.002 and steerInput == 0 then
		currentSteerNorm = 0
	end

	local leftAngleDeg, rightAngleDeg = computeAckermannAnglesDeg(currentSteerNorm, currentSpeedKmh)
	if bindings.SteerFL then
		bindings.SteerFL.TargetAngle = leftAngleDeg
	end
	if bindings.SteerFR then
		bindings.SteerFR.TargetAngle = rightAngleDeg
	end

	-- Curbside kneeling smooth spring actuation (right-side FR & RR springs)
	local kneelRate = 1 / math.max(suspCfg.KneelTransitionSeconds, 0.2)
	local targetKneelAlpha = if kneelActive then 1 else 0
	if kneelAlpha < targetKneelAlpha then
		kneelAlpha = math.min(targetKneelAlpha, kneelAlpha + kneelRate * dt)
	elseif kneelAlpha > targetKneelAlpha then
		kneelAlpha = math.max(targetKneelAlpha, kneelAlpha - kneelRate * dt)
	end
	local rightFreeLen = suspCfg.FreeLengthStuds - suspCfg.KneelSpringDropStuds * kneelAlpha
	if bindings.SpringFR then
		bindings.SpringFR.FreeLength = rightFreeLen
	end
	if bindings.SpringRR then
		bindings.SpringRR.FreeLength = rightFreeLen
	end
	if bindings.SpringFL then
		bindings.SpringFL.FreeLength = suspCfg.FreeLengthStuds
	end
	if bindings.SpringRL then
		bindings.SpringRL.FreeLength = suspCfg.FreeLengthStuds
	end

	-- Drivetrain & Braking computation
	local gearSpec = (transCfg.Gears :: { [string]: BusConfig.GearSpec })[gearId] or transCfg.Gears.N
	local blockedByInterlock = (chassisCfg.DoorOpenThrottleInterlock and doorInterlock) or parkingBrakeOn or emergencyAirLock
	local effectiveThrottle = if blockedByInterlock or isServiceBraking then 0 else throttleInput
	currentThrottle = effectiveThrottle
	currentBraking = isServiceBraking

	local wheelR = dims.WheelRadiusStuds
	local frontTorque = 0
	local frontOmega = 0
	local rearTorque = 0
	local rearOmega = 0

	if parkingBrakeOn or emergencyAirLock then
		frontTorque = airCfg.ParkingBrakeTorque * 0.45
		rearTorque = airCfg.ParkingBrakeTorque
		frontOmega = 0
		rearOmega = 0
	elseif chassisCfg.DoorOpenThrottleInterlock and doorInterlock then
		frontTorque = airCfg.DoorInterlockHoldTorque * 0.45
		rearTorque = airCfg.DoorInterlockHoldTorque
		frontOmega = 0
		rearOmega = 0
	elseif isServiceBraking then
		local brakeFactor = math.clamp(airPressureBar / airCfg.NormalTargetBar, 0.45, 1.0)
		local brakeTorque = airCfg.MaxServiceBrakeTorque * brakeInput * brakeFactor
		frontTorque = brakeTorque * 0.52
		rearTorque = brakeTorque * 0.65
		frontOmega = 0
		rearOmega = 0
	elseif gearSpec.Direction == 0 then
		-- Neutral (N): free-rolling
		frontTorque = 0
		rearTorque = 0
	else
		-- Active Drive (1, 2, 3, D) or Reverse (R)
		local maxSps = gearSpec.MaxSpeedStudsPerSec
		local dir = gearSpec.Direction -- +1 forward, -1 reverse
		local signedSpeedAlongGear = forwardSpeedSps * dir

		if effectiveThrottle > 0.01 then
			-- Low-end diesel torque boost for effortless 6.5% overpass climbs, tapering near top speed
			local speedRatio = math.clamp(math.max(signedSpeedAlongGear, 0) / math.max(maxSps, 1), 0, 1)
			local torqueCurve = chassisCfg.LowEndTorqueBoost - (chassisCfg.LowEndTorqueBoost - 0.72) * speedRatio
			rearTorque = chassisCfg.BaseDriveTorque * gearSpec.TorqueMultiplier * torqueCurve * effectiveThrottle
			-- Negative angular velocity around +X drives forward (-Z); positive drives reverse (+Z)
			rearOmega = -(dir * maxSps) / wheelR
		elseif signedSpeedAlongGear > maxSps and (gearId == "1" or gearId == "2" or gearId == "3") then
			-- Downhill engine braking in low gears (1, 2, 3)
			rearTorque = chassisCfg.EngineBrakeTorque * gearSpec.TorqueMultiplier
			rearOmega = -(dir * maxSps) / wheelR
		else
			-- Smooth diesel coasting drag
			rearTorque = chassisCfg.CoastDragTorque
			rearOmega = 0
		end
	end

	if bindings.MotorFL then
		bindings.MotorFL.MotorMaxTorque = frontTorque
		bindings.MotorFL.AngularVelocity = frontOmega
	end
	if bindings.MotorFR then
		bindings.MotorFR.MotorMaxTorque = frontTorque
		bindings.MotorFR.AngularVelocity = frontOmega
	end
	if bindings.MotorRL then
		bindings.MotorRL.MotorMaxTorque = rearTorque
		bindings.MotorRL.AngularVelocity = rearOmega
	end
	if bindings.MotorRR then
		bindings.MotorRR.MotorMaxTorque = rearTorque
		bindings.MotorRR.AngularVelocity = rearOmega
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

local function updateVisualRig(dt: number)
	if not isSeated or not activeRoot then
		return
	end

	local chassisCfg = BusConfig.Chassis
	local suspCfg = BusConfig.Suspension
	local maxLeanRad = math.rad(chassisCfg.MaxDynamicCasterLeanDeg)
	local camberPerStudRad = math.rad(chassisCfg.CompressionCamberDegPerStud)

	-- Dynamic caster/kingpin lean: top of front wheels leans into the turn (up to 5.5 deg at full lock)
	local casterLeanRad = -currentSteerNorm * maxLeanRad

	local function updateCornerVisual(
		corner: "FL" | "FR" | "RL" | "RR",
		physWheel: BasePart?,
		visMotor: Motor6D?,
		spring: SpringConstraint?,
		isFront: boolean,
		isRight: boolean
	)
		if not physWheel or not visMotor then
			return
		end
		-- Read true angular velocity around wheel's local X axle
		local localAngVel = physWheel.CFrame:VectorToObjectSpace(physWheel.AssemblyAngularVelocity)
		spinAngles[corner] = (spinAngles[corner] + localAngVel.X * dt) % (math.pi * 2)

		if isFront then
			local compression = if spring then math.max(0, suspCfg.RideHeightStuds - spring.CurrentLength) else 0
			local compCamberRad = (if isRight then 1 else -1) * compression * camberPerStudRad
			visMotor.Transform = CFrame.Angles(0, 0, casterLeanRad + compCamberRad) * CFrame.Angles(spinAngles[corner], 0, 0)
		else
			visMotor.Transform = CFrame.Angles(spinAngles[corner], 0, 0)
		end
	end

	updateCornerVisual("FL", bindings.PhysFL, bindings.VisMotorFL, bindings.SpringFL, true, false)
	updateCornerVisual("FR", bindings.PhysFR, bindings.VisMotorFR, bindings.SpringFR, true, true)
	updateCornerVisual("RL", bindings.PhysRL, bindings.VisMotorRL, bindings.SpringRL, false, false)
	updateCornerVisual("RR", bindings.PhysRR, bindings.VisMotorRR, bindings.SpringRR, false, true)

	-- Smoothly rotate 3D steering wheel in sync with steering angle
	if bindings.SteerWheelMotor then
		local wheelRotRad = -currentSteerNorm * math.rad(chassisCfg.SteeringWheelMaxDeg)
		bindings.SteerWheelMotor.Transform = CFrame.Angles(wheelRotRad, 0, 0)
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
	isSeated = seated
	activeBus = bus
	activeBusId = if bus then (bus:GetAttribute("BusId") :: string?) else nil
	activeRoot = if bus then (bus.PrimaryPart or (bus:FindFirstChild("ChassisRoot") :: BasePart?)) else nil
	bindings = resolveBindings(bus)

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

	RunService.Heartbeat:Connect(stepPhysics)
	RunService.RenderStepped:Connect(updateVisualRig)
end

return ChassisDriveController
