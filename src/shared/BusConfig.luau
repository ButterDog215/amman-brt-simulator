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
	MaxSpeedKmh: number,
	MaxSpeedStudsPerSec: number,
	TorqueMultiplier: number,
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

export type CameraModeId = "DriverPOV" | "ExteriorOrbit" | "FreeCam"

export type MirrorModeId = "Both" | "RightOnly" | "Off"

export type KeybindEntry = {
	Action: BusActionId,
	DefaultKey: Enum.KeyCode,
	DisplayName: string,
	Category: "Doors" | "Lights" | "Systems" | "Transmission" | "Camera" | "UI",
	HoldToActivate: boolean,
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
local TIRE_WIDTH_M = 0.275 -- 0.98 studs
local LOW_FLOOR_SILL_M = 0.32
local KNEEL_DROP_M = 0.07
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

	-- Custom Roblox Constraint Chassis tuning (no A-Chassis)
	Chassis = table.freeze({
		TargetMassKg = 12800,
		TargetChassisDensity = 0.35,
		FloorBallastDensity = 1.75,
		EngineBallastDensity = 2.05,
		RoofAcBallastDensity = 0.42,
		TireDensity = 1.25,
		TireFriction = 1.45,
		TireFrictionWeight = 10.0,
		MaxInnerSteerAngleDeg = 53,
		MaxOuterSteerAngleDeg = 42,
		StaticCamberDeg = 0,
		MaxDynamicCasterLeanDeg = 5.5,
		CompressionCamberDegPerStud = 1.5,
		SteerSpeedSensitivityStartKmh = 18,
		SteerSpeedSensitivityMaxKmh = 75,
		SteerHighSpeedScale = 0.34,
		SteerResponseRate = 3.4,
		SteerReturnRate = 5.0,
		SteeringWheelMaxDeg = 540,
		SteerServoMaxTorque = 1200000,
		SteerServoAngularSpeed = 7.5,
		DoorOpenThrottleInterlock = true,
		BaseDriveTorque = 36000,
		LowEndTorqueBoost = 1.55,
		CoastDragTorque = 1800,
		EngineBrakeTorque = 16000,
		HillAssistGradeTolerance = 0.08,
	}),

	-- Kent C air-ride suspension and curbside kneeling targets
	Suspension = table.freeze({
		TopMountOffsetYStuds = m2s(0.92), -- Height of upper spring mount above ground at design ride
		FreeLengthStuds = m2s(0.60),
		RideHeightStuds = m2s(0.44),
		MinLengthStuds = m2s(0.24),
		MaxLengthStuds = m2s(0.66),
		KneelDropMeters = KNEEL_DROP_M,
		KneelDropStuds = m2s(KNEEL_DROP_M),
		KneelSpringDropStuds = m2s(KNEEL_DROP_M * 1.45),
		KneelTransitionSeconds = 1.6,
		KneelMaxSpeedKmh = 2.0,
		StiffnessFront = 29000,
		StiffnessRear = 38500,
		DampingFront = 2200,
		DampingRear = 2950,
		MaxForce = 320000,
		AntiRollStiffness = 18000,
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
		MaxServiceBrakeTorque = 58000,
		ParkingBrakeTorque = 110000,
		DoorInterlockHoldTorque = 90000,
		RetarderMaxTorque = 20000,
		RetarderEngageSpeedKmh = 14.0,
	}),

	-- 1 2 3 D N R automatic gearbox (S = brake only, never auto-reverse)
	Transmission = table.freeze({
		DefaultGear = "N" :: GearId,
		BrakeOnlyOnS = true,
		AutoReverseEnabled = false,
		RequireBrakeToShiftFromNeutral = false,
		MaxShiftSpeedToReverseKmh = 2.5,
		GearOrder = table.freeze({ "1", "2", "3", "D", "N", "R" } :: { GearId }),
		Gears = table.freeze({
			["1"] = table.freeze({
				Id = "1",
				Label = "1 (Low Climb)",
				Direction = 1,
				MaxSpeedKmh = 20,
				MaxSpeedStudsPerSec = kmh2sps(20),
				TorqueMultiplier = 1.70,
			}) :: GearSpec,
			["2"] = table.freeze({
				Id = "2",
				Label = "2 (Urban)",
				Direction = 1,
				MaxSpeedKmh = 38,
				MaxSpeedStudsPerSec = kmh2sps(38),
				TorqueMultiplier = 1.32,
			}) :: GearSpec,
			["3"] = table.freeze({
				Id = "3",
				Label = "3 (Arterial)",
				Direction = 1,
				MaxSpeedKmh = 56,
				MaxSpeedStudsPerSec = kmh2sps(56),
				TorqueMultiplier = 1.10,
			}) :: GearSpec,
			["D"] = table.freeze({
				Id = "D",
				Label = "D (Drive)",
				Direction = 1,
				MaxSpeedKmh = 75,
				MaxSpeedStudsPerSec = kmh2sps(75),
				TorqueMultiplier = 1.0,
			}) :: GearSpec,
			["N"] = table.freeze({
				Id = "N",
				Label = "N (Neutral)",
				Direction = 0,
				MaxSpeedKmh = 0,
				MaxSpeedStudsPerSec = 0,
				TorqueMultiplier = 0.0,
			}) :: GearSpec,
			["R"] = table.freeze({
				Id = "R",
				Label = "R (Reverse)",
				Direction = -1,
				MaxSpeedKmh = 15,
				MaxSpeedStudsPerSec = kmh2sps(15),
				TorqueMultiplier = 1.45,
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
