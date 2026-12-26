# Amman BRT Simulator (Roblox) — Master Spec & Production Plan

## 1. Project & Repo Architecture
* **Target Platform:** Roblox Studio synced via **Rojo** (`default.project.json`, `src/`) with **Rokit** (`rokit.toml` only — drop legacy `aftman.toml`).
* **AI Workflow Docs:** `GEMINI.md`, `TASK_BOARD.md`, `CODEBASE_INDEX.md`, `CHECKPOINT.md`, `NOTEBOOK_SOURCE.md`.
* **Asset Separation:** Keep `src/` strictly for Luau code and route configs; store heavy 3D meshes as modular Studio assets/packages (`.rbxm`) so Rojo live-sync stays fast.
* **World Origin Rule:** Offset Sweileh Terminal (e.g., around `(-3500, +180, -3500)` studs) from Day 1 so the full boomerang-shaped Route 99 centers naturally around `(0, 0, 0)` with zero floating-point physics jitter.

---

## 2. Branding & Decal Layer Architecture (Swap-Ready)
All real-world Otokar Kent C and Amman BRT markings are **kept in full** for authenticity, but isolated on a dedicated **`Branding` layer** (never baked into the base paint or dashboard diffuse textures):
* **Exterior Base Mesh:** Clean crimson/burgundy lower panels, gloss-white roof/AC fairing/A-pillar strips, and gloss-black window mask with zero baked text.
* **Separate `Branding` Layer (Roblox `Decal` / `SurfaceGui` parts or toggleable decal mesh group):**
  * **Manufacturer Marks:** Front cowl metallic `OTOKAR`, side beltline `KENT C`, rear glass-corner `OTOKAR`, steering wheel center `OTOKAR`, instrument cluster `OTOKAR`.
  * **Operator & Transit Marks:** Front & rear `الباص سريع التردد` + Amman crest, `GÜRSEL` + `autobus`, side `عمان / AMMAN`, right-side `BRT`, white Amman skyline wrap, fleet IDs (`K0529`, `K0715`), green-band Jordanian plates (`58-10975`, `58-10993`), windshield accessibility icons.
  * **Interior UI Branding:** `Amman Vision (رؤية عمان)` validator UI and `Kentkart` overhead passenger LCD branding.
* **Benefit:** 100% authentic Amman BRT look right out of the gate; if the game takes off, licensing or swapping to fictionalized badges takes one folder toggle without re-exporting a single mesh.

---

## 3. Otokar Kent C — 4-Module Simulator Breakdown

### Module 1: Exterior Static Shell
* **Body:** 12m 2-axle full low-floor urban bus, flush flat sides, softly rounded front A-pillars with thin vertical white trim, sweeping V-contoured crimson nose, continuous gloss-black glazing band. **Middle-door placement (Blender Module 1):** positioned directly behind the front-wheel crimson panel, closer to the front axle.
* **Glazing & Vents:** Panoramic windshield with upper amber LED destination matrix (`99 صويلح المتحف`), stepped-down 2-pane sliding driver window (left), side amber LED display above front-right window (`أمانة عمان الكبرى`), horizontal sliding upper transom vents, rear-left vertical black engine-intake grille.
* **Asymmetric Rear Fascia:** Left half = vertical stack of horizontal black engine louvers; right half = flush tinted rear window with bottom-edge horizontal red LED 3rd brake light; top-center backup camera pod; corner red LED markers.
* **Roof Layout:** Front flush dark emergency hatch → central contoured white AC pod with recessed dark 2×2 condenser fan bay → rear flush dark emergency hatch → raised rear white/black exhaust cowl fairing (fleet variant).

### Module 2: Movable Exterior Components
* **2-2-0 Doors:** Full-height glazed double-leaf front door and double-leaf middle door gliding inward on vertical corner shafts with black bottom rubber sweep boots and curved safety-yellow interior grab rails.
* **Wheelchair Ramp:** Flush floor-recessed manual fold-out ramp at middle door with red-and-white diagonal hazard edge tape.
* **Wheels & Tires:** Heavy-duty 22.5" city tires on 10-hole convex silver steel front rims (matte-black center hub ring) and deep-dish concave dual rear wheels.
* **Lights & Hardware:** Swept-upward triangular clear dual-pod headlamps + small lower round fog lamps; vertically stacked 4-pod rear taillights in recessed metallic-gray bezels (top to bottom: **amber turn, red tail/brake, red lower brake/fog, clear reverse**); dual opposing pantograph wipers; compact A-pillar vertical black mirrors.

### Module 3: Interior Cabin & Interactive Props
* **Floor & Layout:** 100% flat stepless dark-charcoal speckled anti-slip floor front to back; full-height dark-gray rear-left vertical engine tower; sculpted light-gray front-right wheel-arch pod; yellow angled floor hazard strip at front door sill.
* **Seating:** Two-tone matte gray one-piece molded polymer bucket seats (darker gray top grab-handle rim, lighter gray shell, twin small pan drain holes, fold-down aisle armrests on priority seats).
* **Stanchions & Safety:** Gloss safety-yellow tubular steel poles, gray hanging loop straps, red emergency hammers on window pillars, wheelchair/stroller bay opposite middle door with two matte-black padded leaning boards.
* **Interactive Cabin Systems:**
  * Yellow stanchion `STOP` housings with red Braille push-buttons + integrated rear recessed dual-USB charging port (glowing green USB icon).
  * Illuminated front overhead `STOP` warning sign linked to button press + chime.
  * **Amman Vision (`رؤية عمان`) NFC Validator** on curved yellow tubular stalk beside front-right dash (live clock, blue `Paid`/`Remain` feedback screen, 4 white tap LEDs).
  * **Kentkart Overhead Passenger LCD** (teal header with temp/time/date, dark-navy left route spine with teal active stop highlight, right live map + `000 km/h` readout, bottom route bar + Arabic news ticker) + white dome CCTV camera above.

### Module 4: Interactive Driver Cockpit
* **Controls:** 4-spoke black polyurethane steering wheel, 3-section matte-black wraparound dash with brushed metallic-silver switch faceplates.
* **Right Switch Wing:** Upper-left round air vent, 2 rows illuminated rocker switches, horizontal `1 2 3 D N R` automatic gearbox keypad, **2 round red illuminated door-control buttons**.
* **Right Console:** Angled recessed CCTV touchscreen monitor, black rectangular thermal ticket/receipt box in light-gray tray, yellow validator stalk.
* **Left Console & Enclosure:** Pneumatic parking brake lever, cup holder, auxiliary rocker switches, red emergency button, dual digital HVAC controls; full-height dark-gray driver cab partition with tinted rear window, twin rectangular black interior mirrors, pull-down black/white manual sunshade blind.
* **Instrument Cluster:** Red/orange backlit analog gauges (`0–30` RPM left + fuel sub-dial; `0–140 km/h` right + coolant temp sub-dial) flanking a white-bordered amber center LCD (clock, odometer, trip, air pressure bars).

### Pending Field-Verification Photos (Next Bus Ride)
* Driver POV left dash wing, exact Amman BRT instrument cluster, left side console, and floor pedals.
* Rear-most seating layout past the middle door + rear wheel-arch boxes.
* Middle door interior top (overhead pneumatic actuator/hinge arms) and bottom (wheelchair ramp floor recess).
* Front overhead bulkhead showing the illuminated `STOP` warning sign and Kent C LCD mount.
* Straight 90° eye-level front, rear, left, and right exterior elevation shots.

---

## 4. Route 99 Master Plan (Sweileh Terminal ↔ Jordan Museum)
* **Scale Strategy:** 1:1 bus, road lane widths, intersections, and BRT stations; compressed filler stretches between stops targeting **~4.2–5.0 km (~15,000–17,800 studs)** total (~9–11 min one-way drive).
* **Elevation Pipeline:** Trace continuous centerline + labeled `STOP_`, `CUT_`, `TUNNEL_`, `OVERPASS_`, and `BRIDGE_` pins in **Google Earth Pro** (`.kml`) → inject real elevation (GPS Visualizer / Open-Meteo API) → scale vertical grades to a **6–7% max cap** → flatten all `STOP_` pads to `0°` → apply explicit height overrides for tunnels (`-24 studs`), viaducts (`+24 studs`), and Abdoun Bridge (`+85–100 studs`).
* **Confirmed Route 99 Highlights & Stops:**
  1. **Sweileh BRT Terminal** (curved horseshoe terminal beside Sweileh Park)
  2. **Station 11675 — Yajouz Rd. / Queen Rania St.** (signalized merge into median BRT lane)
  3. **Station 10619 — University of Jordan** (median two-way station + pedestrian overpass)
  4. **Queen Rania St. Tunnel** (underpass dip)
  5. **Sports City Circle** (BRT roundabout loop southwest onto Al-Sharif Naser Ben Jamil St.)
  6. **Wasfi At-Tall St. Elevated Viaduct** (overhead bridge deck + flared concrete columns)
  7. **Wadi Saqra Slip Curve → Kindi St. → Station 10630 (Muhammad Ali Janah St.)**
  8. **Abdoun Bridge Valley Underpass** (Prs. Basmah St. sunken curve beneath Y-pylon cable-stayed bridge)
  9. **Prs. Basmah St. Intersection Station**
  10. **Jordan Museum BRT Terminal** (white tensile canopy turnaround loop)

---

## 5. Phased Production Order
* **Stage 0 — Complete Otokar Kent C (Flat Test Pad):** Finish 100% of the bus mesh, rigging, physics, cameras, cockpit controls, doors, validator, `STOP` sign loop, and live UI displays before building Amman.
* **Stage 1 — Chunk 1 Vertical Slice (~0.7 km: Sweileh Terminal + Outbound/Inbound Descent to Red Cut Line):**
  1. **Pass 1 (BRT Asphalt Only):** Sweileh turnaround + outbound/inbound red BRT asphalt with real dips/climbs, temporary U-turn test loop behind cut line, and locked `Chunk1_EndSocket` CFrame anchor. *Gate: Test-drive downhill & uphill cleanly.*
  2. **Pass 2 (Flanking Streets L & R):** Public lanes, Al-Aarfan St. tie-ins, BRT curbs, medians, sidewalks.
  3. **Pass 3 (Terminal, Signs & Lights):** Sweileh Terminal structure/canopy, BRT signage, traffic lights, streetlights.
  4. **Pass 4 (Buildings & Backdrop):** Sweileh Park, modular Amman limestone buildings (L & R), retaining walls, hillside terrain.
  5. **Pass 5 (AI Traffic & Logic):** AI car traffic paths on flanking streets, NPC passenger boarding/validator loop, route triggers.
* **Stage 2+ — Sequential Chunk Expansion:** Snap Chunk 2 directly onto `Chunk1_EndSocket`, delete the temporary U-turn loop, and repeat the exact 5-pass loop all the way to Jordan Museum.

---

## 6. Roadmap Additions: Driving Modes, Audio, Optimization & Fleet Expansion
* **Sim Mode vs. Realism Mode & Interactive Tutorial:**
  * **Sim Mode (Simple Realistic):** Quick-start setup with automatic parking brake release for immediate pick-up-and-drive sessions.
  * **Realism Mode (Cold & Dark):** Full manual startup procedure (master power, ignition, air-pressure build, manual parking brake release, cockpit switches).
  * **~45s Interactive In-Seat Tutorial:** Guided driver onboarding right from the driver's seat that highlights the next glowing cockpit switch or keybind tailored to the player's chosen mode.
* **Real-World Hybrid Audio Bank & Dynamic Tunnel Acoustics (`M1.8a`–`M1.8j` — Complete):**
  * **Mastering Pipeline (`tools/process_audio.py`):** Repeatable Python + `ffmpeg` pipeline producing 19 Roblox-ready 44.1 kHz Mono `.ogg` (`libvorbis -q:a 5`) cues in `tools/audio_out/` with 6-cyl diesel FFT base-RPM estimation (`audio_manifest.json`).
  * **All 19 Wired `BusConfig.Audio.Cues` (`rbxassetid://`):**
    * Engine & Driveline (`EngineAudioAnchor` + `CabinAudioAnchor`): `kl_engine_idle` (`116736217697432`, `605.6 RPM`), `kl_engine_cruise` (`88127917143068`, `1184.3 RPM`), `kl_engine_load` (`138919487328863`, `1197.8 RPM`), `kl_trans_whine` (`77078827510597`), `kl_engine_start` (`94490658533767`), `kl_engine_stop` (`87024220883238`).
    * Doors (`FrontDoorAudioAnchor` / `MidDoorAudioAnchor`): Zero-beep Solaris front door (`FrontDoorOpen` & `FrontDoorClose` -> `96907525493120`, synced to `1.80 s` / `2.25 s`) vs. middle exit door with warning beeps (`DoorOpen` `88901248851771` `2.35 s` / `DoorClose` `97910463420125` `3.30 s` incl. `0.50 s` beep lead), all with `0.08 s` tail fade-out and real-world `BusConfig.Doors` timings (`ValveDelaySeconds = 0.15`, Front `1.65 s / 2.10 s`, Middle `2.20 s / 2.80 s` + `0.50 s` lead).
    * Pneumatics, Suspension & Cabin (`BrakeAudioAnchor` / `KneelAudioAnchor` / `CockpitAudioAnchor`): Soft-attack full-stop-only `AirBrakeExhaust` (`85700215708078`, `BaseVolume = 0.38`, `PlaybackRegion = [0.86, 1.28]`, `0.08 s` attack / `0.16 s` hold / `0.18 s` release, armed `> 6 km/h` -> triggers once `<= 1.2 km/h`, `2.0 s` cooldown), `ParkingBrakeHiss` (`P`), `KneelAirDump` (`K`), synthesized hollow `PotholeThud` (`91467106926897`, triggers `>= 2 km/h` over bumps), `SwitchClick` (`103275704370750`), `ValidatorBeep` (`93414773472535`), `StopChime` (`111909224635383`).
    * Blinker Relay & Horn: Deterministic 50/50 `1.20 Hz` (`~72 flashes/min`) server-clock (`workspace:GetServerTimeNow()`) blinker relay driving persistent `PlaybackRegion`-trimmed Mercedes `BlinkerTick` (`90256196407446`, `[0.010, 0.095]`) & `BlinkerTock` (`140460103348701`, `[0.018, 0.068]`); hold-to-activate `Horn` (`B` key, `108019231562439`, seamless `LoopRegion = [0.182, 0.782]`, `0.08 s` release fade).
  * **Quiet-Cabin DJ Mix & Coasting Overrun (`BusAudioController.luau` + `BusAudioHelpers.luau`):** Insulated ~2-year-old King Long `DriverPOV` profile (`InteriorClosed.GroupVolume = 0.38`, `InteriorDoorOpen = 0.68`, `Exterior = 1.00`), asymmetric DJ throttle/RPM envelopes (`5.5/s` attack, `2.0/s` release), equal-power crossfades (`cos`/`sin`), off-throttle `CruiseOverrunFloor = 0.74`, and speed-driven `TransWhine` (`15–80 km/h`, `0.68` coast floor) guaranteeing `Idle < Coast < Load`.
  * **Test-Pad Concrete Tunnel & Dynamic Reverb (`TestPadBuilder.luau` + `BusAudioController.luau`):** `130 m` × `12 m` × `5.5 m` concrete box `AcousticTestTunnel_130m` at `Z = +92 m` (`X = -65..+65 m`) with `CollectionService` tag `"AcousticZone"` (`AcousticPreset = "Tunnel"`), smoothly blending `TunnelReverb` (`0.45 s`, `DecayTime = 1.35`, `WetLevel = -7 / -12.5 / -8.5 dB` vs. `-80 dB` dry) + `+2.2 dB` Low / `+1.5 dB` Mid concrete EQ reflection boost.
* **Route 99 Per-Player Optimization Plan:**
  * Roblox `StreamingEnabled` per-player chunk streaming across the full ~4.2–5.0 km corridor.
  * Client chunk/LOD controller paired with frustum and occlusion culling.
  * Reusable modular Amman limestone building kits to minimize unique mesh/texture memory.
  * Nearby-only mirror proxy syncing so `ViewportFrame` side mirrors only mirror nearby dynamic geometry.
* **Second Playable Bus — Otokar Vectio C (Post-MVP Fleet Expansion):**
  * **Otokar Vectio C** (~9.2m midi feeder bus) as the second playable vehicle after the Otokar Kent C.
  * Reuses the Kent C's modular interior prop kit (seats, yellow stanchions, `STOP` buttons, Amman Vision validator, Kentkart LCD, cockpit switch family) and is configured as a second data-driven vehicle preset in `BusConfig.luau`.