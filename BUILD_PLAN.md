# Animatronic Humanoid Head — Master Build Plan (v3.0, agent-executable)

**Date:** 9 Dec 2026 · **Supersedes (as the working plan):** `segmented_animatronic_head_blueprint (1).md` (v2.0), `animatronic_humanoid_head_project_handover.md`, `chatgpt_review.md`
**Goal:** An independent, reverse-engineered head matching the *Valentine / Husk Mk.2* (DeepFriedProps) in expressive range and dynamics, engineered so nothing collides, binds, overheats, or becomes unserviceable.
**Audience:** A capable coding/CAD agent (plus the human who prints, buys, measures and films).

---

## 0. How to read this document

Every claim carries a confidence tag. **Never promote a tag without evidence.**

| Tag | Meaning |
|---|---|
| **[V]** | Verified from a supplied file (drawing/photo/video) or a web source listed in Appendix D |
| **[O]** | Observed by me in the supplied media (interpretation, not measurement) |
| **[A]** | Assumption / seed value for the solver — must be validated by sim or bench test |
| **[T]** | Must be settled by a test or a user decision before it is frozen |
| **[B]** | My background engineering knowledge, not verified this session |

Flags: 🔴 = critical (can sink the build if ignored) · 🟠 = major (will cost rework) · 🟡 = watch.

---

## 1. Executive summary and the critical issues

**Recommended approach (one paragraph):** Build a **code-driven parametric model** (Build123d → STEP/STL) around a single `params.yaml` and `rig.yaml`, with a **numerical kinematics + collision harness** that gates every part before it is printed. Physically prototype in this order: **(a) jaw rig and (b) single eye+lid+brow module in parallel** (both small, both de-risking), then upper-face, lower-face, skull/plates, neck, and finally the AI/expression layer on top of a deterministic motion controller. Target **25 actuators (22 head + 3 neck)** to match the reference, delivered in three tiers so something expressive works early. Plates are cosmetic and ride on proven mechanisms, never the other way round.

### 🔴 Critical issues found (read before anything else)

| # | Issue | Evidence | Consequence / required action |
|---|---|---|---|
| **C1** | **Eye spacing contradiction: 63 mm (blueprint) vs 74.91 mm (drawing).** | In Husk drawing section B‑B, the 74.91 dimension runs exactly between the two eye pivot centres [O, high confidence]. Eyeball Ø30 (R15) is also ~1.25× a human eye (24 mm). 63×1.2 ≈ 75. | The reference head is **≈1.2–1.25× human scale** [O]. Blueprint's 63 mm IPD with Ø30 eyes would look wrong and crowd the lids. **Default: adopt 74.91 mm and the reference scale.** User to confirm scale (§17 D1). Make IPD a single parameter. |
| **C2** | **Blueprint's "root cause" of head rocking is unsupported.** | It attributes rocking to a "C‑bracket neck pivot (77.76 mm)". In drawing A‑A, 77.76 is a *horizontal span in the lower jaw/servo region*, not a neck dimension [O]. In the clips the head has **no neck and rests on its chin cup** on the cutting mat [O]. | Most plausible cause (**H1**): jaw opens by driving the chin cup *down into the table*; reaction lifts/rocks the skull. Others: H2 skull‑frame flex, H3 rear‑base pivot. **Do not design the neck around H3.** Confirm with side/rear footage + accelerometer (§7.1, §14). |
| **C3** | **Power plan is internally inconsistent.** | Blueprint: one 6.0 V 20 A PSU for PWM servos *and* STS3215 smart servos. STS3215 comes in a **7.4 V (4–7.4 V)** and a **12 V (6–12.6 V)** variant; stall ≈ 2.5 A / 2.7 A; 16.5 kg·cm @6 V vs 19.5 @7.4 V vs ~30 @12 V [V: Waveshare, DFRobot, RobotShop]. | Need **two actuator rails** (6 V micro‑servos; 7.4 V or 12 V bus servos), per‑branch fusing, and a stop strategy that does not drop the head (C7). §9. |
| **C4** | **Blueprint under-provisions the lower face.** | Blueprint = 18 head + 3 neck channels. Creator disclosed **22 head + 3 neck** after adding jaw/lower-nose/mouth servos [V per handover; creator's own post]. Stills show many small nose / upper‑lip / lip‑corner plates moving independently [O]. | Cannot match "perfected expression" without nose‑sneer, lip‑corner raise/depress and chin/lower‑lip axes. This plan specifies **22+3** (§8). |
| **C5** | **Documents disagree on what to build first.** | Blueprint Phase 1 = eye/brow pod; handover + ChatGPT review = jaw rig first. | Resolved: shared software/sim infrastructure first, then **jaw rig and eye module in parallel** (independent, small prints, separate risks). §13. |
| **C6** | **0.29 mm eyelid-to-eyeball gap is not printable on FDM.** | Drawing: eyeball R15, inner lid R15.29 [V]. Video 1 shows the creator ordering **white matte resin (SLA/“UTR 8360”) parts from an online service** [O] — the reference cosmetics/lids were likely not FDM. | FDM design gap **≥0.6 mm radial** (tested via coupon), or outsource lids/eyeballs to SLA/MJF. Plan both (§12). |
| **C7** | **E‑stop that cuts actuator power will drop the head and slam the jaw.** | Blueprint E‑stop "cuts actuator V+ immediately". Neck load ≈ 0.5–0.8 N·m static (§7.6). | Use **staged stop**: software torque‑off with controlled lower to rest stops *and* a hard contactor cut as last resort; spring counter‑balance + padded rest stops so a power cut is survivable. §9.4. |
| **C8** | **Collision testing as specified would miss real collisions.** | Blueprint: 120 hand-picked frames, BVH nearest distance. | 120 poses ≠ coverage of a 25‑axis space. Replace with **per‑axis swept sweeps + pairwise coupled sweeps + Monte‑Carlo (≥100 k poses) + tolerance‑stack offsets** (§11.3). Software limits = validated envelope only. |
| **C9** | **Fatigue test too short.** | Blueprint: 1,000 jaw cycles. | 1,000 cycles ≈ 4 min of speech (4 Hz). Jaw must pass **≥100,000 cycles (~7 h)** on the rig before freeze; log wear, play, temperature. |
| **C10** | **Servo speed may limit the jaw and blink, not torque.** | Speech jaw at 5 Hz ±8° needs ~235°/s peak; bigger openings need >450°/s (§7.1 calc). Blink needs ~85° in ≤120 ms. STS3215 class ≈ 45–60 rpm no-load [B] ; ES08MA II ≈ 0.10 s/60° @6 V [V]. | Verify real loaded speeds on bench **before** choosing actuators (G2). Be ready for 2:1 lever ratios, lighter lids, or faster servos. |

### 🟠 Major issues (fix in plan, listed so they aren't lost)

| # | Issue | Action |
|---|---|---|
| M1 | Blueprint labels findings "Validated" — they are interpretations of a drawing, not bench-validated. | Treat every drawing dimension as [O] until a CAD feature uses it and sim passes. §3.2 gives my confidence per dimension. |
| M2 | Blueprint calls EMAX ES08MA II "digital". It is a **12 g metal‑gear *analog*** servo, 4.8–6 V, 0.10 s/60°, ~2.0 kg·cm @6 V [V: retailer listings]. Analog servos hunt/buzz at hold and have wide deadband. | Choose digital metal‑gear micro servos for lids/brows after bench jitter test; same footprint (~23×12×24 mm). |
| M3 | "0.96″ round GC9A01" display is questionable; common GC9A01 modules are **1.28″ (~Ø38 mm)** which cannot fit in a Ø30 eyeball [B]. | Default iris = **WS2812/SK6812 ring + printed light-guide/clear dome** (matches the glowing rings in the stills). Displays are a stretch goal. |
| M4 | Full 163×195×222 mm frame "prints as one piece" is true only for the bounding box. | Modules ≤ 120 mm, printed in a service-friendly orientation (§12). Never a monolithic chassis. |
| M5 | `components.md` is **empty**; ChatGPT review never saw the plan or sketches. | This plan produces the component list (§15). Ignore the review's "I haven't seen the drawings" caveats; its process advice (parametric, gates) is retained. |
| M6 | Neck: "two pushrods give pitch+roll" only works with a defined 2‑DOF joint and symmetric rod placement. | Specified in §7.6 (universal joint + differential pushrods). |
| M7 | Servo/jaw acoustic noise will pollute the voice microphone and the head will be audibly "mechanical". | Mic placement away from head, VAD gating, noise-aware motion profiles. §10.6. |
| M8 | PolyAI Dialog RSN1 interface, vision model, host, camera are unknown. | Software layer is interface-based (§10); resolve in §17. |
| M9 | Reference imagery limited to 2 clips + 3 stills; no side/rear/jaw-close footage. | Required filming list §3.4. |
| M10 | Creator's kit/CAD availability and licence are unverified (Patreon is login-gated; I did not access it). | Design independently from public views only; don't copy their STLs/plate geometry if later acquired without checking licence. |
| M11 | Thermal: 20+ servos packed behind closed plates, black PETG, no airflow. | Thermal budget + vents + temperature telemetry (§9.5). |

---

## 2. Source audit — what each file is, and what survives

| File | Nature | Use in this plan |
|---|---|---|
| `animatronic_humanoid_head_project_handover.md` | Careful, honest brief (separates facts/assumptions). | Authoritative on process rules and open questions. Its 18‑servo count is the *original blueprint's M01–M17(+M18)*, not the creator's. |
| `segmented_animatronic_head_blueprint (1).md` | Rich concept + code-driven pipeline; over-confident ("validated"), some errors (C1–C4, C6, C8, M2, M3). | Source of drawing dimensions, tooling pipeline, safety rules. Mechanical claims re-derived here. |
| `chatgpt_review.md` | Process review; **did not see drawings**. | Retained: parametric master + gates + jaw-first + tolerance coupons. Not retained: Fusion‑only workflow (not agent‑runnable). |
| `components.md` | Empty. | Replaced by §15 BOM. |
| `reference_material/` | Husk Mk.2 blueprint render + technical drawing (A. Baird, dated 05/08/2026), 2 stills, 2 portrait clips (72 s and 94 s, 24 fps, no audio), Sketches (the drawing sheet). | §3. |

---

## 3. Reference analysis

### 3.1 What the media shows [O]

**Valentine (white/grey plated head; stills + clip 2):**
- 16–20 matte plates over a black mechanism, 2–3 mm panel gaps, visible black M2 button-head screws; plates look **resin-printed and sanded** (very fine surface, thin edges).
- Cranium dome is a separate shell with the **top open/gapped** above the forehead — mechanism is accessible from above; no skin.
- Eyes: Ø30‑class white eyeballs with **cyan glowing iris ring + concentric rings**, inside curved eyelid hoods with separate upper and lower lids; lids frame the eye closely.
- Lower face: ~5–8 small blocky plates over nose/upper lip/mouth corners that move independently; **chin cup is a large separate piece**; jaw opens with an orange glow visible (LED or servo wiring).
- Head stands **directly on the chin cup/rear base** on a cutting mat; one USB‑type cable leaves from the right side of the head. No neck visible in clip 2.
- In clip 2 the hand lifts, tilts, and rolls the head freely — the structure is rigid and light enough for one hand (≈ low kg [A]).
- Idle behaviour: eyes saccade, lids track, brows/cheeks/nose twitch; asymmetric expressions common.

**Husk (black bare mechanism; clip 1 + still 4):**
- **Steel rods (guides)** carry brow/forehead carriers vertically; printed links with **hex-shaped pivot bosses** (captured M2 nut hex pockets); hobby PWM servos with **orange/brown/yellow lead** wires; WAGO‑type connectors visible at rear.
- Eyes with **clear dome lens + LED + swappable colour** (green, blue/violet, orange variants shown) → eye module is a self-contained swappable assembly.
- Clear resin/acrylic plates (purple, amber) are used as plate variants → modular plate attachment.
- Video 1 narration subtitles: "uploaded it… selected a… (resin) … Matte white", i.e. plates are ordered from a print service [O].

### 3.2 Drawing dimension map (Husk Mk.2 Prototype V.1) with my confidence

| Dim (mm) | Where | My reading | Confidence |
|---|---|---|---|
| 163.21 | Front view, horizontal | Overall width of mechanism (excl. outer plates) | Med‑High [O] |
| 221.88 | Front view, vertical | Overall height of mechanism frame (excl. cranium dome & chin cup) | Med [O] |
| 194.71 | Side view, horizontal | Overall depth: nose-bridge front to rear servo rack | Med‑High [O] |
| 74.91 | B‑B section, between eye centres | **Eye pivot centre spacing** | **High [O]** |
| 78.3 | B‑B, rear | Width of rear servo rack (three micro-servo bodies across) | High [O] |
| 41.45 | A‑A, rear | Vertical height of the stacked rear servos | Med [O] |
| R15.29 / R20 | B‑B | Inner lid shell R15.29 over eyeball (R≈15); outer lid R20 | High [O] |
| Ø2.1 / Ø3.15 / 7.4 | Detail C 1:1 | Pin bores (≈M2 pin, M3 clearance) and a pivot offset in the lid linkage | Med [O] |
| 39.47, 46.35, 31.58, 32.27 | A‑A / side | Brow/forehead link lengths (four‑bar) | Med [O] |
| 22.15 | Front view | Vertical pitch between brow servo/link stages (blueprint calls it "eye-to-brow offset") | **Low — interpretation unverified** |
| 47.12, 35.5 | Side view, lower | Lower (jaw) link span; 35.5 = height of the large jaw servo body (standard/mid-size servo ~20×40×36 class) | Med / Med‑Low [O] |
| 77.76 | A‑A, bottom | Horizontal span through lower jaw servo/bracket region. **Not shown to be a neck pivot.** | Low [O] — contradicts blueprint |
| 30.27 | B‑B, right | Eye module vertical envelope | Low [O] |

**Derived scale insight [O]:** Core frame 163×222×195 + plates (≈ +12 mm/side) + cranium + chin → overall head ≈ **190 W × ~250 D × ~285 H mm**, i.e. ~**1.2–1.25× adult human**. This is consistent with Ø30 eyes and 75 mm eye spacing. It also fits the X2D plate (256×256×260) per part, *not* as one print.

### 3.3 What is NOT known (do not invent)
Jaw hinge location and exact curved-arm geometry; servo models used; how the "extra jaw servos" are arranged; neck design (none visible); lid linkage layout; actual plate count/shape; weight.

### 3.4 Evidence the human should capture (cheap, high value)
1. **Side-on and rear 60 fps clips of the reference** if obtainable (or screen recordings of the creator's posts); jaw close-ups during speech.
2. Our own printed rig filmed at 120/240 fps (phone slow-mo) for timing comparisons.
3. Re-check Patreon (membership/kit status) — unverified by me.
4. Frame extraction is scripted (`tools/extract_frames.sh`, ffmpeg is installed locally); annotate keyframes into `reference/annotations.csv` (state, time, visible DOF, notes).

---

### 3.5 Clip 3 findings (early plated Valentine build, mostly bare mechanism; 24 fps, camera hand-held) [O]

Frames reviewed: front mouth sequence (6 fps crop), side-on lower-face sequence, and the whole-clip contact sheet.

1. **The mouth is a composite, not one swinging jaw.** Front view: an *upper-lip block* (3 small plates over a row of 3 more) and a *lower-lip row* (3 trapezoid plates) meet when closed. On opening, the **upper block lifts and retracts upward (motion-blurred, so fast) while the lower-lip row drops modestly toward the chin cup**, exposing a **dark flat plate (palate/teeth backing)** and orange wiring behind it. → mouth gap = upper-lip lift + lower-lip drop. This matches the creator's "extra jaw servos" note and explains how the mouth opens widely without a huge mandible swing.
2. **The chin cup appears nearly stationary** relative to the table in both front and side frames and acts as a floor contact; the head also rests on a rear base block. → Supports C2/H1 (chin-contact reaction) and means jaw reaction is transmitted via the lower-lip mechanism into a chin that is on the table. **Confidence: medium** (hand-held camera; verify on our rig).
3. **Speed:** the mouth goes closed → fully open between adjacent frames at 6 fps (≤ ~170 ms) and several open/close cycles occur in ~4 s (~0.5–1 s per cycle). The upper block is the blurriest part → it is the fastest-moving element. Measure exactly with frame differencing at 24 fps (`tools/mouth_gap_tracker.py`).
4. **Nose:** a single central nose plate on its own pivot that visibly lifts/rotates up during wide-open and sneer states → treat as **one central nose-lift axis (S0)**, optionally plus L/R sneer later.
5. **Eyes:** large white spherical eyeballs with glowing iris ring (colour changes by state), protruding proud of the face; **upper lid and lower lid are hemispherical caps** (lower lid reads as a grey half-bowl); eyes carried on short black brackets with the servos immediately behind. Plates were sanded/primed grey-white; plate screws are black round-head with a visible dot at the pivot.
6. **Wiring:** many loose orange servo leads draped over the rear and top — this early build has **no harness management**. Our plan's cable bays/strain relief (§7.8, §9) are a genuine improvement, not nice-to-have.
7. **Rear/top structure:** open skeletal black frame behind the face with a large grey box (electronics/PSU) at the rear; head is only ~2× eyeball width per side — compact.

**Plan changes triggered by this clip**
- **Mouth DOF re-split (supersedes §7.1/§8 wording where they imply one mandible does all the opening):** J1 = lower-lip/jaw group drop (smaller travel, e.g. 12–18° equivalent), **U0/U1/U2 = upper-lip lift (centre + L/R corners) as first-class speech actuators** (promote from Tier B to **Tier A**), J2 = chin/lower-lip curl. Opening demand is shared → lower jaw speed/torque requirement (eases C10) and lower reaction torque into the chin (eases C2).
- Add a **mouth-cavity liner/palate plate** (dark, matte) so interior wiring never shows.
- Add **S0 central nose-lift** (Tier C).
- Jaw-rig scope (P3a) becomes a **"mouth rig"**: lower-lip group + upper-lip block + chin cup on a bench frame, so the shared-opening geometry is validated, not just a hinge.

## 4. Requirements and "parity" targets

"As dynamic as the original" must be measurable. Values are **[A]** until the reference footage is analysed; they are design targets, not claims about the reference.

| Capability | Target |
|---|---|
| Head DOF | 22 head + 3 neck = 25 (Tier A=16, B=+4, C=+5) |
| Visible plates | 16–20, 2.0–3.0 mm static gaps, removable individually |
| Blink | close ≤ 130 ms, hold 20–40 ms, open 200–300 ms; both lids, independent L/R for winks |
| Eye saccade | ≥ 300°/s peak (servo-limited); range pan ±30°, tilt −25…+20° (limited by lids) |
| Eyelid | upper ~0–85°, lower ~0–35° [A]; follow eye pitch (0.6× upper, 0.25× lower) |
| Brows | ±8 mm linear / ±15° arc, 4 axes |
| Jaw | 0–28° open (≈50 mm incisor gap), 4–5 Hz ±6° speech band, close ≤ 80 ms, no hard-stop slam |
| Lip/cheek | smile/sneer/snarl, asymmetric, independent L/R |
| Neck | yaw ±70°, pitch ±20°, roll ±15° [A]; ≥ 120°/s yaw |
| Control rate | host→MCU 60 Hz; MCU interpolation 100–200 Hz; bus servos synced write |
| End-to-end latency | phoneme timing → mouth motion onset ≤ 100 ms after audio compensation |
| Life | jaw ≥ 100 k cycles, lids ≥ 250 k blinks, no printed-part cracking |
| Serviceability | any single servo replaceable ≤ 15 min with ≤ 2 plates removed |
| Safety | see §9.4 |

**Parity scorecard (§14.4):** same line of dialogue and same emotion list recorded on both; compare frame-by-frame (jaw open/close timings, blink cadence, eye-lead-head delay, expression holds) in `reference/parity_report.md`.

---

## 5. Key architecture decisions (ADR summary)

| ID | Decision | Rationale | Alternative |
|---|---|---|---|
| ADR‑1 | Scale ≈ 1.2–1.25× human, IPD 74.91 mm, Ø30 eyes as seeds; **scale factor `s` is fit-driven (user confirmed 9 Dec: proportionate, not human-exact)** | Reference dims; room for mechanisms | Life-size 63 mm IPD needs ~Ø24 eyes and denser packing — much harder |
| ADR‑2 | Code‑CAD (Build123d) + STEP/STL, params in YAML | Agent-runnable, reproducible, diffable | Fusion 360 (ChatGPT review): human-only; can still open the STEP |
| ADR‑3 | Rotary servos + four‑bar/slider‑crank pushrods + steel guide rods | Matches reference [O]; compact | Linear actuators: too large (blueprint rule retained) |
| ADR‑4 | Hybrid actuation: micro PWM (or micro smart) for eyes/lids/brows/lower-face; **smart bus servos for jaw + neck** | Telemetry where loads are high; cheapest fit in 78.3 mm rack | All-bus: better telemetry but bigger (XL330 20×34×26 mm vs ~23×12×24 mm micro) |
| ADR‑5 | Actuator abstraction layer: `rig.yaml` maps logical channels → driver (PCA9685 / STS bus / XL330) | Swap actuators after bench test without touching AI code | Hard-coded IDs |
| ADR‑6 | Staged prototypes with hard gates (G0–G8) | Prevents the "STL correct but mechanically unusable" failure | One-shot full head |
| ADR‑7 | Jaw is an **instrumented rig first**; reaction forces measured | C2 unknown | Guess |
| ADR‑8 | Plates are replaceable skins on proven mechanisms; plate count tiered | Printability, tuning | One big shell |
| ADR‑9 | Head final mount = neck on weighted/clamped pedestal; **jaw rig tested on a rigid bench frame, not chin-supported** | Isolate reaction physics | Copy chin-on-table |

---

## 6. Coordinate system, datums and master parameters

**Units mm, degrees. Right-handed.** (Blueprint uses origin at neck pivot; keep that, because neck loads and CoG are measured about it.)

- Origin **O = centre of the neck universal joint** (head/neck interface). X = right (+) of head centreline (X=0 symmetry plane); Y = forward (+, face direction); Z = up.
- Datums: `D_eye` (plane through eye centres, Z = z_eye), `D_jaw` (jaw hinge axis, parallel to X), `D_cam` (camera optical centre), `D_cog` (measured head CoG).
- Left/right modules are **separate components** that share a mirrored definition but independent calibration.

### 6.1 `config/params.yaml` seed values
(Every value has `value`, `unit`, `source`, `confidence`; the agent must refuse to change a [V]/[O] value without citing a reason.)

```yaml
scale_vs_human: {value: 1.2, source: "drawing 74.91 vs 63", conf: O}   # TBD by user (D1)
eye:
  ipd: 74.91                 # [O] B-B
  ball_radius: 15.0          # [O]
  lid_inner_radius_ref: 15.29   # reference; FDM uses +0.6 gap
  lid_inner_radius_fdm: 15.6    # [A] verify with coupon
  lid_outer_radius: 20.0     # [O]
  pan_range: [-30, 30]       # [A]
  tilt_range: [-25, 20]      # [A]
  upper_lid_range: [0, 85]   # [A]
  lower_lid_range: [0, 35]   # [A]
frame:
  width: 163.21  height: 221.88  depth: 194.71     # [O] mechanism envelope, excl. plates
  rear_rack_width: 78.3  rear_rack_height: 41.45    # [O]
jaw:
  open_max_deg: 28           # [A] blueprint
  speech_amp_deg: 6          # [A]
  link_coupler: 47.12        # [O] seed
  crank_radius: 25           # [A] seed
  mass_kg: 0.20  cg_radius: 85  # [A] MUST be measured
clearance:
  plate_gap_static: 2.5      # [A] 2.0-3.0
  plate_min_dynamic: 1.0
  mech_min: 1.5
  cable_min: 3.0
  tol_stack_print: 0.2       # per-interface, RSS-combined
  transmission_angle_min: 40 # four-bar rule, deg
  stop_margin_deg: 2         # soft limit -> hard stop
  singularity_margin_deg: 10
print:
  moving_clearance: 0.4      # [A] per side, to be set by coupon
  press_fit: 0.15
  m2_clear: 2.2   m3_clear: 3.3   # [A] coupon-verified
```

### 6.2 Rules
1. No magic numbers in part code; everything from params or derived.
2. Each part script exports: STEP, STL, `joints.json` entry (axis, origin, limits, link ID), `mass_properties`.
3. Any change to params re-runs the full check suite (`make check`).

---

## 7. Subsystem specifications

### 7.1 Jaw (primary structural subsystem — build/measure first)

**Mechanism (reference [O]):** sickle-shaped swing arm giving a down-and-back chin trajectory, driven by a large servo through a crank + coupler (47.12 mm lower link in drawing); chin cup + lower cheek/side plates ride on the arm.

**Design:**
- Hinge: two **MR105ZZ (5×10×4)** bearings on a Ø5 hardened shaft, supported both sides in boxed PETG‑CF ears; **servo output is never a bearing**.
- Servo drives through crank + adjustable coupler (M3 ball links, left/right threaded); coupler length and attachment slots adjustable on the rig.
- Hard stops: opening and closing, metal-on-rubber/elastomer; closing stop set so the servo never presses jaw against stop continuously. Software soft limit ≥2° inside.
- Counterbalance spring only after measured jaw mass/CoG.
- Lower-face coupling (lip/cheek pull at >12° open) done by **linkage from the jaw arm or a separate actuator**, not blueprint-style "Blender drivers" (those only exist in the render).
- Pinch guard: closing torque limited by servo torque-limit register; gap geometry avoids <8 mm finger-trap at mid-travel where possible.

**Preliminary load calculation [A] (assumptions flagged; replace with measured):**
- m = 0.20 kg, r_cg = 0.085 m → gravity torque ≈ 0.20·9.81·0.085 ≈ **0.17 N·m** (1.7 kg·cm) at the hinge.
- Inertia I ≈ m·r² ≈ 1.45×10⁻³ kg·m². Speech 5 Hz, ±6° (θ₀ = 0.105 rad): ω = 31.4 rad/s → α = θ₀ω² ≈ 103 rad/s² → T_dyn ≈ 0.15 N·m; peak ang. velocity ≈ 3.3 rad/s ≈ **190°/s**.
- Peak at hinge ≈ 0.17 + 0.15 ≈ 0.32 N·m; with ×2 margin and friction ⇒ **design for ≥0.65 N·m available at hinge, continuous-safe**.
- Larger gestures (±14° at 4 Hz) ⇒ ≈ 350°/s ⇒ **speed, not torque, is the limiter** (C10).
- STS3215 (12 V) stall ≈ 30 kg·cm = 2.9 N·m [V]; usable continuous ≈ 30–40 % of stall [B rule-of-thumb] ≈ 1 N·m → torque OK; speed to verify.

**Reaction / rocking investigation (C2):** Jaw reaction torque at the hinge ≈ the jaw torque (≈0.3–0.5 N·m peak). H1 (chin-contact) adds a vertical impulse on the table; H2/H3 are frame/pivot flex. **Rig experiment matrix:** (a) rig bolted rigid, (b) rig resting on chin-cup analogue on a table, (c) rig on neck-like pivot. Measure with a 6‑axis IMU on the skull (1 kHz), phone slow‑mo, and servo current. Outcome decides: stiffen / compliant mount / program intentional head-nod synchronised to jaw (a *controlled* expressive device, not accidental).

**Acceptance (rig):** reaches 28° without binding; closes repeatably (±0.5°) without hitting stop under power; no pivot play growth > 0.15 mm after 100 k cycles; servo case ≤ 60 °C steady-state at speech duty; no dead-centre (transmission angle ≥ 40° throughout, ≥10° from singularity); parts can be disassembled without damage; reaction motion measured and documented.

### 7.2 Eyes (2 modules, independent)

- Eyeball Ø30 (white sclera body, printed or cast; iris insert Ø≈12–14 with light-guide). Rotates about its centre in a **2‑DOF gimbal** (pan about Z, tilt about X) driven by **two pushrods per eye from rear servos** [B: common open-source eye-mech pattern; reference B‑B shows rear servo rack feeding forward]. Independent L/R pan allows convergence.
- Rear eye servos live in the 78.3 × 41.45 mm rack; pushrod length ≈ 100–140 mm → **rod buckling and slop checks** (use Ø2–3 mm steel rod, ball links at both ends, preload to remove backlash).
- Eye wiring: LED ring (≈16 × SK6812/WS2812, ≤25 % brightness cap, ≈0.25 A per eye) with ultra-flex silicone wire, 150° service loop; connectors reachable from rear.
- Eye module = **swappable cartridge** (as in Husk colour swaps [O]): 4 screws, one 6‑pin connector.
- Range limited so the pupil never passes behind the lid hood; mechanical stops at pan ±33°, tilt −28/+23° [A].

### 7.3 Eyelids

- Upper and lower lids per eye are **concentric shells pivoting about the eye centre** (R15.29/R20 ref; FDM +0.6 mm gap; see C6). Pivot on Ø2.1/Ø3.15 pins [O]; for FDM: Ø2 stainless pin in PTFE‑free printed bore with 0.15–0.2 mm clearance, or flanged brass bushes.
- Each lid has its own servo (4) via short four‑bar; **lid inertia minimised** (shell ≤ 1.2 mm wall at interior, ≈ 2 g each) for 130 ms blinks.
- Lids track tilt (software coupling) so lid never contacts eyeball; geometry check across the whole (pan × tilt × lid) cube.
- Lid hoods (plates) attach to lid carriers, not directly to servo horns.

### 7.4 Brows and forehead

- 4 axes: inner L/R, outer L/R. Four-bar linkages from rear rack (39.47/46.35/31.58/32.27 link spans as seeds [O]) driving brow carriers on **2–3 mm hardened steel guide rods** with printed sliders (reference [O]).
- Output travel ±8 mm; guide rods need linear bearings or bronze sleeves — do **not** run PETG on bare steel for 100 k cycles without a wear test.
- Optional Tier D: forehead plate lift L/R (the big plates in stills).

### 7.5 Mid/lower face

Tiering of the extra 9 DOF (cheeks, nose, lip corners, mouth-corner depressors, chin/lower lip):
- **Cheek/zygomatic** (L/R): smile/cheek raise; slider on short rod, rear servo.
- **Nose sneer** (L/R): small plate rotating about an axis alongside the nasal bridge.
- **Upper-lip / lip-corner raise** (L/R) and **mouth-corner depress** (L/R): short four-bars from servos placed low-lateral, **shown in the stills as plate groups**; the “4 additional jaw servos” (creator) is the evidence this region was reworked for reliability.
- **Chin/lower lip** (1): on the jaw arm.
- Plates in this region must tolerate jaw open/close at all expression states (collision harness §11.3).

### 7.6 Neck (Tier B/C schedule: mounting interface now, full design after weighing)

- 3 DOF: **yaw** base turntable (608ZZ ×2 or crossed‑roller; gear/belt reduction 1:1–3:1), **pitch/roll** by a **Hooke/ball universal joint** at origin O + **two push‑rods** left/right of centre (same‑direction = pitch, differential = roll) with M3 aluminium ball links. [B]
- **Head mass estimate [A]:** 22 servos ≈ 0.40 kg, jaw servo 0.07, frame 0.35, plates 0.30, eyes 0.12, wiring/PCBs 0.15 ⇒ **≈1.4 kg; plan for 2.0 kg**. At 40 mm CoG offset ⇒ 0.78 N·m static pitch — close to the usable limit of one STS3215‑12V per axis ⇒ **counterbalance springs (§C7), 2:1 lever or larger actuator (e.g. Dynamixel XM‑class) [B]**. Neck actuator is selected *after* weighing the printed head (Phase 7), not earlier.
- Reaction from jaw goes into the neck: need pitch stiffness; add **neck brake/anti-backdrive** option (worm or detent) if holding current is excessive.
- Harness: hollow column; **yaw ±70° ⇒ ≥100 mm service loop**; cable gland and strain relief at both ends.
- Weighted pedestal (≥5 kg) or table clamp; **decision D2**.

### 7.7 Skull/chassis and plates

- Chassis modules (each ≤ ~120 mm): (1) rear servo rack, (2) eye frame, (3) brow frame, (4) midface frame, (5) jaw/lower frame, (6) neck interface plate, (7) cranium dome (2 pieces), (8) camera bay. All modules bolt to a **load-bearing spine**; no plate carries load.
- Metal reinforcement where bearings/ball joints are loaded (aluminium inserts, steel rods).
- Plates: 16–20, 2.5 mm nominal, inner perimeter 45° chamfer, M2 heat‑set into carrier bosses; 2.5 mm proud of mechanism; adjacent-plate overlap lips so gaps stay visually closed through travel; plates carry ≥1 mm overlap/underlap to avoid visible mechanism at extremes.
- Surface/finish: sanded + primer, matte; resin/SLA service for fine plates (D4).

### 7.8 Camera, audio, cabling bays
- Camera bay at nasion (30×30×20 reserve), wide-FOV; optional second external camera; gaze mapping requires camera-to-eye calibration.
- Speaker/mic in base, away from servo noise; wiring channels: **power (thick), bus/PWM (signal), LED** separated; ferrite/shield where long runs.

---

## 8. Actuator and channel map (22 head + 3 neck)

Candidate = pending bench test (G2). `P` = PWM micro (digital metal-gear, ES08MA‑II‑size), `B` = smart bus.

| ID | Zone | Function | Tier | Candidate | Notes |
|---|---|---|---|---|---|
| E1–E2 | Eyes | L pan, L tilt | A | P (or micro smart) | independent; convergence |
| E3–E4 | Eyes | R pan, R tilt | A | P | |
| L1–L2 | Upper lids | L, R | A | P fast | blink target |
| L3–L4 | Lower lids | L, R | A | P | |
| B1–B2 | Brow inner | L, R | A | P | |
| B3–B4 | Brow outer | L, R | A | P | |
| J1 | Jaw | open/close | A | **B (STS3215‑12V or equivalent)** | speed check (C10) |
| N1–N3 | Neck | yaw, pitch, roll | A | B (sized after weigh-in) | C7 |
| C1–C2 | Cheek | L, R | B | P | |
| U1–U2 | Upper lip / corner raise | L, R | B | P | |
| S1–S2 | Nose sneer | L, R | C | P | |
| D1–D2 | Mouth-corner depress | L, R | C | P | |
| J2 | Chin/lower lip | 1 | C | P/B | on jaw arm |

Tier A = 4+4+4+4+1+3 = **16**; B = +4 (**20**); C = +5 (**25**).

**Actuator rating rules (reiterated):** no choice from stall torque alone; require loaded speed, current, temperature, duty, backlash, jitter, repeatability, noise. Verified datapoints so far:
- Feetech STS3215 (7.4 V ver.): 19.5 kg·cm @7.4 V (16.5 @6 V), stall ≈2.5 A, rated ≈0.65 A; 12 V ver.: ≈30 kg·cm, stall ≈2.7 A; ~45×24.7×35 mm, 55 g, 25‑T spline [V] — beware sub-model/gear-material variants.
- Dynamixel XL330‑M288‑T: 3.7–6 V (5 V rec.), 0.52 N·m stall @5 V (1.47 A), 103 rpm no-load, ~20×34×26 mm, 18 g [V] — strong candidate for neck-adjacent or eye if the 20×34 footprint is accommodated.
- EMAX ES08MA II: analog, 4.8–6 V, 0.12→0.10 s/60°, 1.6→2.0 kg·cm, 12 g [V].

---

## 9. Electronics, power and safety

### 9.1 Topology
```
Mains → PSU-A (6.0 V, ≥20 A) → fused distribution (per ≤4 servos, 3 A blade/resettable) → PWM micro-servos (2×PCA9685)
      → PSU-B (7.4 V or 12 V, ≥10 A) → fused → bus servos (jaw, neck) 
      → PSU-C (5 V, ≥5 A) → logic + LED rings (separate from servo rails; common ground at one star point)
Host (Pi 5 / PC) ⇄ USB ⇄ ESP32-S3 ⇄ I²C → PCA9685 ×2 ; half-duplex UART → bus servos ; GPIO → LED data (level-shifted 74AHCT125)
```
- 2200 µF/16 V decoupling per servo group; LED power limited in firmware.
- PCA9685 is a PWM generator only (no feedback). Bus must be bridged by a proper half-duplex driver; bus servos need unique IDs, set offline.
- Peak current: do not rely on averages. Budget = sum of stall of any group that can move simultaneously (expression onset moves many at once) → rails sized and fused accordingly; log actual peak on the bench (G5).
- Wire gauge from current: ≥18 AWG trunks, 22–24 AWG branches; connectors rated ≥2× branch current; strain relief everywhere.

### 9.2 Controller firmware (ESP32‑S3, PlatformIO)
- Fixed-rate loop (200 Hz): receive targets (60 Hz) → per-axis **rate/accel limits + minimum-jerk or critically-damped spring** → clamp to soft limits → write.
- State machine: `BOOT(torque off)` → `HANDSHAKE` → `CALIBRATED` → `ARMED` → `RUN` ↔ `SAFE_REST` / `FAULT`.
- Watchdog: host silent >250 ms → glide to neutral over 1 s; >2 s → torque off with rest-stop landing (see 9.4).
- Telemetry (bus servos) at ≥20 Hz: position, load, voltage, temperature, error flags. Fault thresholds in `rig.yaml`.

### 9.3 Calibration
Per-axis `{id, driver, direction, offset, min_soft, max_soft, hard_min, hard_max, vmax, amax, neutral, curve}` in `config/rig.yaml`; guided calibration CLI/web UI finds mechanical ends at *reduced torque*, stores offsets; refuses to arm if config hash changes without recalibration.

### 9.4 Safety (staged stop)
1. **Soft stop** (software/estop button read by MCU): all axes glide to rest pose at limited speed, then torque off.
2. **Hard stop** (latching contactor in actuator rails): used only when MCU unresponsive or overcurrent; neck rests on padded stops, jaw on a rubber stop; springs bias the head to a safe rest so power-off ≠ drop.
3. Torque-limit registers set conservatively (jaw closing torque limited for pinch safety); current/thermal trip.
4. Tests only with head clamped; supervised; guard shields during bench runs; no hands in jaw during power. Visible E‑stop within reach.

### 9.5 Thermal
Log servo case temps; target ≤60 °C steady at speech duty; vent slots in plates/cranium; derate speed when temperature >55 °C; consider small quiet 40 mm fan in cranium. LED rings can heat eyeballs → check eyeball temperature.

---

## 10. Software and expression system (the "dynamic" part)

### 10.1 Layers
```
[Dialogue/AI] → intent {emotion, valence/arousal, speech text/audio, attention target}
   → [Expression engine] → logical channels (FACS-style) → [Behaviour layers blended by priority]
   → [Actuator mapping: rig.yaml] → [MCU motion controller] → servos
```
AI layer never knows servo IDs; it speaks in **logical channels** (e.g. `brow_inner_L`, `jaw`, `lid_upper_R`, `gaze_x`).

### 10.2 Expression model (FACS-style mapping)
| AU | Meaning | Channels |
|---|---|---|
| AU1/2 | inner / outer brow raise | B1,B2 / B3,B4 |
| AU4 | brow lower/furrow | B1–B4 (inner down) |
| AU5 / AU7 | lid raise / lid tighten | L1,L2 / L3,L4 |
| AU6 / AU12 | cheek raise / lip-corner pull | C1,C2 / U1,U2 |
| AU9 / AU10 | nose wrinkle / upper-lip raise | S1,S2 / U1,U2 |
| AU15 | lip-corner depress | D1,D2 |
| AU17 / AU25–27 | chin raise / lips part / jaw drop | J2 / J1 |

Emotion presets (joy, sadness, anger, fear, surprise, disgust, contempt, curiosity, thinking, listening) = AU vectors with onset/hold/decay timing; **blend** by weight; asymmetry & small random variation (±3 %, 10–30 ms L/R offset) to avoid mechanical sameness.

### 10.3 Behaviour layers (priority-blended)
1. **Idle life:** blinks (mean ~4 s, 2–10 s random, 10 % double-blink, blink on large gaze shifts), micro‑saccades (±0.5–1° every 0.2–1 s), slow breathing sway (≤0.5° neck, ~0.2 Hz), occasional brow/cheek micro-twitches.
2. **Gaze/attention:** vision target → eyes saccade first (50–100 ms lead) → head follows when gaze offset >15° (≈70 % eyes / 30 % neck), vestibulo-ocular compensation, lids track eye pitch.
3. **Speech:** viseme/phoneme timing → jaw + lip channels; jaw uses **smoothed viseme amplitude with anticipation** (leads audio slightly), lip-corner pull/pucker from viseme class, stress → brow flash/head micro-nod. *Prefer true phoneme timing; fall back to energy-envelope only if RSN1 gives PCM only.*
4. **Emotion layer** (above), 5. **Reflexes** (startle, wake, shut-down).
Each layer outputs desired channel values; arbitration = weighted blend with per-channel priority/masking (e.g. blink overrides lid, speech owns jaw).

### 10.4 Motion shaping
Minimum-jerk interpolation for planned gestures; critically-damped second-order tracker for reactive targets; per-axis vmax/amax measured on the bench; small deliberate **overshoot/settle** on lids and brows to read as "alive"; no clamp-snap at limits.

### 10.5 Timing and sync
Measure servo latency (command → motion onset, typically 20–60 ms [B]); **delay audio playback by the max mouth latency** so mouth leads/matches; lip‑sync offset parameter in config. Log timestamps both sides.

### 10.6 Audio/vision practicalities
- Servo noise → place mic away, gate mic during jaw/neck bursts or use echo‑cancel; reduce noisy motion profiles during listening.
- Vision: lightweight face detector/landmarks (e.g. MediaPipe/YuNet class [B]) at 30 Hz → gaze target; camera-to-head calibration step.
- Pose authoring: Bottango (unverified compatibility) or an in-house timeline tool writing `poses/*.yaml` through the same channel API.

---

## 11. Code-CAD and simulation pipeline

### 11.1 Repo layout (create with `git init`; this folder is **not** a git repo)
```
humanoid-head/
  README.md  Makefile  pyproject.toml
  docs/ (this plan, adr/*.md, reference_analysis/)
  reference/ (frames/, annotations.csv, parity_report.md)
  config/ params.yaml  rig.yaml  actuators/*.yaml (spec + source + date)
  cad/ common/ jaw/ eye/ lids/ brow/ midface/ neck/ skull/ plates/ assemblies/
  sim/ kinematics/ collision/ torque/ montecarlo/
  fw/ (ESP32-S3)   host/ (audio, vision, expression, calibration)   tools/
  tests/            manufacturing/ (stl/, 3mf/, coupons/, print_profiles/)   logs/   bom/
```

### 11.2 Tools
Python ≥3.11, **Build123d** (or CadQuery), numpy/scipy (four-bar & Jacobian solvers), **trimesh + python-fcl** (or OCP booleans) for collision/min-distance, pytest, optional MuJoCo/PyBullet for dynamics, Blender (`bpy`) only for renders/animation previews. Native STEP is the exchange format (humans may open it in Fusion/Onshape).

### 11.3 Verification suite (`make check`) — replaces the blueprint's 120‑frame test
1. **Geometry sanity:** watertight, manifold, wall ≥ 1.2 mm (≥ 0.8 mm plates edges), hole sizes from params.
2. **Kinematics:** each linkage solved over its full range; report transmission angle (≥ 40°), singularity distance (≥10°), mechanical advantage curve, output travel vs target.
3. **Collision/clearance (static + dynamic):**
   a. per-axis sweeps at 0.5–1° steps; b. **pairwise sweeps** for every neighbouring pair of axes (grid); c. **Monte-Carlo ≥100 k random poses** within *software limits* + extremal poses (all combinations of limit corners for neighbour groups); d. repeat with **tolerance offsets** (±0.2 mm RSS per interface, hinge play 0.15 mm).
   Pass: plate–plate ≥ 1.0 mm dynamic (≥ 2.0 mm static rest), mech–mech ≥ 1.5 mm, wire–moving ≥ 3.0 mm; output offending pair/pose/min-distance CSV. Zero interference allowed.
4. **Torque/power:** per-axis torque vs angle from mass properties; compare with actuator derated spec; peak-current estimate.
5. **Reach/limit consistency:** software limits ≤ validated envelope ≤ hard stops < singularities.
6. **Printability:** orientation, overhang report, bridging, bore compensation, part ≤ plate volume (256×256×260 single nozzle; **235.5×256×256 if dual-nozzle used** [V]).
7. **BOM/serviceability:** each fastener has tool-cone clearance (≥10 mm cone), servo removable path exists, cable bend ≥ 5× diameter.

### 11.4 Reproducibility rules
Deterministic builds (seeded), explicit units, STEP+STL+`joints.json`+`mass.json` per part, versioned `params.yaml`, CI-style `make check` artifact stored in `logs/`. Parts are never printed unless the report from the *current* param hash is green.

---

## 12. Manufacturing (Bambu Lab X2D)

- **Printer [V]:** X2D, 256×256×260 mm single-nozzle; 235.5×256×256 mm dual-nozzle; chamber to 65 °C, nozzles to 300 °C; dual nozzle (second nozzle mainly for supports). Verify actual machine, nozzle (hardened 0.4 mm needed for CF), AMS availability.
- **Materials — UPDATED 9 Dec: user has only PLA + PETG, no resin outsourcing (see §17a); PETG structural, PLA plates. The options below are superseded where they mention CF/ASA/SLA.**
- **Materials (original options) [B/A]:** structural → PETG‑CF or ASA (chamber), pins/bushing interfaces tested for wear; gears/high-load tabs → PA‑CF if available; plates → matte PLA/ASA for FDM, or **SLA/MJF service** for fine plates and lids (as the reference apparently did).
- **Process:** 0.16 mm layers, 4 walls, 30–40 % gyroid for chassis; 0.12 mm for plates; orient so layer lines don't run across thin pivot ears, load along filaments; fillet transitions; ribs/boxed sections.
- **Tolerance coupon (first print, 1 h):** holes Ø2.0–2.6 step 0.05; Ø3.0–3.6; pin slides at 0.1–0.3 mm clearance; bearing seats (MR63ZZ 3×6×2.5, MR105ZZ 5×10×4, 608ZZ 8×22×7); heat-set insert pilots for M2/M2.5/M3; sphere/lid gap test 0.3–0.8 mm; overhang & bridge test. Results → `params.yaml`.
- **Hardware:** M2/M2.5/M3 brass heat-set inserts + button/socket screws; Ø2/Ø3 stainless pins; Ø2–3 mm ground steel rods; M2/M3 rods; ball links; PTFE or bronze sleeves; 608ZZ/MR105ZZ/MR63ZZ bearings; springs; nylon‑lock nuts or thread-lock.
- **Do not** screw directly into plastic for frequently serviced joints; **do not** make any part not removable without destroying it.
- Splitting: at mechanical/cosmetic boundaries, not just at build-plate limits; each module has dowel pins + two accessible fasteners.

---

## 13. Phased execution plan with gates (agent work packages)

Legend: **[AG]** agent-executable · **[HU]** human action required.

| Phase | Work | Deliverables | Gate (exit criteria) |
|---|---|---|---|
| **P0 – Setup & evidence** | [AG] `git init`, repo scaffold, env, `params.yaml/rig.yaml` seeds with source/confidence; [AG] extract frames from the 2 clips, annotate; [HU] provide 60 fps side/rear footage, confirm scale, budget, support, voice/vision interfaces, printer/nozzle specifics (§17) | repo, `reference/annotations.csv`, decisions log | **G0:** all D‑decisions answered or defaulted in writing |
| **P1 – Sim harness** | [AG] four-bar/slider solvers, collision engine, torque calculator, Monte‑Carlo runner, BOM generator; unit tests using known analytic cases | `sim/`, `tests/` green | **G1:** harness reproduces hand calcs (jaw torque, a known four-bar) to <2 % |
| **P2 – Actuator bench** | [HU] buy 2–3 candidates for each class; [AG] write bench scripts (sweep, step response, speed, current, temp, jitter, pose-hold, speech‑profile duty); [HU] run, log | `actuators/*.yaml` w/ measured data | **G2:** actuator choice per class justified by *measured* speed/torque/jitter; fixes C10 |
| **P3a – Jaw rig** | [AG] adjustable rig CAD + STL + coupon; sim sweep of pivot/crank/coupler; [HU] print/assemble; instrumented tests (IMU, current, temp, video); 100 k cycles | rig report, measured jaw mass/CoG, reaction data, decision on C2 | **G3:** §7.1 acceptance met; jaw geometry frozen as `jaw_v1` |
| **P3b – Eye module** *(parallel)* | [AG] eye+lids+brow pod CAD (single eye first, then mirrored pair); sim checks; coupon; [HU] print/assemble; bench blink/saccade tests; LED ring | module report, blink timing, wear check | **G4:** blink ≤130 ms, saccade ≥300°/s, no lid-eye contact across (pan×tilt×lid) cube; 250 k blinks planned/started |
| **P4 – Upper & mid face** | brows, forehead, cheeks, nose, lip corners, as independent modules; plate prototypes; integrate onto a **mock chassis** | modules + collision report | **G5:** Monte‑Carlo clean; peak-current log; thermal OK |
| **P5 – Full chassis & plates** | assemble modules on spine; cranium; cable routing; camera bay; full plate set; service-access check | full STEP/STL set, harness drawing, BOM | **G6:** `make check` green; 15‑min servo swap demonstrated |
| **P6 – Neck & stand** | **weigh head, find CoG**; size neck; counterbalance springs; pedestal; staged-stop tests | neck design, load calc, safety tests | **G7:** staged stop & power-cut survivable; no head drop; yaw/pitch/roll speed/range met |
| **P7 – Integration & expression** | firmware, host stack, calibration UI, expression engine, RSN1 + vision hooks; latency sync; parity scorecard | working demo, `parity_report.md` | **G8:** side-by-side parity review; 8 h soak test without fault |

**Rule:** never start a later phase's *printing* before the gate of the prior mechanism it depends on; CAD/sim for later phases may proceed in parallel using `[A]` values, flagged.

**Rough sequencing [A]:** P0–P1 ≈ 1–2 weeks agent time; P2 ≈ 1 week (shipping dependent); P3a/b ≈ 2–4 weeks; P4–P5 ≈ 4–6 weeks; P6–P7 ≈ 3–5 weeks. Dependent on printing queues and part delivery.

---

## 14. Test and instrumentation plan

1. **Per‑actuator:** unloaded sweep → loaded (real link) → temperature rise → jitter at hold (analog vs digital) → backlash (dial gauge/camera).
2. **Rig data capture** (`logs/`): commanded vs measured position, bus current/voltage/temp, IMU (1 kHz), slow‑mo video at 120–240 fps; each run has config hash + part revision.
3. **Staged tests:** unloaded → single joint with real linkage → jaw rig under load → one facial module → multi-axis coordinated → full head clamped → long-duration speech duty → AI integration.
4. **Parity tests:** reference clip vs ours: jaw open/close time (frames @24/60 fps), blink cadence, eye–head lead, expression hold shapes; scored in `parity_report.md`.
5. **Failure logging:** every crack/slip/overheat → ADR or design-rule update.

---

## 15. Draft component list / BOM (replaces empty `components.md`)

Qty are targets; status all **TBD‑test** until G2. Prices intentionally omitted (budget unconfirmed — **do not treat £1,000–2,500 as approved**).

| Item | Qty | Candidate | Notes |
|---|---|---|---|
| Micro servos, metal-gear digital (23×12×24) | 20 (+4 spare) | ES08MA‑II‑class (analog → prefer digital equivalent) | eyes, lids, brows, face |
| Bus servo, jaw | 1 (+1 spare) | Feetech STS3215 (check voltage variant & model code) | speed test |
| Bus servos, neck | 3 | STS3215‑12V or Dynamixel XM/XL class | sized after weigh-in |
| MCU | 1 | ESP32‑S3 DevKit | + half-duplex bus driver |
| PWM driver | 2 | PCA9685 | addresses set |
| PSUs | 3 | 6 V ≥20 A, 7.4/12 V ≥10 A, 5 V ≥5 A | fusing, contactor, E‑stop |
| LED rings | 2 (+2) | 16‑LED WS2812/SK6812, 16–20 mm OD | brightness cap |
| Bearings | ~12 | MR105ZZ, MR63ZZ, 608ZZ ×2 | + spares |
| Rods/pins/links | lots | Ø2–3 mm ground steel, M2/M3 rod, ball links, Ø2/Ø3 pins | |
| Fasteners | kit | M2/2.5/3 brass inserts + screws | |
| Springs | 2–4 | per counterbalance calc | |
| Camera | 1 | wide-FOV compact (e.g. Pi Cam 3 Wide class) | camera bay |
| Host | 1 | Pi 5 / PC | TBD |
| Filament | — | PETG‑CF/ASA + PLA/ASA; resin service for plates (optional) | |
| Calibration kit | — | calipers, dial gauge, kitchen scale (0.1 g), IMU (e.g. MPU‑6050/BNO055) | |
| Safety | — | E‑stop, contactor, fuses, guards | |

---

## 16. Risk register (top items)

| Risk | L | I | Mitigation |
|---|---|---|---|
| Jaw speed insufficient (C10) | M | H | bench test; lever ratio; alternative servo |
| Rocking/reaction unresolved (C2) | M | H | rig matrix; stiffen/compliance/intentional nod |
| Head drop on power loss (C7) | M | H | staged stop, springs, rest stops |
| FDM can't hold lid/eye gap (C6) | H | M | coupon; ≥0.6 mm; SLA outsource |
| Brownout from simultaneous servo onset | M | H | rails, decoupling, current-limited motion onset, logging |
| PETG wear on steel rods/pins | M | M | bushings, wear test |
| Plate collisions at expression extremes | M | M | Monte‑Carlo; overlap lips |
| Thermal soak in plated head | M | M | vents, fan, telemetry derating |
| Scope creep to 25 DOF before basics work | H | M | tier gates |
| IP/licence ambiguity vs creator's kit | L | H | independent design; check licence before using any provided files |
| Missing reference footage limits parity | H | M | §3.4 capture list |

---

## 17a. Resolved by the user (9 Dec 2026) — supersedes conflicting text elsewhere

- **Scale:** proportionate, not human-exact; scale up as needed so every component fits. Implementation: one `scale_s` parameter (≥1.0, seed 1.2) applied to *geometry only*; hardware (servos, bearings, rods, LED rings) never scales. Choose the smallest `s` for which the P1 packing/collision check passes with margin.
- **Budget:** not strict for now (no purchase list approved until gate G2).
- **Printing:** only **PLA + PETG** on the X2D, **no resin outsourcing**. PETG for everything load-bearing (no CF/ASA); PLA for cosmetic plates only, kept away from warm servos (PLA softens ~55–60 °C); lids/eyeballs printed at 0.08–0.12 mm layers with ≥0.6 mm gaps, then sanded/primed; thicker ribs instead of CF stiffness; metal pins/inserts at every loaded joint.
- **Electronics:** ESP32-S3 (or similar) motion controller; **this Mac is the host** (AI interaction, audio playback, vision). Mac owning audio playback makes latency compensation easy (delay audio by the measured mouth latency).
- **Duty:** demo, not all-day. Soak target relaxed from 8 h to 2 h; jaw cycle test stays at 100 k.
- **Footage:** reviewed; sufficient to start. Remaining gaps are closed by measuring our own rig.

## 17. Decisions and information needed from the user (original list; see 17a for answers)

| ID | Question | Default if unanswered |
|---|---|---|
| D1 | Scale: reference ≈1.2–1.25× (IPD 74.91, Ø30 eyes) or life-size (63 mm)? | Reference scale |
| D2 | Final support: weighted pedestal, clamp, or torso? | Weighted pedestal ≥5 kg |
| D3 | Budget (incl. host, PSUs, camera, resin service)? | Not assumed — Tier A bill only |
| D4 | OK to outsource resin plates/lids? Printers/filaments actually on hand (nozzle, AMS)? | FDM first; resin optional |
| D5 | PolyAI Dialog RSN1 interface: PCM only or timestamped phonemes/visemes? Host computer, camera, vision model? | PCM + energy/phoneme fallback; Pi 5 + USB cam |
| D6 | Continuous operation duty (demo vs all-day)? | Demo duty, soak-tested 8 h |
| D7 | Is upper-head nod during speech a desired expression (programmed) or to be eliminated? | Programmed, optional |
| D8 | Tier priorities if budget limits (A→B→C)? | A then B then C |
| D9 | Can the human supply side/rear reference footage and re-check Patreon kit status? | Proceed without |

---

## Appendix A — Hand-calc seeds (replace with `sim/torque` outputs)
- Jaw gravity torque = m·g·r_cg. Dynamic torque = I·α, α = θ₀(2πf)². Peak velocity = θ₀·2πf. Servo torque available at crank = hinge torque × (jaw arm effective radius / crank radius ratio), checked at every angle via the Jacobian.
- Neck static pitch torque = M·g·d_cog; with spring: subtract k·x·r.
- Blink: required angular rate ≈ 85° / 0.12 s ≈ 700°/s at the lid → ≥ 0.085 s/60° servo with lever 1:1; hence fast servo + low-inertia lid.

## Appendix B — Joint manifest schema (`joints.json`)
```json
{"id":"jaw","type":"revolute","parent":"skull","child":"jaw_arm",
 "origin_mm":[0,0,0],"axis":[1,0,0],"limits_deg":[0,28],"soft_deg":[2,26],
 "driver":"J1","coupler_mm":47.12,"crank_mm":25,"notes":"seed values [A]"}
```

## Appendix C — Naming
Parts `<zone>_<name>_<side>_v<rev>`; STL files include param hash; BOM keyed by part ID.

## Appendix D — Sources
- Supplied: `projecthuskmk2.png`, `Sketches.png` (Husk Mk.2 Prototype V.1 drawing, A. Baird, 05/08/2026), two stills, two clips.
- Feetech STS3215: [Waveshare ST3215 docs](https://docs.waveshare.com/ST3215_Servo), [DFRobot](https://www.dfrobot.com/product-2961.html), [Core Electronics](https://core-electronics.com.au/feetech-sts3215-smart-servo.html.plain.md), [servodatabase](https://servodatabase.com/servo/feetech/sts3215), [RobotShop 12 V](https://eu.robotshop.com/products/feetech-12v-30kgcm-magnetic-encoding-servo-sts3215)
- Bambu X2D: [All3DP](https://all3dp.com/4/bambu-lab-x2d/), [3D Printing Industry](https://3dprintingindustry.com/news/bambu-lab-launches-x2d-dual-nozzle-3d-printer-targeting-reduced-post-processing-and-material-waste-251005/), [B&H listing](https://www.bhphotovideo.com/c/product/1966032-REG/bambu_lab_pf004_p_us_x2d_3d_printer.html)
- Dynamixel XL330: [ROBOTIS e‑Manual](https://emanual.robotis.com/docs/en/dxl/x/xl330-m288/), [Generation Robots](https://www.generationrobots.com/en/403817-dynamixel-xl330-m288-t-servo-motor.html)
- EMAX ES08MA II: [GetFPV](https://www.getfpv.com/electronics/servos/emax-es08ma-ii-12g-mini-metal-gear-analog-servo-for-rc-model.html), [Little Bird](https://littlebirdelectronics.com.au/products/emax-es08ma-ii-12g-mini-metal-gear-analog-servo-for-rc-model)
- Not accessed (login/blocked): Instagram posts, Patreon pages — creator statements are as relayed in the handover.
