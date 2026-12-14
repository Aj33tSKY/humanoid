# Head layout mockup + clip 4 (bare mouth close-up) findings
Status: LAYOUT ONLY (envelopes). View: `docs/head_layout_viewer.html`. Check: `PYTHONPATH=. python sim/head_layout_check.py` → `logs/head_layout_report.json`.

## 1. Packing result (70 poses, 180 part pairs): the bench mouth rig does NOT fit the head
| Item | Bench rig (head coords) | Head frame |
|---|---|---|
| Height | z −82 … 160 (242 mm) | 0 … 221.88 |
| Depth | y 46 … 209 | 0 … 194.71 |
| Width (excl. bench base) | ±72 | ±81.6 |
Interference (0 mm) found: rig cheeks/arms vs eye tilt/lid servos and eyeballs (cheeks reach z=160, eye zone is z≈98–138);
upper-lip block vs nose envelope; chin cup 23 mm forward of the plates and 82 mm below chin line.
Meaning: the rig is a valid *mechanism*, but 1.5× too tall. Next iteration must re-package it for the head:
1. Hinge higher/closer to the mouth line; shorten arms and chin bridge (mouth line→chin ≈ 50 mm at this scale, rig has 72).
2. Move the jaw servo behind/below the hinge, not under the chin (or use a bell-crank), cheeks lowered to ≤ z 100.
3. Re-run the linkage search with the new servo position; re-run both checks.
Eye layout, servo positions, nose, brow bar are LAYOUT guesses (human-proportion), not reference measurements.

## 2. Clip 4 (Screen Recording 23.13.12, 94 s, bare mouth close-ups) — what is visible [O], what is not
- Lower mouth is a cluster of hex-boss printed links and cranks sitting on a horizontal box servo; a small **coil spring** between
  link nodes is visible on several opens (extension/compression, ~Ø4 mm, ~12 mm long) [O].
- **Thin flat printed strips** (~1.5×8 mm, textured, curved) run from the lower cluster up/outward to the mouth corner arcs; they bend
  as the mouth opens, i.e. flexure/leaf elements driven by jaw travel rather than their own servo [O]. What they connect to at the far end is NOT resolved from this angle [T].
- A **C-shaped arc plate** at each mouth corner swings with the jaw [O]. Wago-style connectors visible at the right side (wiring) [O].
- Not established: spring rate, strip material (PETG vs TPU), exact anchor points, whether strips are tensioned. Need a rear/top bare-mouth view or a bench experiment.
Design response (proposed, not built): passive secondary lip motion via (a) PETG leaf strips from jaw corner to lip-corner plate,
(b) return springs on lip links so the jaw drives them in one direction. Prototype on coupons: strip thickness 1.0/1.5/2.0 mm × width 6/8 mm, springs 0.3–0.5 N/mm.
