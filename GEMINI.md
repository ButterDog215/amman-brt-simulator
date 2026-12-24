# Amman BRT Simulator — Project Rules (Antigravity)

1. **Low-Token Boot:** Read ONLY `CODEBASE_INDEX.md` and `CHECKPOINT.md` (if non-empty) at ticket start. Do NOT scan the whole repo or read `TASK_BOARD.md` unless asked.
2. **Surgical Reads:** Open only the exact `.luau` files named in the ticket. If a file is >600 lines, search/read only the needed section.
3. **Rojo & Luau:** All code lives in `src/shared/`, `src/server/`, or `src/client/` with `--!strict` on line 1. Keep `"$ignoreUnknownInstances": true` in `default.project.json`.
4. **Single Entry Points:** Only `Bootstrap.server.luau` and `Bootstrap.client.luau` auto-run (never `init.server.luau` / `init.client.luau`).
5. **Centralized Remotes:** Every RemoteEvent/RemoteFunction lives exclusively in `src/shared/Remotes.luau`. Never create ad-hoc remotes.
6. **Amman BRT Architecture:**
   - **Camera Modes:** Full interactive 1P driver cockpit camera (with smooth mirror/head-look) + toggleable exterior chase/free camera for drivers; walkable 1P passenger mode.
   - **Stage 0 Bus-First Rule:** Finish a 100% drivable, interactable 4-module **Otokar Kent C** (1: Static Exterior Shell, 2: Movable Doors/Wheels/Ramp/Wipers/Lights, 3: Low-Floor Cabin & Props, 4: Interactive Cockpit) on a flat test pad BEFORE building Amman map chunks.
   - **Isolated `Branding` Layer:** Keep all real Otokar Kent C, Amman BRT (`الباص سريع التردد`), `GÜRSEL`, `autobus`, `Amman Vision`, and `Kentkart` badges/decals inside a dedicated swap-ready `Branding` layer (`Decal`/`SurfaceGui` overlays)—never baked into base mesh textures.
   - **5-Pass Chunk Build Order:** Build Route 99 in sequential chunks starting with Chunk 1 (~0.7 km Sweileh Terminal + Queen Rania descent). Within every chunk, complete and verify in strict order: **Pass 1 (BRT Asphalt + slopes/overpass decks only)** -> **Pass 2 (Flanking L/R Streets & Curbs)** -> **Pass 3 (Stations, Signage & Signals)** -> **Pass 4 (Buildings, Parks & Terrain)** -> **Pass 5 (AI Traffic & Chunk Logic)**.
   - **World Origin & EndSockets:** Offset Sweileh Terminal (`(-3500, +180, -3500)` studs) so full Route 99 centers near `(0, 0, 0)` with zero floating-point jitter. Lock an `EndSocket` CFrame anchor at the end of every chunk so the next chunk snaps flush.
   - **Client-Side 60 FPS Presentation:** Server owns authoritative bus state, route progress, fares, doors, and NPC/AI traffic targets; client handles 60 FPS NPC/traffic interpolation, live `SurfaceGui` displays (Kentkart LCD, red-backlit instrument cluster, LED route signs, Amman Vision validator), and cockpit feedback.
   - **Config-Driven:** Store bus physics, lighting, route stops, fares, timetable scoring, and chunk sockets in `src/shared/GameConfig.luau`, `src/shared/BusConfig.luau`, and `src/shared/RouteConfig.luau`.
7. **800-Line Cap:** Keep every `.luau` file under 800 lines. Split into submodules before crossing ~700 lines.
8. **Scope Lock:** Build ONLY what the ticket asks—no unrequested refactors.
9. **Silent Execution & Handoff:** No preamble or narration. Update `CODEBASE_INDEX.md` if files/remotes changed, then output ONLY this block (unless blocked—then ask 1 short question):
   [HANDOFF]
   Ticket:
   Changed: <file1, file2>
   Verified: <rojo build / test result>
   Next/Blocker: <none or 1-line note>
10. **Git Hygiene, Auto-Push & Backup Rule:**
    - Run `git status` before starting any task so unrelated changes never get mixed.
    - Before committing, verify: `rojo build -o build.rbxlx` succeeds, all modified/new `.luau` files start with `--!strict`, stay strictly <= 800 lines, register remotes only in `src/shared/Remotes.luau`, and store constants in `GameConfig.luau`, `BusConfig.luau`, or `RouteConfig.luau`. Never commit `build.rbxlx`, `backups/`, secrets, or files > 25 MB.
    - Immediately after finishing any single feature, chunk pass, script, or bugfix, run all of these automatically without asking:
      1. `git add -A`
      2. `git commit -m "<type>(<scope>): <short imperative summary>"`
      3. `git push origin main`
    - **Milestone Backups:** Whenever a milestone or sub-milestone completes (e.g., `M0.1`, `M1.1`), also create an annotated Git restore tag (`git tag -a backup/<milestone>-<YYYYMMDD> -m "Backup <milestone>"` + `git push origin --tags`) and copy `build.rbxlx` to `backups/build-<milestone>-<YYYYMMDD-HHMM>.rbxlx` (local-only, gitignored).
    - Never force-push (`--force`) or amend pushed commits unless explicitly instructed. If `git push` fails (e.g., network/auth issue), keep the local commit and report the push error in `Next/Blocker`.
    - End every response with the short commit hash, commit message, and push status (`pushed to origin/main` or error).
11. **Locked UI Theme (`src/client/UiTheme.luau`):** `src/client/UiTheme.luau` is the locked Amman BRT theme (BRT crimson, clean limestone white, cockpit charcoal, amber LED, Kentkart teal, safety yellow, and flat 2D keycap helpers). All HUDs, prompts, menus, and toasts MUST use it.