--!strict
--[[
	tools/roblox/assemble_kinglong_model.luau
	1-Click Idempotent Roblox Studio Command Bar Assembly & Motor6D Rigging Script
	for the 5-module 1:1 King Long XMQ6127AGW (Amman BRT Simulator — Ticket M3.0).

	HOW TO RUN IN ROBLOX STUDIO:
	  1. Create a Folder named `KingLong_Import_Raw` in `Workspace` (or import directly
	     into `Workspace` and this script will auto-group the 5 imported FBX models).
	  2. Import all 5 FBX files from `assets/exports/KingLong_XMQ6127AGW_*.fbx` using
	     File -> Import 3D with:
	       - Import File as Single Mesh: OFF
	       - Rig Type: None
	       - Scale Unit: Centimeter (for M1_Shell, M2_Movables, M3_Interior, M4_Cockpit)
	                     Meter      (for M1_Branding — verify preview ~42.8 studs long)
	       - Anchored: ON
	       - Insert Using Scene Position: ON
	       - Invert Negative Faces: OFF
	  3. Paste this entire script into Roblox Studio's Command Bar (or Model -> Run Script)
	     and press Enter.
	  4. Right-click the selected `Workspace.KingLong_XMQ6127AGW_Rigged.KingLong_XMQ6127AGW`
	     in Explorer -> Save to File... -> `assets/roblox/KingLong_XMQ6127AGW.rbxm`.
]]

local CollectionService = game:GetService("CollectionService")
local Selection = game:GetService("Selection")
local Workspace = game:GetService("Workspace")

-- ============================================================================
-- 1. Exact M1 Scale & Factory Dimension Constants (1 stud = 0.28 m)
-- ============================================================================
local METERS_PER_STUD = 0.28
local STUDS_PER_METER = 1 / METERS_PER_STUD -- 3.5714285714285716

local function m2s(m: number): number
	return m * STUDS_PER_METER
end

local function s2m(s: number): number
	return s * METERS_PER_STUD
end

local TARGET_LENGTH_M, TARGET_WIDTH_M, TARGET_HEIGHT_M = 11.98, 2.55, 3.09
local LOW_FLOOR_SILL_M, WHEEL_RADIUS_M, DOOR_HEIGHT_M = 0.34, 0.48, 2.06
local FRONT_AXLE_FWD_M, REAR_AXLE_FWD_M = 3.32, -2.68
local FRONT_DOOR_CENTER_M, MID_DOOR_CENTER_M = 4.975, 0.145
local HALF_L_M, HALF_W_M = TARGET_LENGTH_M * 0.5, TARGET_WIDTH_M * 0.5

local RAW_FOLDER_NAME, RIGGED_CONTAINER_NAME, MODEL_NAME = "KingLong_Import_Raw", "KingLong_XMQ6127AGW_Rigged", "KingLong_XMQ6127AGW"
local SAVE_PATH_HINT = "assets/roblox/KingLong_XMQ6127AGW.rbxm"
local TAG_INTERACTABLE, TAG_ANIMATED, TAG_SCREEN = "CockpitInteractable", "KingLongAnimated", "BusDisplayScreen"

type ModuleId = "M1_Shell" | "M1_Branding" | "M2_Movables" | "M3_Interior" | "M4_Cockpit"
type FolderName = "ExteriorShell" | "Branding" | "Movables" | "Interior" | "Cockpit"

type ModuleDef = {
	Id: ModuleId,
	Patterns: { string },
	TargetFolder: FolderName,
	ExpectedCount: number,
	ExpectedSpanMeters: number,
	OriginAnchorPart: string,
}

local MODULE_DEFS: { ModuleDef } = {
	{ Id = "M1_Shell", Patterns = { "m1_shell" }, TargetFolder = "ExteriorShell", ExpectedCount = 28, ExpectedSpanMeters = 11.98, OriginAnchorPart = "M1_Body_Shell_Base" },
	{ Id = "M1_Branding", Patterns = { "m1_branding", "branding" }, TargetFolder = "Branding", ExpectedCount = 6, ExpectedSpanMeters = 12.01, OriginAnchorPart = "M1_Brand_Plates" },
	{ Id = "M2_Movables", Patterns = { "m2_movables", "movables" }, TargetFolder = "Movables", ExpectedCount = 14, ExpectedSpanMeters = 9.17, OriginAnchorPart = "M2_Door_Sills" },
	{ Id = "M3_Interior", Patterns = { "m3_interior", "interior" }, TargetFolder = "Interior", ExpectedCount = 18, ExpectedSpanMeters = 11.60, OriginAnchorPart = "M3_Cabin_Floor_And_Steps" },
	{ Id = "M4_Cockpit", Patterns = { "m4_cockpit", "cockpit" }, TargetFolder = "Cockpit", ExpectedCount = 66, ExpectedSpanMeters = 2.45, OriginAnchorPart = "M4_Dashboard_Body" },
}

-- ============================================================================
-- 2. Joint & Control Metadata Table (66 Motor6Ds)
-- ============================================================================
type JointMeta = {
	CanonicalName: string,
	ControlId: string,
	ControlType: "Rocker" | "Plunger" | "Lever" | "Twist" | "Door" | "Needle",
	Interactive: boolean,
	PivotAxis: "X" | "Y" | "Z",
	ThrowDeg: number?,
	ThrowStuds: number?,
	SecondaryAxis: ("X" | "Y" | "Z")?,
	SecondaryThrowDeg: number?,
	ActionId: string?,
	BasisKind: "Chassis" | "Column" | "Ignition" | "Cluster" | "RightWing" | "LeftWing" | "ConsoleDeck" | "Terrace" | "LeftSkirt" | "Wiper",
	Axle: ("Front" | "Rear")?,
	Side: ("Left" | "Right")?,
	Corner: ("FL" | "FR" | "RL" | "RR")?,
}

local JOINT_MAP: { [string]: JointMeta } = {}

local function regJoint(names: { string }, meta: JointMeta)
	for _, n in ipairs(names) do
		JOINT_MAP[n] = meta
	end
end

-- M2 Movables (11 Motor6Ds)
regJoint({ "M2_Wheel_FL" }, { CanonicalName = "M2_Wheel_FL", ControlId = "WHEEL_FL", ControlType = "Twist", Interactive = false, PivotAxis = "X", ThrowDeg = 360, SecondaryAxis = "Y", SecondaryThrowDeg = 53.5, BasisKind = "Chassis", Axle = "Front", Side = "Left", Corner = "FL" })
regJoint({ "M2_Wheel_FR" }, { CanonicalName = "M2_Wheel_FR", ControlId = "WHEEL_FR", ControlType = "Twist", Interactive = false, PivotAxis = "X", ThrowDeg = 360, SecondaryAxis = "Y", SecondaryThrowDeg = 53.5, BasisKind = "Chassis", Axle = "Front", Side = "Right", Corner = "FR" })
regJoint({ "M2_Wheel_RL", "M2_Wheel_RL_Dual" }, { CanonicalName = "M2_Wheel_RL_Dual", ControlId = "WHEEL_RL", ControlType = "Twist", Interactive = false, PivotAxis = "X", ThrowDeg = 360, BasisKind = "Chassis", Axle = "Rear", Side = "Left", Corner = "RL" })
regJoint({ "M2_Wheel_RR", "M2_Wheel_RR_Dual" }, { CanonicalName = "M2_Wheel_RR_Dual", ControlId = "WHEEL_RR", ControlType = "Twist", Interactive = false, PivotAxis = "X", ThrowDeg = 360, BasisKind = "Chassis", Axle = "Rear", Side = "Right", Corner = "RR" })
regJoint({ "M2_Door_Front_LeafF" }, { CanonicalName = "M2_Door_Front_LeafF", ControlId = "DOOR_FRONT_LEAF_F", ControlType = "Door", Interactive = false, PivotAxis = "Y", ThrowDeg = 90, ThrowStuds = m2s(0.55), ActionId = "ToggleFrontDoor", BasisKind = "Chassis" })
regJoint({ "M2_Door_Front_LeafR" }, { CanonicalName = "M2_Door_Front_LeafR", ControlId = "DOOR_FRONT_LEAF_R", ControlType = "Door", Interactive = false, PivotAxis = "Y", ThrowDeg = -90, ThrowStuds = m2s(0.55), ActionId = "ToggleFrontDoor", BasisKind = "Chassis" })
regJoint({ "M2_Door_Mid_LeafF" }, { CanonicalName = "M2_Door_Mid_LeafF", ControlId = "DOOR_MID_LEAF_F", ControlType = "Door", Interactive = false, PivotAxis = "Y", ThrowDeg = 90, ThrowStuds = m2s(0.55), ActionId = "ToggleMiddleDoor", BasisKind = "Chassis" })
regJoint({ "M2_Door_Mid_LeafR" }, { CanonicalName = "M2_Door_Mid_LeafR", ControlId = "DOOR_MID_LEAF_R", ControlType = "Door", Interactive = false, PivotAxis = "Y", ThrowDeg = -90, ThrowStuds = m2s(0.55), ActionId = "ToggleMiddleDoor", BasisKind = "Chassis" })
regJoint({ "M2_Wheelchair_Ramp" }, { CanonicalName = "M2_Wheelchair_Ramp", ControlId = "WHEELCHAIR_RAMP", ControlType = "Door", Interactive = true, PivotAxis = "Z", ThrowDeg = -176, BasisKind = "Chassis" })
regJoint({ "M2_Wiper_Left" }, { CanonicalName = "M2_Wiper_Left", ControlId = "WIPER_LEFT", ControlType = "Lever", Interactive = false, PivotAxis = "Z", ThrowDeg = 78, ActionId = "ToggleWipers", BasisKind = "Wiper" })
regJoint({ "M2_Wiper_Right" }, { CanonicalName = "M2_Wiper_Right", ControlId = "WIPER_RIGHT", ControlType = "Lever", Interactive = false, PivotAxis = "Z", ThrowDeg = -78, ActionId = "ToggleWipers", BasisKind = "Wiper" })

-- M4 Primary Driver Controls & Needles
regJoint({ "M4_Steering_Wheel" }, { CanonicalName = "M4_Steering_Wheel", ControlId = "STEERING_WHEEL", ControlType = "Twist", Interactive = false, PivotAxis = "Z", ThrowDeg = 720, BasisKind = "Column" })
regJoint({ "M4_Stalk_Left_Signal" }, { CanonicalName = "M4_Stalk_Left_Signal", ControlId = "STALK_LEFT_SIGNAL", ControlType = "Lever", Interactive = true, PivotAxis = "Z", ThrowDeg = 18, SecondaryAxis = "Y", SecondaryThrowDeg = 12, ActionId = "LeftIndicator", BasisKind = "Column" })
regJoint({ "M4_Stalk_Right_Retarder" }, { CanonicalName = "M4_Stalk_Right_Retarder", ControlId = "STALK_RIGHT_RETARDER", ControlType = "Lever", Interactive = true, PivotAxis = "Z", ThrowDeg = -36, BasisKind = "Column" })
regJoint({ "M4_Ignition_Key" }, { CanonicalName = "M4_Ignition_Key", ControlId = "IGNITION_KEY", ControlType = "Twist", Interactive = true, PivotAxis = "Z", ThrowDeg = -90, BasisKind = "Ignition" })
regJoint({ "M4_Pedal_Brake" }, { CanonicalName = "M4_Pedal_Brake", ControlId = "PEDAL_BRAKE", ControlType = "Lever", Interactive = false, PivotAxis = "X", ThrowDeg = -18, BasisKind = "Chassis" })
regJoint({ "M4_Pedal_Throttle" }, { CanonicalName = "M4_Pedal_Throttle", ControlId = "PEDAL_THROTTLE", ControlType = "Lever", Interactive = false, PivotAxis = "X", ThrowDeg = -22, BasisKind = "Chassis" })
regJoint({ "M4_Parking_Brake_Lever" }, { CanonicalName = "M4_Parking_Brake_Lever", ControlId = "PARKING_BRAKE", ControlType = "Lever", Interactive = true, PivotAxis = "X", ThrowDeg = 52, ActionId = "ToggleParkingBrake", BasisKind = "Chassis" })
regJoint({ "M4_Master_Battery_Switch" }, { CanonicalName = "M4_Master_Battery_Switch", ControlId = "MASTER_BATTERY", ControlType = "Twist", Interactive = true, PivotAxis = "Z", ThrowDeg = 90, BasisKind = "LeftSkirt" })
regJoint({ "M4_Left_Emergency_Btn" }, { CanonicalName = "M4_Left_Emergency_Btn", ControlId = "EMG_BTN", ControlType = "Plunger", Interactive = true, PivotAxis = "Z", ThrowStuds = m2s(0.0030), BasisKind = "ConsoleDeck" })
regJoint({ "M4_Driver_Cab_Door" }, { CanonicalName = "M4_Driver_Cab_Door", ControlId = "CAB_DOOR", ControlType = "Door", Interactive = true, PivotAxis = "Y", ThrowDeg = -95, BasisKind = "Chassis" })

for _, nSpec in ipairs({
	{ Name = "M4_Needle_RPM", Id = "NEEDLE_RPM", Sweep = -220 },
	{ Name = "M4_Needle_Speed", Id = "NEEDLE_SPEED", Sweep = -220 },
	{ Name = "M4_Needle_Volt", Id = "NEEDLE_VOLT", Sweep = -120 },
	{ Name = "M4_Needle_Air", Id = "NEEDLE_AIR", Sweep = -120 },
	{ Name = "M4_Needle_Temp", Id = "NEEDLE_TEMP", Sweep = -120 },
	{ Name = "M4_Needle_Fuel", Id = "NEEDLE_FUEL", Sweep = -120 },
}) do
	regJoint({ nSpec.Name }, { CanonicalName = nSpec.Name, ControlId = nSpec.Id, ControlType = "Needle", Interactive = false, PivotAxis = "Z", ThrowDeg = nSpec.Sweep, BasisKind = "Cluster" })
end

local ROCKER_ACTIONS: { [number]: string } = {
	[1] = "ToggleHeadlights", [3] = "ToggleInteriorLights", [6] = "ToggleKneel",
	[7] = "ToggleFrontDoor", [8] = "ToggleMiddleDoor", [10] = "ToggleHazards", [11] = "ToggleWipers",
}
for i = 1, 16 do
	local c = string.format("R%02d", i)
	regJoint({ `M4_Rocker_{c}` }, { CanonicalName = `M4_Rocker_{c}`, ControlId = c, ControlType = "Rocker", Interactive = true, PivotAxis = "X", ThrowDeg = 14, ActionId = ROCKER_ACTIONS[i], BasisKind = "RightWing" })
end
for i = 1, 12 do
	local c = string.format("L%02d", i)
	regJoint({ `M4_Rocker_{c}` }, { CanonicalName = `M4_Rocker_{c}`, ControlId = c, ControlType = "Rocker", Interactive = true, PivotAxis = "X", ThrowDeg = 14, BasisKind = "LeftWing" })
end
for i = 1, 5 do
	local c, p = string.format("C%02d", i), string.format("M4_Console_Sw_%02d", i)
	regJoint({ p }, { CanonicalName = p, ControlId = c, ControlType = "Rocker", Interactive = true, PivotAxis = "X", ThrowDeg = 14, BasisKind = "ConsoleDeck" })
end
for _, g in ipairs({ "1", "2", "3", "D", "N", "R" }) do
	regJoint({ `M4_ZF_Btn_{g}` }, { CanonicalName = `M4_ZF_Btn_{g}`, ControlId = `ZF_{g}`, ControlType = "Plunger", Interactive = true, PivotAxis = "Z", ThrowStuds = m2s(0.0025), ActionId = `Gear{g}`, BasisKind = "Terrace" })
end

local SCREEN_PARTS: { [string]: string } = {
	M4_Cluster_LCD = "ClusterLCD", M3_Kentkart_Overhead_LCD = "KentkartOverheadLCD",
	M3_Validator_Screen = "AmmanValidatorScreen", M3_Overhead_Stop_Box = "OverheadStopSign",
}

local EXPECTED_ALL_PARTS: { string } = {
	-- M1_Shell (28)
	"M1_Body_Shell_Base", "M1_Front_BumperAndCheeks", "M1_Front_DestMatrixBox", "M1_Front_HeadlampAssembly",
	"M1_Front_LightLenses", "M1_Front_WiperApron", "M1_Glass_FritMask", "M1_Glass_Rear", "M1_Glass_Side",
	"M1_Glass_Windshield", "M1_Rear_BumperAndFogLamps", "M1_Rear_EngineLidAndLouvers", "M1_Rear_InteriorGlassProps",
	"M1_Rear_Taillights", "M1_Rear_WindowSurroundAndHeader", "M1_Roof_ACPod", "M1_Roof_FrontBrow",
	"M1_Roof_HatchesAndRails", "M1_Side_DestMatrixBox", "M1_Side_GlazingMask_Trim", "M1_Side_Pillars_Curb",
	"M1_Side_Pillars_Driver", "M1_Side_RearGlassWrap", "M1_Side_TransomVents", "M1_Trim_SideHardwareAndMarkers",
	"M1_Trim_SidePanelsAndLouvers", "M1_Trim_WheelArchesAndUnderbody", "M1_Window_Frit_Dots",
	-- M1_Branding (6)
	"M1_Brand_Decals_Curb", "M1_Brand_Decals_Driver", "M1_Brand_Decals_Front", "M1_Brand_Decals_Rear",
	"M1_Brand_Emblems3D", "M1_Brand_Plates",
	-- M2_Movables (14)
	"M2_Door_Front_LeafF", "M2_Door_Front_LeafR", "M2_Door_Mid_LeafF", "M2_Door_Mid_LeafR", "M2_Door_Sills",
	"M2_Mirror_Left", "M2_Mirror_Right", "M2_Wheel_FL", "M2_Wheel_FR", "M2_Wheel_RL_Dual", "M2_Wheel_RR_Dual",
	"M2_Wheelchair_Ramp", "M2_Wiper_Left", "M2_Wiper_Right",
	-- M3_Interior (18)
	"M3_Amman_Validator_Unit", "M3_Cabin_Ceiling_And_Lighting", "M3_Cabin_Floor_And_Steps", "M3_Cabin_Hanging_Straps",
	"M3_Cabin_LED_Strips", "M3_Cabin_Safety_Props", "M3_Cabin_Seats_Front", "M3_Cabin_Seats_Rear",
	"M3_Cabin_Stanchions_And_Rails", "M3_Cabin_Walls_And_Trim", "M3_Door_Header_Hardware", "M3_Driver_Partition",
	"M3_Front_Bulkhead_Props", "M3_Interior_Decals", "M3_Kentkart_Overhead_LCD", "M3_Overhead_Stop_Box",
	"M3_Sewoo_Printer", "M3_Validator_Screen",
	-- M4_Cockpit static (11)
	"M4_Cluster_LCD", "M4_Column_Shroud", "M4_Dashboard_Body", "M4_Dead_Pedal", "M4_Driver_Floormat",
	"M4_Driver_Seat", "M4_Gauge_Cluster", "M4_Left_Console_Controls", "M4_Left_Panel_Controls",
	"M4_Right_Panel_Controls", "M4_ZF_Gearbox_Keypad",
}
for _, meta in pairs(JOINT_MAP) do
	if string.sub(meta.CanonicalName, 1, 3) == "M4_" and not table.find(EXPECTED_ALL_PARTS, meta.CanonicalName) then
		table.insert(EXPECTED_ALL_PARTS, meta.CanonicalName)
	end
end

-- ============================================================================
-- 3. Geometry, Orthonormal Basis & Bounding-Box Helpers
-- ============================================================================
local function cleanImportedPartName(rawName: string): string
	local trimmed = string.gsub(rawName, "%.%d+$", "")
	trimmed = string.gsub(trimmed, "_Mesh$", "")
	return trimmed
end

local function computeWorldAABB(parts: { BasePart }): (Vector3, Vector3)
	local minX, minY, minZ = math.huge, math.huge, math.huge
	local maxX, maxY, maxZ = -math.huge, -math.huge, -math.huge
	for _, p in ipairs(parts) do
		local cf = p.CFrame
		local hs = p.Size * 0.5
		local rx = math.abs(cf.XVector.X) * hs.X + math.abs(cf.YVector.X) * hs.Y + math.abs(cf.ZVector.X) * hs.Z
		local ry = math.abs(cf.XVector.Y) * hs.X + math.abs(cf.YVector.Y) * hs.Y + math.abs(cf.ZVector.Y) * hs.Z
		local rz = math.abs(cf.XVector.Z) * hs.X + math.abs(cf.YVector.Z) * hs.Y + math.abs(cf.ZVector.Z) * hs.Z
		local pos = cf.Position
		minX, maxX = math.min(minX, pos.X - rx), math.max(maxX, pos.X + rx)
		minY, maxY = math.min(minY, pos.Y - ry), math.max(maxY, pos.Y + ry)
		minZ, maxZ = math.min(minZ, pos.Z - rz), math.max(maxZ, pos.Z + rz)
	end
	return Vector3.new(minX, minY, minZ), Vector3.new(maxX, maxY, maxZ)
end

local function scalePartsAroundWorldOrigin(parts: { BasePart }, scale: number)
	for _, p in ipairs(parts) do
		local cf = p.CFrame
		p.Size = p.Size * scale
		p.CFrame = CFrame.new(cf.Position * scale) * cf.Rotation
		if p:IsA("MeshPart") then
			local piv = p.PivotOffset
			p.PivotOffset = CFrame.new(piv.Position * scale) * piv.Rotation
		end
	end
end

local function translateParts(parts: { BasePart }, delta: Vector3)
	for _, p in ipairs(parts) do
		p.CFrame = p.CFrame + delta
	end
end

local function rotateParts180YawAroundOrigin(parts: { BasePart })
	local rot180 = CFrame.Angles(0, math.pi, 0)
	for _, p in ipairs(parts) do
		p.CFrame = rot180 * p.CFrame
	end
end

-- Exact right-handed CFrame builder (+Z = zExact.Unit, +X orthonormalized from xHint)
local function frameFromZ(pos: Vector3, xHint: Vector3, zExact: Vector3): CFrame
	local z = zExact.Unit
	local xProj = xHint - z * xHint:Dot(z)
	local x = if xProj.Magnitude > 1e-5 then xProj.Unit else Vector3.xAxis
	local y = z:Cross(x).Unit
	return CFrame.fromMatrix(pos, x, y, z)
end

-- Exact right-handed CFrame builder (+X = xExact.Unit, +Z orthonormalized from zHint)
local function frameFromX(pos: Vector3, xExact: Vector3, zHint: Vector3): CFrame
	local x = xExact.Unit
	local zProj = zHint - x * zHint:Dot(x)
	local z = if zProj.Magnitude > 1e-5 then zProj.Unit else Vector3.zAxis
	local y = z:Cross(x).Unit
	return CFrame.fromMatrix(pos, x, y, z)
end

-- ============================================================================
-- 4. Input Discovery & Module Validation (`Workspace.KingLong_Import_Raw`)
-- ============================================================================
local function matchModuleId(containerName: string): ModuleId?
	local lower = string.lower(containerName)
	for _, def in ipairs(MODULE_DEFS) do
		for _, pat in ipairs(def.Patterns) do
			if string.find(lower, pat, 1, true) ~= nil then
				return def.Id
			end
		end
	end
	return nil
end

local function ensureRawImportContainer(): Instance
	local rawFolder = Workspace:FindFirstChild(RAW_FOLDER_NAME)
	if rawFolder then
		return rawFolder
	end

	-- Convenience: if user imported the 5 FBX models directly into Workspace, auto-group them
	local looseMatches: { Instance } = {}
	for _, child in ipairs(Workspace:GetChildren()) do
		if child ~= script and child.Name ~= RIGGED_CONTAINER_NAME and matchModuleId(child.Name) ~= nil then
			table.insert(looseMatches, child)
		end
	end
	if #looseMatches > 0 then
		local created = Instance.new("Folder")
		created.Name = RAW_FOLDER_NAME
		created.Parent = Workspace
		for _, inst in ipairs(looseMatches) do
			inst.Parent = created
		end
		print(`[KingLongRig] Auto-grouped {#looseMatches} imported FBX containers into Workspace.{RAW_FOLDER_NAME}`)
		return created
	end

	error(
		`[KingLongRig] Missing Workspace.{RAW_FOLDER_NAME}! Create Folder '{RAW_FOLDER_NAME}' in Workspace and import all 5 KingLong_XMQ6127AGW_*.fbx files into it first.`
	)
end

local rawContainer = ensureRawImportContainer()
local discoveredContainers: { [ModuleId]: { Instance } } = {
	M1_Shell = {}, M1_Branding = {}, M2_Movables = {}, M3_Interior = {}, M4_Cockpit = {},
}
for _, child in ipairs(rawContainer:GetChildren()) do
	local modId = matchModuleId(child.Name)
	if modId then
		table.insert(discoveredContainers[modId], child)
	elseif child:IsA("MeshPart") then
		local n = cleanImportedPartName(child.Name)
		local p3 = string.sub(n, 1, 3)
		local pfx: ModuleId? = if string.sub(n, 1, 9) == "M1_Brand_" then "M1_Branding"
			elseif p3 == "M1_" then "M1_Shell"
			elseif p3 == "M2_" then "M2_Movables"
			elseif p3 == "M3_" then "M3_Interior"
			elseif p3 == "M4_" then "M4_Cockpit"
			else nil
		if pfx then
			table.insert(discoveredContainers[pfx], child)
		end
	end
end

local missingModules: { string } = {}
for _, def in ipairs(MODULE_DEFS) do
	if #discoveredContainers[def.Id] == 0 then
		table.insert(missingModules, `{def.Id} (expected {def.ExpectedCount} MeshParts)`)
	end
end
if #missingModules > 0 then
	error(`[KingLongRig] ABORTED — Missing imported FBX module(s) in Workspace.{RAW_FOLDER_NAME}: {table.concat(missingModules, ", ")}`)
end

-- ============================================================================
-- 5. Non-Destructive Clone, Per-Module Scale & LHD Orientation Normalization
-- ============================================================================
local existingRigged = Workspace:FindFirstChild(RIGGED_CONTAINER_NAME)
if existingRigged then
	existingRigged:Destroy()
end

local riggedContainer = Instance.new("Folder")
riggedContainer.Name, riggedContainer.Parent = RIGGED_CONTAINER_NAME, Workspace

local rootModel = Instance.new("Model")
rootModel.Name = MODEL_NAME
rootModel:SetAttribute("VehicleId", "KingLong_XMQ6127AGW")
rootModel:SetAttribute("MetersPerStud", METERS_PER_STUD)
rootModel:SetAttribute("ChassisRootOffsetYStuds", m2s(LOW_FLOOR_SILL_M))
rootModel.Parent = riggedContainer

local subFolders: { [FolderName]: Folder } = {} :: any
for _, fName in ipairs({ "ExteriorShell", "Branding", "Movables", "Interior", "Cockpit" } :: { FolderName }) do
	local f = Instance.new("Folder")
	f.Name, f.Parent = fName, rootModel
	subFolders[fName] = f
end
local walkCollidersFolder = Instance.new("Folder")
walkCollidersFolder.Name, walkCollidersFolder.Parent = "WalkColliders", rootModel

local clonedByModule: { [ModuleId]: { MeshPart } } = {
	M1_Shell = {}, M1_Branding = {}, M2_Movables = {}, M3_Interior = {}, M4_Cockpit = {},
}
local allMeshes: { MeshPart } = {}
local partsByName: { [string]: MeshPart } = {}

for _, def in ipairs(MODULE_DEFS) do
	local bucket = clonedByModule[def.Id]
	for _, srcRoot in ipairs(discoveredContainers[def.Id]) do
		local candidates: { Instance } = if srcRoot:IsA("MeshPart") then { srcRoot } else srcRoot:GetDescendants()
		for _, inst in ipairs(candidates) do
			if inst:IsA("MeshPart") then
				local clone = inst:Clone()
				local cleanName = cleanImportedPartName(clone.Name)
				local jointSpec = JOINT_MAP[cleanName]
				if jointSpec and jointSpec.CanonicalName ~= cleanName then
					clone:SetAttribute("SourceMeshName", cleanName)
					cleanName = jointSpec.CanonicalName
				end
				clone.Name = cleanName
				clone.Anchored = true
				clone.Parent = subFolders[def.TargetFolder]
				table.insert(bucket, clone)
				table.insert(allMeshes, clone)
				partsByName[cleanName] = clone
			end
		end
	end
	if #bucket ~= def.ExpectedCount then
		warn(`[KingLongRig] Module {def.Id} part count = {#bucket} (expected {def.ExpectedCount})`)
	end
end

-- 5A. Per-module shared-origin snap (via each FBX's LclTranslation=(0,0,0) anchor part) + scale normalization
local appliedScales: { string } = {}
for _, def in ipairs(MODULE_DEFS) do
	local modParts: { BasePart } = {}
	for _, mp in ipairs(clonedByModule[def.Id]) do
		table.insert(modParts, mp)
	end
	if #modParts > 0 then
		-- Snap module's FBX (0,0,0) anchor pivot to World (0,0,0) first if Studio offset the import
		local anchorMesh = partsByName[def.OriginAnchorPart]
		if anchorMesh and anchorMesh.PivotOffset.Position.Magnitude > 1e-4 then
			local anchorPivPos = anchorMesh:GetPivot().Position
			if anchorPivPos.Magnitude > 0.001 then
				translateParts(modParts, -anchorPivPos)
				print(string.format("[KingLongRig] Snapped %s anchor (%s) to (0,0,0) (delta = %.3f, %.3f, %.3f studs)",
					def.Id, def.OriginAnchorPart, -anchorPivPos.X, -anchorPivPos.Y, -anchorPivPos.Z))
			end
		end

		local bMin, bMax = computeWorldAABB(modParts)
		local ext = bMax - bMin
		local maxSpanStuds = math.max(ext.X, ext.Z)
		local expectedSpanStuds = m2s(def.ExpectedSpanMeters)
		local ratio = expectedSpanStuds / math.max(maxSpanStuds, 1e-4)

		-- Snap clean known metric import ratios (0.01x, 0.28x, 1/0.28x, 0.01/0.28x, 100/0.28x) if close
		local cleanFactors = {
			STUDS_PER_METER, -- 3.57142857 (imported raw meters as 1 stud)
			STUDS_PER_METER * 0.01, -- 0.03571429 (imported raw cm as 1 stud)
			STUDS_PER_METER * 100.0, -- 357.142857
			0.01,
			100.0,
			METERS_PER_STUD,
		}
		local chosenScale = ratio
		for _, cf in ipairs(cleanFactors) do
			if math.abs(ratio - cf) / cf < 0.04 then
				chosenScale = cf
				break
			end
		end

		if math.abs(chosenScale - 1.0) > 0.018 then
			scalePartsAroundWorldOrigin(modParts, chosenScale)
			table.insert(appliedScales, string.format("%s x%.6f", def.Id, chosenScale))
		end
	end
end

-- 5B. Verify shared ground-center origin sits strictly at World (0, 0, 0)
local allBaseParts: { BasePart } = {}
for _, mp in ipairs(allMeshes) do
	table.insert(allBaseParts, mp)
end
local shellAnchor = partsByName["M1_Body_Shell_Base"]
if shellAnchor and shellAnchor.PivotOffset.Position.Magnitude <= 1e-4 then
	-- Fallback only if Studio stripped PivotOffset on zero-origin meshes
	local shellBaseParts: { BasePart } = {}
	for _, mp in ipairs(clonedByModule.M1_Shell) do
		table.insert(shellBaseParts, mp)
	end
	local shellMin0, shellMax0 = computeWorldAABB(shellBaseParts)
	local centerXZ_X = (shellMin0.X + shellMax0.X) * 0.5
	local centerXZ_Z = (shellMin0.Z + shellMax0.Z) * 0.5
	local groundY = shellMax0.Y - m2s(TARGET_HEIGHT_M)
	local wFL, wFR = partsByName["M2_Wheel_FL"], partsByName["M2_Wheel_FR"]
	if wFL and wFR then
		groundY = ((wFL:GetPivot().Position.Y + wFR:GetPivot().Position.Y) * 0.5) - m2s(WHEEL_RADIUS_M)
	end
	local originShift = Vector3.new(-centerXZ_X, -groundY, -centerXZ_Z)
	if originShift.Magnitude > 0.001 then
		translateParts(allBaseParts, originShift)
	end
end

-- 5C. Automatic Left-Hand-Drive (-X) & -Z Forward 180-deg yaw check
local yawCorrected = false
local steerWheelPart = partsByName["M4_Steering_Wheel"]
if steerWheelPart then
	local swPos = steerWheelPart:GetPivot().Position
	if swPos.Z > 0 then
		-- Imported facing +Z (with LHD steering wheel on +X): rotate 180 deg around +Y so Forward = -Z & LHD = -X!
		rotateParts180YawAroundOrigin(allBaseParts)
		yawCorrected = true
	end
end

-- Also ensure Branding front decals sit on -Z (in case M1_Branding had no Rz=180 root transform vs M1_Shell)
local brandFront = partsByName["M1_Brand_Decals_Front"]
if brandFront and brandFront.CFrame.Position.Z > 0 then
	local brandBase: { BasePart } = {}
	for _, mp in ipairs(clonedByModule.M1_Branding) do
		table.insert(brandBase, mp)
	end
	rotateParts180YawAroundOrigin(brandBase)
	print("[KingLongRig] Aligned M1_Branding 180-deg yaw around (0,0,0) to match -Z Front / +X Curbside")
end

-- ============================================================================
-- 6. Create PrimaryPart `ChassisOrigin` & Live `RigAttachments`
-- ============================================================================
local function makeInvisiblePart(name: string, size: Vector3, cf: CFrame, parent: Instance, anchored: boolean, canCollide: boolean): Part
	local p = Instance.new("Part")
	p.Name, p.Size, p.CFrame = name, size, cf
	p.Transparency, p.Anchored, p.Massless = 1, anchored, true
	p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = canCollide, false, false, false
	p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	p.Parent = parent
	return p
end

local chassisOrigin = makeInvisiblePart("ChassisOrigin", Vector3.new(1, 1, 1), CFrame.identity, rootModel, true, false)
rootModel.PrimaryPart = chassisOrigin

local function weldToOrigin(part: BasePart, weldName: string?): WeldConstraint
	local weld = Instance.new("WeldConstraint")
	weld.Name = weldName or `Weld_{part.Name}`
	weld.Part0, weld.Part1, weld.Parent = chassisOrigin, part, part
	return weld
end

-- Massless invisible carrier Part at (0,0,0) so all RigAttachments are genuine Roblox Attachments
local rigAttachmentsPart = makeInvisiblePart("RigAttachments", Vector3.new(0.2, 0.2, 0.2), CFrame.identity, rootModel, false, false)
weldToOrigin(rigAttachmentsPart, "Weld_RigAttachments")

local function addRigAttachment(name: string, posGroundStuds: Vector3, eulerDeg: Vector3?, rootRelativeYOffsetStuds: number?): Attachment
	local att = Instance.new("Attachment")
	att.Name = name
	local cf = CFrame.new(posGroundStuds)
	if eulerDeg then
		cf = cf * CFrame.Angles(math.rad(eulerDeg.X), math.rad(eulerDeg.Y), math.rad(eulerDeg.Z))
	end
	att.CFrame = cf
	if rootRelativeYOffsetStuds ~= nil then
		att:SetAttribute("ChassisRootRelativePos", posGroundStuds - Vector3.new(0, rootRelativeYOffsetStuds, 0))
	end
	att.Parent = rigAttachmentsPart
	return att
end

local sillStuds = m2s(LOW_FLOOR_SILL_M)
local midAxleFwdM = (FRONT_AXLE_FWD_M + REAR_AXLE_FWD_M) * 0.5

-- Exact 7 BusAudioController spatial audio anchors (ground-relative on RigAttachments + ChassisRoot-relative attribute)
addRigAttachment("EngineAudioAnchor", Vector3.new(-m2s(0.65), sillStuds + m2s(0.55), m2s(HALF_L_M - 1.60)), nil, sillStuds)
addRigAttachment("CabinAudioAnchor", Vector3.new(0, sillStuds + m2s(2.05), -m2s(0.40)), nil, sillStuds)
addRigAttachment("BrakeAudioAnchor", Vector3.new(0, sillStuds - m2s(0.04), -m2s(midAxleFwdM)), nil, sillStuds)
addRigAttachment("KneelAudioAnchor", Vector3.new(m2s(HALF_W_M - 0.18), sillStuds - m2s(0.04), -m2s(midAxleFwdM)), nil, sillStuds)
addRigAttachment("FrontDoorAudioAnchor", Vector3.new(m2s(HALF_W_M - 0.18), sillStuds + m2s(DOOR_HEIGHT_M), -m2s(FRONT_DOOR_CENTER_M)), nil, sillStuds)
addRigAttachment("MidDoorAudioAnchor", Vector3.new(m2s(HALF_W_M - 0.18), sillStuds + m2s(DOOR_HEIGHT_M), -m2s(MID_DOOR_CENTER_M)), nil, sillStuds)
addRigAttachment("CockpitAudioAnchor", Vector3.new(-m2s(0.60), sillStuds + m2s(0.85), -m2s(HALF_L_M - 0.85)), nil, sillStuds)

-- DriverPOV camera, LHD seat center & ETS2 mirror camera attachments
addRigAttachment("DriverCameraAnchor", Vector3.new(-m2s(0.760), m2s(1.685), -m2s(4.520)), Vector3.new(-8, 0, 0))
addRigAttachment("DriverSeatAnchor", Vector3.new(-m2s(0.760), m2s(0.880), -m2s(4.440)), nil)
addRigAttachment("MirrorLeftCam", Vector3.new(-m2s(1.48), m2s(2.08), -m2s(HALF_L_M - 0.12)), Vector3.new(-5, 176, 0))
addRigAttachment("MirrorRightCam", Vector3.new(m2s(1.48), m2s(2.08), -m2s(HALF_L_M - 0.12)), Vector3.new(-6, 184, 0))

-- Exterior Headlight, Taillight, Brake, Reverse & 4-Corner Indicator light attachments
local lampX = m2s(HALF_W_M - 0.38)
local indX = m2s(HALF_W_M - 0.16)
local frontLampY = m2s(LOW_FLOOR_SILL_M + 0.46)
local rearLampY = m2s(LOW_FLOOR_SILL_M + 0.62)
local halfLStuds = m2s(HALF_L_M)

for _, side in ipairs({ { Suffix = "L", Sign = -1 }, { Suffix = "R", Sign = 1 } }) do
	addRigAttachment(`Headlight{side.Suffix}`, Vector3.new(side.Sign * lampX, frontLampY, -halfLStuds), nil)
	addRigAttachment(`Taillight{side.Suffix}`, Vector3.new(side.Sign * lampX, rearLampY, halfLStuds), Vector3.new(0, 180, 0))
	addRigAttachment(`BrakeLight{side.Suffix}`, Vector3.new(side.Sign * lampX, rearLampY + m2s(0.20), halfLStuds), Vector3.new(0, 180, 0))
	addRigAttachment(`ReverseLight{side.Suffix}`, Vector3.new(side.Sign * (lampX - m2s(0.28)), rearLampY, halfLStuds), Vector3.new(0, 180, 0))
	addRigAttachment(`IndicatorF{side.Suffix}`, Vector3.new(side.Sign * indX, frontLampY + m2s(0.18), -halfLStuds), nil)
	addRigAttachment(`IndicatorR{side.Suffix}`, Vector3.new(side.Sign * indX, rearLampY + m2s(0.40), halfLStuds), Vector3.new(0, 180, 0))
end

-- ============================================================================
-- 7. Pivot-Preserving Rigging (`WeldConstraint` vs `Motor6D`) & Safe Physics Props
-- ============================================================================
-- Precompute analytical / pivot-derived panel axes in Roblox ChassisOrigin space (+X Right, +Y Up, -Z Forward)
local colTiltRad = math.rad(30.0)
local colY = Vector3.new(0, math.sin(colTiltRad), -math.cos(colTiltRad))
local colZ = Vector3.new(0, math.cos(colTiltRad), math.sin(colTiltRad))
local colRot = CFrame.fromMatrix(Vector3.zero, Vector3.xAxis, colY, colZ)

local ignDirCol = (Vector3.new(-0.044, -0.058, -0.204) - Vector3.new(-0.024, -0.042, -0.180)).Unit
local ignWorldZ = colRot:VectorToWorldSpace(ignDirCol)

local clusterZ = Vector3.new(0, 0.6401844, 0.7682213).Unit

local r01, r16 = partsByName["M4_Rocker_R01"], partsByName["M4_Rocker_R16"]
local uRight = if r01 and r16
	then (r16:GetPivot().Position - r01:GetPivot().Position).Unit
	else Vector3.new(0.875, -0.355, 0.328).Unit

local l01, l05 = partsByName["M4_Rocker_L01"], partsByName["M4_Rocker_L05"]
local uLeft = if l01 and l05
	then (l05:GetPivot().Position - l01:GetPivot().Position).Unit
	else Vector3.new(0.781, 0, -0.625).Unit

local zf1, zfR = partsByName["M4_ZF_Btn_1"], partsByName["M4_ZF_Btn_R"]
local uTerrace = if zf1 and zfR
	then (zfR:GetPivot().Position - zf1:GetPivot().Position).Unit
	else uRight
-- Lower-right ZF terrace reclines 34 deg from horizontal parallel to uTerrace, facing up-aft toward DriverPOV
local horizNormalRight = Vector3.new(-uTerrace.Z, 0, uTerrace.X).Unit
if horizNormalRight.Z < 0 then
	horizNormalRight = -horizNormalRight
end
local nTerrace = (Vector3.yAxis * math.cos(math.rad(34.0)) + horizNormalRight * math.sin(math.rad(34.0))).Unit

local wiperZ = Vector3.new(0, math.sin(math.rad(12.0)), -math.cos(math.rad(12.0))).Unit

local function buildJointWorldCFrame(part: MeshPart, meta: JointMeta): CFrame
	local pos, kind = part:GetPivot().Position, meta.BasisKind
	if kind == "Column" then return CFrame.new(pos) * colRot
	elseif kind == "Ignition" then return frameFromZ(pos, Vector3.xAxis, ignWorldZ)
	elseif kind == "Cluster" then return frameFromZ(pos, Vector3.xAxis, clusterZ)
	elseif kind == "RightWing" then return frameFromX(pos, uRight, Vector3.new(-0.28, 0.64, 0.72))
	elseif kind == "LeftWing" then return frameFromX(pos, uLeft, Vector3.new(0.62, 0.64, 0.45))
	elseif kind == "ConsoleDeck" then return frameFromX(pos, Vector3.xAxis, Vector3.yAxis)
	elseif kind == "Terrace" then return frameFromZ(pos, uTerrace, nTerrace)
	elseif kind == "LeftSkirt" then return frameFromZ(pos, Vector3.zAxis, Vector3.xAxis)
	elseif kind == "Wiper" then return frameFromZ(pos, Vector3.xAxis, wiperZ)
	end
	return CFrame.new(pos)
end

local motorCount = 0
local weldCount = 0
local interactiveCount = 0

for _, part in ipairs(allMeshes) do
	local jointMeta = JOINT_MAP[part.Name]
	local isInteractive = jointMeta ~= nil and jointMeta.Interactive

	-- Physics-safe visual mesh flags (ZERO mass or collision interference with M1 air-ride chassis!)
	part.Massless = true
	part.CanCollide = false
	part.CanTouch = false
	part.CanQuery = isInteractive

	pcall(function()
		(part :: any).CollisionFidelity = Enum.CollisionFidelity.Box
	end)

	if part.Name == "M3_Interior_Decals" then
		pcall(function()
			(part :: any).DoubleSided = false
		end)
	end

	-- Ensure untextured transparent window glass panes remain see-through if FBX material alpha imported opaque
	if
		(part.Name == "M1_Glass_Windshield" or part.Name == "M1_Glass_Side" or part.Name == "M1_Glass_Rear")
		and part.Transparency < 0.05
		and part:FindFirstChildOfClass("SurfaceAppearance") == nil
	then
		part.Material = Enum.Material.Glass
		part.Transparency = if part.Name == "M1_Glass_Windshield" then 0.68 else 0.48
	end

	local screenId = SCREEN_PARTS[part.Name]
	if screenId then
		part:SetAttribute("ScreenId", screenId)
		CollectionService:AddTag(part, TAG_SCREEN)
	end

	if jointMeta then
		local jointCF = buildJointWorldCFrame(part, jointMeta)
		local motor = Instance.new("Motor6D")
		motor.Name = `Motor_{part.Name}`
		motor.Part0 = chassisOrigin
		motor.Part1 = part
		motor.C0 = chassisOrigin.CFrame:ToObjectSpace(jointCF)
		motor.C1 = part.CFrame:ToObjectSpace(jointCF)
		motor.Parent = chassisOrigin
		motorCount += 1

		CollectionService:AddTag(part, TAG_ANIMATED)
		part:SetAttribute("MotorName", motor.Name)
		part:SetAttribute("ControlId", jointMeta.ControlId)
		part:SetAttribute("ControlType", jointMeta.ControlType)
		part:SetAttribute("PivotAxis", jointMeta.PivotAxis)
		local optAttrs: { [string]: any } = {
			ThrowDeg = jointMeta.ThrowDeg,
			ThrowStuds = jointMeta.ThrowStuds,
			SecondaryPivotAxis = jointMeta.SecondaryAxis,
			SecondaryThrowDeg = jointMeta.SecondaryThrowDeg,
			ActionId = jointMeta.ActionId,
			Axle = jointMeta.Axle,
			Side = jointMeta.Side,
			Corner = jointMeta.Corner,
		}
		for k, v in pairs(optAttrs) do
			part:SetAttribute(k, v)
		end

		if isInteractive then
			CollectionService:AddTag(part, TAG_INTERACTABLE)
			interactiveCount += 1
		end
	else
		weldToOrigin(part)
		weldCount += 1
	end

	-- Unanchor visual mesh ONLY after its joint to anchored ChassisOrigin is live
	part.Anchored = false
end

-- ============================================================================
-- 8. Lightweight Walk-In Cabin Colliders (`WalkColliders`, CollisionGroup = "BusInterior")
-- ============================================================================
local function addWalkSlab(name: string, xMinM: number, xMaxM: number, zMinM: number, zMaxM: number, topYM: number, thickM: number)
	local size = Vector3.new(m2s(xMaxM - xMinM), m2s(thickM), m2s(zMaxM - zMinM))
	local cf = CFrame.new(m2s((xMinM + xMaxM) * 0.5), m2s(topYM - thickM * 0.5), m2s((zMinM + zMaxM) * 0.5))
	local slab = makeInvisiblePart(name, size, cf, walkCollidersFolder, false, true)
	slab.CollisionGroup = "BusInterior"
	weldToOrigin(slab, `Weld_{name}`)
end

-- Exact millimeter match to M3_Cabin_Floor_And_Steps (front & middle +X doorways completely unobstructed!)
addWalkSlab("Walk_LowEntryFloor", -1.215, 1.215, -5.850, 0.720, 0.346, 0.036)
addWalkSlab("Walk_DriverPlatform", -1.215, -0.140, -5.780, -3.420, 0.540, 0.194)
addWalkSlab("Walk_RearStep_1", -0.340, 0.340, 0.720, 1.020, 0.530, 0.184)
addWalkSlab("Walk_RearStep_2", -0.340, 0.340, 1.020, 1.320, 0.720, 0.190)
addWalkSlab("Walk_RearStep_3", -0.340, 0.340, 1.320, 1.620, 0.910, 0.190)
addWalkSlab("Walk_RaisedRearAisle", -0.340, 0.340, 1.620, 5.750, 0.910, 0.060)
addWalkSlab("Walk_RearPlinth_Left", -1.215, -0.340, 0.720, 5.168, 1.060, 0.150)
addWalkSlab("Walk_RearPlinth_Right", 0.340, 1.215, 0.720, 5.168, 1.060, 0.150)
addWalkSlab("Walk_RearPlinth_Bench", -1.215, 1.215, 5.168, 5.750, 1.060, 0.150)

-- ============================================================================
-- 9. Built-In Audit Report & Studio Explorer Selection
-- ============================================================================
local finalShellParts: { BasePart } = {}
for _, mp in ipairs(clonedByModule.M1_Shell) do
	table.insert(finalShellParts, mp)
end
local fMin, fMax = computeWorldAABB(finalShellParts)
local measWStuds = fMax.X - fMin.X
local measHStuds = fMax.Y -- From ground Y = 0.000 to AC Pod crown
local measLStuds = fMax.Z - fMin.Z

local missingExpected: { string } = {}
for _, expName in ipairs(EXPECTED_ALL_PARTS) do
	if partsByName[expName] == nil then
		table.insert(missingExpected, expName)
	end
end

local swVerify = partsByName["M4_Steering_Wheel"]
local swPosFinal = if swVerify then swVerify:GetPivot().Position else Vector3.zero
local lhdOk = (swPosFinal.X < -1.0 and swPosFinal.Z < -10.0)

Selection:Set({ rootModel })

print("================================================================================")
print("[KingLongRig] KING LONG XMQ6127AGW ASSEMBLY & MOTOR6D RIGGING AUDIT REPORT")
print("================================================================================")
print(string.format("  Output Model        : Workspace.%s.%s (PrimaryPart = ChassisOrigin @ 0,0,0)", RIGGED_CONTAINER_NAME, MODEL_NAME))
print(string.format("  Total MeshParts     : %d / 132 (Shell=%d, Brand=%d, Mov=%d, Int=%d, Cock=%d)",
	#allMeshes, #clonedByModule.M1_Shell, #clonedByModule.M1_Branding, #clonedByModule.M2_Movables, #clonedByModule.M3_Interior, #clonedByModule.M4_Cockpit))
print(string.format("  Shell Dimensions    : %.3f L x %.3f W x %.3f H studs  (%.3f m x %.3f m x %.3f m)",
	measLStuds, measWStuds, measHStuds, s2m(measLStuds), s2m(measWStuds), s2m(measHStuds)))
print(string.format("  Target BusConfig    : %.3f L x %.3f W x %.3f H studs  (11.980 m x 2.550 m x 3.090 m)",
	m2s(TARGET_LENGTH_M), m2s(TARGET_WIDTH_M), m2s(TARGET_HEIGHT_M)))
print(string.format("  Scale Adjustments   : %s", if #appliedScales > 0 then table.concat(appliedScales, ", ") else "None needed (1:1 exact)"))
print(string.format("  LHD & -Z Forward    : %s (M4_Steering_Wheel @ X=%.3f, Y=%.3f, Z=%.3f studs; 180-YawFixed=%s)",
	if lhdOk then "VERIFIED" else "CHECK ORIENTATION!", swPosFinal.X, swPosFinal.Y, swPosFinal.Z, tostring(yawCorrected)))
print(string.format("  Rigged Joints       : %d Motor6Ds in ChassisOrigin + %d Static WeldConstraints", motorCount, weldCount))
print(string.format("  Interactive Controls: %d tagged '%s' (CanQuery = true)", interactiveCount, TAG_INTERACTABLE))
print(string.format("  WalkColliders       : %d slabs (CollisionGroup = 'BusInterior', doorways open)", #walkCollidersFolder:GetChildren()))
print(string.format("  RigAttachments      : %d attachments (7 Audio + DriverPOV + Mirrors + 12 Lamps)", #rigAttachmentsPart:GetChildren()))
print(string.format("  Missing Parts (%d)   : %s", #missingExpected, if #missingExpected == 0 then "NONE (100% Complete)" else table.concat(missingExpected, ", ")))
print(string.format("  NEXT STEP           : Right-click selected '%s' -> Save to File... -> %s", MODEL_NAME, SAVE_PATH_HINT))
print("================================================================================")
