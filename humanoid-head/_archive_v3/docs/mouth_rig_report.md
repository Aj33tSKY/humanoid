# Mouth rig — design & simulation report (CAD v0.1)

**Status: designed and verified IN SIMULATION ONLY. Nothing printed, nothing bench-tested.** Every number below inherits the
assumptions listed in §6. Source of truth: `config/mouth_rig.yaml` → `cad/mouth_rig/` → `sim/mouth_rig_check.py`.
Preview: `docs/mouth_rig_side_view.png` (closed / speech / wide open).

## 1. What the rig is
A bench frame that reproduces the **composite mouth opening seen in the reference clips**: a **lower-lip/jaw group** swinging on
a bearing-supported hinge, plus an **upper-lip block** that lifts on its own small servo. Chin cup, plates and palate are
*stand-ins* (envelopes) so the mechanism, loads and clearances can be proven before cosmetic geometry exists.

- Frame: base plate (slotted), two cheeks carrying a Ø5 hinge shaft in vertical slots, crossbar, upper pivot plates.
- Jaw group (moves together): 2 arms (MR105ZZ bearings pressed in outboard seats), lug beam, chin bridge, chin cup, 3 lower plates.
- Upper-lip group: 2 pivot arms, pad, dark **palate** plate, 3 upper plates, driven by a micro servo crank-rocker.
- Drives: STS3215-12V (jaw) via horn–coupler–lug; ES08MA-II-class micro servo (lip) via horn–coupler–lug.

## 2. Linkage design (solved, not guessed)
Found by `sim/linkage_search.py` (grid search over servo position, crank, coupler, lug radius; ranks by transmission angle,
speed ratio, compactness).

| | Jaw | Upper lip |
|---|---|---|
| Servo shaft (Y, Z) | (0, −90) | (57, 63) |
| Crank / coupler / rocker (mm) | 40 / 47.12 / 40 | 14 / 22 / 14 |
| Operating range | 0 → 28° | 0 → 12° (≈ 10 mm front lift) |
| Mechanical stops | −0.4° … +31.6° | −0.4° … +13.6° |
| Min transmission angle | **72°** (rule ≥ 40°) | **82°** |
| Link angle ÷ servo angle | **0.98 – 1.02** (≈ 1:1) | 1.00 |
| Crank sweep for operating range | 27.9° | 12.0° |

Why this matters: a near-1:1 ratio means the jaw moves as fast as the servo horn **and** the servo's torque reaches the jaw
undiluted — which addresses the plan's top risk (C10, speed). The 47.12 mm coupler is the length read off the Husk drawing; the search
independently found it valid. **Coupler length error across the stroke < 1e-5 mm** (rigid-body check).

## 3. Clearance verification
Method (plan §11.3): all joint-limit corners + per-axis sweeps + random poses, **including the mechanical stops**, with
FCL mesh-to-mesh distance on every pair of parts that can move relative to each other. Required distances: 1.5 mm
mechanism-to-mechanism, 1.0 mm plate-to-plate (dynamic), 0.4 mm for intentionally washered pairs. Run again with +0.2 mm
tolerance stack-up added to every requirement.

| Run | Poses | Violations (nominal) | Violations (+0.2 mm stack) |
|---|---|---|---|
| Standard (corners + sweeps + 400 random) | 506 | **0** | **0** |
| Large (20,000 random) | 20,106 | **0** | **0** |

Tightest non-washer gaps: cheek↔jaw arm and cheek↔chin bridge **2.0 mm**; closed plate-to-plate **3.0 mm**.
Washered pairs (horn, coupler, lug) sit at 0.8 mm by design. Parts: all 26 watertight; all fit the X2D plate.

**Design problems the sweeps caught (and what was changed):**
1. *Closed-stop overtravel vs 2.5 mm mouth gap.* A 2° stop beyond closed lifted the chin bridge 3.5 mm into the upper-lip pad.
   → Closed hard stop now 0.4° (jaw) / 0.4° (lip); mouth gap 3.0 mm; open-end margin takes the rest of the window.
2. *Washer gaps (0.5 mm) failed the tolerance-stack rule.* → 0.8 mm gaps; jaw arms/cheeks/shaft moved outward 2 mm.
3. *Chin cup hit the base beyond ~19° opening.* → base lowered 20 mm (hinge height 150 mm above base).
4. *Lip-servo bracket too close to the horn.* → bracket shortened.
(Also fixed: a wrong part name in the washer-pair table, which the tests would have hidden.)

## 4. Mouth opening achieved (vertical gap between plate rows, mm)
| Pose (jaw°, lip°) | Gap |
|---|---|
| 0, 0 (closed) | 3.0 |
| 8, 3 (small speech) | 18.8 |
| 14, 6 (large speech) | 30.8 |
| 28, 0 (jaw only) | 47.6 |
| 28, 12 (wide open) | 56.5 |
| 0, 12 (lip only) | 11.9 |
→ ±6° jaw speech motion gives ≈ 12 mm gap swing; the upper lip adds ≈ 9 mm at full lift and lets the jaw do less.
(The clip-3 mouth looked fully open at roughly this scale; the true reference gap is unknown.)

## 5. Mass and load (ESTIMATED)
- Jaw group ≈ **0.12 kg**, CoG ≈ (y 84, z −49) mm from hinge. Gravity torque max ≈ 0.10 N·m; dynamic (±6° @ 5 Hz) ≈ 0.13 N·m;
  total ≈ **0.23 N·m**, peak velocity ≈ 188 °/s.
- STS3215-12V: usable ≈ 1.0 N·m (35 % of stall, assumption) vs 0.45 N·m needed with 2× margin → **torque OK in the model**.
- The plan's seed (0.20 kg, r 85 mm) is heavier than this rig's jaw. The final head jaw (plates, lower-face servos) will be heavier,
  so the rig has a **ballast provision** (steel washers on the chin cup, BOM) to test 0.12 → 0.30 kg.
- **Speed is still unverified** — needs the servo bench test (G2).

## 6. Assumptions and known simplifications (read before trusting anything)
| # | Item | Risk |
|---|---|---|
| 1 | Servo shaft is on the servo's height axis, 10 mm (STS) / 6 mm (ES08) from the +Y end; body dims from retailer pages / assumed | Pockets and shaft positions WILL need adjusting to the real parts — use the slots. **ES08MA-II envelope (23×12×24) is assumed.** |
| 2 | Densities: PETG ×0.5 effective, PLA plates ×0.9, chin cup 45 g override | Weigh the printed parts; update `MASS_OVERRIDE_KG`. |
| 3 | Single-sided jaw drive (one lug beam on the right arm) | Twist across the chin bridge; rig should measure arm skew. Mirror a second lug if skew > ~0.5 mm. |
| 4 | No fillets/ribs; cheeks are 8 mm slabs 242 mm tall | Possible flex under load — measure. **Cheeks (242 mm) fit the X2D single-nozzle plate (260) but NOT dual-nozzle (235.5).** |
| 5 | Fasteners/pins modelled as holes; shaft/bearings excluded from collision (contact by design) | Check fit with coupons first. |
| 6 | Servo cradle/pillar blocks, not final brackets; base slots not yet matched to fasteners | Detail pass after first assembly. |
| 7 | Plates/cup/palate are envelope stand-ins | Cosmetic geometry comes later (plan P4/P5). |
| 8 | PLA/PETG printed hinge/pivot fits unknown | **Print `manufacturing/coupon/` in both materials first**, then set `print.*` and `hinge.seat_clear`. |
| 9 | Reaction/rocking behaviour (plan C2) is NOT modelled | It is measured on the rig (IMU, chin-on-table vs rigid-bench). |

## 7. Next actions
1. **You:** print the 4 coupons (PLA and PETG). ~1–2 h. Report back the smallest sliding hole per series, bearing-seat offset
   that presses in firmly, insert pilot that holds, and lid-gap that rotates freely.
2. **You:** order servos (jaw STS3215-12V, micro servos, ESP32-S3, PCA9685, PSUs, IMU) — `docs/bench_test_and_shopping_list.md`.
3. **Me:** write bench scripts (sweep, step response, jitter, speech duty, peak current) and a rig test plan including the
   chin-on-table reaction test, then update `config/params.yaml` with coupon results and re-run `make check`.
4. **Then:** print the rig (PETG) and run the acceptance criteria in BUILD_PLAN §7.1.

## 8. Files
`config/mouth_rig.yaml` · `cad/mouth_rig/{design,model,export}.py` · `cad/coupon/tolerance_coupon.py` · `sim/linkage_search.py` ·
`sim/mouth_rig_check.py` · `tests/test_mouth_rig.py` · `manufacturing/mouth_rig/*.{step,stl}` · `manufacturing/coupon/*.{step,stl}` ·
`bom/mouth_rig_bom.csv` · `logs/mouth_rig_report*.json`
