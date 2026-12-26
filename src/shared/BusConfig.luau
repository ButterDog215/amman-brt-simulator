--!strict
--[[
	BusConfig.luau
	Multi-bus vehicle preset registry (default: 1:1 factory King Long XMQ6127AGW),
	Single-Body Raycast Air-Ride chassis tuning, air-brake & 6-speed gearbox tables,
	unified MSFS-style Actions/Keybinds, 3-mode Camera config, 3D Audio slots,
	and swap-ready Branding isolation layer.
]]

local GameConfig = require(script.Parent.GameConfig)

local m2s = GameConfig.MetersToStuds
local kmh2sps = GameConfig.KmhToStudsPerSec

export type GearId = "1" | "2" | "3" | "D" | "N" | "R"

export type GearSpec = {
	Id: GearId,
	Label: string,
	Direction: number,
	MaxAutoGear: number,
	MaxSpeedKmh: number,
	MaxSpeedStudsPerSec: number,
	TorqueMultiplier: number,
}

export type AutoGearSpec = {
	GearNumber: number,
	MinKmh: number,
	UpshiftKmh: number,
	DownshiftKmh: number,
	LaunchAccelMps2: number,
	PeakAccelMps2: number,
	MinRpm: number,
	ShiftRpm: number,
}

export type BusActionId =
	"ToggleFrontDoor"
	| "ToggleMiddleDoor"
	| "ToggleHeadlights"
	| "ToggleInteriorLights"
	| "ToggleHazards"
	| "LeftIndicator"
	| "RightIndicator"
	| "ToggleParkingBrake"
	| "ToggleKneel"
	| "ToggleWipers"
	| "Horn"
	| "Gear1"
	| "Gear2"
	| "Gear3"
	| "GearD"
	| "GearN"
	| "GearR"
	| "CycleCamera"
	| "ToggleFreeCam"
	| "CycleMirrors"
	| "ToggleTooltips"
	| "CenterSteering"
	| "ToggleSeatAdjust"

export type CameraModeId = "DriverPOV" | "ExteriorOrbit" | "FreeCam"

export type MirrorModeId = "Both" | "RightOnly" | "Off"

export type KneelStateId = "Level" | "Kneeling" | "Kneeled" | "Raising"

export type SpeedCurvePoint = {
	SpeedKmh: number,
	Scale: number,
}

export type SteeringConfig = {
	MaxInnerSteerAngleDeg: number,
	MaxOuterSteerAngleDeg: number,
	SpeedLockCurve: { SpeedCurvePoint },
	LockUnwindRate: number,
	TurnInSpeedStartKmh: number,
	TurnInSpeedMaxKmh: number,
	TurnInHighSpeedScale: number,
	CounterSteerRateMultiplier: number,
}

export type TiresConfig = {
	FrontLateralMu: number,
	RearLateralMu: number,
	CrawlStictionSpeedStudsPerSec: number,
}

export type KneelConfig = {
	KeyCode: Enum.KeyCode,
	DropMeters: number,
	DropStuds: number,
	KneelDuration: number,
	RaiseDuration: number,
	MaxActivateSpeedKmh: number,
	AutoUnkneelSpeedKmh: number,
	AirPressureCostBar: number,
}

export type KeybindEntry = {
	Action: BusActionId,
	DefaultKey: Enum.KeyCode,
	DisplayName: string,
	Category: "Doors" | "Lights" | "Systems" | "Transmission" | "Camera" | "UI",
	HoldToActivate: boolean,
}

export type AudioCueSpec = {
	SoundId: string,
	BaseVolume: number,
	PitchMin: number,
	PitchMax: number,
	RollOffMaxDistance: number,
	RollOffMinDistance: number,
	Looped: boolean,
	BaseRpm: number?,
	PlaybackRegionMin: number?,
	PlaybackRegionMax: number?,
	LoopRegionMin: number?,
	LoopRegionMax: number?,
}

local function makeKeybind(
	action: BusActionId,
	key: Enum.KeyCode,
	displayName: string,
	category: "Doors" | "Lights" | "Systems" | "Transmission" | "Camera" | "UI",
	hold: boolean?
): KeybindEntry
	return table.freeze({
		Action = action,
		DefaultKey = key,
		DisplayName = displayName,
		Category = category,
		HoldToActivate = hold == true,
	})
end

-- Factory 1:1 King Long XMQ6127AGW dimensions (meters; 1 stud = 0.28 m)
-- Roblox bus local axes: +X Right (curb/doors), +Y Up, -Z Forward (front bumper), +Z Aft
local KL_LENGTH_M = 11.98 -- 42.79 studs
local KL_WIDTH_M = 2.55 -- 9.11 studs
local KL_HEIGHT_M = 3.09 -- 11.04 studs (including rooftop AC pod)
local KL_ROOF_CROWN_M = 2.86 -- 10.21 studs (body roof crown beneath AC pod)
local KL_AC_POD_H_M = KL_HEIGHT_M - KL_ROOF_CROWN_M -- 0.23 m (0.82 studs)
local KL_GROUND_CLEARANCE_M = 0.30 -- 1.07 studs (lower skirt; 7 deg approach/departure)
local KL_LOW_FLOOR_M = 0.34 -- 1.21 studs (front/mid low-entry aisle)
local KL_KNEEL_DROP_M = 0.052 -- ~0.186 studs right-side ECAS kneel (~1.8-2.2 deg curb tilt with high-CoM roll amplification)
local KL_WHEELBASE_M = 6.00 -- 21.43 studs
local KL_FRONT_OVERHANG_M = 2.67 -- 9.54 studs -> Front Axle at +3.32 m forward (Roblox Z = -3.32 m)
local KL_REAR_OVERHANG_M = 3.31 -- 11.82 studs -> Rear Axle at -2.68 m aft (Roblox Z = +2.68 m)
local KL_FRONT_AXLE_FWD_M = (KL_LENGTH_M * 0.5) - KL_FRONT_OVERHANG_M -- +3.32 m (+11.86 studs)
local KL_REAR_AXLE_FWD_M = -(KL_LENGTH_M * 0.5) + KL_REAR_OVERHANG_M -- -2.68 m (-9.57 studs)
local KL_FRONT_TRACK_M = 2.102 -- 7.51 studs (front tire centers at +/-1.051 m)
local KL_REAR_TRACK_M = 1.860 -- 6.64 studs (rear dual-wheel centers at +/-0.930 m)
local KL_TIRE_DIAMETER_M = 0.96 -- 3.43 studs (22.5" city bus tire)
local KL_WHEEL_RADIUS_M = KL_TIRE_DIAMETER_M * 0.5 -- 0.48 m (1.714 studs)
local KL_TIRE_WIDTH_M = 0.275 -- 0.98 studs (single tire width)
local KL_REAR_DUAL_SPACING_M = 0.31 -- 1.11 studs (center-to-center dual rear spacing)
local KL_REAR_DUAL_WIDTH_M = KL_REAR_DUAL_SPACING_M + KL_TIRE_WIDTH_M -- 0.585 m (2.09 studs; outer sidewall at +/-1.2225 m, ~5.25 cm inside 2.55 m body)
local KL_TURNING_RADIUS_M = 11.0 -- 39.29 studs
local KL_DOOR_HEIGHT_M = 2.06 -- 7.36 studs (clears R15 adult avatars cleanly)
local KL_FRONT_DOOR_START_M = 4.35 -- +4.35 m to +5.60 m forward of body center
local KL_FRONT_DOOR_END_M = 5.60
local KL_FRONT_DOOR_W_M = KL_FRONT_DOOR_END_M - KL_FRONT_DOOR_START_M -- 1.25 m (4.46 studs)
local KL_FRONT_DOOR_CENTER_M = (KL_FRONT_DOOR_START_M + KL_FRONT_DOOR_END_M) * 0.5 -- +4.975 m
local KL_MID_DOOR_START_M = -0.48 -- -0.48 m to +0.77 m from body center
local KL_MID_DOOR_END_M = 0.77
local KL_MID_DOOR_W_M = KL_MID_DOOR_END_M - KL_MID_DOOR_START_M -- 1.25 m (4.46 studs)
local KL_MID_DOOR_CENTER_M = (KL_MID_DOOR_START_M + KL_MID_DOOR_END_M) * 0.5 -- +0.145 m
local KL_HALF_L_M = KL_LENGTH_M * 0.5 -- 5.99 m
local KL_HALF_W_M = KL_WIDTH_M * 0.5 -- 1.275 m

local KING_LONG_PRESET = table.freeze({
	ModelId = "KingLong_XMQ6127AGW",
	ModelName = "KingLong_XMQ6127AGW_Bus",
	DefaultBusId = "KingLong_Test_01",
	DisplayName = "King Long XMQ6127AGW",
	Manufacturer = "King Long",

	Dimensions = table.freeze({
		LengthMeters = KL_LENGTH_M,
		WidthMeters = KL_WIDTH_M,
		HeightMeters = KL_HEIGHT_M,
		RoofCrownHeightMeters = KL_ROOF_CROWN_M,
		AcPodHeightMeters = KL_AC_POD_H_M,
		GroundClearanceMeters = KL_GROUND_CLEARANCE_M,
		LowFloorSillHeightMeters = KL_LOW_FLOOR_M,
		KneeledSillHeightMeters = KL_LOW_FLOOR_M - KL_KNEEL_DROP_M,
		WheelbaseMeters = KL_WHEELBASE_M,
		FrontOverhangMeters = KL_FRONT_OVERHANG_M,
		RearOverhangMeters = KL_REAR_OVERHANG_M,
		FrontAxleFromCenterMeters = KL_FRONT_AXLE_FWD_M,
		RearAxleFromCenterMeters = KL_REAR_AXLE_FWD_M,
		FrontTrackWidthMeters = KL_FRONT_TRACK_M,
		RearTrackWidthMeters = KL_REAR_TRACK_M,
		TrackWidthMeters = KL_FRONT_TRACK_M, -- Backward-compatible alias
		TireDiameterMeters = KL_TIRE_DIAMETER_M,
		WheelRadiusMeters = KL_WHEEL_RADIUS_M,
		TireWidthMeters = KL_TIRE_WIDTH_M,
		RearDualSpacingMeters = KL_REAR_DUAL_SPACING_M,
		RearDualTireWidthMeters = KL_REAR_DUAL_WIDTH_M,
		TurningRadiusMeters = KL_TURNING_RADIUS_M,
		ApproachAngleDeg = 7.0,
		DepartureAngleDeg = 7.0,
		DoorHeightMeters = KL_DOOR_HEIGHT_M,
		FrontDoorWidthMeters = KL_FRONT_DOOR_W_M,
		FrontDoorStartFromCenterMeters = KL_FRONT_DOOR_START_M,
		FrontDoorEndFromCenterMeters = KL_FRONT_DOOR_END_M,
		FrontDoorCenterFromCenterMeters = KL_FRONT_DOOR_CENTER_M,
		MidDoorWidthMeters = KL_MID_DOOR_W_M,
		MidDoorStartFromCenterMeters = KL_MID_DOOR_START_M,
		MidDoorEndFromCenterMeters = KL_MID_DOOR_END_M,
		MidDoorCenterFromCenterMeters = KL_MID_DOOR_CENTER_M,

		LengthStuds = m2s(KL_LENGTH_M),
		WidthStuds = m2s(KL_WIDTH_M),
		HeightStuds = m2s(KL_HEIGHT_M),
		RoofCrownHeightStuds = m2s(KL_ROOF_CROWN_M),
		AcPodHeightStuds = m2s(KL_AC_POD_H_M),
		GroundClearanceStuds = m2s(KL_GROUND_CLEARANCE_M),
		LowFloorSillHeightStuds = m2s(KL_LOW_FLOOR_M),
		KneeledSillHeightStuds = m2s(KL_LOW_FLOOR_M - KL_KNEEL_DROP_M),
		WheelbaseStuds = m2s(KL_WHEELBASE_M),
		FrontOverhangStuds = m2s(KL_FRONT_OVERHANG_M),
		RearOverhangStuds = m2s(KL_REAR_OVERHANG_M),
		FrontAxleFromCenterStuds = m2s(KL_FRONT_AXLE_FWD_M),
		RearAxleFromCenterStuds = m2s(KL_REAR_AXLE_FWD_M),
		FrontTrackWidthStuds = m2s(KL_FRONT_TRACK_M),
		RearTrackWidthStuds = m2s(KL_REAR_TRACK_M),
		TrackWidthStuds = m2s(KL_FRONT_TRACK_M), -- Backward-compatible alias
		TireDiameterStuds = m2s(KL_TIRE_DIAMETER_M),
		WheelRadiusStuds = m2s(KL_WHEEL_RADIUS_M),
		TireWidthStuds = m2s(KL_TIRE_WIDTH_M),
		RearDualSpacingStuds = m2s(KL_REAR_DUAL_SPACING_M),
		RearDualTireWidthStuds = m2s(KL_REAR_DUAL_WIDTH_M),
		TurningRadiusStuds = m2s(KL_TURNING_RADIUS_M),
		DoorHeightStuds = m2s(KL_DOOR_HEIGHT_M),
		FrontDoorWidthStuds = m2s(KL_FRONT_DOOR_W_M),
		FrontDoorStartFromCenterStuds = m2s(KL_FRONT_DOOR_START_M),
		FrontDoorEndFromCenterStuds = m2s(KL_FRONT_DOOR_END_M),
		FrontDoorCenterFromCenterStuds = m2s(KL_FRONT_DOOR_CENTER_M),
		MidDoorWidthStuds = m2s(KL_MID_DOOR_W_M),
		MidDoorStartFromCenterStuds = m2s(KL_MID_DOOR_START_M),
		MidDoorEndFromCenterStuds = m2s(KL_MID_DOOR_END_M),
		MidDoorCenterFromCenterStuds = m2s(KL_MID_DOOR_CENTER_M),
	}),

	Performance = table.freeze({
		MaxSpeedKmh = 80.0,
		MinTurningRadiusMeters = KL_TURNING_RADIUS_M,
		MinGradeabilityPercent = 30.0,
		FuelTankLiters = 300,
		SeatedPassengers = 29,
		MaxPassengers = 85,
	}),

	-- Ground-relative Roblox local offsets (+X Right, +Y Up from ground Y=0, -Z Forward)
	-- Audio anchors are relative to ChassisRoot (which sits at Y = LowFloorSillHeightStuds)
	Anchors = table.freeze({
		DriverSeatOffset = Vector3.new(-m2s(0.72), m2s(KL_LOW_FLOOR_M + 0.54), -m2s(KL_HALF_L_M - 1.52)),
		DriverSeatBaseOffset = Vector3.new(-m2s(0.72), m2s(KL_LOW_FLOOR_M + 0.225), -m2s(KL_HALF_L_M - 1.52)),
		DashCenterOffset = Vector3.new(-m2s(0.48), m2s(KL_LOW_FLOOR_M + 0.78), -m2s(KL_HALF_L_M - 0.76)),
		DashBodyOffset = Vector3.new(-m2s(0.48), m2s(KL_LOW_FLOOR_M + 0.48), -m2s(KL_HALF_L_M - 0.70)),
		SteeringColumnOffset = Vector3.new(-m2s(0.72), m2s(KL_LOW_FLOOR_M + 0.56), -m2s(KL_HALF_L_M - 0.94)),
		LeftMirrorOffset = Vector3.new(-m2s(1.48), m2s(2.08), -m2s(KL_HALF_L_M - 0.12)),
		RightMirrorOffset = Vector3.new(m2s(1.48), m2s(2.08), -m2s(KL_HALF_L_M - 0.12)),
		HeadlightXStuds = m2s(KL_HALF_W_M - 0.38),
		IndicatorXStuds = m2s(KL_HALF_W_M - 0.16),
		FrontLampYStuds = m2s(KL_LOW_FLOOR_M + 0.46),
		RearLampYStuds = m2s(KL_LOW_FLOOR_M + 0.62),
		Audio = table.freeze({
			Engine = Vector3.new(-m2s(0.65), m2s(0.55), m2s(KL_HALF_L_M - 1.60)),
			Cabin = Vector3.new(0, m2s(2.05), -m2s(0.40)),
			Brake = Vector3.new(0, -m2s(0.04), -m2s((KL_FRONT_AXLE_FWD_M + KL_REAR_AXLE_FWD_M) * 0.5)),
			KneelRight = Vector3.new(m2s(KL_HALF_W_M - 0.18), -m2s(0.04), -m2s((KL_FRONT_AXLE_FWD_M + KL_REAR_AXLE_FWD_M) * 0.5)),
			FrontDoor = Vector3.new(m2s(KL_HALF_W_M - 0.18), m2s(KL_DOOR_HEIGHT_M), -m2s(KL_FRONT_DOOR_CENTER_M)),
			MidDoor = Vector3.new(m2s(KL_HALF_W_M - 0.18), m2s(KL_DOOR_HEIGHT_M), -m2s(KL_MID_DOOR_CENTER_M)),
			Cockpit = Vector3.new(-m2s(0.60), m2s(0.85), -m2s(KL_HALF_L_M - 0.85)),
		}),
	}),

	-- Per-vehicle ECAS right-side (+X curb) air-suspension kneeling spec
	Kneel = table.freeze({
		KeyCode = Enum.KeyCode.K,
		DropMeters = KL_KNEEL_DROP_M,
		DropStuds = m2s(KL_KNEEL_DROP_M),
		KneelDuration = 1.4,
		RaiseDuration = 1.8,
		MaxActivateSpeedKmh = 5.0,
		AutoUnkneelSpeedKmh = 6.0,
		AirPressureCostBar = 0.25,
	}) :: KneelConfig,

	-- Per-vehicle speed-sensitive steering lock taper (full 11.0 m / 53.5 deg lock up to 14 km/h)
	Steering = table.freeze({
		MaxInnerSteerAngleDeg = 53.5,
		MaxOuterSteerAngleDeg = 42.5,
		SpeedLockCurve = table.freeze({
			table.freeze({ SpeedKmh = 0.0, Scale = 1.00 }),
			table.freeze({ SpeedKmh = 14.0, Scale = 1.00 }),
			table.freeze({ SpeedKmh = 30.0, Scale = 0.48 }),
			table.freeze({ SpeedKmh = 50.0, Scale = 0.26 }),
			table.freeze({ SpeedKmh = 80.0, Scale = 0.14 }),
		}),
		LockUnwindRate = 7.5,
		TurnInSpeedStartKmh = 25.0,
		TurnInSpeedMaxKmh = 80.0,
		TurnInHighSpeedScale = 0.50,
		CounterSteerRateMultiplier = 1.0,
	}) :: SteeringConfig,

	-- Per-vehicle commercial city-bus tire lateral grip caps (~0.55 G avg; front understeer bias)
	Tires = table.freeze({
		FrontLateralMu = 0.52,
		RearLateralMu = 0.58,
		CrawlStictionSpeedStudsPerSec = 1.5,
	}) :: TiresConfig,
})

-- Multi-bus preset table (add Otokar_Vectio_C or other fleet models here)
local VEHICLES = table.freeze({
	KingLong_XMQ6127AGW = KING_LONG_PRESET,
})

local ACTIVE_VEHICLE_ID = "KingLong_XMQ6127AGW"
local ACTIVE_VEHICLE = VEHICLES[ACTIVE_VEHICLE_ID]

local BusConfig = {
	ActiveVehicleId = ACTIVE_VEHICLE_ID,
	Vehicles = VEHICLES,
	ActiveVehicle = ACTIVE_VEHICLE,

	-- Backward-compatible aliases pointing to the active vehicle preset
	ModelId = ACTIVE_VEHICLE.ModelId,
	Dimensions = ACTIVE_VEHICLE.Dimensions,
	Performance = ACTIVE_VEHICLE.Performance,
	Anchors = ACTIVE_VEHICLE.Anchors,
	Kneel = ACTIVE_VEHICLE.Kneel,
	Steering = ACTIVE_VEHICLE.Steering,
	Tires = ACTIVE_VEHICLE.Tires,

	-- Set false to hide outer graybox body panels while leaving floor, wheels, seat & dashboard visible
	ShowGrayboxBody = true,

	-- 2-2-0 inward-gliding door system (double front, double middle, no rear door)
	Doors = table.freeze({
		Layout = "2-2-0",
		DoorType = "InwardGliding",
		ValveDelaySeconds = 0.15,
		FrontDoorOpenSeconds = 1.65,
		FrontDoorCloseSeconds = 2.10,
		MiddleDoorOpenSeconds = 2.20,
		MiddleDoorCloseSeconds = 2.80,
		CloseWarningChimeLeadSeconds = 0.50,
		MaxSpeedToOpenKmh = 2.0,
		MaxSpeedToOpenStudsPerSec = kmh2sps(2.0),
	}),

	-- Single-Body Raycast Air-Ride Chassis & Custom Tire Physics tuning
	Chassis = table.freeze({
		TargetMassKg = 12800,
		TargetChassisDensity = 0.96,
		FloorBallastDensity = 5.12,
		EngineBallastDensity = 3.04,
		UpperBodyBallastDensity = 1.76,
		UnderbodyFriction = 0.04,
		-- Tuned on 6.00 m wheelbase & 2.102 m front track for exact 11.0 m (39.29 stud) swept turning radius
		MaxInnerSteerAngleDeg = ACTIVE_VEHICLE.Steering.MaxInnerSteerAngleDeg,
		MaxOuterSteerAngleDeg = ACTIVE_VEHICLE.Steering.MaxOuterSteerAngleDeg,
		StaticCamberDeg = 0,
		MaxDynamicCasterLeanDeg = 5.5,
		SteerSpeedSensitivityStartKmh = 18,
		SteerSpeedSensitivityMaxKmh = 80,
		SteerHighSpeedScale = 0.34,
		SteerLowSpeedFullLockSec = 1.35,
		SteerTurnRateSpeedStartKmh = 15.0,
		SteerTurnRateSpeedMaxKmh = 70.0,
		SteerTurnRateHighSpeedScale = 0.42,
		SteerCasterMinSpeedKmh = 1.2,
		SteerCasterRefSpeedKmh = 55.0,
		SteerCasterMaxRate = 1.35,
		SteerReverseCasterScale = 0.45,
		SteerQuickCenterRate = 2.4,
		SteeringWheelMaxDeg = 720,
		DoorOpenThrottleInterlock = true,
		LateralFrictionCoeff = 1.25,
		LongitudinalFrictionCoeff = 1.35,
		StaticHoldFrictionCoeff = 1.65,
		LateralGripStiffness = 14.0,
		StaticHoldDamping = 26.0,
		StaticHoldSpeedThresholdKmh = 0.6,
		LowSpeedStictionSpeedStudsPerSec = 1.5,
		LowSpeedStictionDamping = 28.0,
		LowSpeedStictionSpring = 14.0,
		LowSpeedStictionMaxErrorStuds = 0.25,
		ThrottleSpoolUpSec = 1.1,
		ThrottleSpoolTauSec = 0.40,
		ThrottleReleaseSec = 0.20,
		SoftLaunchMaxKmh = 12.0,
		HillStartReserveMps2 = 0.16,
		MinGradeabilityPercent = 30.0, -- Low-gear torque converter supports >= 30% grade climbs
		GovernorKmh = 80.0,
		GovernorSoftStartKmh = 78.2,
		ReverseMaxKmh = 15.0,
		ReverseLaunchAccelMps2 = 0.58,
		ReversePeakAccelMps2 = 0.88,
		ServiceBrakeDecelMps2 = 5.0,
		RollingDragDecelMps2 = 0.085,
		AeroDragCoeffPerM = 0.00026,
		EngineBrakeDecelMps2 = 1.45,
		RealWorldGravityMps2 = 9.81,
		EarthGravityStudsPerSec2 = 9.81 / GameConfig.METERS_PER_STUD,
		MaxPhysicsStepDt = 1 / 30,
	}),

	-- Mathematically balanced Raycast Air-Ride Suspension & Curbside Kneeling
	Suspension = table.freeze({
		HubForceOffsetYStuds = -m2s(KL_LOW_FLOOR_M), -- Ground contact patch height (Y = 0 when ChassisRoot is at LowFloorSillHeight)
		CastOriginUpOffsetStuds = 4.00, -- Cast starts 4.00 studs above ground (inside wheel arch)
		RestSpringLengthStuds = 4.00 - m2s(KL_WHEEL_RADIUS_M),
		TargetStaticCompressionStuds = 0.70,
		FreeSpringLengthStuds = (4.00 - m2s(KL_WHEEL_RADIUS_M)) + 0.70,
		NaturalFrequencyHz = 1.40,
		MaxBumpTravelStuds = 0.80,
		MaxDroopTravelStuds = 0.85,
		DroopTaperFrac = 0.35,
		MinSpringLengthStuds = 0.60,
		DampingRatio = 0.37,
		CompressionDampingRatio = 0.44,
		ReboundDampingRatio = 0.30,
		MaxCompressionVelocityStudsPerSec = 18.0,
		BumpStopMultiplier = 4.2,
		MaxWheelForceMultiplier = 4.5,
		AntiRollRatioFront = 0.55,
		AntiRollRatioRear = 0.65,
		LateralRollMomentScale = 0.70,
		PitchTransferLeverArmStuds = 4.05,
		BrakePitchTransferScale = 1.10,
		AccelPitchTransferScale = 3.20,
		KneelDropMeters = ACTIVE_VEHICLE.Kneel.DropMeters,
		KneelDropStuds = ACTIVE_VEHICLE.Kneel.DropStuds,
		KneelTransitionSeconds = ACTIVE_VEHICLE.Kneel.KneelDuration,
		KneelMaxSpeedKmh = ACTIVE_VEHICLE.Kneel.MaxActivateSpeedKmh,
	}),

	-- Pneumatic air-brake system targets (~8.5 bar normal operating pressure)
	AirBrakes = table.freeze({
		InitialPressureBar = 8.5,
		NormalTargetBar = 8.5,
		MaxPressureBar = 9.0,
		NormalMinBar = 7.2,
		LowPressureWarningBar = 5.8,
		EmergencySpringLockBar = 4.2,
		EmergencyReleaseBar = 5.0,
		CompressorFillRateBarPerSec = 0.34,
		ServiceBrakeDrainPerPressBar = 0.14,
		ServiceBrakeDrainPerSecBar = 0.36,
		ParkingBrakeReleaseDrainBar = 0.25,
		KeyboardBrakeInitialBite = 0.18,
		KeyboardBrakeRampSeconds = 0.75,
		KeyboardBrakeReleaseSeconds = 0.16,
		KeyboardBrakeCurveExponent = 1.65,
		BrakeLampThreshold = 0.05,
		GentleStopHoldDamping = 10.0,
		MaxServiceBrakeTorque = 58000,
		ParkingBrakeTorque = 110000,
		DoorInterlockHoldTorque = 90000,
		RetarderMaxTorque = 20000,
		RetarderEngageSpeedKmh = 14.0,
	}),

	-- 1 2 3 D N R automatic gearbox (6-speed auto curve up to 80 km/h; S = brake only, never auto-reverse)
	Transmission = table.freeze({
		DefaultGear = "N" :: GearId,
		BrakeOnlyOnS = true,
		AutoReverseEnabled = false,
		RequireBrakeToShiftFromNeutral = false,
		MaxShiftSpeedToReverseKmh = 2.5,
		Shift1To2Duration = 0.44,
		Shift1To2TorqueFloor = 0.32,
		Shift1To2RpmSyncRate = 6.5,
		ConverterSlipMaxRpm = 210,
		ShiftBlendHighSeconds = 0.11,
		ShiftBlendHighMinTorque = 0.50,
		ShiftBlendDownshiftSeconds = 0.12,
		ShiftBlendDownshiftMinTorque = 0.55,
		IdleRpm = 650,
		ShiftRpm = 2100,
		RedlineRpm = 2300,
		GearOrder = table.freeze({ "1", "2", "3", "D", "N", "R" } :: { GearId }),
		AutoGears = table.freeze({
			[1] = table.freeze({ GearNumber = 1, MinKmh = 0, UpshiftKmh = 14, DownshiftKmh = 0, LaunchAccelMps2 = 0.55, PeakAccelMps2 = 1.04, MinRpm = 650, ShiftRpm = 2100 }) :: AutoGearSpec,
			[2] = table.freeze({ GearNumber = 2, MinKmh = 14, UpshiftKmh = 27, DownshiftKmh = 10.5, LaunchAccelMps2 = 0.98, PeakAccelMps2 = 1.04, MinRpm = 1260, ShiftRpm = 2100 }) :: AutoGearSpec,
			[3] = table.freeze({ GearNumber = 3, MinKmh = 27, UpshiftKmh = 42, DownshiftKmh = 23.5, LaunchAccelMps2 = 0.87, PeakAccelMps2 = 0.94, MinRpm = 1280, ShiftRpm = 2100 }) :: AutoGearSpec,
			[4] = table.freeze({ GearNumber = 4, MinKmh = 42, UpshiftKmh = 56, DownshiftKmh = 38.5, LaunchAccelMps2 = 0.67, PeakAccelMps2 = 0.75, MinRpm = 1320, ShiftRpm = 2100 }) :: AutoGearSpec,
			[5] = table.freeze({ GearNumber = 5, MinKmh = 56, UpshiftKmh = 69, DownshiftKmh = 52.5, LaunchAccelMps2 = 0.50, PeakAccelMps2 = 0.60, MinRpm = 1380, ShiftRpm = 2100 }) :: AutoGearSpec,
			[6] = table.freeze({ GearNumber = 6, MinKmh = 69, UpshiftKmh = 80, DownshiftKmh = 65.5, LaunchAccelMps2 = 0.40, PeakAccelMps2 = 0.53, MinRpm = 1420, ShiftRpm = 2000 }) :: AutoGearSpec,
		}),
		Gears = table.freeze({
			["1"] = table.freeze({ Id = "1", Label = "1 (Low Climb)", Direction = 1, MaxAutoGear = 1, MaxSpeedKmh = 15, MaxSpeedStudsPerSec = kmh2sps(15), TorqueMultiplier = 1.0 }) :: GearSpec,
			["2"] = table.freeze({ Id = "2", Label = "2 (Urban)", Direction = 1, MaxAutoGear = 2, MaxSpeedKmh = 28, MaxSpeedStudsPerSec = kmh2sps(28), TorqueMultiplier = 1.0 }) :: GearSpec,
			["3"] = table.freeze({ Id = "3", Label = "3 (Arterial)", Direction = 1, MaxAutoGear = 3, MaxSpeedKmh = 43, MaxSpeedStudsPerSec = kmh2sps(43), TorqueMultiplier = 1.0 }) :: GearSpec,
			["D"] = table.freeze({ Id = "D", Label = "D (Drive)", Direction = 1, MaxAutoGear = 6, MaxSpeedKmh = 80, MaxSpeedStudsPerSec = kmh2sps(80), TorqueMultiplier = 1.0 }) :: GearSpec,
			["N"] = table.freeze({ Id = "N", Label = "N (Neutral)", Direction = 0, MaxAutoGear = 0, MaxSpeedKmh = 0, MaxSpeedStudsPerSec = 0, TorqueMultiplier = 0.0 }) :: GearSpec,
			["R"] = table.freeze({ Id = "R", Label = "R (Reverse)", Direction = -1, MaxAutoGear = 0, MaxSpeedKmh = 15, MaxSpeedStudsPerSec = kmh2sps(15), TorqueMultiplier = 1.0 }) :: GearSpec,
		}),
	}),

	-- Unified MSFS-style Actions so 3D cockpit buttons and custom keybinds fire the same action IDs
	Actions = table.freeze({
		ToggleFrontDoor = "ToggleFrontDoor" :: BusActionId,
		ToggleMiddleDoor = "ToggleMiddleDoor" :: BusActionId,
		ToggleHeadlights = "ToggleHeadlights" :: BusActionId,
		ToggleInteriorLights = "ToggleInteriorLights" :: BusActionId,
		ToggleHazards = "ToggleHazards" :: BusActionId,
		LeftIndicator = "LeftIndicator" :: BusActionId,
		RightIndicator = "RightIndicator" :: BusActionId,
		ToggleParkingBrake = "ToggleParkingBrake" :: BusActionId,
		ToggleKneel = "ToggleKneel" :: BusActionId,
		ToggleWipers = "ToggleWipers" :: BusActionId,
		Horn = "Horn" :: BusActionId,
		Gear1 = "Gear1" :: BusActionId,
		Gear2 = "Gear2" :: BusActionId,
		Gear3 = "Gear3" :: BusActionId,
		GearD = "GearD" :: BusActionId,
		GearN = "GearN" :: BusActionId,
		GearR = "GearR" :: BusActionId,
		CycleCamera = "CycleCamera" :: BusActionId,
		ToggleFreeCam = "ToggleFreeCam" :: BusActionId,
		CycleMirrors = "CycleMirrors" :: BusActionId,
		ToggleTooltips = "ToggleTooltips" :: BusActionId,
		CenterSteering = "CenterSteering" :: BusActionId,
		ToggleSeatAdjust = "ToggleSeatAdjust" :: BusActionId,
	}),

	-- Default rebindable keybinds table (zero collisions; laptop-friendly)
	Keybinds = table.freeze({
		ToggleFrontDoor = makeKeybind("ToggleFrontDoor", Enum.KeyCode.F, "Front Door", "Doors"),
		ToggleMiddleDoor = makeKeybind("ToggleMiddleDoor", Enum.KeyCode.G, "Middle Door", "Doors"),
		ToggleHeadlights = makeKeybind("ToggleHeadlights", Enum.KeyCode.L, "Headlights", "Lights"),
		ToggleInteriorLights = makeKeybind("ToggleInteriorLights", Enum.KeyCode.I, "Interior Lights", "Lights"),
		ToggleHazards = makeKeybind("ToggleHazards", Enum.KeyCode.X, "Hazards", "Lights"),
		LeftIndicator = makeKeybind("LeftIndicator", Enum.KeyCode.Q, "Left Indicator", "Lights"),
		RightIndicator = makeKeybind("RightIndicator", Enum.KeyCode.E, "Right Indicator", "Lights"),
		ToggleParkingBrake = makeKeybind("ToggleParkingBrake", Enum.KeyCode.P, "Parking Brake", "Systems"),
		ToggleKneel = makeKeybind("ToggleKneel", ACTIVE_VEHICLE.Kneel.KeyCode, "Kneel Bus", "Systems"),
		ToggleWipers = makeKeybind("ToggleWipers", Enum.KeyCode.T, "Wipers", "Systems"),
		Horn = makeKeybind("Horn", Enum.KeyCode.B, "Horn", "Systems", true),
		Gear1 = makeKeybind("Gear1", Enum.KeyCode.One, "Gear 1", "Transmission"),
		Gear2 = makeKeybind("Gear2", Enum.KeyCode.Two, "Gear 2", "Transmission"),
		Gear3 = makeKeybind("Gear3", Enum.KeyCode.Three, "Gear 3", "Transmission"),
		GearD = makeKeybind("GearD", Enum.KeyCode.Four, "Drive (D)", "Transmission"),
		GearN = makeKeybind("GearN", Enum.KeyCode.Five, "Neutral (N)", "Transmission"),
		GearR = makeKeybind("GearR", Enum.KeyCode.Six, "Reverse (R)", "Transmission"),
		CycleCamera = makeKeybind("CycleCamera", Enum.KeyCode.C, "Cycle Camera", "Camera"),
		ToggleFreeCam = makeKeybind("ToggleFreeCam", Enum.KeyCode.V, "Toggle FreeCam", "Camera"),
		CycleMirrors = makeKeybind("CycleMirrors", Enum.KeyCode.M, "Cycle Mirrors", "UI"),
		ToggleTooltips = makeKeybind("ToggleTooltips", Enum.KeyCode.H, "Toggle Tooltips", "UI"),
		CenterSteering = makeKeybind("CenterSteering", Enum.KeyCode.Backspace, "Center Steering", "Systems"),
		ToggleSeatAdjust = makeKeybind("ToggleSeatAdjust", Enum.KeyCode.O, "Seat Adjust", "Camera"),
	}),

	-- Plug-and-play Gamepad1 analog tuning & convenience bindings
	Gamepad = table.freeze({
		TriggerDeadzone = 0.05,
		ThumbstickDeadzone = 0.10,
		ThumbstickCurveExponent = 1.6,
		Bindings = table.freeze({
			[Enum.KeyCode.ButtonL1] = "LeftIndicator" :: BusActionId,
			[Enum.KeyCode.ButtonR1] = "RightIndicator" :: BusActionId,
			[Enum.KeyCode.ButtonY] = "CycleCamera" :: BusActionId,
			[Enum.KeyCode.ButtonB] = "ToggleParkingBrake" :: BusActionId,
		}),
	}),

	-- MSFS-style cockpit interaction & synchronized lamp blink constants
	Cockpit = table.freeze({
		SwitchTag = "CockpitSwitch",
		ActionAttribute = "ActionId",
		MaxInteractDistanceStuds = 16.0,
		IndicatorBlinkHz = 1.20,
	}),

	-- ETS2-style 30 FPS side mirror ViewportFrame overlay settings (anchors driven by active vehicle preset)
	Mirrors = table.freeze({
		RefreshRateHz = 30,
		RefreshInterval = 1 / 30,
		DefaultMode = "Both" :: MirrorModeId,
		ModeOrder = table.freeze({ "Both", "RightOnly", "Off" } :: { MirrorModeId }),
		LeftFov = 50,
		RightFov = 54,
		LeftAnchorOffset = ACTIVE_VEHICLE.Anchors.LeftMirrorOffset,
		RightAnchorOffset = ACTIVE_VEHICLE.Anchors.RightMirrorOffset,
		LeftCameraPitchDeg = -5,
		LeftCameraYawDeg = 176,
		RightCameraPitchDeg = -6,
		RightCameraYawDeg = 184,
		OverlayWidthPx = 114,
		OverlayHeightPx = 228,
	}),

	-- Exactly 3 camera modes with smooth scroll-wheel zoom limits
	Camera = table.freeze({
		DefaultMode = "DriverPOV" :: CameraModeId,
		ModeOrder = table.freeze({ "DriverPOV", "ExteriorOrbit", "FreeCam" } :: { CameraModeId }),
		ZoomSmoothness = 12.0,
		SeatAdjust = table.freeze({
			MinYStuds = -0.35, -- ~-10 cm
			MaxYStuds = 0.40, -- ~+11 cm
			MinZStuds = -0.45, -- ~-13 cm (back)
			MaxZStuds = 0.45, -- ~+13 cm (forward)
			StepStuds = 0.01 / GameConfig.METERS_PER_STUD, -- 1 cm per click
			DefaultYStuds = 0,
			DefaultZStuds = 0,
		}),
		Modes = table.freeze({
			DriverPOV = table.freeze({
				Id = "DriverPOV" :: CameraModeId,
				FreeCursor = true,
				RightClickFreelook = true,
				HideLocalDriver = true,
				LockBusDrivingInputs = false,
				EyeOffsetFromSeat = Vector3.new(0, 1.95, -0.1),
				DefaultFov = 70,
				MinFov = 38,
				MaxFov = 85,
				ScrollFovStep = 4,
				MaxYawDeg = 115,
				MinPitchDeg = -45,
				MaxPitchDeg = 35,
			}),
			ExteriorOrbit = table.freeze({
				Id = "ExteriorOrbit" :: CameraModeId,
				FreeCursor = false,
				RightClickFreelook = true,
				HideLocalDriver = false,
				TuckedArmDriver = true,
				LockBusDrivingInputs = false,
				DefaultFov = 65,
				MinDistanceStuds = m2s(5.5),
				DefaultDistanceStuds = m2s(13.5),
				MaxDistanceStuds = m2s(32.0),
				ScrollDistanceStepStuds = m2s(1.5),
				MinPitchDeg = -10,
				MaxPitchDeg = 65,
				AutoChaseReturnSpeed = 2.6,
				AutoChaseMinSpeedStuds = 2.0,
				AutoChaseDelaySec = 1.2,
			}),
			FreeCam = table.freeze({
				Id = "FreeCam" :: CameraModeId,
				FreeCursor = false,
				RightClickFreelook = true,
				HideLocalDriver = false,
				LockBusDrivingInputs = true,
				DefaultFov = 70,
				MinFov = 30,
				MaxFov = 95,
				ScrollFovStep = 5,
				MoveSpeedStudsPerSec = m2s(12.0),
				FastMoveMultiplier = 2.5,
				SlowMoveMultiplier = 0.35,
			}),
		}),
	}),

	-- Swap-ready 3D spatial audio slots (M1.8d: quiet insulated DriverPOV, full-stop air hiss, front vs. mid door split)
	-- Profile: Insulated ~2-year-old Amman King Long XMQ6127AGW (hybrid King Long + Otokar bank)
	Audio = table.freeze({
		ExteriorSoundGroupName = "AmmanBrtExteriorGroup",
		Cues = table.freeze({
			CabinIdleHum = table.freeze({ SoundId = "rbxassetid://116736217697432", BaseVolume = 0.035, PitchMin = 0.96, PitchMax = 1.35, RollOffMaxDistance = 40, RollOffMinDistance = 18, Looped = true, BaseRpm = 605.6 }) :: AudioCueSpec,
			EngineIdle = table.freeze({ SoundId = "rbxassetid://116736217697432", BaseVolume = 0.65, PitchMin = 0.95, PitchMax = 2.25, RollOffMaxDistance = 220, RollOffMinDistance = 38, Looped = true, BaseRpm = 605.6 }) :: AudioCueSpec,
			EngineCruise = table.freeze({ SoundId = "rbxassetid://88127917143068", BaseVolume = 0.62, PitchMin = 0.55, PitchMax = 1.80, RollOffMaxDistance = 220, RollOffMinDistance = 38, Looped = true, BaseRpm = 1184.3 }) :: AudioCueSpec,
			EngineLoad = table.freeze({ SoundId = "rbxassetid://138919487328863", BaseVolume = 0.95, PitchMin = 0.54, PitchMax = 1.80, RollOffMaxDistance = 240, RollOffMinDistance = 40, Looped = true, BaseRpm = 1197.8 }) :: AudioCueSpec,
			TurboSpool = table.freeze({ SoundId = "", BaseVolume = 0.16, PitchMin = 0.85, PitchMax = 1.48, RollOffMaxDistance = 120, RollOffMinDistance = 24, Looped = true }) :: AudioCueSpec,
			TransWhine = table.freeze({ SoundId = "rbxassetid://77078827510597", BaseVolume = 0.14, PitchMin = 0.72, PitchMax = 1.55, RollOffMaxDistance = 160, RollOffMinDistance = 34, Looped = true }) :: AudioCueSpec,
			PotholeThud = table.freeze({ SoundId = "rbxassetid://91467106926897", BaseVolume = 0.65, PitchMin = 0.90, PitchMax = 1.08, RollOffMaxDistance = 85, RollOffMinDistance = 28, Looped = false }) :: AudioCueSpec,
			CabinClank = table.freeze({ SoundId = "", BaseVolume = 0.24, PitchMin = 0.92, PitchMax = 1.08, RollOffMaxDistance = 48, RollOffMinDistance = 14, Looped = false }) :: AudioCueSpec,
			AirBrakeExhaust = table.freeze({ SoundId = "rbxassetid://85700215708078", BaseVolume = 0.38, PitchMin = 0.94, PitchMax = 1.06, RollOffMaxDistance = 140, RollOffMinDistance = 28, Looped = false, PlaybackRegionMin = 0.86, PlaybackRegionMax = 1.28 }) :: AudioCueSpec,
			ParkingBrakeHiss = table.freeze({ SoundId = "rbxassetid://85700215708078", BaseVolume = 0.65, PitchMin = 0.96, PitchMax = 1.04, RollOffMaxDistance = 120, RollOffMinDistance = 28, Looped = false }) :: AudioCueSpec,
			KneelAirDump = table.freeze({ SoundId = "rbxassetid://85700215708078", BaseVolume = 0.65, PitchMin = 0.95, PitchMax = 1.05, RollOffMaxDistance = 120, RollOffMinDistance = 28, Looped = false }) :: AudioCueSpec,
			FrontDoorOpen = table.freeze({ SoundId = "rbxassetid://96907525493120", BaseVolume = 0.56, PitchMin = 1.15, PitchMax = 1.18, RollOffMaxDistance = 95, RollOffMinDistance = 22, Looped = false, PlaybackRegionMin = 0.10, PlaybackRegionMax = 2.20 }) :: AudioCueSpec,
			FrontDoorClose = table.freeze({ SoundId = "rbxassetid://96907525493120", BaseVolume = 0.54, PitchMin = 0.94, PitchMax = 0.97, RollOffMaxDistance = 95, RollOffMinDistance = 22, Looped = false, PlaybackRegionMin = 0.05, PlaybackRegionMax = 2.20 }) :: AudioCueSpec,
			DoorOpen = table.freeze({ SoundId = "rbxassetid://88901248851771", BaseVolume = 0.68, PitchMin = 1.00, PitchMax = 1.02, RollOffMaxDistance = 110, RollOffMinDistance = 24, Looped = false, PlaybackRegionMin = 1.30, PlaybackRegionMax = 3.68 }) :: AudioCueSpec,
			DoorClose = table.freeze({ SoundId = "rbxassetid://97910463420125", BaseVolume = 0.68, PitchMin = 0.99, PitchMax = 1.01, RollOffMaxDistance = 110, RollOffMinDistance = 24, Looped = false, PlaybackRegionMin = 0.25, PlaybackRegionMax = 3.55 }) :: AudioCueSpec,
			DoorPneumatic = table.freeze({ SoundId = "", BaseVolume = 0.56, PitchMin = 0.96, PitchMax = 1.04, RollOffMaxDistance = 90, RollOffMinDistance = 22, Looped = false }) :: AudioCueSpec,
			DoorWarningBeep = table.freeze({ SoundId = "", BaseVolume = 0.36, PitchMin = 1.00, PitchMax = 1.00, RollOffMaxDistance = 80, RollOffMinDistance = 20, Looped = false }) :: AudioCueSpec,
			ValidatorBeep = table.freeze({ SoundId = "rbxassetid://93414773472535", BaseVolume = 0.48, PitchMin = 1.00, PitchMax = 1.00, RollOffMaxDistance = 42, RollOffMinDistance = 14, Looped = false }) :: AudioCueSpec,
			StopChime = table.freeze({ SoundId = "rbxassetid://111909224635383", BaseVolume = 0.54, PitchMin = 1.00, PitchMax = 1.00, RollOffMaxDistance = 55, RollOffMinDistance = 18, Looped = false }) :: AudioCueSpec,
			SwitchClick = table.freeze({ SoundId = "rbxassetid://103275704370750", BaseVolume = 0.45, PitchMin = 0.97, PitchMax = 1.04, RollOffMaxDistance = 28, RollOffMinDistance = 10, Looped = false }) :: AudioCueSpec,
			BlinkerTick = table.freeze({ SoundId = "rbxassetid://90256196407446", BaseVolume = 0.16, PitchMin = 0.99, PitchMax = 1.01, RollOffMaxDistance = 28, RollOffMinDistance = 10, Looped = false, PlaybackRegionMin = 0.010, PlaybackRegionMax = 0.095 }) :: AudioCueSpec,
			BlinkerTock = table.freeze({ SoundId = "rbxassetid://140460103348701", BaseVolume = 0.14, PitchMin = 0.99, PitchMax = 1.01, RollOffMaxDistance = 28, RollOffMinDistance = 10, Looped = false, PlaybackRegionMin = 0.018, PlaybackRegionMax = 0.068 }) :: AudioCueSpec,
			Horn = table.freeze({ SoundId = "rbxassetid://108019231562439", BaseVolume = 0.72, PitchMin = 1.00, PitchMax = 1.00, RollOffMaxDistance = 200, RollOffMinDistance = 30, Looped = true, LoopRegionMin = 0.182, LoopRegionMax = 0.782 }) :: AudioCueSpec,
			EngineStart = table.freeze({ SoundId = "rbxassetid://94490658533767", BaseVolume = 0.62, PitchMin = 0.98, PitchMax = 1.02, RollOffMaxDistance = 150, RollOffMinDistance = 32, Looped = false }) :: AudioCueSpec,
			EngineStop = table.freeze({ SoundId = "rbxassetid://87024220883238", BaseVolume = 0.58, PitchMin = 0.98, PitchMax = 1.02, RollOffMaxDistance = 150, RollOffMinDistance = 32, Looped = false }) :: AudioCueSpec,
		}),
		Mix = table.freeze({
			CabinHumPeakRpm = 740,
			CabinHumFadeEndRpm = 1300,
			CabinHumFadeSpeedKmh = 24,
			CabinHumExteriorScale = 0.12,
			InteriorIdleEngineScale = 0.14,
			InteriorCruiseEngineScale = 0.36,
			InteriorLoadEngineScale = 0.64,
			InteriorAirMuffleScale = 0.65,
			ThrottleAttackRate = 5.5,
			ThrottleReleaseRate = 2.0,
			RpmAttackRate = 7.5,
			RpmReleaseRate = 2.4,
			IdleFadeStartRpm = 750,
			IdleFadeEndRpm = 1250,
			EngineCrossfadeStartRpm = 900,
			EngineCrossfadeEndRpm = 1750,
			EngineCruisePeakRpm = 1380,
			EngineCruiseBandRpm = 620,
			CruiseOverrunFloor = 0.74,
			CruiseSpeedFillFullKmh = 55.0,
			TransWhineStartKmh = 15.0,
			TransWhineCoastFloor = 0.68,
			TransWhineThrottleBoost = 0.22,
			TransWhineBrakeBoost = 0.32,
			ThrottleLoadExponent = 1.40,
			ShiftDipDepth = 0.22,
			BumpClankThreshold = 1.8,
			BumpClankMaxImpulse = 12.0,
			BumpMinSpeedKmh = 2.0,
			BumpClankCooldownSec = 0.28,
			AirBrakeStopArmSpeedKmh = 6.0,
			AirBrakeStopTriggerSpeedKmh = 1.2,
			AirBrakeStopMinBrakePressure = 0.12,
			AirBrakeStopCooldownSec = 2.0,
			AirBrakeAttackSec = 0.08,
			AirBrakeHoldSec = 0.16,
			AirBrakeReleaseSec = 0.18,
			DoorTailFadeSec = 0.08,
			HornReleaseFadeSec = 0.08,
			SwitchClickCooldownSec = 0.06,
			CockpitExteriorScale = 0.18,
			AcousticsSmoothRate = 8.0,
			Acoustics = table.freeze({
				InteriorClosed = table.freeze({ LowGain = 1.0, MidGain = -6.0, HighGain = -14.5, GroupVolume = 0.38 }),
				InteriorDoorOpen = table.freeze({ LowGain = 0.8, MidGain = -2.2, HighGain = -6.5, GroupVolume = 0.68 }),
				Exterior = table.freeze({ LowGain = 0.0, MidGain = 0.0, HighGain = 0.0, GroupVolume = 1.00 }),
			}),
			Tunnel = table.freeze({
				BlendTimeSec = 0.45, DecayTime = 1.35, Density = 0.78, Diffusion = 0.85, DryWetLevel = -80.0,
				WetExterior = -7.0, WetInteriorClosed = -12.5, WetInteriorDoorOpen = -8.5, EqLowBoost = 2.2, EqMidBoost = 1.5,
			}),
		}),
	}),

	-- Swap-ready Branding layer (isolated from base meshes for Decal/SurfaceGui overlays)
	Branding = table.freeze({
		LayerName = "Branding",
		Enabled = true,
		Strings = table.freeze({
			Manufacturer = ACTIVE_VEHICLE.Manufacturer,
			VehicleModel = ACTIVE_VEHICLE.DisplayName,
			ServiceNameEn = "Amman BRT",
			ServiceNameAr = "الباص سريع التردد",
			OperatorName = "GÜRSEL",
			SubBrand = "autobus",
			FareSystem = "Kentkart",
			AuthorityName = "Amman Vision",
		}),
		Assets = table.freeze({
			ManufacturerFrontEmblem = "rbxassetid://0",
			ModelSideBadge = "rbxassetid://0",
			AmmanBrtLiveryLogo = "rbxassetid://0",
			GurselOperatorDecal = "rbxassetid://0",
			AutobusWordmark = "rbxassetid://0",
			AmmanVisionCrest = "rbxassetid://0",
			KentkartValidatorFace = "rbxassetid://0",
		}),
	}),
}

return table.freeze(BusConfig)
