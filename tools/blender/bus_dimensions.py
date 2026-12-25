"""
bus_dimensions.py
Single source of truth for 1:1 factory King Long XMQ6127AGW coordinates shared
between Roblox (`src/shared/BusConfig.luau`) and Blender modeling scripts
(`01_exterior_shell.py` and onward).

Axis Mapping (Roblox Bus Local Space <-> Blender World Space):
--------------------------------------------------------------
- Scale: 1 Roblox stud = 0.28 m  (1 m = 3.5714285714285716 studs)
- Origin (0, 0, 0): Ground contact plane directly beneath the geometric plan
  center of the bus body (halfway between front and rear bumpers, halfway
  between left and right body panels).
  Note: In Roblox, `ChassisRoot` is centered at `Y = LOW_FLOOR_SILL_HEIGHT_M`
  (0.34 m / 1.2143 studs) above this ground origin.

  Direction        | Blender (meters) | Roblox Local (studs or meters)
  -----------------+------------------+-------------------------------
  Right (Curbside) | +X               | +X
  Left  (Driver)   | -X               | -X
  Forward (Front)  | +Y               | -Z
  Aft     (Rear)   | -Y               | +Z
  Up               | +Z               | +Y

  Conversion:
    blender_m(x, y, z) -> roblox_m(x, z, -y) -> roblox_studs(x/0.28, z/0.28, -y/0.28)
    roblox_m(rx, ry, rz) -> blender_m(rx, -rz, ry)
"""

from __future__ import annotations

from typing import Tuple

# =============================================================================
# Scale & Unit Conversion
# =============================================================================
VEHICLE_ID: str = "KingLong_XMQ6127AGW"
DISPLAY_NAME: str = "King Long XMQ6127AGW"

METERS_PER_STUD: float = 0.28
STUDS_PER_METER: float = 1.0 / METERS_PER_STUD  # 3.5714285714285716


def m_to_studs(meters: float) -> float:
    return meters * STUDS_PER_METER


def studs_to_m(studs: float) -> float:
    return studs * METERS_PER_STUD


def blender_to_roblox_m(x: float, y: float, z: float) -> Tuple[float, float, float]:
    """Convert Blender (+X Right, +Y Forward, +Z Up) meters to Roblox (+X Right, +Y Up, -Z Forward) meters."""
    return (x, z, -y)


def blender_to_roblox_studs(x: float, y: float, z: float) -> Tuple[float, float, float]:
    """Convert Blender meters to Roblox studs."""
    return (m_to_studs(x), m_to_studs(z), m_to_studs(-y))


def roblox_m_to_blender(rx: float, ry: float, rz: float) -> Tuple[float, float, float]:
    """Convert Roblox (+X Right, +Y Up, -Z Forward) meters to Blender (+X Right, +Y Forward, +Z Up) meters."""
    return (rx, -rz, ry)


# =============================================================================
# Core 1:1 Factory Exterior & Floor Dimensions (Meters & Studs)
# =============================================================================
LENGTH_M: float = 11.98
WIDTH_M: float = 2.55
HEIGHT_TOTAL_M: float = 3.09       # Including rooftop AC pod
ROOF_CROWN_HEIGHT_M: float = 2.86  # Main body roof crown
AC_POD_HEIGHT_M: float = HEIGHT_TOTAL_M - ROOF_CROWN_HEIGHT_M  # 0.23 m
GROUND_CLEARANCE_M: float = 0.30   # Lower skirt clearance (7 deg approach/departure)
LOW_FLOOR_SILL_HEIGHT_M: float = 0.34  # Front/mid low-entry aisle height
KNEEL_DROP_M: float = 0.24

HALF_LENGTH_M: float = LENGTH_M * 0.5  # 5.99 m (Front bumper +5.99 m, Rear bumper -5.99 m in Blender +Y)
HALF_WIDTH_M: float = WIDTH_M * 0.5    # 1.275 m (Curbside +1.275 m, Driver side -1.275 m in Blender +X)

LENGTH_STUDS: float = m_to_studs(LENGTH_M)                         # 42.7857
WIDTH_STUDS: float = m_to_studs(WIDTH_M)                           # 9.1071
HEIGHT_TOTAL_STUDS: float = m_to_studs(HEIGHT_TOTAL_M)             # 11.0357
ROOF_CROWN_HEIGHT_STUDS: float = m_to_studs(ROOF_CROWN_HEIGHT_M)   # 10.2143
AC_POD_HEIGHT_STUDS: float = m_to_studs(AC_POD_HEIGHT_M)           # 0.8214
GROUND_CLEARANCE_STUDS: float = m_to_studs(GROUND_CLEARANCE_M)     # 1.0714
LOW_FLOOR_SILL_HEIGHT_STUDS: float = m_to_studs(LOW_FLOOR_SILL_HEIGHT_M)  # 1.2143
KNEEL_DROP_STUDS: float = m_to_studs(KNEEL_DROP_M)                 # 0.8571

# =============================================================================
# Axles, Overhangs, Track Widths & 22.5" Tires
# =============================================================================
WHEELBASE_M: float = 6.00
FRONT_OVERHANG_M: float = 2.67
REAR_OVERHANG_M: float = 3.31

# Longitudinal axle coordinates from geometric center (+Y Forward in Blender; -Z Forward in Roblox)
FRONT_AXLE_Y_M: float = HALF_LENGTH_M - FRONT_OVERHANG_M   # +3.32 m forward
REAR_AXLE_Y_M: float = -HALF_LENGTH_M + REAR_OVERHANG_M    # -2.68 m aft
FRONT_AXLE_ROBLOX_Z_M: float = -FRONT_AXLE_Y_M             # -3.32 m
REAR_AXLE_ROBLOX_Z_M: float = -REAR_AXLE_Y_M               # +2.68 m

FRONT_TRACK_WIDTH_M: float = 2.102          # Front tire centers at +/-1.051 m
FRONT_HALF_TRACK_M: float = FRONT_TRACK_WIDTH_M * 0.5  # 1.051 m
REAR_TRACK_WIDTH_M: float = 1.860           # Rear dual-wheel centerline at +/-0.930 m
REAR_HALF_TRACK_M: float = REAR_TRACK_WIDTH_M * 0.5    # 0.930 m

TIRE_DIAMETER_M: float = 0.96               # 22.5" city bus tire
WHEEL_RADIUS_M: float = TIRE_DIAMETER_M * 0.5  # 0.48 m
TIRE_WIDTH_M: float = 0.275                 # Single tire section width
REAR_DUAL_SPACING_M: float = 0.31           # Center-to-center spacing between inner & outer dual tires
REAR_DUAL_TOTAL_WIDTH_M: float = REAR_DUAL_SPACING_M + TIRE_WIDTH_M  # 0.585 m
REAR_OUTER_TIRE_CENTER_X_M: float = REAR_HALF_TRACK_M + (REAR_DUAL_SPACING_M * 0.5)  # 1.085 m
REAR_INNER_TIRE_CENTER_X_M: float = REAR_HALF_TRACK_M - (REAR_DUAL_SPACING_M * 0.5)  # 0.775 m
REAR_OUTER_SIDEWALL_X_M: float = REAR_OUTER_TIRE_CENTER_X_M + (TIRE_WIDTH_M * 0.5)   # 1.2225 m (~5.25 cm inside 1.275 m body)

WHEELBASE_STUDS: float = m_to_studs(WHEELBASE_M)                       # 21.4286
FRONT_OVERHANG_STUDS: float = m_to_studs(FRONT_OVERHANG_M)             # 9.5357
REAR_OVERHANG_STUDS: float = m_to_studs(REAR_OVERHANG_M)               # 11.8214
FRONT_AXLE_Y_STUDS: float = m_to_studs(FRONT_AXLE_Y_M)                 # +11.8571
REAR_AXLE_Y_STUDS: float = m_to_studs(REAR_AXLE_Y_M)                   # -9.5714
FRONT_TRACK_WIDTH_STUDS: float = m_to_studs(FRONT_TRACK_WIDTH_M)       # 7.5071
FRONT_HALF_TRACK_STUDS: float = m_to_studs(FRONT_HALF_TRACK_M)         # 3.7536
REAR_TRACK_WIDTH_STUDS: float = m_to_studs(REAR_TRACK_WIDTH_M)         # 6.6429
REAR_HALF_TRACK_STUDS: float = m_to_studs(REAR_HALF_TRACK_M)           # 3.3214
TIRE_DIAMETER_STUDS: float = m_to_studs(TIRE_DIAMETER_M)               # 3.4286
WHEEL_RADIUS_STUDS: float = m_to_studs(WHEEL_RADIUS_M)                 # 1.7143
TIRE_WIDTH_STUDS: float = m_to_studs(TIRE_WIDTH_M)                     # 0.9821
REAR_DUAL_SPACING_STUDS: float = m_to_studs(REAR_DUAL_SPACING_M)       # 1.1071
REAR_DUAL_TOTAL_WIDTH_STUDS: float = m_to_studs(REAR_DUAL_TOTAL_WIDTH_M)  # 2.0893

# Exact wheel hub centers in Blender (X, Y, Z) meters (Z = WHEEL_RADIUS_M)
WHEEL_HUBS_BLENDER_M = {
    "FL": (-FRONT_HALF_TRACK_M, FRONT_AXLE_Y_M, WHEEL_RADIUS_M),
    "FR": (FRONT_HALF_TRACK_M, FRONT_AXLE_Y_M, WHEEL_RADIUS_M),
    "RL": (-REAR_HALF_TRACK_M, REAR_AXLE_Y_M, WHEEL_RADIUS_M),
    "RR": (REAR_HALF_TRACK_M, REAR_AXLE_Y_M, WHEEL_RADIUS_M),
}

# Exact wheel hub centers in Roblox local (X, Y, Z) studs (ground-relative)
WHEEL_HUBS_ROBLOX_STUDS = {
    k: blender_to_roblox_studs(*v) for k, v in WHEEL_HUBS_BLENDER_M.items()
}

# =============================================================================
# 2-2-0 Door Openings (Right / Curb Side: +X = +1.275 m)
# =============================================================================
DOOR_HEIGHT_M: float = 2.06
DOOR_HEIGHT_STUDS: float = m_to_studs(DOOR_HEIGHT_M)  # 7.3571
DOOR_SILL_Z_M: float = LOW_FLOOR_SILL_HEIGHT_M        # 0.34 m
DOOR_TOP_Z_M: float = DOOR_SILL_Z_M + DOOR_HEIGHT_M   # 2.40 m

FRONT_DOOR_WIDTH_M: float = 1.25
FRONT_DOOR_Y_START_M: float = 4.35   # Aft edge of front door in Blender +Y
FRONT_DOOR_Y_END_M: float = 5.60     # Forward edge of front door in Blender +Y
FRONT_DOOR_Y_CENTER_M: float = (FRONT_DOOR_Y_START_M + FRONT_DOOR_Y_END_M) * 0.5  # +4.975 m

MID_DOOR_WIDTH_M: float = 1.25
MID_DOOR_Y_START_M: float = -0.48    # Aft edge of middle door in Blender +Y
MID_DOOR_Y_END_M: float = 0.77       # Forward edge of middle door in Blender +Y
MID_DOOR_Y_CENTER_M: float = (MID_DOOR_Y_START_M + MID_DOOR_Y_END_M) * 0.5        # +0.145 m

FRONT_DOOR_WIDTH_STUDS: float = m_to_studs(FRONT_DOOR_WIDTH_M)        # 4.4643
FRONT_DOOR_Y_START_STUDS: float = m_to_studs(FRONT_DOOR_Y_START_M)    # 15.5357
FRONT_DOOR_Y_END_STUDS: float = m_to_studs(FRONT_DOOR_Y_END_M)        # 20.0000
FRONT_DOOR_Y_CENTER_STUDS: float = m_to_studs(FRONT_DOOR_Y_CENTER_M)  # 17.7679

MID_DOOR_WIDTH_STUDS: float = m_to_studs(MID_DOOR_WIDTH_M)            # 4.4643
MID_DOOR_Y_START_STUDS: float = m_to_studs(MID_DOOR_Y_START_M)        # -1.7143
MID_DOOR_Y_END_STUDS: float = m_to_studs(MID_DOOR_Y_END_M)            # 2.7500
MID_DOOR_Y_CENTER_STUDS: float = m_to_studs(MID_DOOR_Y_CENTER_M)      # 0.5179

# =============================================================================
# Cockpit, Mirror, Lamp & 3D Audio Anchors (Blender +X Right, +Y Fwd, +Z Up, meters)
# =============================================================================
ANCHORS_BLENDER_M = {
    # Cockpit & Driver Station (Left-Hand Drive)
    "DriverSeat": (-0.72, HALF_LENGTH_M - 1.52, LOW_FLOOR_SILL_HEIGHT_M + 0.54),          # (-0.72, 4.47, 0.88)
    "DriverSeatBase": (-0.72, HALF_LENGTH_M - 1.52, LOW_FLOOR_SILL_HEIGHT_M + 0.225),     # (-0.72, 4.47, 0.565)
    "DashCenter": (-0.48, HALF_LENGTH_M - 0.76, LOW_FLOOR_SILL_HEIGHT_M + 0.78),          # (-0.48, 5.23, 1.12)
    "DashBody": (-0.48, HALF_LENGTH_M - 0.70, LOW_FLOOR_SILL_HEIGHT_M + 0.48),            # (-0.48, 5.29, 0.82)
    "SteeringColumn": (-0.72, HALF_LENGTH_M - 0.94, LOW_FLOOR_SILL_HEIGHT_M + 0.56),      # (-0.72, 5.05, 0.90)
    # ETS2 A-Pillar Mirror Cameras
    "LeftMirror": (-1.48, HALF_LENGTH_M - 0.12, 2.08),                                    # (-1.48, 5.87, 2.08)
    "RightMirror": (1.48, HALF_LENGTH_M - 0.12, 2.08),                                    # (+1.48, 5.87, 2.08)
    # Exterior Lamps
    "HeadlightL": (-(HALF_WIDTH_M - 0.38), HALF_LENGTH_M, LOW_FLOOR_SILL_HEIGHT_M + 0.46),
    "HeadlightR": (HALF_WIDTH_M - 0.38, HALF_LENGTH_M, LOW_FLOOR_SILL_HEIGHT_M + 0.46),
    "TaillightL": (-(HALF_WIDTH_M - 0.38), -HALF_LENGTH_M, LOW_FLOOR_SILL_HEIGHT_M + 0.62),
    "TaillightR": (HALF_WIDTH_M - 0.38, -HALF_LENGTH_M, LOW_FLOOR_SILL_HEIGHT_M + 0.62),
    # 3D Spatial Audio Anchors (ground-relative in Blender; subtract LOW_FLOOR_SILL_HEIGHT_M for ChassisRoot-relative)
    "EngineAudioAnchor": (-0.65, -(HALF_LENGTH_M - 1.60), LOW_FLOOR_SILL_HEIGHT_M + 0.55),
    "CabinAudioAnchor": (0.0, 0.40, LOW_FLOOR_SILL_HEIGHT_M + 2.05),
    "BrakeAudioAnchor": (0.0, (FRONT_AXLE_Y_M + REAR_AXLE_Y_M) * 0.5, LOW_FLOOR_SILL_HEIGHT_M - 0.04),
    "FrontDoorAudioAnchor": (HALF_WIDTH_M - 0.18, FRONT_DOOR_Y_CENTER_M, LOW_FLOOR_SILL_HEIGHT_M + DOOR_HEIGHT_M),
    "MidDoorAudioAnchor": (HALF_WIDTH_M - 0.18, MID_DOOR_Y_CENTER_M, LOW_FLOOR_SILL_HEIGHT_M + DOOR_HEIGHT_M),
    "CockpitAudioAnchor": (-0.60, HALF_LENGTH_M - 0.85, LOW_FLOOR_SILL_HEIGHT_M + 0.85),
}

ANCHORS_ROBLOX_STUDS = {
    k: blender_to_roblox_studs(*v) for k, v in ANCHORS_BLENDER_M.items()
}

# =============================================================================
# Factory Performance & Capacity Metadata
# =============================================================================
PERFORMANCE = {
    "max_speed_kmh": 80.0,
    "min_turning_radius_m": 11.0,
    "min_turning_radius_studs": m_to_studs(11.0),
    "approach_angle_deg": 7.0,
    "departure_angle_deg": 7.0,
    "min_gradeability_percent": 30.0,
    "fuel_tank_liters": 300,
    "seated_passengers": 29,
    "max_passengers": 85,
}
