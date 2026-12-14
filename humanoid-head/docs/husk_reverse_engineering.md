# Husk Mk.2 — skeleton reverse-engineering (v2)

**Status:** this is an architecture model, not printable CAD yet. Every pivot node is placed from the creator's drawing. Mechanism topology comes from the drawing plus the bare-skeleton screen recording. Part shapes are simplified: hex bosses, dog-bone links, servo envelopes. Supersedes the v1 bench mouth rig and the head layout mockup, which were not derived from the reference.

- Viewer (animated expression clips): `docs/husk_skeleton_viewer.html`
- Fidelity check (model outlines drawn over the original drawing): `docs/husk_overlay_front.png`, `docs/husk_overlay_side.png`
- Code: `cad/husk/skeleton.py` (nodes, parts, kinematics), `cad/husk/pose.py`, `tools/husk_overlay.py`, `tools/make_husk_viewer.py`
- Raw node detections: `reference/drawing_nodes_px.json`

## 1. Method
1. **Drawing calibration.** `Sketches.png` (HUSK MK.2 PROTOTYPE V.1) is drawn at one scale. Its dimension lines give 221.88 mm = 875 px, 163.21 mm = 640 px and 194.71 mm = 769 px, so the scale is **3.94 px/mm** in the front and side views. Both views share z rows (third-angle projection).
2. **Node detection.** Hough-circle detection found the pivot holes: 36 in the front view and 39 in the side view. They were converted to mm (x from the front view; y measured from the rearmost point; z from the chin underside).
3. **Topology.** Links were traced on the drawing (front, side, A-A, B-B, detail C, two isometric views) and checked against the screen recording (bare skeleton, 94 s).
4. **Verification.** The model is projected back onto the drawing, so outline mismatches are visible directly. Kinematics are checked numerically.

Confidence tags: **V** = dimensioned on the drawing, **D** = digitised from it, **O** = seen in video, **A** = my inference.

## 2. Construction standard (confirmed by the creator)
- Pivots are plain printed holes sized for **M2 screws**; there are no shoulder screws. Drawing detail C: Ø2.1 [V].
- High-wear hinges use **brass tube** bushings whose bore fits the M2 screw. Drawing detail C: Ø3.15 seat, which suits 3 mm OD tube [V]. The creator reports the M2 hex heads strip easily, so use **Torx or hex-socket M2 screws** and a printed spacer stack.
- **Brass rods** about 2 mm are used as pushrods for the brows and forehead [O].
- Structure is built from **hex-boss nodes** (about 10–13 mm across flats) joined by flat dog-bone links, with plates screwed onto the nodes [O]/[D].
- Servos: about **13 micro servos** (MG90S/SG90 envelope; the drawing body is 32–33 mm including tabs [D]) and **1 standard servo** for the jaw (A-A section body 40.6 × 22.8 mm [D]).

## 3. Mechanism inventory
| # | Mechanism | Actuation (from the drawing) | Key nodes (mm, x / y / z) | Conf. |
|---|---|---|---|---|
| 1 | **Eyes** | Ø30 balls (R15) on a gimbal with a rear bearing (front view). Pan: yoked by a U-bar behind both eyes (B-B, 30.27 deep), driven by the centre rack servo. Tilt: second centre rack servo | centres ±37.45 / 149.5 / 128.7 | V/D, yoke A |
| 2 | **Lids**, upper and lower per eye | Shells with inner radius R15.29 and outer R20, pivoting on the eye's horizontal axis. Each is pushed by a link from the **rear servo rack** to a pin 15.4 mm above or below the eye centre | pins y 149.2, z 144.4 / 113.7; rack shafts y 90.5, z 135.2 / 121.5 | D |
| 3 | **Servo rack** | 3 columns × 2 levels of micro servos (eye L, centre, eye R × upper/lower), 78.3 wide × 41.45 tall | x ±39.15, y 73–108, z 100–141.5 | V/D |
| 4 | **Brows** L/R | A top micro servo at each temple drives a **2 mm brass rod** down to the inner brow node. The brow arc (R20 band) pivots at the outer node | horn (±24.4, 193); inner brow (±22, 143); outer pivot (±59.4, 134.5) | D, pivot A |
| 5 | **Forehead/glabella** | A top-centre servo, leaning back, drives the forehead node through a long link. The plate pivots at the glabella hex | servo shaft (0, 120, 187); node (0, 150.8, 177.4); glabella (0, 152, 154.5) | D |
| 6 | **Gable truss** | Λ-shaped forehead frame (A-A, 32.27 / 46.35) tying the rack to the brow area | apex about (131, 168) | D |
| 7 | **Cheeks** | A lever pivots at side hex S8. Its cheek node is tied by a **diagonal link to the upper-lip corner**, so raising the cheek lifts the lip corner (secondary motion). A second diagonal link from the nose to the outer cheek forms the "X" in the front view | pivot (±38, 121, 123); node (±38, 149.5, 100) | D, drive A |
| 8 | **Upper lip** | A carrier hangs from the nose. Its corner plates hinge on it and are driven by the cheek ties | centre (0, 169, 66.8); corners (±16, 162, 63.5) | D, hinge A |
| 9 | **Jaw** | **Direct drive on the standard servo**. The jaw frame (side plates, chin block, under-bar, lower-lip horseshoe ring with 5 hex nodes, chin hex) is bolted to the horn, with an idler on the far side | hinge (y 102, z 67); lower-lip ring z 41–47; chin z 7.7 | D, hinge A |
| 10 | **Mouth corners**, five-bar per side | An **upper micro servo fixed to the skull** (shaft 91.8 / 90.4, crank 15.1) and a **lower micro servo riding on the jaw** (shaft 91.8 / 25.0, crank 19.5) drive two arc links. The upper arc is 49.4; the lower arc is **47.12 [V]** and is a **thin flat strip**. They meet at the corner node. The crank pins are **35.5 apart [V]** | corner (±42, 145.2, 57.2) | V/D, plane x A |
| 11 | **Springs** | Small coil springs between lower-lip nodes and the corner, which keep the strip under tension and damp it | — | O, placement A |
| 12 | Rear servo | A servo at the very back (side and A-A sections), purpose unknown. Possibly neck or tension | y 0–56, z 44–72 | D, purpose ? |

## 4. Where the secondary motion comes from (checked in the kinematics)
- **The jaw drags the corners.** The lower corner servo rides on the jaw. Opening the jaw 24° moves each corner **11.6 mm down and 7.5 mm back** with no extra servo, and the corner follows a curved path because the upper arc constrains it.
- **The corners have 2 DOF on top of that.** Upper and lower servos move each corner about ±5–8 mm, independently per side, which gives smiles, frowns, smirks and puckers.
- **Cheeks drive the lip.** Raising a cheek 14° lifts the upper-lip corner **5.5 mm** through the tie link.
- **Compliance.** The lower arc is a thin printed strip and the corners are sprung. That makes the lips flex and settle after fast moves, which is the "alive" look in the clips. It is not modelled dynamically yet.

## 5. DOF list (16 modelled)
eye_pan, eye_tilt, lid_up_L/R, lid_lo_L/R, brow_L/R, forehead, cheek_L/R, jaw, mc_up_L/R, mc_lo_L/R. The cheek drive is not yet identified.

## 6. Fidelity check results
- **Fit within about 1–3 mm of the drawing:** the rack servos and frame, eye and lid centres, lid pushrod pins, gable hex, jaw servo body, five-bar pins and arcs, upper and lower lip hex rings, chin hex and brow hexes.
- **Approximate:** the brow and forehead servo orientations, and the shapes of the jaw side plates. These are not dimensioned and are partly hidden.
- **Not yet modelled:** organic face plates (about 30), the eye gimbal internals and LED, cable routing, the rear servo's purpose, the cheek drive source, and the nose plates.

## 7. Open questions (need a better view or the creator)
1. Cheek lever drive: a rack servo, or a pushrod from the forehead?
2. Eye tilt mechanism: is the second centre rack servo actually tilt?
3. Are the lids yoked left/right or independent? The drawing suggests independent, since there are 4 lid servos.
4. Jaw idler side, and whether the jaw servo horn carries the full load (the jaw is about 100+ g).
5. Strip material and thickness, and spring rate. Proposed coupons: PETG strip 1.0 / 1.5 / 2.0 × 6 / 8 mm; springs 0.2–0.5 N/mm.

## 8. Next steps
1. Clearance sweep of all 16 DOF and the expression clips with the existing FCL harness.
2. Printable Build123d parts mechanism by mechanism, starting with the **mouth module (jaw + five-bar corners + lips)**: real dog-bones, hex nodes with M2/brass-tube bores, servo pockets.
3. Bench-print the mouth module and tune the strip and springs.
4. Plates last, sculpted, and mounted to the existing node positions.
