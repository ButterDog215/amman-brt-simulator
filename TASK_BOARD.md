# Amman BRT Simulator — Task Board

## Active: M0 — Repo & Core Skeleton
- [ ] **M0.1 — Rojo Setup & Entry Points:** `default.project.json`, `rokit.toml`, `Bootstrap.server.luau`, `Bootstrap.client.luau`, `Remotes.luau`, `GameConfig.luau`, `BusConfig.luau`, `RouteConfig.luau`, `UiTheme.luau`, and flat Kent C test pad.
- [ ] **M0.2 — Camera & Interaction Framework:** 1P driver cockpit camera (with mirror/head-look), toggleable exterior chase/free camera, walkable 1P passenger mode, and unified cockpit/cabin interaction controller.

## M1 — Stage 0: 100% Working Otokar Kent C (Flat Test Pad)
- [ ] **M1.1 — 4-Module Kent C Assembly & Branding Layer:** Import/build static shell (noting Kent C middle-door placement directly behind the front-wheel crimson panel, closer to the front axle, for Blender Module 1), movable exterior parts (10-hole wheels, 2-2-0 inward-gliding doors, manual wheelchair ramp, wipers, 3-pod/4-pod lights), low-floor cabin, cockpit shell, and isolated swap-ready `Branding` layer.
- [ ] **M1.2 — Driving Physics & Cockpit Controls:** Heavy 12m urban bus chassis, steering, air brakes, curb kneeling, clickable/keybound `1 2 3 D N R` gear keypad, 2 red door buttons, parking brake, lights, and wipers.
- [ ] **M1.3 — Live Displays & Passenger Loop:** Red-backlit instrument cluster, exterior amber LED signs (`99 صويلح المتحف`), Kentkart overhead LCD, Amman Vision (`رؤية عمان`) NFC validator (`Paid`/`Remain` + chime), and `STOP` button -> chime -> illuminated overhead `STOP` sign.
- [ ] **M1.8 — Real-World Amman Audio Batch Processing:** Batch-process real-world Amman / Otokar Kent C recordings (engine, turbo, ZF retarder, air brakes, doors, cabin ambience) and bind into swap-ready `BusConfig.Audio` spatial slots.
- [ ] **M1.9 — Sim vs. Realism Modes & Interactive Tutorial:** Add **Sim Mode** (Simple Realistic quick-start with auto parking brake release) vs. **Realism Mode** (Cold & Dark full manual startup) + a **~45s interactive in-seat tutorial** that highlights the next glowing switch/keybind for the chosen mode.

## M2 — Stage 1: Chunk 1 Vertical Slice (~0.7 km: Sweileh Terminal & Descent)
- [ ] **M2.1 — Pass 1 (BRT Asphalt Only):** Process Google Earth Pro `.kml` elevation -> build Sweileh turnaround + outbound/inbound red BRT asphalt to red cut line, lock `Chunk1_EndSocket`, add temporary U-turn test loop, verify downhill & uphill drive.
- [ ] **M2.2 — Pass 2 (Flanking Streets L & R):** Public lanes on both sides of Queen Rania St., Al-Aarfan St. tie-ins, BRT curbs, medians, and sidewalks.
- [ ] **M2.3 — Pass 3 (Terminal, Signs & Signals):** Sweileh BRT Terminal building/canopy/bays, BRT-only signs, lane arrows, traffic signals, and streetlights.
- [ ] **M2.4 — Pass 4 (Buildings & Backdrop):** Sweileh Park, modular Amman limestone buildings (L & R), retaining walls, and hillside terrain.
- [ ] **M2.5 — Pass 5 (AI Traffic & Chunk Logic):** AI car traffic paths on flanking lanes, NPC passenger boarding/validator loop at Sweileh Terminal, and route triggers.

## M3 — Route 99 Expansion (Chunk 2 -> Chunk 4 to Jordan Museum)
- [ ] **M3.1 — Chunk 2:** Snap to `Chunk1_EndSocket` (remove temp loop) -> Station 11675 (Yajouz merge) & Station 10619 (University of Jordan + pedestrian bridge) through 5-pass loop.
- [ ] **M3.2 — Chunk 3:** Queen Rania Tunnel, Sports City Circle, Wasfi At-Tall Viaduct, Wadi Saqra slip curve, Station 10630 (Muhammad Ali Janah St.) through 5-pass loop.
- [ ] **M3.3 — Chunk 4:** Prs. Basmah descent, Abdoun Bridge valley underpass, Prs. Basmah intersection station, and Jordan Museum white-canopy terminal loop through 5-pass loop.
- [ ] **M3.4 — Route 99 Per-Player Optimization Plan:** Enable Roblox `StreamingEnabled` per-player chunk streaming + client chunk/LOD controller + frustum/occlusion culling + modular limestone building kits + nearby-only mirror proxy syncing.

## M4 — Shifts, Audio/Visual Polish & Progression
- [ ] **M4.1 — Full Route 99 Shift & Economy:** Eastbound/Westbound timetables, smooth-driving/stop accuracy scoring, JOD/XP rewards, DataStore persistence.
- [ ] **M4.2 — Authentic Audio & Lighting:** Engine/retarder/air-brake/door-buzzer SFX, Arabic/English station announcements, Amman day/sunset/night cycle, fleet ID selector (`K0529`, `K0715`).

## Later Milestones (Post-MVP)
- [ ] **M5 — Fleet & Route Expansion:** Add second playable bus **Otokar Vectio C** (~9.2m midi feeder bus) reusing the Kent C's modular interior prop kit and configured as a second data-driven vehicle preset in `BusConfig.luau`, plus Amman Bus feeder/secondary BRT routes.