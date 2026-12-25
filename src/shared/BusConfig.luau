--!strict
--[[
	BusConfig.luau
	Otokar Kent C 12m real-world dimensions, custom Constraint Chassis tuning,
	air-brake & gearbox tables, unified MSFS-style Actions/Keybinds, 3-mode Camera config,
	and swap-ready Branding isolation layer.
]]

local GameConfig = require(script.Parent.GameConfig)

local m2s = GameConfig.MetersToStuds
local kmh2sps = GameConfig.KmhToStudsPerSec

export type GearId = "1" | "2" | "3" | "D" | "N" | "R"

export type GearSpec = {
	Id: GearId,
	Label: string,
	Direction: number, -- 1 forward, 0 neutral, -1 reverse
	MaxAutoGear: number, -- 0 for N/R, 1..3 for manual hold, 6 for D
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
}

-- Real-world Otokar Kent C 12m measurements (meters) and derived stud values (1 stud = 0.28m)
local LENGTH_M = 12.00 -- 42.86 studs
local WIDTH_M = 2.55 -- 9.11 studs
local HEIGHT_M = 3.05 -- 10.89 studs
local WHEELBASE_M = 5.64 -- 20.14 studs
local FRONT_OVERHANG_M = 2.74 -- 9.79 studs
local REAR_OVERHANG_M = 3.62 -- 12.93 studs
local TRACK_WIDTH_M = 2.10 -- 7.50 studs (tire center-to-center)
local TIRE_DIAMETER_M = 0.96 -- 3.43 studs (275/70 R22.5)
local WHEEL_RADIUS_M = TIRE_DIAMETER_M * 0.5 -- 0.48m (1.71 studs)
local TIRE_WIDTH_M = 0.275 -- 0.98 studs (front single tire)
local REAR_DUAL_TIRE_WIDTH_M = 0.546 -- 1.95 studs (rear dual tires)
local LOW_FLOOR_SILL_M = 0.32
local KNEEL_DROP_M = 0.322 -- ~1.15 studs curbside kneeling drop
local TURNING_RADIUS_M = 12.0

local BusConfig = {
	ModelId = "OtokarKentC_12m",

	-- Set false to hide outer graybox body panels while leaving floor, wheels, seat & dashboard visible
	ShowGrayboxBody = true,

	Dimensions = table.freeze({
		LengthMeters = LENGTH_M,
		WidthMeters = WIDTH_M,
		HeightMeters = HEIGHT_M,
		WheelbaseMeters = WHEELBASE_M,
		FrontOverhangMeters = FRONT_OVERHANG_M,
		RearOverhangMeters = REAR_OVERHANG_M,
		TrackWidthMeters = TRACK_WIDTH_M,
		TireDiameterMeters = TIRE_DIAMETER_M,
		WheelRadiusMeters = WHEEL_RADIUS_M,
		TireWidthMeters = TIRE_WIDTH_M,
		RearDualTireWidthMeters = REAR_DUAL_TIRE_WIDTH_M,
		LowFloorSillHeightMeters = LOW_FLOOR_SILL_M,
		KneeledSillHeightMeters = LOW_FLOOR_SILL_M - KNEEL_DROP_M,
		TurningRadiusMeters = TURNING_RADIUS_M,

		LengthStuds = m2s(LENGTH_M),
		WidthStuds = m2s(WIDTH_M),
		HeightStuds = m2s(HEIGHT_M),
		WheelbaseStuds = m2s(WHEELBASE_M),
		FrontOverhangStuds = m2s(FRONT_OVERHANG_M),
		RearOverhangStuds = m2s(REAR_OVERHANG_M),
		TrackWidthStuds = m2s(TRACK_WIDTH_M),
		TireDiameterStuds = m2s(TIRE_DIAMETER_M),
		WheelRadiusStuds = m2s(WHEEL_RADIUS_M),
		TireWidthStuds = m2s(TIRE_WIDTH_M),
		RearDualTireWidthStuds = m2s(REAR_DUAL_TIRE_WIDTH_M),
		LowFloorSillHeightStuds = m2s(LOW_FLOOR_SILL_M),
		KneeledSillHeightStuds = m2s(LOW_FLOOR_SILL_M - KNEEL_DROP_M),
		TurningRadiusStuds = m2s(TURNING_RADIUS_M),
	}),

	-- 2-2-0 inward-gliding door system (double front, double middle, no rear door)
	Doors = table.freeze({
		Layout = "2-2-0",
		DoorType = "InwardGliding",
		FrontDoorOpenSeconds = 1.65,
		FrontDoorCloseSeconds = 1.85,
		MiddleDoorOpenSeconds = 1.75,
		MiddleDoorCloseSeconds = 2.0,
		CloseWarningChimeLeadSeconds = 0.65,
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
		MaxInnerSteerAngleDeg = 53,
		MaxOuterSteerAngleDeg = 42,
		StaticCamberDeg = 0,
		MaxDynamicCasterLeanDeg = 5.5,
		SteerSpeedSensitivityStartKmh = 18,
		SteerSpeedSensitivityMaxKmh = 75,
		SteerHighSpeedScale = 0.34,
		SteerLowSpeedFullLockSec = 1.35,
		SteerTurnRateSpeedStartKmh = 15.0,
		SteerTurnRateSpeedMaxKmh = 65.0,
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
		ThrottleSpoolUpSec = 1.1,
		ThrottleSpoolTauSec = 0.40,
		ThrottleReleaseSec = 0.20,
		SoftLaunchMaxKmh = 12.0,
		HillStartReserveMps2 = 0.16,
		GovernorKmh = 75.0,
		GovernorSoftStartKmh = 73.4,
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
		HubForceOffsetYStuds = -m2s(LOW_FLOOR_SILL_M), -- Ground contact patch height for true CoM roll/dive leverage
		CastOriginUpOffsetStuds = 4.00, -- Cast starts ~4.00 studs above ground (inside wheel arch)
		RestSpringLengthStuds = 4.00 - m2s(WHEEL_RADIUS_M),
		TargetStaticCompressionStuds = 0.70,
		FreeSpringLengthStuds = (4.00 - m2s(WHEEL_RADIUS_M)) + 0.70,
		NaturalFrequencyHz = 1.40, -- Composed heavy city-bus pneumatic air-ride (~1.35-1.45 Hz)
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
		KneelDropMeters = KNEEL_DROP_M,
		KneelDropStuds = 1.15,
		KneelTransitionSeconds = 1.6,
		KneelMaxSpeedKmh = 2.0,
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

	-- 1 2 3 D N R automatic gearbox (ZF EcoLife 6-speed auto curve; S = brake only, never auto-reverse)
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
			[1] = table.freeze({
				GearNumber = 1,
				MinKmh = 0,
				UpshiftKmh = 14,
				DownshiftKmh = 0,
				LaunchAccelMps2 = 0.55,
				PeakAccelMps2 = 1.04,
				MinRpm = 650,
				ShiftRpm = 2100,
			}) :: AutoGearSpec,
			[2] = table.freeze({
				GearNumber = 2,
				MinKmh = 14,
				UpshiftKmh = 26,
				DownshiftKmh = 10.5,
				LaunchAccelMps2 = 0.98,
				PeakAccelMps2 = 1.04,
				MinRpm = 1260,
				ShiftRpm = 2100,
			}) :: AutoGearSpec,
			[3] = table.freeze({
				GearNumber = 3,
				MinKmh = 26,
				UpshiftKmh = 40,
				DownshiftKmh = 22.5,
				LaunchAccelMps2 = 0.87,
				PeakAccelMps2 = 0.94,
				MinRpm = 1280,
				ShiftRpm = 2100,
			}) :: AutoGearSpec,
			[4] = table.freeze({
				GearNumber = 4,
				MinKmh = 40,
				UpshiftKmh = 54,
				DownshiftKmh = 36.5,
				LaunchAccelMps2 = 0.67,
				PeakAccelMps2 = 0.75,
				MinRpm = 1320,
				ShiftRpm = 2100,
			}) :: AutoGearSpec,
			[5] = table.freeze({
				GearNumber = 5,
				MinKmh = 54,
				UpshiftKmh = 66,
				DownshiftKmh = 50.5,
				LaunchAccelMps2 = 0.50,
				PeakAccelMps2 = 0.60,
				MinRpm = 1380,
				ShiftRpm = 2100,
			}) :: AutoGearSpec,
			[6] = table.freeze({
				GearNumber = 6,
				MinKmh = 66,
				UpshiftKmh = 75,
				DownshiftKmh = 62.5,
				LaunchAccelMps2 = 0.40,
				PeakAccelMps2 = 0.53,
				MinRpm = 1420,
				ShiftRpm = 1980,
			}) :: AutoGearSpec,
		}),
		Gears = table.freeze({
			["1"] = table.freeze({
				Id = "1",
				Label = "1 (Low Climb)",
				Direction = 1,
				MaxAutoGear = 1,
				MaxSpeedKmh = 15,
				MaxSpeedStudsPerSec = kmh2sps(15),
				TorqueMultiplier = 1.0,
			}) :: GearSpec,
			["2"] = table.freeze({
				Id = "2",
				Label = "2 (Urban)",
				Direction = 1,
				MaxAutoGear = 2,
				MaxSpeedKmh = 27,
				MaxSpeedStudsPerSec = kmh2sps(27),
				TorqueMultiplier = 1.0,
			}) :: GearSpec,
			["3"] = table.freeze({
				Id = "3",
				Label = "3 (Arterial)",
				Direction = 1,
				MaxAutoGear = 3,
				MaxSpeedKmh = 41,
				MaxSpeedStudsPerSec = kmh2sps(41),
				TorqueMultiplier = 1.0,
			}) :: GearSpec,
			["D"] = table.freeze({
				Id = "D",
				Label = "D (Drive)",
				Direction = 1,
				MaxAutoGear = 6,
				MaxSpeedKmh = 75,
				MaxSpeedStudsPerSec = kmh2sps(75),
				TorqueMultiplier = 1.0,
			}) :: GearSpec,
			["N"] = table.freeze({
				Id = "N",
				Label = "N (Neutral)",
				Direction = 0,
				MaxAutoGear = 0,
				MaxSpeedKmh = 0,
				MaxSpeedStudsPerSec = 0,
				TorqueMultiplier = 0.0,
			}) :: GearSpec,
			["R"] = table.freeze({
				Id = "R",
				Label = "R (Reverse)",
				Direction = -1,
				MaxAutoGear = 0,
				MaxSpeedKmh = 15,
				MaxSpeedStudsPerSec = kmh2sps(15),
				TorqueMultiplier = 1.0,
			}) :: GearSpec,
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
		ToggleFrontDoor = table.freeze({
			Action = "ToggleFrontDoor",
			DefaultKey = Enum.KeyCode.F,
			DisplayName = "Front Door",
			Category = "Doors",
			HoldToActivate = false,
		}) :: KeybindEntry,
		ToggleMiddleDoor = table.freeze({
			Action = "ToggleMiddleDoor",
			DefaultKey = Enum.KeyCode.G,
			DisplayName = "Middle Door",
			Category = "Doors",
			HoldToActivate = false,
		}) :: KeybindEntry,
		ToggleHeadlights = table.freeze({
			Action = "ToggleHeadlights",
			DefaultKey = Enum.KeyCode.L,
			DisplayName = "Headlights",
			Category = "Lights",
			HoldToActivate = false,
		}) :: KeybindEntry,
		ToggleInteriorLights = table.freeze({
			Action = "ToggleInteriorLights",
			DefaultKey = Enum.KeyCode.I,
			DisplayName = "Interior Lights",
			Category = "Lights",
			HoldToActivate = false,
		}) :: KeybindEntry,
		ToggleHazards = table.freeze({
			Action = "ToggleHazards",
			DefaultKey = Enum.KeyCode.X,
			DisplayName = "Hazards",
			Category = "Lights",
			HoldToActivate = false,
		}) :: KeybindEntry,
		LeftIndicator = table.freeze({
			Action = "LeftIndicator",
			DefaultKey = Enum.KeyCode.Q,
			DisplayName = "Left Indicator",
			Category = "Lights",
			HoldToActivate = false,
		}) :: KeybindEntry,
		RightIndicator = table.freeze({
			Action = "RightIndicator",
			DefaultKey = Enum.KeyCode.E,
			DisplayName = "Right Indicator",
			Category = "Lights",
			HoldToActivate = false,
		}) :: KeybindEntry,
		ToggleParkingBrake = table.freeze({
			Action = "ToggleParkingBrake",
			DefaultKey = Enum.KeyCode.P,
			DisplayName = "Parking Brake",
			Category = "Systems",
			HoldToActivate = false,
		}) :: KeybindEntry,
		ToggleKneel = table.freeze({
			Action = "ToggleKneel",
			DefaultKey = Enum.KeyCode.K,
			DisplayName = "Kneel Bus",
			Category = "Systems",
			HoldToActivate = false,
		}) :: KeybindEntry,
		ToggleWipers = table.freeze({
			Action = "ToggleWipers",
			DefaultKey = Enum.KeyCode.T,
			DisplayName = "Wipers",
			Category = "Systems",
			HoldToActivate = false,
		}) :: KeybindEntry,
		Horn = table.freeze({
			Action = "Horn",
			DefaultKey = Enum.KeyCode.B,
			DisplayName = "Horn",
			Category = "Systems",
			HoldToActivate = true,
		}) :: KeybindEntry,
		Gear1 = table.freeze({
			Action = "Gear1",
			DefaultKey = Enum.KeyCode.One,
			DisplayName = "Gear 1",
			Category = "Transmission",
			HoldToActivate = false,
		}) :: KeybindEntry,
		Gear2 = table.freeze({
			Action = "Gear2",
			DefaultKey = Enum.KeyCode.Two,
			DisplayName = "Gear 2",
			Category = "Transmission",
			HoldToActivate = false,
		}) :: KeybindEntry,
		Gear3 = table.freeze({
			Action = "Gear3",
			DefaultKey = Enum.KeyCode.Three,
			DisplayName = "Gear 3",
			Category = "Transmission",
			HoldToActivate = false,
		}) :: KeybindEntry,
		GearD = table.freeze({
			Action = "GearD",
			DefaultKey = Enum.KeyCode.Four,
			DisplayName = "Drive (D)",
			Category = "Transmission",
			HoldToActivate = false,
		}) :: KeybindEntry,
		GearN = table.freeze({
			Action = "GearN",
			DefaultKey = Enum.KeyCode.Five,
			DisplayName = "Neutral (N)",
			Category = "Transmission",
			HoldToActivate = false,
		}) :: KeybindEntry,
		GearR = table.freeze({
			Action = "GearR",
			DefaultKey = Enum.KeyCode.Six,
			DisplayName = "Reverse (R)",
			Category = "Transmission",
			HoldToActivate = false,
		}) :: KeybindEntry,
		CycleCamera = table.freeze({
			Action = "CycleCamera",
			DefaultKey = Enum.KeyCode.C,
			DisplayName = "Cycle Camera",
			Category = "Camera",
			HoldToActivate = false,
		}) :: KeybindEntry,
		ToggleFreeCam = table.freeze({
			Action = "ToggleFreeCam",
			DefaultKey = Enum.KeyCode.V,
			DisplayName = "Toggle FreeCam",
			Category = "Camera",
			HoldToActivate = false,
		}) :: KeybindEntry,
		CycleMirrors = table.freeze({
			Action = "CycleMirrors",
			DefaultKey = Enum.KeyCode.M,
			DisplayName = "Cycle Mirrors",
			Category = "UI",
			HoldToActivate = false,
		}) :: KeybindEntry,
		ToggleTooltips = table.freeze({
			Action = "ToggleTooltips",
			DefaultKey = Enum.KeyCode.H,
			DisplayName = "Toggle Tooltips",
			Category = "UI",
			HoldToActivate = false,
		}) :: KeybindEntry,
		CenterSteering = table.freeze({
			Action = "CenterSteering",
			DefaultKey = Enum.KeyCode.Backspace,
			DisplayName = "Center Steering",
			Category = "Systems",
			HoldToActivate = false,
		}) :: KeybindEntry,
		ToggleSeatAdjust = table.freeze({
			Action = "ToggleSeatAdjust",
			DefaultKey = Enum.KeyCode.O,
			DisplayName = "Seat Adjust",
			Category = "Camera",
			HoldToActivate = false,
		}) :: KeybindEntry,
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
		IndicatorBlinkHz = 1.5,
	}),

	-- ETS2-style 30 FPS side mirror ViewportFrame overlay settings (tall portrait, ultra-thin 1px frame)
	Mirrors = table.freeze({
		RefreshRateHz = 30,
		RefreshInterval = 1 / 30,
		DefaultMode = "Both" :: MirrorModeId,
		ModeOrder = table.freeze({ "Both", "RightOnly", "Off" } :: { MirrorModeId }),
		LeftFov = 50,
		RightFov = 54,
		LeftAnchorOffset = Vector3.new(-m2s(1.48), m2s(2.08), -m2s(5.88)),
		RightAnchorOffset = Vector3.new(m2s(1.48), m2s(2.08), -m2s(5.88)),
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
				HideLocalDriver = true, -- No visible 1st-person hands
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
				LockBusDrivingInputs = true, -- WASD/Q/E flies camera; bus driving/switch inputs locked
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

	-- Swap-ready 3D spatial Otokar Kent C audio slots (paste uploaded rbxassetid:// IDs with zero code edits)
	Audio = table.freeze({
		ExteriorSoundGroupName = "AmmanBrtExteriorGroup",
		Cues = table.freeze({
			-- CabinAudioAnchor: deep low-frequency idle vibration hum (strongest 650-850 RPM)
			CabinIdleHum = table.freeze({ SoundId = "", BaseVolume = 0.42, PitchMin = 0.90, PitchMax = 1.18, RollOffMaxDistance = 28, RollOffMinDistance = 4, Looped = true }) :: AudioCueSpec,
			-- EngineAudioAnchor: rear-left diesel idle/load loops, turbo spool & ZF retarder/gear whine
			EngineIdle = table.freeze({ SoundId = "", BaseVolume = 0.58, PitchMin = 0.88, PitchMax = 1.35, RollOffMaxDistance = 140, RollOffMinDistance = 12, Looped = true }) :: AudioCueSpec,
			EngineLoad = table.freeze({ SoundId = "", BaseVolume = 0.72, PitchMin = 0.78, PitchMax = 1.55, RollOffMaxDistance = 175, RollOffMinDistance = 14, Looped = true }) :: AudioCueSpec,
			TurboSpool = table.freeze({ SoundId = "", BaseVolume = 0.28, PitchMin = 0.85, PitchMax = 1.48, RollOffMaxDistance = 95, RollOffMinDistance = 10, Looped = true }) :: AudioCueSpec,
			TransWhine = table.freeze({ SoundId = "", BaseVolume = 0.24, PitchMin = 0.72, PitchMax = 1.60, RollOffMaxDistance = 85, RollOffMinDistance = 8, Looped = true }) :: AudioCueSpec,
			-- CabinAudioAnchor: suspension-triggered metallic stanchion/panel clank one-shots
			CabinClank = table.freeze({ SoundId = "", BaseVolume = 0.48, PitchMin = 0.92, PitchMax = 1.08, RollOffMaxDistance = 32, RollOffMinDistance = 5, Looped = false }) :: AudioCueSpec,
			-- BrakeAudioAnchor: pneumatic air-brake exhaust, parking brake valve hiss & kneel air dump
			AirBrakeExhaust = table.freeze({ SoundId = "", BaseVolume = 0.65, PitchMin = 0.94, PitchMax = 1.06, RollOffMaxDistance = 90, RollOffMinDistance = 10, Looped = false }) :: AudioCueSpec,
			ParkingBrakeHiss = table.freeze({ SoundId = "", BaseVolume = 0.58, PitchMin = 0.96, PitchMax = 1.04, RollOffMaxDistance = 75, RollOffMinDistance = 8, Looped = false }) :: AudioCueSpec,
			KneelAirDump = table.freeze({ SoundId = "", BaseVolume = 0.55, PitchMin = 0.95, PitchMax = 1.05, RollOffMaxDistance = 75, RollOffMinDistance = 8, Looped = false }) :: AudioCueSpec,
			-- FrontDoorAudioAnchor / MidDoorAudioAnchor: pneumatic door hiss/clunk + optional closing beep
			DoorPneumatic = table.freeze({ SoundId = "", BaseVolume = 0.56, PitchMin = 0.96, PitchMax = 1.04, RollOffMaxDistance = 65, RollOffMinDistance = 8, Looped = false }) :: AudioCueSpec,
			DoorWarningBeep = table.freeze({ SoundId = "", BaseVolume = 0.36, PitchMin = 1.00, PitchMax = 1.00, RollOffMaxDistance = 55, RollOffMinDistance = 6, Looped = false }) :: AudioCueSpec,
			-- CockpitAudioAnchor: tactile switch click & server-clock-synced blinker relay tick-tock
			SwitchClick = table.freeze({ SoundId = "", BaseVolume = 0.44, PitchMin = 0.96, PitchMax = 1.06, RollOffMaxDistance = 16, RollOffMinDistance = 3, Looped = false }) :: AudioCueSpec,
			BlinkerTick = table.freeze({ SoundId = "", BaseVolume = 0.32, PitchMin = 1.00, PitchMax = 1.02, RollOffMaxDistance = 18, RollOffMinDistance = 3, Looped = false }) :: AudioCueSpec,
			BlinkerTock = table.freeze({ SoundId = "", BaseVolume = 0.28, PitchMin = 0.90, PitchMax = 0.92, RollOffMaxDistance = 18, RollOffMinDistance = 3, Looped = false }) :: AudioCueSpec,
		}),
		Mix = table.freeze({
			CabinHumPeakRpm = 760,
			CabinHumFadeEndRpm = 1450,
			CabinHumFadeSpeedKmh = 28,
			CabinHumExteriorScale = 0.20,
			EngineCrossfadeStartRpm = 900,
			EngineCrossfadeEndRpm = 1750,
			ShiftDipDepth = 0.22,
			BumpClankThreshold = 3.2,
			BumpClankMaxImpulse = 14.0,
			BumpClankCooldownSec = 0.28,
			AirBrakeReleaseMinPeak = 0.35,
			AirBrakeReleaseThreshold = 0.14,
			AirBrakeCooldownSec = 0.45,
			SwitchClickCooldownSec = 0.06,
			CockpitExteriorScale = 0.18,
			AcousticsSmoothRate = 8.0,
			Acoustics = table.freeze({
				InteriorClosed = table.freeze({ LowGain = 2.0, MidGain = -4.5, HighGain = -13.0, GroupVolume = 0.72 }),
				InteriorDoorOpen = table.freeze({ LowGain = 1.5, MidGain = -2.0, HighGain = -6.5, GroupVolume = 0.86 }),
				Exterior = table.freeze({ LowGain = 0.0, MidGain = 0.0, HighGain = 0.0, GroupVolume = 1.00 }),
			}),
		}),
	}),

	-- Swap-ready Branding layer (isolated from base meshes for Decal/SurfaceGui overlays)
	Branding = table.freeze({
		LayerName = "Branding",
		Enabled = true,
		Strings = table.freeze({
			Manufacturer = "Otokar",
			VehicleModel = "Kent C",
			ServiceNameEn = "Amman BRT",
			ServiceNameAr = "الباص سريع التردد",
			OperatorName = "GÜRSEL",
			SubBrand = "autobus",
			FareSystem = "Kentkart",
			AuthorityName = "Amman Vision",
		}),
		Assets = table.freeze({
			OtokarFrontEmblem = "rbxassetid://0",
			KentCSideBadge = "rbxassetid://0",
			AmmanBrtLiveryLogo = "rbxassetid://0",
			GurselOperatorDecal = "rbxassetid://0",
			AutobusWordmark = "rbxassetid://0",
			AmmanVisionCrest = "rbxassetid://0",
			KentkartValidatorFace = "rbxassetid://0",
		}),
	}),
}

return table.freeze(BusConfig)
