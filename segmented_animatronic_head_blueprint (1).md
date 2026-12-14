# Master Engineering & AI-CAD Plan: Segmented-Plate Animatronic Humanoid Head

**Version:** 2.0 (Reverse-Engineered & Simulation-Ready)  
**Target Reference:** DeepFriedProps / *Valentine* & *Husk Mk.2* (A. Baird)  
**Fabrication Hardware:** Bambu Lab X2D (Dual-Nozzle, Heated Chamber)  
**AI & Compute Stack:** PolyAI Dialog RSN1 (Voice), Lightweight Vision Model, Host PC/Pi + Deterministic Real-Time Motion Controller  
**Purpose:** Complete context, reverse-engineered mechanical specs, and code-driven CAD/simulation workflow to hand over to ChatGPT / Claude Code for parametric generation and kinematics testing.

---

## 1. Executive Summary & Ground Rules for AI Assistants

This document governs the independent engineering and reverse-engineered design of an expressive, human-scale **segmented-plate animatronic humanoid head**. It serves as the physical embodiment for a conversational AI system powered by **PolyAI Dialog RSN1** and a lightweight vision model.

### Strict Engineering Rules (Do Not Violate)
1. **Separate Confirmed Facts from Hypotheses:** Do not invent unverified dimensions or claim external kit availability. Treat all dimensions derived from reference drawings as starting targets until validated on a bench rig.
2. **No Electric Linear Actuators in the Skull:** Reverse-engineering of the *Husk Mk.2* CAD wireframe and orthographic blueprint confirms that the multi-layer upper facial motion is achieved using **stacked rotary micro-servos driving parallel four-bar linkage pushrods**, not linear actuators.
3. **Prioritize the Jaw & Structural Stiffness First:** Rapid jaw articulation generates high reaction torque. Validate jaw kinematics, frame stiffness, and center-of-gravity balance on a bench rig before printing the full skull.
4. **Code-Driven CAD + Automated Clash Detection:** Do not rely on freehand mesh sculpting for mechanical internals. Use parametric Python CAD (`Build123d` / `CadQuery`) for the endoskeleton and linkages, paired with headless **Blender (`bpy`)** kinematic rigging and `BVHTree` collision detection across full-range expression animations.
5. **Budget & Hardware Discipline:** Do not assume an unconfirmed budget. Size actuators using continuous torque, speed, current, and thermal duty-cycle data—never stall torque alone.

---

## 2. Reverse-Engineered Mechanical Findings (Validated from CAD & Blueprints)

Inspection of the *Husk Mk.2 Prototype V.1* orthographic drawing (dated `05/08/2026`) and 3D CAD wireframe clarifies the exact internal architecture:

### A. Confirmed Core Mechanical Envelope (Excluding Outer Plates)
* **Core Width (Ear-to-Ear Mech Frame):** `163.21 mm`
* **Core Height (Upper Brow Frame to Lower Chin Pivot):** `221.88 mm`
* **Core Depth (Nasal Bridge Front to Rear Servo Rack):** `194.71 mm`
* **Eye-to-Brow Vertical Offset:** `22.15 mm` (upper brow linkage span: `39.47 mm` front link / `46.35 mm` rear link)
* **Rear Eye/Lid Servo Rack:** `78.30 mm` total width × `41.45 mm` vertical stack height
* **Eyeball & Concentric Eyelid Geometry (Section B–B):**
  * Eyeball sphere diameter: `~30.0 mm` (`R15.0 mm` nominal) with an equatorial guide seam.
  * Inner eyelid shell radius: `R15.29 mm` (`0.29 mm` radial air gap over eyeball).
  * Outer eyelid shell radius: `R20.00 mm` (`4.71 mm` radial envelope including shell thickness and clearance).
  * Eyelids pivot coaxially around the eyeball center on `Ø2.1 mm` (`M2`) and `Ø3.15 mm` (`M3`) pin bores (Detail C).
* **Jaw & Lower-Face Mechanism:**
  * Driven by a curved sickle-shaped swing arm (`47.12 mm` lower link span, `35.50 mm` vertical actuator mount height) rather than a simple single-axis hinge, creating a natural downward-and-backwards human jaw trajectory.
  * Creator updates noted scaling from **18 servos** up to **22 head actuators + 3 neck actuators (25 total)** specifically to reinforce jaw reliability and articulate the lower nose/upper lip/cheek zones independently.

### B. Multi-Layer Endoskeleton & Four-Bar Linkages
* **Layer 1 (Central Core & Rear Servo Rack):** A rigid internal skeleton holds stacked rows of standard micro-servos (`~23 × 12.5 × 22 mm` class) behind the eye sockets and nasal cavity.
* **Layer 2 (Four-Bar Pushrod Transmission):** Long, rigid linkage arms extend forward from the rear servo horns to the front facial sub-frames. Small angular rotations at the rear servo horns translate into smooth, near-linear sliding and tilting of the brow, eyelid, and cheek carriers.
* **Layer 3 (Segmented Outer Armor Plates):** ~16–18 rigid cosmetic shells attach to the moving carriers via `M2` fasteners:
  * *Static:* Cranium dome, nasal bridge (or micro-articulated).
  * *Dynamic:* Left/right upper brow plates, left/right inner brow plates, left/right upper eyelid hoods, left/right lower eyelid rims, left/right zygomatic (upper cheek) plates, left/right nasolabial/upper-lip plates, left/right lower cheek plates, upper teeth/gum segment, and articulated chin cup.

### C. Why the Upper Head Rocks During Speech (Root Cause & Engineering Fix)
* **Observation:** In table-mounted video clips, forceful mouth opening causes the upper head to pitch/rock slightly with each word.
* **Mechanical Cause:** The internal skull mounts to the neck column via a **single C-shaped U-bracket pivot** at the lower rear base (`77.76 mm` base offset) driven by oblique pushrods. Because the skull's center of gravity (CoG) sits forward of this rear pivot, rapid downward acceleration of the jaw creates an equal and opposite **reaction torque** that pitches the skull upward against slight compliance in the neck linkages.
* **Design Decision:** Keep the skull structurally rigid and mount it on a properly balanced, stiff neck gimbal with **counterbalance tension springs** behind the pitch axis. If subtle speech-coupled head nod is desired, program it intentionally in the motion controller rather than relying on mechanical flex.

---

## 3. Actuator Architecture & Control Topology (20–25 DOF Target)

### A. PWM Hobby Servos vs. Serial-Bus Smart Servos
Before locking the BOM, evaluate two actuator ecosystems:

| Feature | Standard PWM Digital Servos (e.g., EMAX ES08MA II, DS3225MG) | Serial-Bus Smart Servos (e.g., Feetech STS3215 / SCS0009, Dynamixel XL330) |
| :--- | :--- | :--- |
| **Wiring** | 3-wire star topology (1 cable per motor back to PCA9685) | Daisy-chained 3-wire/4-wire bus (drastically cleaner neck routing) |
| **Telemetry** | Open-loop (no position, load, or temperature feedback) | Closed-loop readback (position, voltage, load, temperature) |
| **Pose Authoring** | Requires software sliders or external teaching rig | Supports torque-off manual posing & readback capture |
| **Cost & Size** | Very compact (`9g–12g` micro size fits tight eye stack easily) | Slightly larger housing; verify fit inside `78.3 mm` rear eye rack |

**Hybrid Recommendation:** Use **compact 9g–12g metal-gear digital PWM servos** (or `XL330` micro smart servos if dimensions fit the `78.3 mm` rack) for the dense upper-face eye/lid/brow cluster, and **high-torque serial-bus servos** (e.g., Feetech STS3215 `30kg` or validated high-torque digital servos) for the **Jaw** and **3-DOF Neck** where load telemetry, thermal protection, and daisy-chain wiring are critical.

### B. Functional Channel Allocation (21-DOF Baseline)

| Channel ID | Subsystem | Axis / Function | Qty | Kinematic Coupling / Notes |
| :--- | :--- | :--- | :---: | :--- |
| **CH01–02** | Eyes | Left Eye Pan (X) & Tilt (Y) | 2 | Independent pan allows convergence/cross-eye |
| **CH03–04** | Eyes | Right Eye Pan (X) & Tilt (Y) | 2 | Software-ganged by default, independent override |
| **CH05–06** | Eyelids | Upper Eyelids (L / R) | 2 | Tracks eye pitch at ~60% ratio + blink override |
| **CH07–08** | Eyelids | Lower Eyelids (L / R) | 2 | Squint / micro-expression tracking |
| **CH09–10** | Eyebrows | Inner Brow Raise / Furrow (L / R) | 2 | Driven via four-bar pushrods from rear rack |
| **CH11–12** | Eyebrows | Outer Brow Arch / Tilt (L / R) | 2 | Driven via four-bar pushrods from rear rack |
| **CH13–14** | Mid-Face | Zygomatic / Upper Cheek Lift (L / R) | 2 | Secondary coupling with smile & brow squint |
| **CH15–16** | Upper Lip | Nasolabial / Sneer / Lip Corner (L / R) | 2 | Viseme spread/pucker & asymmetric expressions |
| **CH17** | Jaw | Primary Mandible Open / Close | 1 | High-duty-cycle speech axis; dual-bearing pivot |
| **CH18** | Lower Lip | Chin Cup / Lower Lip Curl | 1 | Secondary articulation on curved jaw arm |
| **CH19** | Neck | Yaw (Left / Right Pan) | 1 | Base-mounted `270°` actuator + `1:1` spur gear set |
| **CH20–21** | Neck | Pitch & Roll (Differential Twin Pushrods) | 2 | Base-mounted actuators + M3 aluminum ball links |

---

## 4. Fabrication & Bambu Lab X2D Manufacturing Spec

### A. Printer Envelope & Multi-Material Strategy
* **Build Volume Fit:** The Bambu Lab X2D (`256 × 256 × 260 mm` single-nozzle; `235.5 × 256 × 256 mm` dual-nozzle) prints the entire `163.21 × 194.71 × 221.88 mm` internal endoskeleton in single-piece modules without splitting.
* **Dual-Nozzle Advantage:** Load structural engineering filament in Nozzle 1 and dedicated breakaway/soluble support interface filament in Nozzle 2. This ensures clean `Ø2.1 mm` / `Ø3.15 mm` bearing bores, accurate servo pockets, and smooth internal four-bar linkage channels.

### B. Material & Print Parameters
* **Endoskeleton, Servo Racks, Gears & Linkage Arms:**
  * **Material:** **PETG-CF** (Carbon Fiber PETG) or **ASA** (printed in the 65 °C heated chamber). Avoid standard PLA for structural parts due to creep under continuous servo load and motor heat.
  * **Settings:** `0.4 mm` hardened steel nozzle, `0.16 mm` layer height, `4` wall loops, `30%–40%` gyroid infill, horizontal hole expansion calibrated (`+0.1 mm` to `+0.15 mm` for pin bores).
* **Outer Segmented Face Plates:**
  * **Material:** **Matte PLA** or **ASA** (chosen for clean sanding, filler-primer adhesion, and metallic/weathered dry-brush finishing).
  * **Settings:** `0.12 mm` variable layer height, `2.5 mm` nominal wall thickness, `45°` chamfered perimeter edges on the inner side to prevent adjacent plates from catching during motion.

### C. Mechanical Hardware BOM
* **Bearings:** `608ZZ` (`8×22×7 mm`) for neck yaw turntable; `MR105ZZ` (`5×10×4 mm`) for jaw main hinge; `MR63ZZ` (`3×6×2.5 mm`) and `Ø2 mm / Ø3 mm` stainless steel dowel pins for four-bar linkages.
* **Linkages:** `M2` stainless steel threaded rods + `M2` nylon/metal clevises (facial linkages); `M3` stainless steel threaded rods + `M3` anodized aluminum ball-head tie-rod ends (neck pitch/roll pushrods).
* **Fasteners:** `M2`, `M2.5`, and `M3` brass heat-set inserts + black oxide socket/button-head cap screws.
* **Ocular Optics:** `2×` `0.96"` round `GC9A01` IPS TFT displays (SPI) OR custom resin-cast iris lenses backlit by `16-LED WS2812B` NeoPixel rings (`16–20 mm` OD).

---

## 5. AI-Driven Parametric CAD & Simulation Pipeline (How to Build It)

An LLM agent cannot guarantee `2.0 mm` mechanical clearances across 18 moving plates using freehand mesh sculpting alone. Instead, instruct ChatGPT / Claude Code to execute a **two-stage code-driven CAD and automated collision-simulation pipeline**:

```text
[Stage 1: Parametric CAD in Python (Build123d / CadQuery)]
  ├── Define master parameters (IPD, eyeball R15, linkage lengths, bore tolerances)
  ├── Solve 2D/3D four-bar linkage kinematics via SciPy/NumPy (verify no toggle locks)
  ├── Generate solid endoskeleton, servo pockets, linkage arms & pin bores
  └── Export clean STEP & high-res STL assemblies
               │
               ▼
[Stage 2: Headless Blender (bpy) Rigging & BVH Clash Simulation]
  ├── Import endoskeleton STLs & generate segmented outer shell plates (2.5mm thick)
  ├── Rig armature bones to exact CAD pivot coordinates + add secondary-motion drivers
  ├── Run 120-frame extreme-expression stress animation (all axes swept)
  ├── Execute mathutils.bvhtree.BVHTree clearance check across every plate pair
  └── Auto-flag any clearance < 1.5mm + render multi-angle cutaway inspection sheets
```

### Step-by-Step Execution Workflow for the AI Coding Agent

1. **Repository & Tooling Setup:**
   * Set up a Python environment containing `build123d` (or `cadquery`), `numpy`, `scipy`, and headless **Blender 4.x+** (`blender --background --python <script.py>`).
   * Maintain a single source of truth `params.json` defining all global coordinates (`(0,0,0)` at the skull-to-neck universal pivot), servo dimensions, and clearance rules.
2. **Parametric Endoskeleton & Linkage Generation (`build123d`):**
   * Write modular Python scripts (`eye_pod.py`, `jaw_mech.py`, `skull_core.py`, `neck_base.py`).
   * Before lofting solids, run a kinematic solver verifying that a `±35°` servo horn sweep produces the exact target angular travel on the eyelids (`0°` open to `85°` closed), brows (`±15°`), and jaw (`0°` closed to `28°` open) with smooth mechanical advantage.
3. **Segmented Plate Shelling & Secondary Motion Rig (`bpy`):**
   * Import the generated STLs into Blender.
   * Slice the outer facial mask into the ~18 plate zones, solidify to `2.5 mm`, bevel/chamfer inner edges by `45°`, and maintain a **`2.5 mm–3.0 mm` resting gap** between neighboring plates.
   * Bind each plate to its linkage bone. Add **Blender Drivers / Transformation Constraints** for lifelike secondary motion:
     * *Eye-to-Lid Coupling:* Upper eyelid follows eye pitch (`+0.6×` ratio); lower eyelid follows (`+0.25×` ratio).
     * *Jaw-to-Cheek/Lip Coupling:* Opening the jaw past `12°` subtly pulls the lower cheek plates inward (`2.0 mm`) and pitches the nasolabial plates so the face deforms cohesively.
4. **Automated Collision & Clearance Verification (`BVHTree`):**
   * Run a scripted 120-frame stress-test animation sweeping extreme asymmetric expressions (e.g., max jaw open + full brow furrow + full eye roll + cheek sneer).
   * At every frame, compute exact mesh-to-mesh minimum distances using `BVHTree.find_nearest()`.
   * **Pass Criterion:** Minimum distance between any two moving plates—or between a moving plate and the endoskeleton—must remain **`≥ 1.5 mm`** across all 120 frames. If a clash occurs, the script outputs the exact colliding part names, frame number, and coordinates so the AI agent can trim the plate perimeter or adjust the linkage offset iteratively.

---

## 6. Embedded Control, Safety & AI Integration Architecture

```text
[Host Computer (PC / Jetson / Pi 5)]
  ├── PolyAI Dialog RSN1 (TTS PCM/Phoneme Stream) ──► Viseme & Formant Extractor (60 Hz) ──┐
  ├── Camera + Lightweight Vision Model ───────────► Face/Gaze Target (X, Y, Z) (30 Hz) ──┼──► USB-Serial / UART
  └── Emotion / Conversational State ──────────────► Expression Blender & Easing Engine ──┘    (921,600 baud)
                                                                                                    │
                                                                                    [Real-Time Motion Controller]
                                                                                     (ESP32-S3 / Dedicated MCU)
                                                                                     ├── 50Hz EMA Trajectory Filter
                                                                                     ├── Hardcoded Min/Max Clamps
                                                                                     ├── Watchdog & E-Stop Monitor
                                                                                     └── PWM (PCA9685) + Serial Bus
```

### Critical Safety & Electronics Rules
* **Power Isolation:** Never power actuators through the microcontroller. Use a dedicated regulated **6.0V 20A PSU** (with `2200µF 16V` decoupling capacitors across servo power rails) isolated from the **5V/3.3V** logic supply, plus a physical **Emergency Stop (E-Stop)** switch cutting actuator V+ power immediately.
* **Safe Startup & Watchdog:** On boot, hold all PWM outputs disabled until serial handshake and calibration config are verified. If host telemetry drops for `>250 ms`, smoothly interpolate all axes back to a neutral safe resting pose.
* **Motion Filtering:** Apply per-axis Exponential Moving Average (EMA) smoothing (`alpha = 0.15–0.35`) and velocity/acceleration clamping on the microcontroller so raw AI viseme or gaze frames never cause violent mechanical snapping.

---

## 7. Phased Development & Validation Roadmap

1. **Phase 1 — Software Rig & Eye/Brow Pod Simulation (Current Priority):**
   * Set up the `Build123d` + `Blender bpy` repo.
   * Model and simulate **Module 01 (Single Eye + Dual Eyelids + 2-Axis Brow Four-Bar Pod)**. Run the 120-frame BVH collision test and render cutaway verification views.
   * Print Module 01 on the Bambu Lab X2D in PETG-CF, assemble with `M2` pins/bearings, and bench-test actuation.
2. **Phase 2 — Jaw & Lower-Skull Demonstrator:**
   * Model and print an adjustable bench-mounted **Jaw + Curved Swing-Arm + Lower Skull Fixture**.
   * Measure actual torque, current draw, thermal rise, backlash, and reaction torque over 1,000 simulated speech cycles before locking the skull frame.
3. **Phase 3 — Full Endoskeleton & Segmented Plate Integration:**
   * Generate the full `163 × 195 × 222 mm` endoskeleton and all ~18 outer plates.
   * Run full-head BVH clash simulation in Blender, print in PETG-CF + Matte PLA/ASA, assemble with heat-set inserts, and finish plates.
4. **Phase 4 — Neck Gimbal, Counterbalance & Base Stand:**
   * Weigh the completed head assembly and measure exact Center of Gravity (CoG).
   * Print and assemble the 3-DOF neck column (`1:1` yaw spur gears + twin M3 pushrod pitch/roll linkage) with rear counterbalance springs.
5. **Phase 5 — PolyAI Dialog RSN1 & Vision Integration:**
   * Connect phoneme/viseme timing from PolyAI output and gaze targets from the vision model into the real-time motion controller with eye-leading-head behavior (`70%` eye / `30%` neck split).

---

## 8. Immediate Handover Prompt for ChatGPT / Coding Agent

*Copy and paste the prompt below alongside this markdown file when starting your CAD & simulation repository:*

> "Review the attached `animatronic_head_blueprint.md` thoroughly. Act as my senior robotics mechanical engineer and computational CAD developer. Do not skip directly to full-head meshes. Start with **Phase 1: Module 01 (Eye, Dual Concentric Eyelids, and Four-Bar Brow Pod)**.
> 
> 1. Write a clean, modular Python script using `build123d` (or `cadquery`) that generates the parametric endoskeleton pod, `30mm` eyeball, concentric `R15.29mm`/`R20mm` eyelid shells, four-bar linkage arms, and micro-servo mounts (`78.3mm` rear rack standard), exporting STL files and a `joints.json` pivot manifest.
> 2. Write a companion headless Blender (`blender --background --python`) script that imports the STLs, rigs the kinematic bones with realistic secondary-motion drivers, attaches chamfered `2.5mm` outer brow/lid armor plates, animates a 120-frame extreme-expression sweep, and runs a `mathutils.bvhtree` collision check printing any inter-part clearance under `1.5mm`."