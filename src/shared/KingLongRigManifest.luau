--!strict
--[[
	KingLongRigManifest.luau
	Shared single-source-of-truth manifest documenting the 1:1 King Long XMQ6127AGW
	5-module Blender -> Roblox Studio FBX import contract, assembled hierarchy,
	66 Motor6D joint specs, interactive cockpit ControlIds, and SurfaceGui screens.
]]

local GameConfig = require(script.Parent.GameConfig)

local m2s = GameConfig.MetersToStuds

export type ModuleKey = "M1_Shell" | "M1_Branding" | "M2_Movables" | "M3_Interior" | "M4_Cockpit"
export type TargetFolderName = "ExteriorShell" | "Branding" | "Movables" | "Interior" | "Cockpit"
export type ControlType = "Rocker" | "Plunger" | "Lever" | "Twist" | "Door" | "Needle"
export type PivotAxisId = "X" | "Y" | "Z"

export type ModuleSpec = {
	Key: ModuleKey,
	FbxFileName: string,
	TargetFolder: TargetFolderName,
	ExpectedMeshCount: number,
	RecommendedImportScaleUnit: "Centimeter",
}

export type RigJointSpec = {
	PartName: string,
	SourceAliases: { string }?,
	MotorName: string,
	Folder: TargetFolderName,
	ControlId: string,
	ControlType: ControlType,
	Interactive: boolean,
	PivotAxis: PivotAxisId,
	ThrowDeg: number?,
	ThrowStuds: number?,
	SecondaryAxis: PivotAxisId?,
	SecondaryThrowDeg: number?,
	ActionId: string?,
	Label: string,
	Axle: ("Front" | "Rear")?,
	Side: ("Left" | "Right")?,
	Corner: ("FL" | "FR" | "RL" | "RR")?,
}

export type ScreenSurfaceSpec = {
	ScreenId: string,
	PartName: string,
	Folder: TargetFolderName,
	WidthMeters: number,
	HeightMeters: number,
	Description: string,
}

local function joint(
	partName: string,
	folder: TargetFolderName,
	controlId: string,
	controlType: ControlType,
	interactive: boolean,
	pivotAxis: PivotAxisId,
	throwDeg: number?,
	throwStuds: number?,
	actionId: string?,
	label: string,
	extra: {
		Aliases: { string }?,
		SecondaryAxis: PivotAxisId?,
		SecondaryThrowDeg: number?,
		Axle: ("Front" | "Rear")?,
		Side: ("Left" | "Right")?,
		Corner: ("FL" | "FR" | "RL" | "RR")?,
	}?
): RigJointSpec
	return table.freeze({
		PartName = partName,
		SourceAliases = if extra and extra.Aliases then table.freeze(extra.Aliases) else nil,
		MotorName = `Motor_{partName}`,
		Folder = folder,
		ControlId = controlId,
		ControlType = controlType,
		Interactive = interactive,
		PivotAxis = pivotAxis,
		ThrowDeg = throwDeg,
		ThrowStuds = throwStuds,
		SecondaryAxis = if extra then extra.SecondaryAxis else nil,
		SecondaryThrowDeg = if extra then extra.SecondaryThrowDeg else nil,
		ActionId = actionId,
		Label = label,
		Axle = if extra then extra.Axle else nil,
		Side = if extra then extra.Side else nil,
		Corner = if extra then extra.Corner else nil,
	})
end

local RIGHT_WING_ROCKER_META: { { Id: string, Part: string, Action: string?, Label: string } } = {
	{ Id = "R01", Part = "M4_Rocker_R01", Action = "ToggleHeadlights", Label = "Headlights" },
	{ Id = "R02", Part = "M4_Rocker_R02", Action = nil, Label = "Front Fog Lamps" },
	{ Id = "R03", Part = "M4_Rocker_R03", Action = "ToggleInteriorLights", Label = "Cabin Interior Lights" },
	{ Id = "R04", Part = "M4_Rocker_R04", Action = nil, Label = "Passenger AC Blower" },
	{ Id = "R05", Part = "M4_Rocker_R05", Action = nil, Label = "Windshield Defroster" },
	{ Id = "R06", Part = "M4_Rocker_R06", Action = "ToggleKneel", Label = "ECAS Curbside Kneel" },
	{ Id = "R07", Part = "M4_Rocker_R07", Action = "ToggleFrontDoor", Label = "Front Entrance Door (Door 1)" },
	{ Id = "R08", Part = "M4_Rocker_R08", Action = "ToggleMiddleDoor", Label = "Middle Exit Door (Door 2)" },
	{ Id = "R09", Part = "M4_Rocker_R09", Action = nil, Label = "Wheelchair Ramp Enable" },
	{ Id = "R10", Part = "M4_Rocker_R10", Action = "ToggleHazards", Label = "Hazard Warning Lamps" },
	{ Id = "R11", Part = "M4_Rocker_R11", Action = "ToggleWipers", Label = "Windshield Wiper / Wash" },
	{ Id = "R12", Part = "M4_Rocker_R12", Action = nil, Label = "Mirror Heater" },
	{ Id = "R13", Part = "M4_Rocker_R13", Action = nil, Label = "Exhaust Brake Cutout" },
	{ Id = "R14", Part = "M4_Rocker_R14", Action = nil, Label = "Driver Booster Fan" },
	{ Id = "R15", Part = "M4_Rocker_R15", Action = nil, Label = "LED Destination Sign Power" },
	{ Id = "R16", Part = "M4_Rocker_R16", Action = nil, Label = "Roof Ventilation Hatch" },
}

local LEFT_WING_ROCKER_META: { { Id: string, Part: string, Action: string?, Label: string } } = {
	{ Id = "L01", Part = "M4_Rocker_L01", Action = nil, Label = "ASR Traction Control Off" },
	{ Id = "L02", Part = "M4_Rocker_L02", Action = nil, Label = "ECAS Raise Chassis" },
	{ Id = "L03", Part = "M4_Rocker_L03", Action = nil, Label = "ECAS Normal Ride Level" },
	{ Id = "L04", Part = "M4_Rocker_L04", Action = nil, Label = "Rear Fog Lamp" },
	{ Id = "L05", Part = "M4_Rocker_L05", Action = nil, Label = "Emergency Engine Stop" },
	{ Id = "L06", Part = "M4_Rocker_L06", Action = nil, Label = "Driver Dome Lamp" },
	{ Id = "L07", Part = "M4_Rocker_L07", Action = nil, Label = "Stepwell Courtesy Lights" },
	{ Id = "L08", Part = "M4_Rocker_L08", Action = nil, Label = "Roof Marker Lamps" },
	{ Id = "L09", Part = "M4_Rocker_L09", Action = nil, Label = "Cabin Heater Stage 1" },
	{ Id = "L10", Part = "M4_Rocker_L10", Action = nil, Label = "Cabin Heater Stage 2" },
	{ Id = "L11", Part = "M4_Rocker_L11", Action = nil, Label = "Driver Side Demister" },
	{ Id = "L12", Part = "M4_Rocker_L12", Action = nil, Label = "Front Electric Sunblind" },
}

local CONSOLE_SWITCH_META: { { Id: string, Part: string, Action: string?, Label: string } } = {
	{ Id = "C01", Part = "M4_Console_Sw_01", Action = nil, Label = "Bus Stop Brake (HOLD)" },
	{ Id = "C02", Part = "M4_Console_Sw_02", Action = nil, Label = "Power Mirror Adjust / Fold" },
	{ Id = "C03", Part = "M4_Console_Sw_03", Action = nil, Label = "Exterior Boarding PA Speaker" },
	{ Id = "C04", Part = "M4_Console_Sw_04", Action = nil, Label = "CCTV Monitor Mode (CAM)" },
	{ Id = "C05", Part = "M4_Console_Sw_05", Action = nil, Label = "Warning Lamp Test (TEST)" },
}

local ZF_KEYPAD_META: { { Id: string, Part: string, Action: string, Label: string } } = {
	{ Id = "ZF_1", Part = "M4_ZF_Btn_1", Action = "Gear1", Label = "ZF EcoLife Gear 1" },
	{ Id = "ZF_2", Part = "M4_ZF_Btn_2", Action = "Gear2", Label = "ZF EcoLife Gear 2" },
	{ Id = "ZF_3", Part = "M4_ZF_Btn_3", Action = "Gear3", Label = "ZF EcoLife Gear 3" },
	{ Id = "ZF_D", Part = "M4_ZF_Btn_D", Action = "GearD", Label = "ZF EcoLife Drive (D)" },
	{ Id = "ZF_N", Part = "M4_ZF_Btn_N", Action = "GearN", Label = "ZF EcoLife Neutral (N)" },
	{ Id = "ZF_R", Part = "M4_ZF_Btn_R", Action = "GearR", Label = "ZF EcoLife Reverse (R)" },
}

local JOINTS: { RigJointSpec } = {
	-- M2 Movables (11 Motor6Ds; M2_Door_Sills & M2_Mirror_Left/Right weld rigidly to ChassisOrigin)
	joint("M2_Wheel_FL", "Movables", "WHEEL_FL", "Twist", false, "X", 360, nil, nil, "Front Left Wheel", {
		Axle = "Front",
		Side = "Left",
		Corner = "FL",
		SecondaryAxis = "Y",
		SecondaryThrowDeg = 53.5,
	}),
	joint("M2_Wheel_FR", "Movables", "WHEEL_FR", "Twist", false, "X", 360, nil, nil, "Front Right Wheel", {
		Axle = "Front",
		Side = "Right",
		Corner = "FR",
		SecondaryAxis = "Y",
		SecondaryThrowDeg = 53.5,
	}),
	joint("M2_Wheel_RL_Dual", "Movables", "WHEEL_RL", "Twist", false, "X", 360, nil, nil, "Rear Left Dual Wheel", {
		Aliases = { "M2_Wheel_RL" },
		Axle = "Rear",
		Side = "Left",
		Corner = "RL",
	}),
	joint("M2_Wheel_RR_Dual", "Movables", "WHEEL_RR", "Twist", false, "X", 360, nil, nil, "Rear Right Dual Wheel", {
		Aliases = { "M2_Wheel_RR" },
		Axle = "Rear",
		Side = "Right",
		Corner = "RR",
	}),
	joint("M2_Door_Front_LeafF", "Movables", "DOOR_FRONT_LEAF_F", "Door", false, "Y", 90, m2s(0.55), "ToggleFrontDoor", "Front Door Forward Leaf"),
	joint("M2_Door_Front_LeafR", "Movables", "DOOR_FRONT_LEAF_R", "Door", false, "Y", -90, m2s(0.55), "ToggleFrontDoor", "Front Door Rear Leaf"),
	joint("M2_Door_Mid_LeafF", "Movables", "DOOR_MID_LEAF_F", "Door", false, "Y", 90, m2s(0.55), "ToggleMiddleDoor", "Middle Door Forward Leaf"),
	joint("M2_Door_Mid_LeafR", "Movables", "DOOR_MID_LEAF_R", "Door", false, "Y", -90, m2s(0.55), "ToggleMiddleDoor", "Middle Door Rear Leaf"),
	joint("M2_Wheelchair_Ramp", "Movables", "WHEELCHAIR_RAMP", "Door", true, "Z", -176, nil, nil, "Manual Fold-Out Wheelchair Ramp"),
	joint("M2_Wiper_Left", "Movables", "WIPER_LEFT", "Lever", false, "Z", 78, nil, "ToggleWipers", "Left Pantograph Wiper"),
	joint("M2_Wiper_Right", "Movables", "WIPER_RIGHT", "Lever", false, "Z", -78, nil, "ToggleWipers", "Right Pantograph Wiper"),

	-- M4 Steering Column, Footwell, Cab Door, Handbrake & Isolators (10 Motor6Ds)
	joint("M4_Steering_Wheel", "Cockpit", "STEERING_WHEEL", "Twist", false, "Z", 720, nil, nil, "King Long 460mm Steering Wheel"),
	joint("M4_Stalk_Left_Signal", "Cockpit", "STALK_LEFT_SIGNAL", "Lever", true, "Z", 18, nil, "LeftIndicator", "Left Turn Signal / High-Beam Stalk", {
		SecondaryAxis = "Y",
		SecondaryThrowDeg = 12,
	}),
	joint("M4_Stalk_Right_Retarder", "Cockpit", "STALK_RIGHT_RETARDER", "Lever", true, "Z", -36, nil, nil, "Right Hydraulic Retarder Stalk (Stages 0-4)"),
	joint("M4_Ignition_Key", "Cockpit", "IGNITION_KEY", "Twist", true, "Z", -90, nil, nil, "Ignition Key (OFF/ACC/ON/START)"),
	joint("M4_Pedal_Brake", "Cockpit", "PEDAL_BRAKE", "Lever", false, "X", -18, nil, nil, "Pneumatic Service Brake Pedal"),
	joint("M4_Pedal_Throttle", "Cockpit", "PEDAL_THROTTLE", "Lever", false, "X", -22, nil, nil, "Organ-Style Electronic Throttle Pedal"),
	joint("M4_Parking_Brake_Lever", "Cockpit", "PARKING_BRAKE", "Lever", true, "X", 52, nil, "ToggleParkingBrake", "Pneumatic Parking Brake Valve Lever"),
	joint("M4_Master_Battery_Switch", "Cockpit", "MASTER_BATTERY", "Twist", true, "Z", 90, nil, nil, "Master Battery Isolator Rotary Switch"),
	joint("M4_Left_Emergency_Btn", "Cockpit", "EMG_BTN", "Plunger", true, "Z", nil, m2s(0.0030), nil, "Emergency Door / Power Override Plunger"),
	joint("M4_Driver_Cab_Door", "Cockpit", "CAB_DOOR", "Door", true, "Y", -95, nil, nil, "Driver Cab Hinged Partition Door"),

	-- M4 Instrument Cluster Needles (6 Motor6Ds; clockwise sweep around cluster normal +Z)
	joint("M4_Needle_RPM", "Cockpit", "NEEDLE_RPM", "Needle", false, "Z", -220, nil, nil, "Tachometer Needle (0-3500 RPM)"),
	joint("M4_Needle_Speed", "Cockpit", "NEEDLE_SPEED", "Needle", false, "Z", -220, nil, nil, "Speedometer Needle (0-140 km/h)"),
	joint("M4_Needle_Volt", "Cockpit", "NEEDLE_VOLT", "Needle", false, "Z", -120, nil, nil, "Battery Voltmeter Needle (18-32 V)"),
	joint("M4_Needle_Air", "Cockpit", "NEEDLE_AIR", "Needle", false, "Z", -120, nil, nil, "Air Brake Pressure Needle (0-12 bar)"),
	joint("M4_Needle_Temp", "Cockpit", "NEEDLE_TEMP", "Needle", false, "Z", -120, nil, nil, "Coolant Temperature Needle (40-120 C)"),
	joint("M4_Needle_Fuel", "Cockpit", "NEEDLE_FUEL", "Needle", false, "Z", -120, nil, nil, "Diesel Fuel Level Needle (0-1/1)"),
}

for _, item in ipairs(RIGHT_WING_ROCKER_META) do
	table.insert(JOINTS, joint(item.Part, "Cockpit", item.Id, "Rocker", true, "X", 14, nil, item.Action, item.Label))
end
for _, item in ipairs(LEFT_WING_ROCKER_META) do
	table.insert(JOINTS, joint(item.Part, "Cockpit", item.Id, "Rocker", true, "X", 14, nil, item.Action, item.Label))
end
for _, item in ipairs(CONSOLE_SWITCH_META) do
	table.insert(JOINTS, joint(item.Part, "Cockpit", item.Id, "Rocker", true, "X", 14, nil, item.Action, item.Label))
end
for _, item in ipairs(ZF_KEYPAD_META) do
	table.insert(JOINTS, joint(item.Part, "Cockpit", item.Id, "Plunger", true, "Z", nil, m2s(0.0025), item.Action, item.Label))
end

local JOINTS_BY_PART: { [string]: RigJointSpec } = {}
local JOINTS_BY_CONTROL_ID: { [string]: RigJointSpec } = {}
for _, spec in ipairs(JOINTS) do
	JOINTS_BY_PART[spec.PartName] = spec
	JOINTS_BY_CONTROL_ID[spec.ControlId] = spec
	if spec.SourceAliases then
		for _, alias in ipairs(spec.SourceAliases) do
			JOINTS_BY_PART[alias] = spec
		end
	end
end

local KingLongRigManifest = {
	ModelName = "KingLong_XMQ6127AGW",
	RiggedContainerName = "KingLong_XMQ6127AGW_Rigged",
	RawImportContainerName = "KingLong_Import_Raw",
	PrimaryPartName = "ChassisOrigin",
	RbxmSavePath = "assets/roblox/KingLong_XMQ6127AGW.rbxm",

	Tags = table.freeze({
		CockpitInteractable = "CockpitInteractable",
		AnimatedPart = "KingLongAnimated",
		DisplayScreen = "BusDisplayScreen",
	}),

	-- Exact M1 Physics Chassis <-> M2/M3 Visual Rig Scale & Axis Contract
	ChassisContract = table.freeze({
		MetersPerStud = GameConfig.METERS_PER_STUD, -- 0.28 m/stud
		StudsPerMeter = GameConfig.STUDS_PER_METER, -- 3.5714285714285716 studs/m
		LengthMeters = 11.98,
		WidthMeters = 2.55,
		HeightMeters = 3.09,
		RoofCrownMeters = 2.86,
		GroundClearanceMeters = 0.30,
		LowFloorSillMeters = 0.34,
		CabinDeckTopMeters = 0.346,
		DriverPlatformTopMeters = 0.540,
		RearRaisedAisleTopMeters = 0.910,
		RearSeatPlinthTopMeters = 1.060,
		WheelbaseMeters = 6.00,
		FrontAxleZStuds = -m2s(3.32),
		RearAxleZStuds = m2s(2.68),
		WheelRadiusStuds = m2s(0.48),
		ChassisRootRestHeightStuds = m2s(0.34), -- ChassisRoot sits +1.2143 studs above ChassisOrigin (0,0,0)
		Axes = table.freeze({
			Forward = -Vector3.zAxis, -- -Z = Front bumper
			Right = Vector3.xAxis, -- +X = Curbside (2-2-0 doors)
			Up = Vector3.yAxis, -- +Y = Up from road plane
		}),
	}),

	Modules = table.freeze({
		table.freeze({ Key = "M1_Shell" :: ModuleKey, FbxFileName = "KingLong_XMQ6127AGW_M1_Shell.fbx", TargetFolder = "ExteriorShell" :: TargetFolderName, ExpectedMeshCount = 28, RecommendedImportScaleUnit = "Centimeter" :: "Centimeter" }),
		table.freeze({ Key = "M1_Branding" :: ModuleKey, FbxFileName = "KingLong_XMQ6127AGW_M1_Branding.fbx", TargetFolder = "Branding" :: TargetFolderName, ExpectedMeshCount = 6, RecommendedImportScaleUnit = "Centimeter" :: "Centimeter" }),
		table.freeze({ Key = "M2_Movables" :: ModuleKey, FbxFileName = "KingLong_XMQ6127AGW_M2_Movables.fbx", TargetFolder = "Movables" :: TargetFolderName, ExpectedMeshCount = 14, RecommendedImportScaleUnit = "Centimeter" :: "Centimeter" }),
		table.freeze({ Key = "M3_Interior" :: ModuleKey, FbxFileName = "KingLong_XMQ6127AGW_M3_Interior.fbx", TargetFolder = "Interior" :: TargetFolderName, ExpectedMeshCount = 18, RecommendedImportScaleUnit = "Centimeter" :: "Centimeter" }),
		table.freeze({ Key = "M4_Cockpit" :: ModuleKey, FbxFileName = "KingLong_XMQ6127AGW_M4_Cockpit.fbx", TargetFolder = "Cockpit" :: TargetFolderName, ExpectedMeshCount = 66, RecommendedImportScaleUnit = "Centimeter" :: "Centimeter" }),
	}),

	ExpectedTotalMeshParts = 132,
	ExpectedMotor6DCount = #JOINTS, -- 66 Motor6Ds

	StaticMeshNames = table.freeze({
		ExteriorShell = table.freeze({
			"M1_Body_Shell_Base", "M1_Front_BumperAndCheeks", "M1_Front_DestMatrixBox",
			"M1_Front_HeadlampAssembly", "M1_Front_LightLenses", "M1_Front_WiperApron",
			"M1_Glass_FritMask", "M1_Glass_Rear", "M1_Glass_Side", "M1_Glass_Windshield",
			"M1_Rear_BumperAndFogLamps", "M1_Rear_EngineLidAndLouvers", "M1_Rear_InteriorGlassProps",
			"M1_Rear_Taillights", "M1_Rear_WindowSurroundAndHeader", "M1_Roof_ACPod",
			"M1_Roof_FrontBrow", "M1_Roof_HatchesAndRails", "M1_Side_DestMatrixBox",
			"M1_Side_GlazingMask_Trim", "M1_Side_Pillars_Curb", "M1_Side_Pillars_Driver",
			"M1_Side_RearGlassWrap", "M1_Side_TransomVents", "M1_Trim_SideHardwareAndMarkers",
			"M1_Trim_SidePanelsAndLouvers", "M1_Trim_WheelArchesAndUnderbody", "M1_Window_Frit_Dots",
		}),
		Branding = table.freeze({
			"M1_Brand_Decals_Curb", "M1_Brand_Decals_Driver", "M1_Brand_Decals_Front",
			"M1_Brand_Decals_Rear", "M1_Brand_Emblems3D", "M1_Brand_Plates",
		}),
		Movables = table.freeze({
			"M2_Door_Sills", "M2_Mirror_Left", "M2_Mirror_Right",
		}),
		Interior = table.freeze({
			"M3_Amman_Validator_Unit", "M3_Cabin_Ceiling_And_Lighting", "M3_Cabin_Floor_And_Steps",
			"M3_Cabin_Hanging_Straps", "M3_Cabin_LED_Strips", "M3_Cabin_Safety_Props",
			"M3_Cabin_Seats_Front", "M3_Cabin_Seats_Rear", "M3_Cabin_Stanchions_And_Rails",
			"M3_Cabin_Walls_And_Trim", "M3_Door_Header_Hardware", "M3_Driver_Partition",
			"M3_Front_Bulkhead_Props", "M3_Interior_Decals", "M3_Kentkart_Overhead_LCD",
			"M3_Overhead_Stop_Box", "M3_Sewoo_Printer", "M3_Validator_Screen",
		}),
		Cockpit = table.freeze({
			"M4_Cluster_LCD", "M4_Column_Shroud", "M4_Dashboard_Body", "M4_Dead_Pedal",
			"M4_Driver_Floormat", "M4_Driver_Seat", "M4_Gauge_Cluster", "M4_Left_Console_Controls",
			"M4_Left_Panel_Controls", "M4_Right_Panel_Controls", "M4_ZF_Gearbox_Keypad",
		}),
	}),

	Joints = table.freeze(JOINTS),
	JointsByPart = table.freeze(JOINTS_BY_PART),
	JointsByControlId = table.freeze(JOINTS_BY_CONTROL_ID),

	Screens = table.freeze({
		table.freeze({
			ScreenId = "ClusterLCD",
			PartName = "M4_Cluster_LCD",
			Folder = "Cockpit" :: TargetFolderName,
			WidthMeters = 0.124,
			HeightMeters = 0.078,
			Description = "Center CAN-bus multi-function instrument cluster LCD (124x78 mm, Cold & Dark until ignition)",
		}) :: ScreenSurfaceSpec,
		table.freeze({
			ScreenId = "KentkartOverheadLCD",
			PartName = "M3_Kentkart_Overhead_LCD",
			Folder = "Interior" :: TargetFolderName,
			WidthMeters = 0.520,
			HeightMeters = 0.300,
			Description = "Passenger-facing upper partition Kentkart Route 99 next-stop info monitor",
		}) :: ScreenSurfaceSpec,
		table.freeze({
			ScreenId = "AmmanValidatorScreen",
			PartName = "M3_Validator_Screen",
			Folder = "Interior" :: TargetFolderName,
			WidthMeters = 0.088,
			HeightMeters = 0.116,
			Description = "Front entrance stanchion Amman Vision / Kentkart NFC fare validator LCD",
		}) :: ScreenSurfaceSpec,
		table.freeze({
			ScreenId = "OverheadStopSign",
			PartName = "M3_Overhead_Stop_Box",
			Folder = "Interior" :: TargetFolderName,
			WidthMeters = 0.320,
			HeightMeters = 0.095,
			Description = "Front bulkhead passenger STOP requested LED display box",
		}) :: ScreenSurfaceSpec,
	}),

	AudioAnchorNames = table.freeze({
		"EngineAudioAnchor",
		"CabinAudioAnchor",
		"BrakeAudioAnchor",
		"KneelAudioAnchor",
		"FrontDoorAudioAnchor",
		"MidDoorAudioAnchor",
		"CockpitAudioAnchor",
	}),
}

return table.freeze(KingLongRigManifest)
