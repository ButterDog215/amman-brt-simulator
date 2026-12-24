# Amman BRT Simulator — Codebase Index

**Last Updated:** M0.2 — Test Pad Polish, 1:1 Kent C Graybox Test Bus, 3-Mode Camera, MSFS Cockpit Clicking & 30 FPS Mirror Overlays

## Shared (`src/shared/`)
- `Remotes.luau` — Centralized, strictly typed RemoteEvent/RemoteFunction registry (`InitServer`, `InitClient`, `GetEvent`, `GetFunction`, `GetAll`) and `BusStateSnapshot` payload type.
- `GameConfig.luau` — World scale (`METERS_PER_STUD = 0.28`, `STUDS_PER_METER = 1 / 0.28`), unit converters, adult avatar scaling, collision group names (`Players`, `Passengers`, `BusInterior`), `UseFlatTestPad = true`, and `SweilehOriginOffset`.
- `BusConfig.luau` — Otokar Kent C 12m real-world dimensions, 2-2-0 inward-gliding door timings, Constraint Chassis & air-ride suspension/air-brake tuning, `1 2 3 D N R` gearbox (`S` = brake only), unified MSFS-style `Actions` & rebindable `Keybinds` (`Q`/`E` indicators, `C`/`V` camera, `M` mirrors, `H` tooltips, `F`/`G` doors, `L`/`I`/`X`/`P`/`K`, `1-6` gears), `Cockpit` interaction constants, 30 FPS `Mirrors` overlay settings, 3-mode `Camera` config (`DriverPOV`, `ExteriorOrbit`, `FreeCam`), and swap-ready `Branding` layer.
- `RouteConfig.luau` — All 10 bilingual Route 99 stops (`Sweileh Terminal <-> Jordan Museum`) and `ChunkSockets.Chunk1_EndSocket` placeholder.
- `TestPadBuilder.luau` — Procedural Kent C Proving Ground near `(0, 0, 0)` (asphalt yard, SpawnLocation, 1:1 mock Amman BRT station matched to low-floor sill height, raised red BRT lane strip with zero z-fighting, 6.5% grade overpass, 12m turning-radius circle, and suspension ripple strip).

## Server (`src/server/`)
- `Bootstrap.server.luau` — Sole server auto-run entry point (initializes `Remotes`, registers `PhysicsService` collision groups, builds Proving Ground via `TestPadBuilder`, spawns the 1:1 stationary graybox Kent C bus via `GrayboxBusBuilder`, starts `BusStateController`, and applies adult avatar scaling + `Players` collision group on character spawn).
- `GrayboxBusBuilder.luau` — Spawns the 1:1 stationary (anchored) Otokar Kent C graybox test bus parked in the red BRT lane beside the mock station curb, with hollow low-floor cabin, front/middle door cutouts & movable leaves, left-hand-drive `VehicleSeat`, exterior/interior lights, synchronized amber indicators, A-pillar mirror anchors (`LeftMirrorAnchor`, `RightMirrorAnchor`), and 3D `"CockpitSwitch"` dashboard console + `1 2 3 D N R` gear keypad.
- `BusStateController.luau` — Authoritative server-side bus state controller validating `BusActionRequest` from the seated driver, animating door leaves, driving headlights/taillights/brake lights/interior lights, synchronized indicator/hazard blink loop, lit 3D dashboard buttons, and broadcasting `BusStateSync` / handling `GetBusState`.

## Client (`src/client/`)
- `Bootstrap.client.luau` — Sole client auto-run entry point wiring `Remotes`, `BusInputRouter`, `CameraController`, `CockpitInteract`, and `MirrorOverlay`.
- `UiTheme.luau` — Locked Amman BRT visual theme (BRT crimson, limestone white, cockpit charcoal, amber LED, Kentkart teal, safety yellow, typography presets, card styling, flat 2D keycap helpers).
- `BusInputRouter.luau` — Unified action handler routing 3D cockpit clicks and rebindable `BusConfig` keybinds, blocking bus/indicator/switch keybinds during `FreeCam`, hiding local driver in `DriverPOV`, and applying tucked-arm / accessory-clamped seated pose in `ExteriorOrbit`/`FreeCam`.
- `CameraController.luau` — 3-mode seated camera system (`DriverPOV` free-cursor + RMB freelook + scroll FOV; `ExteriorOrbit` RMB orbit + scroll distance + velocity-driven auto-chase return; `FreeCam` WASD/Q/E/Shift fly + RMB look + scroll FOV) with clean Roblox camera restoration on seat exit.
- `CockpitInteract.luau` — MSFS-style `DriverPOV` cursor raycasting onto `"CockpitSwitch"` buttons with hover `Highlight`, Left-Click action trigger, `UiTheme` hover tooltips (`Action [Click / Key]`), and `H`/HUD-toggleable tooltip status strip.
- `MirrorOverlay.luau` — ETS2-style 30 FPS top-left/top-right `ViewportFrame` side mirror overlays in `DriverPOV` (`M` cycles `Both -> RightOnly -> Off`) with lightweight Proving Ground & bus-flank proxy WorldModels updated from `LeftMirrorAnchor` / `RightMirrorAnchor`.

## Registered Remotes (`src/shared/Remotes.luau`)
- **RemoteEvents:** `BusActionRequest`, `BusDriveInput`, `BusGearShiftRequest`, `BusStateSync`, `RouteStateSync`
- **RemoteFunctions:** `GetBusState`, `GetRouteState`

## World & Chunk Anchors (`data/`)
- **Sweileh Terminal Origin Offset:** `(-3500, 180, -3500)` studs (provisional until Chunk 1 Pass 1 lock)
- **Chunk1_EndSocket:** `RouteConfig.ChunkSockets.Chunk1_EndSocket` (placeholder until M2.1)
