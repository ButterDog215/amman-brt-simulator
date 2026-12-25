# Amman BRT Simulator — Codebase Index

**Last Updated:** M1 — Drivable 1:1 Otokar Kent C Physics Chassis, Ackermann Steering & Wheel Tilt, Air-Ride Suspension & Bundled M0.2 Fixes

## Shared (`src/shared/`)
- `Remotes.luau` — Centralized, strictly typed RemoteEvent/RemoteFunction registry (`InitServer`, `InitClient`, `GetEvent`, `GetFunction`, `GetAll`) and extended `BusStateSnapshot` payload type (brake/reverse lamps, door interlock, pneumatic air pressure).
- `GameConfig.luau` — World scale (`METERS_PER_STUD = 0.28`, `STUDS_PER_METER = 1 / 0.28`), unit converters, adult avatar scaling, collision group names (`Players`, `Passengers`, `BusInterior`, `BusChassis`, `BusWheels`), `UseFlatTestPad = true`, and `SweilehOriginOffset`.
- `BusConfig.luau` — Exact 1:1 Otokar Kent C 12m dimensions (`12.00m x 2.55m`, wheelbase `5.64m`, front/rear overhangs `2.74m`/`3.62m`, track `2.10m`, `275/70 R22.5` tires), `ShowGrayboxBody` toggle, Ackermann (`53 deg`/`42 deg`) & `5.5 deg` dynamic caster lean constants, air-ride suspension & curbside kneeling, pneumatic air-brakes (`~8.5 bar`), `1 2 3 D N R` gearbox (`75 km/h` max, `15 km/h` reverse, `S` = brake only), unified `Actions`/`Keybinds`, tall portrait 30 FPS `Mirrors` settings, 3-mode `Camera` config, and swap-ready `Branding` layer.
- `RouteConfig.luau` — All 10 bilingual Route 99 stops (`Sweileh Terminal <-> Jordan Museum`) and `ChunkSockets.Chunk1_EndSocket` placeholder.
- `TestPadBuilder.luau` — Procedural Kent C Proving Ground near `(0, 0, 0)` (asphalt yard, SpawnLocation, 1:1 mock Amman BRT station matched to low-floor sill height, raised red BRT lane strip, 6.5% grade overpass, true 12.0m radius / 24.0m diameter turning circle, and suspension ripple strip).

## Server (`src/server/`)
- `Bootstrap.server.luau` — Sole server auto-run entry point (initializes `Remotes`, registers `PhysicsService` collision groups including `BusChassis`/`BusWheels`, builds Proving Ground via `TestPadBuilder`, spawns unanchored drivable Kent C via `BusChassisBuilder` + `GrayboxBusBuilder`, starts `BusStateController` + `BusPhysicsServer`, and applies adult avatar scaling).
- `BusChassisBuilder.luau` — Builds the unanchored invisible monocoque `ChassisRoot`, weighted Kent C ballasts (floor pan, rear-left engine tower, roof AC pod), 4-wheel `PrismaticConstraint` + `SpringConstraint` + `HingeConstraint` suspension/steering/motor rig, upright 0° static-camber physics tire cylinders (`BusWheels`), and named mount folders/parts (`ExteriorMount`, `InteriorMount`, `CockpitMount`, `DoorsMount`, `WheelVisualFL/FR/RL/RR`).
- `BusPhysicsServer.luau` — Server physics authority managing vehicle network ownership for the seated driver, unoccupied parking-brake hold, curbside kneeling speed/throttle auto-relevel rules, and `BusDriveInput` telemetry ingestion.
- `GrayboxBusBuilder.luau` — Attaches massless welded 1:1 graybox exterior (`ShowGrayboxBody` toggleable), low-floor cabin, moving-bus `Weld` doors, left-hand-drive `VehicleSeat`, glare-free interior/exterior/reverse lamps, A-pillar mirror anchors, lowered/leveled rotating 3D steering wheel, and driver-facing 3D `"CockpitSwitch"` dashboard onto `BusChassisBuilder` mounts.
- `BusStateController.luau` — Authoritative server-side bus state controller validating `BusActionRequest`, tweening moving-bus door `Weld.C0`, driving headlights/taillights/brake/reverse/glare-free interior lights, ONE single shared server flash clock for lockstep indicators & 4-corner hazards, lit 3D dashboard switches, and `BusStateSync` / `GetBusState`.

## Client (`src/client/`)
- `Bootstrap.client.luau` — Sole client auto-run entry point wiring `Remotes`, `BusInputRouter`, `CameraController`, `ChassisDriveController`, `CockpitInteract`, `MirrorOverlay`, and `TelemetryHud`.
- `UiTheme.luau` — Locked Amman BRT visual theme (BRT crimson, limestone white, cockpit charcoal, amber LED, Kentkart teal, safety yellow, typography presets, card styling, flat 2D keycap helpers, and frosted-white translucent `StyleFrostedCard` helper).
- `BusInputRouter.luau` — Unified action handler routing 3D cockpit clicks and rebindable `BusConfig` keybinds, blocking bus/indicator/switch keybinds during `FreeCam`, hiding local driver in `DriverPOV`, and applying tucked-arm / accessory-clamped seated pose in `ExteriorOrbit`/`FreeCam`.
- `CameraController.luau` — 3-mode seated camera system (`DriverPOV`, `ExteriorOrbit` with velocity-driven auto-chase return, `FreeCam` pausing bus inputs cleanly) with clean Roblox camera restoration on seat exit.
- `ChassisDriveController.luau` — 60 FPS local driving physics & visual rig controller (speed-sensitive Ackermann steering, rear-engine diesel drivetrain, `1 2 3 D N R` gearbox with downhill engine braking, brake-only `S`, door-open interlock, parking brake, pneumatic air-brake tank simulation, curbside kneeling spring sync, dynamic 5.5° front wheel caster lean + compression camber, and 3D steering wheel rotation).
- `CockpitInteract.luau` — MSFS-style `DriverPOV` cursor raycasting onto `"CockpitSwitch"` buttons with hover `Highlight`, Left-Click action trigger, frosted-white translucent hover tooltips (`Action [Click / Key]`), and `H`/HUD-toggleable status strip.
- `MirrorOverlay.luau` — ETS2-style 30 FPS tall portrait `ViewportFrame` side mirror overlays in `DriverPOV` (ultra-thin 1px border, zero badges/chrome, `M` cycles `Both -> RightOnly -> Off`) showing slim bus flank + curb/lane behind.
- `TelemetryHud.luau` — Compact frosted-white corner telemetry strip (visible only while seated) displaying live speed (`km/h`), gear (`1 2 3 D N R`), parking brake, door interlock, kneel state, and pneumatic air pressure (`bar`).

## Registered Remotes (`src/shared/Remotes.luau`)
- **RemoteEvents:** `BusActionRequest`, `BusDriveInput`, `BusGearShiftRequest`, `BusStateSync`, `RouteStateSync`
- **RemoteFunctions:** `GetBusState`, `GetRouteState`

## World & Chunk Anchors (`data/`)
- **Sweileh Terminal Origin Offset:** `(-3500, 180, -3500)` studs (provisional until Chunk 1 Pass 1 lock)
- **Chunk1_EndSocket:** `RouteConfig.ChunkSockets.Chunk1_EndSocket` (placeholder until M2.1)
