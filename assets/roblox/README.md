# Isolated Roblox Binary Models (`assets/roblox/`)

Heavy 3D `MeshPart` assemblies live here as binary `.rbxm` packages (outside `src/`) so `rojo build` and live-sync stay instant.

## Expected Package
- `assets/roblox/KingLong_XMQ6127AGW.rbxm` — Assembled, pivot-rigged 132-`MeshPart` (`66` `Motor6D` + `66` `WeldConstraint`) **King Long XMQ6127AGW** model generated in Roblox Studio by running `tools/roblox/assemble_kinglong_model.luau` on the 5 imported FBX modules (`assets/exports/KingLong_XMQ6127AGW_*.fbx`).
