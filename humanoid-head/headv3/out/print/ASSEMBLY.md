# HeadV4 assembly guide (2026-12-15)

Replaces `out/ASSEMBLY_pass1_backup.md` (Dec 12: M2 screw pivots and brass bushings, two lid servos per eye - all superseded).
Source of truth: `rig.py` + `hw.py`. Fusion document `HeadV4_skeleton`. Counts below are read from `out/fasteners.json` and `out/pins.json`.
Nothing here has been built yet: fits marked *(coupon)* are nominal until the coupon is printed.

## 0. Fit coupon first (`out/print/00_FitCoupon.stl`, 80 x 96 x 5 mm, flat)
| feature | where | what to find |
|---|---|---|
| 1.80 - 2.50 ladder | row 1 | 2 mm dowel: snug push (glue bore, now 2.00) and free-turning (running bore, now 2.25) |
| 2.80 - 3.50 ladder | row 2 | 3 mm guide rod press / slide (3.0 / 3.2) and 3 mm jaw dowel glue / run (3.00 / 3.25) |
| 3.9 - 4.3, 3.4, 4.5, 1.5 / 1.7 / 1.8 | row 3 | M3 heat-set insert, M3 clearance, horn-screw driver, servo screw pilots |
| MG90S window, MG996R window | middle strips | servo drops in, ears sit flat, screws line up (measure your servos) |
| 7.90 - 8.15 ladder, 4.8 thick | far strip | F693ZZ bearing: firm thumb press, flange flat (now 8.00) |
Put the sizes that work into `hw.py` (one constant each) and rebuild before printing anything else.

## 1. How the head goes together
| joint | fixing | located by |
|---|---|---|
| Core on Base | 4 x M3 into inserts | screws only |
| EyeFrame L / R on Core side walls | 4 x M3 each, from inside the spine box | screws only |
| Forehead on Core roof | 4 x M3 | screws only |
| Cheek L / R on EyeFrame | 2 x M3 each | screws only |
| Cortex shell | 4 to Core, 4 to Forehead, 2 to Base, 1 to each EyeFrame | screws only |
| Eye unit (eye + yoke) on EyeFrame | slides onto the frame tongue, 1 pan dowel | tongue |
| Tilt rods, smile drive | printed snap ball joints | snap |
| Face plates (37) on the skeleton | 51 x M3x8 countersunk into short inserts | hex boss in a hex recess (cannot turn), one screw each node |
| Moving joints | 2 mm dowel glued in one part, running in the other, push-on washer where a part could slide off | - |
| Jaw hinge | F693ZZ bearing in each jaw wall, M3x12 axle into an insert in the hanger | bearing |
| Jaw crank / link | 3 mm dowels | - |
Module joints use 3.4 mm clearance holes on M3, so each module can sit up to about 0.2 mm off before the screws are tightened. There are no tabs, tongues or clips between modules yet.

## 2. Hardware
| item | qty |
|---|---|
| MG996R servo | 2 (jaw) |
| Micro servo, MG90S class | 14: pan, tilt, lids 2, brows 3, nose, upper lip, centre lip, smile 2, gum 2 |
| M3 screws, skeleton | 48 (includes the 2 jaw axles, M3x12) |
| M3x8 countersunk, face plates | 51 |
| M3 heat-set inserts | skeleton joints + 2 jaw hangers + 51 short ones for the face nodes |
| Servo ear screws / horn screws | 36 / 16 |
| F693ZZ flanged bearing 3 x 8 x 4 | 2 |
| 2 mm dowel, cut to length | 62 pins, 6 - 17 mm (lengths per part below) |
| 3 mm dowel | 2 x 11 mm (cranks), 2 x 17 mm (jaw lugs) |
| Push-on retaining washers | 43 (4 of them 3 mm size) |
| 3 mm steel guide rods | nose and brow sliders (lengths: measure from the model) |

Pins by the part they are glued in (length mm; `*` = 3 mm dowel; `x2` = same on the right side):
Base 8, 15 | BrowArm x2 8 | BrowCArm 7 | BrowCLink 8 | BrowCSlider 8, 8 | BrowLink x2 8 | BrowSlider x2 10 | EyeFrame x2 9, 9, 9 | Eye x2 9, 9, 7, 7 | Eyebrow x2 9 | GumArm x2 7 | GumUpper x2 9 | Jaw 8, 17*, 17* | JawCrank 11* | JawCrank2 11* | LidLow x2 13 | LidUpArm x2 11, 6 | LidUp x2 7 | LipCArm 14 | LipCLever 8 | LipUpArm 11 | LipUpLever 16 | NoseArm 8 | NoseLink 8 | NoseSlider 10, 10, 10, 10, 17 | NoseTip 17 | SmileArm x2 12 | SmileLow x2 8 | SmileUp x2 8 | TieBar 10, 10, 8

## 3. Order of assembly
Rule for every pivot: glue the dowel in the part with the tight bore, let it cure, then fit the running part and its washer. Centre every servo (1500 us) before fitting its horn.

1. **Inserts**, all of them, before any servo: Base, Core, both EyeFrames, Forehead, both jaw hangers (from the inboard boss face, so the axle pulls the insert into the plastic), and the 51 face nodes.
2. **Jaw module (pilot build).**
   1. Press a bearing into each jaw wall from outside, flange outside.
   2. Mount the centre-lip and both gum servos in the Jaw; fit their arms, the lip lever and rod.
   3. Mount both MG996Rs in the Base. Fit the cranks on the horns, glue the 3 mm crank pins, then the links.
   4. Offer the Jaw up between the hangers and fit the two M3x12 axles through the bearings. Snug only: the seat ring clamps the inner race, the jaw must swing freely.
   5. Glue the 3 mm lug pins through the links into the jaw lugs. Hand-cycle the jaw through its full travel.
3. **Lower face on the Base:** upper-lip servo and lever, both smile servos, smile arms, drives (snap balls), smile bars and links, gum arms and crescents.
4. **Core:** pan, tilt and nose servos; pan arm, tie bar, tilt crank; nose slider on its rods, nose arm and link.
5. **Core onto Base:** 4 screws.
6. **Eye modules, each on the bench first.**
   1. Eye into its yoke (2 tilt dowels from outside), yoke onto the EyeFrame tongue (pan dowel).
   2. Both lids on their side pivots.
   3. One lid servo, shaft inboard, in the pocket behind the eye. Fit the two-pin horn at the open position.
   4. Lower-lid rod goes on first, next to the horn; the upper-lid rod sits outside it, on the pin that carries the printed spacer. Then both rods onto the lid levers.
   5. Sweep the horn 60 degrees by hand: both lids must meet and reopen without touching the eye or the crossbar.
7. **Eye modules onto the Core:** 4 screws each from inside the spine box; connect the tie bar and the tilt rods (snap).
8. **Forehead:** three brow servos, sliders on their rods, arms and links, eyebrow arms; then 4 screws onto the Core roof.
9. **Cheeks** onto the EyeFrames (2 screws each).
10. **Wiring:** leads tied at the slots, out through the neck floor. Power every servo once and run each motion before closing up.
11. **Cortex shell:** 12 screws.
12. **Face plates last,** from the inside layers out. Each plate drops onto its hex bosses; one M3x8 countersunk screw per node.

## 4. Checks already done in the model
- Fusion interference sweep, 10 poses: 0 touches.
- Rules check (pins, washers, connectivity): clean. Every pin joint stays together in all animation states.
- Face plates: 51 screw holes and countersinks cut, driver path clear, 0 static hits, no plate-skeleton clearance below zero in motion.
- Torque margins (stall / need): jaw 11, nose 3.6 (lowest), all others 6.7 or more.
