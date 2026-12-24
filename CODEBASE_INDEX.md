# Amman BRT Simulator — Codebase Index

**Last Updated:** M0.1 — Core Repo Skeleton, Configs, Locked UiTheme & Kent C Proving Ground

## Shared (`src/shared/`)
- `Remotes.luau` — Centralized, strictly typed RemoteEvent/RemoteFunction registry (`InitServer`, `InitClient`, `GetEvent`, `GetFunction`, `GetAll`).
- `GameConfig.luau` — World scale (`METERS_PER_STUD = 0.28`, `STUDS_PER_METER = 1 / 0.28`), unit converters, adult avatar scaling, collision group names (`Players`, `Passengers`, `BusInterior`), `UseFlatTestPad = true`, and `SweilehOriginOffset`.
- `BusConfig.luau` — Otokar Kent C 12m real-world dimensions, 2-2-0 inward-gliding door timings, Constraint Chassis & air-ride suspension/air-brake tuning, `1 2 3 D N R` gearbox (`S` = brake only), unified MSFS-style `Actions` & `Keybinds`, 3-mode `Camera` config (`DriverPOV`, `ExteriorOrbit`, `FreeCam`), and swap-ready `Branding` layer.
- `RouteConfig.luau` — All 10 bilingual Route 99 stops (`Sweileh Terminal <-> Jordan Museum`) and `ChunkSockets.Chunk1_EndSocket` placeholder.
- `TestPadBuilder.luau` — Procedural Kent C Proving Ground near `(0, 0, 0)` (asphalt yard, SpawnLocation, 1:1 mock Amman BRT station matched to low-floor sill height, 6.5% grade overpass, 12m turning-radius circle, and suspension ripple strip).

## Server (`src/server/`)
- `Bootstrap.server.luau` — Sole server auto-run entry point (initializes `Remotes`, registers `PhysicsService` collision groups, builds Proving Ground via `TestPadBuilder`, applies adult avatar scaling and `Players` collision group on character spawn).

## Client (`src/client/`)
- `Bootstrap.client.luau` — Sole client auto-run entry point (resolves client-side `Remotes` and verifies core modules boot cleanly).
- `UiTheme.luau` — Locked Amman BRT visual theme (BRT crimson, limestone white, cockpit charcoal, amber LED, Kentkart teal, safety yellow, typography presets, card styling, flat 2D keycap helpers).

## Registered Remotes (`src/shared/Remotes.luau`)
- **RemoteEvents:** `BusActionRequest`, `BusDriveInput`, `BusGearShiftRequest`, `BusStateSync`, `RouteStateSync`
- **RemoteFunctions:** `GetBusState`, `GetRouteState`

## World & Chunk Anchors (`data/`)
- **Sweileh Terminal Origin Offset:** `(-3500, 180, -3500)` studs (provisional until Chunk 1 Pass 1 lock)
- **Chunk1_EndSocket:** `RouteConfig.ChunkSockets.Chunk1_EndSocket` (placeholder until M2.1)
