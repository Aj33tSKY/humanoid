# HeadV3 assembly guide (pass 2, 2026-12-13)

Source of truth: `headv3/rig.py` (geometry) and `headv3/hw.py` (hardware sizes). Fusion: cloud doc **HeadV3_polished**.
- STLs: `headv3/out/head/*.stl` (78 printed parts). Fit coupon: `headv3/out/print/00_FitCoupon.stl`.
- Standards: `BUILD_STANDARD.md` (joints, design rules). Print research with sources: `PRINT_RESEARCH.md`.

**Model status.** Every check passes:
- python rules R1–R4 (`drc.py`): pivots, bare pin gaps, hole walls, connectivity;
- Fusion rules R5–R7 (`drc_fusion.py`): hole walls, tool access in assembly order, square bearing seats;
- the 10-state motion sweep, with 0 collisions.

**Nothing is printed until the full assembly is approved.**

## 0. Before any real part: coupons
Printed holes come out undersized: a 2.0 mm PLA hole prints at about 1.74 mm on Bambu machines (see `PRINT_RESEARCH.md` §2). Every bore size in `hw.py` is a design value until the coupon confirms it.

1. **Fit coupon** (`00_FitCoupon.stl`, 80 × 82 × 5 mm, about 27 g). Print it flat, profile A (§2). Each ladder runs small to large from the notched corner.

| row | holes | what to find | sets in `hw.py` |
|---|---|---|---|
| 1 | 1.80 → 2.50, 0.05 steps | Ø2 dowel: the hole where it's a firm push (glue bore), and the hole where it turns freely with no play (running bore) | `PIN_FIX`, `PIN_RUN` |
| 2 | 2.80 → 3.50, 0.05 steps | Ø3 rod: a press fit (seat), and a free slide with no rattle (carriage) | `ROD_PRESS`, `ROD_SLIDE` |
| 3 | 3.9 / 4.0 / 4.1 / 4.2 / 4.3 | M3 heat-set insert goes in straight and holds | `INS_D` |
| 3 | 3.4, 4.5, 1.5 / 1.7 / 1.8 | M3 clearance; horn-screw driver; servo screw pilots | `M3_CLR`, `HORN_DRIVER`, `SERVO_PILOT` |
| windows | MG90S (3 mm plate), MG996R (5 mm plate, 4 inserts) | the servo drops in, its ears sit flat, the holes line up. **Measure your MG996R ear pitch** | `MICRO` / `BIG`, `MG996R_HOLES_V` |

   Change only the constant; every part follows. Then rebuild and re-run the checks.

2. **Function coupons** (not modelled yet; see the open items):
   - a lever pair on a pin;
   - a rod and carriage;
   - 3 ball/socket variants (socket R3.00 / 3.05 / 3.10, slots 0.6 / 0.8 / 1.0);
   - insert bosses;
   - an MG996R ear mount.

   Snap each ball 20 times and swing it through its range. Leave a loaded lever for 48 h to check for creep.

3. **Pilot module: the jaw.** Print it, build it, run it on its servos, and only then print the rest.

## 1. Bill of materials (from the model)
| item | qty | note |
|---|---|---|
| MG996R servo | 2 | jaw: stacked on the centre line, lower horn → left, upper horn → right (identical linkages). **Upper servo's command is mirrored** (it faces the other way); trim both so neither fights the other |
| MG90S servo (metal gear) | 16 | eyes 2, lids 4, brows 3, nose 1, lips 2, smile 2, gum 2 |
| Ø2 mm steel pins | 68 | schedule in §5 (regenerate from out/pins.json after the 1.2× scale). Buy 1 m of Ø2 ground silver-steel rod and cut it to length (~734 mm needed). Or use ISO 2338 / 8734 dowels where a stock length matches. Chamfer the cut ends |
| Ø2 push-on retaining washers (starlock, Ø2 shaft) | 42 | buy 60. Pin ends listed in drc.json 'R8 retaining washer'; those pins are 1.2 mm longer |
| M3×12 thread-forming screws (plastic) | 8 | MG996R ears (2 servos × 4) into 2.5 pilots, no inserts |
| Ø2 plug / dab of epoxy | 2 | eye pan-pin access hole (top pole) after the pin is in |
| CA glue (medium) + 2-part epoxy | 1 each | CA for the glue bores; epoxy for the eye cap and anywhere near a running bore (§3) |
| light grease / PTFE dry lube | 1 | running bores and rod carriages |
| Ø3 mm steel rod (ground) | 8 | 68 × 4 (side brows), 64 × 2 (centre brow), 61.5 × 2 (nose) |
| M3 heat-set insert (M3 × 5 × 4.0 OD) | 65 | buy 80. 42 go in the frame parts (Core 12, Base 10, EyeFrames 14, Forehead 4, Cheeks 2); 23 go in small moving parts, mostly face-plate nodes. Hole size per the coupon |
| M3 SHCS | 44 | M3×8 (cheeks, cortex), M3×10 (MG996R ears 8, Core→Base 4, EyeFrame→Core 8), M3×12 (Forehead roof 4) |
| MG90S self-tappers | 32 | supplied with the servos (2 per servo) |
| 2.5 mm zip ties | ~20 | tie slots on the eye walls and the bridge |
| servo extension leads | as needed | harness exits through the 22 mm hole in the neck floor |

No longer used: M2 pivot screws, brass tube, nyloc nuts, RC ball links. Every pivot is now a Ø2 pin, and the spatial joints are printed snap-fit balls.

## 2. Printing (Bambu X2D, 0.4 nozzle)
The X2D builds 256 × 256 × 260 mm (235.5 wide with both nozzles), so every part fits. Full reasoning and sources are in `PRINT_RESEARCH.md`.

**Profiles.** Bambu Studio can set a profile per object, so one plate can mix them.

| profile | parts | layer | walls | infill | notes |
|---|---|---|---|---|---|
| **A** levers, arms, links, balls, sockets | the thin moving parts | 0.16 (0.12 for balls/sockets) | 4 | 40–60 % gyroid (2.5 mm parts end up nearly solid) | seam painted away from bores |
| **B** frames, sliders, brackets | Base, Core, EyeFrame, Forehead, Jaw, Cortex, sliders, levers with inserts | 0.20 | 4; 5–6 round insert bosses and servo ears (modifier) | 25–30 % gyroid | tree supports where listed |
| **C** cosmetic / shells | eye ring and cap, lids, eyebrows, nose tip and bridge | 0.12–0.16, or variable | 3 | 15–20 % | eye cap dome up |

**Rules.**
- **Bore orientation.** Vertical bores print round, so the orientation below puts as many pivot bores vertical as the part allows (column 4).
- **Horizontal bores** (e.g. Base, Jaw, Gum, the smile links) print slightly oval:
  - shape them as teardrops, or ream them after printing (see the next rule);
  - glue bores: ream with a 2.0 mm drill by hand;
  - running bores: ream with a 2.25 drill or a 2.3 reamer.
- **X-Y hole compensation:** leave Bambu's at 0, and put coupon-measured sizes in `hw.py` instead. Its compensation adds the same offset to every hole, whatever its size.
- **Snap-fit balls:** print the ball necks lying flat; an upright Ø3 neck snaps across its layers. Print the sockets with the slots flat.
  - If a PLA socket cracks on the coupon, use PLA Tough+ or PETG for the TiltRods and SmileDrives.
- **Material near warm servos:** standard PLA softens at about 57 °C, so print the MG996R parts (Base, Jaw, jaw cranks, links) in PETG.
  - Set servo limits so nothing stalls against a stop.
- **Print order:**
  1. coupons;
  2. the jaw module (pilot);
  3. core and eyes;
  4. lower face;
  5. nose and forehead;
  6. cheeks and cortex.

  Group small A-profile parts on shared plates by module.

### Print table (generated: `headv3/print_table.py` from `out/print_orient.json`)
"down" means that face goes on the bed. Supports were estimated from downward faces steeper than 45°.

| module | part | down | pivot bores vertical | size mm | supports | profile | material |
|---|---|---|---|---|---|---|---|
| jaw | GumArm_L | -x | 1/1 | 2x26x26 | none (0 mm²) | A | PLA |
| jaw | GumArm_R | -x | 1/1 | 2x26x26 | none (0 mm²) | A | PLA |
| jaw | Jaw | -y | 0/5 | 101x120x34 | tree (813 mm²) | B | PETG |
| jaw | JawCrankF | -x | 2/2 | 12x35x16 | a few (204 mm²) | A | PETG |
| jaw | JawCrankR | +x | 1/1 | 12x16x53 | none (0 mm²) | A | PETG |
| jaw | JawIdlerF | +x | 3/3 | 12x35x16 | a few (209 mm²) | A | PETG |
| jaw | JawIdlerR | -x | 2/2 | 12x16x53 | none (0 mm²) | A | PETG |
| jaw | JawLink_L | -x | 2/2 | 3x7x31 | none (0 mm²) | A | PETG |
| jaw | JawLink_R | -x | 2/2 | 3x7x31 | none (0 mm²) | A | PETG |
| jaw | LipCArm | +x | 1/1 | 7x12x19 | none (0 mm²) | A | PLA |
| jaw | LipCLever | -x | 2/2 | 35x17x26 | a few (187 mm²) | B | PLA |
| jaw | LipCRod | -x | 2/2 | 2x22x8 | none (0 mm²) | A | PLA |
| base | Base | -y | 0/4 | 104x155x72 | tree (4615 mm²) | B | PETG |
| base | GumUpper_L | -x | 2/2 | 29x41x26 | a few (288 mm²) | B | PLA |
| base | GumUpper_R | +x | 2/2 | 29x41x26 | a few (288 mm²) | B | PLA |
| base | Gum_L | -z | 0/2 | 18x67x12 | a few (131 mm²) | A | PLA |
| base | Gum_R | -z | 0/2 | 18x67x12 | a few (163 mm²) | A | PLA |
| base | LipUpArm | +x | 1/1 | 7x12x20 | none (0 mm²) | A | PLA |
| base | LipUpLever | +x | 3/3 | 37x21x17 | a few (195 mm²) | B | PLA |
| base | LipUpRod | -x | 2/2 | 2x20x28 | none (0 mm²) | A | PLA |
| base | SmileArm_L | +x | 1/1 | 10x27x39 | a few (106 mm²) | A | PLA |
| base | SmileArm_R | -x | 1/1 | 10x27x39 | none (0 mm²) | A | PLA |
| base | SmileDrive_L | +x | 0/0 | 25x21x18 | a few (98 mm²) | A | PLA Tough+/PETG if PLA cracks |
| base | SmileDrive_R | -x | 0/0 | 25x21x18 | none (13 mm²) | A | PLA Tough+/PETG if PLA cracks |
| base | SmileLink_L | +x | 0/2 | 21x15x16 | none (25 mm²) | A | PLA |
| base | SmileLink_R | -x | 0/2 | 21x15x16 | none (25 mm²) | A | PLA |
| base | SmileLow_L | +z | 0/2 | 27x16x40 | none (25 mm²) | B | PLA |
| base | SmileLow_R | +x | 0/2 | 27x16x40 | a few (61 mm²) | B | PLA |
| base | SmileUp_L | -x | 0/2 | 40x25x42 | a few (71 mm²) | B | PLA |
| base | SmileUp_R | -x | 0/2 | 40x25x42 | a few (81 mm²) | B | PLA |
| core | Core | +z | 0/0 | 80x156x123 | tree (2991 mm²) | B | PLA |
| core | PanArm | -z | 1/1 | 12x36x2 | none (0 mm²) | A | PLA |
| core | TieBar | +z | 3/3 | 82x7x6 | none (0 mm²) | A | PLA |
| core | TiltCrank | +z | 0/0 | 90x12x28 | a few (66 mm²) | B | PLA |
| eye | EyeCap_L | -y | 2/2 | 39x15x39 | tree (1168 mm²) | C | PLA |
| eye | EyeCap_R | -y | 2/2 | 39x15x39 | tree (1168 mm²) | C | PLA |
| eye | EyeFrame_L | +z | 1/3 | 63x106x86 | tree (2045 mm²) | B | PLA |
| eye | EyeFrame_R | +z | 1/3 | 63x106x86 | tree (2034 mm²) | B | PLA |
| eye | Eye_L | +y | 2/4 | 40x24x43 | a few (151 mm²) | C | PLA |
| eye | Eye_R | +y | 2/4 | 40x24x43 | a few (111 mm²) | C | PLA |
| eye | EyebrowArm_L | +z | 0/2 | 18x9x25 | a few (34 mm²) | A | PLA |
| eye | EyebrowArm_R | +z | 0/2 | 18x9x25 | a few (34 mm²) | A | PLA |
| eye | LidLowArm_L | -x | 1/1 | 2x17x23 | none (0 mm²) | A | PLA |
| eye | LidLowArm_R | -x | 1/1 | 2x17x23 | none (0 mm²) | A | PLA |
| eye | LidLowRod_L | -x | 2/2 | 2x71x8 | none (0 mm²) | A | PLA |
| eye | LidLowRod_R | -x | 2/2 | 2x71x8 | none (0 mm²) | A | PLA |
| eye | LidLow_L | -x | 3/3 | 51x27x31 | a few (97 mm²) | C | PLA |
| eye | LidLow_R | +x | 3/3 | 51x27x31 | a few (97 mm²) | C | PLA |
| eye | LidUpArm_L | -x | 1/1 | 2x18x23 | none (0 mm²) | A | PLA |
| eye | LidUpArm_R | -x | 1/1 | 2x18x23 | none (0 mm²) | A | PLA |
| eye | LidUpRod_L | -x | 2/2 | 2x53x13 | none (0 mm²) | A | PLA |
| eye | LidUpRod_R | -x | 2/2 | 2x53x13 | none (0 mm²) | A | PLA |
| eye | LidUp_L | +y | 0/3 | 45x30x28 | a few (105 mm²) | C | PLA |
| eye | LidUp_R | -y | 0/3 | 45x30x28 | a few (107 mm²) | C | PLA |
| eye | TiltRod_L | +x | 0/0 | 6x37x21 | a few (35 mm²) | A | PLA Tough+/PETG if PLA cracks |
| eye | TiltRod_R | -x | 0/0 | 6x37x21 | a few (35 mm²) | A | PLA Tough+/PETG if PLA cracks |
| eye | Yoke_L | +z | 2/4 | 23x34x10 | a few (96 mm²) | A | PLA |
| eye | Yoke_R | +z | 2/4 | 23x34x10 | a few (96 mm²) | A | PLA |
| nose | NoseArm | -x | 1/1 | 2x27x12 | none (0 mm²) | A | PLA |
| nose | NoseBridge | -x | 2/2 | 13x15x27 | a few (161 mm²) | C | PLA |
| nose | NoseLink | -x | 2/2 | 2x10x32 | none (0 mm²) | A | PLA |
| nose | NoseSlider | -x | 0/6 | 43x34x52 | tree (430 mm²) | B | PLA |
| nose | NoseTip | +y | 0/2 | 10x22x14 | a few (87 mm²) | C | PLA |
| forehead | BrowArm_L | -x | 1/1 | 2x26x16 | none (0 mm²) | A | PLA |
| forehead | BrowArm_R | -x | 1/1 | 2x26x16 | none (0 mm²) | A | PLA |
| forehead | BrowCArm | -x | 1/1 | 2x26x16 | none (0 mm²) | A | PLA |
| forehead | BrowCLink | -x | 2/2 | 2x16x29 | none (0 mm²) | A | PLA |
| forehead | BrowCSlider | -x | 1/3 | 35x44x40 | a few (226 mm²) | B | PLA |
| forehead | BrowLink_L | -x | 2/2 | 2x12x19 | none (0 mm²) | A | PLA |
| forehead | BrowLink_R | -x | 2/2 | 2x12x19 | none (0 mm²) | A | PLA |
| forehead | BrowSlider_L | +x | 0/2 | 25x32x22 | a few (241 mm²) | B | PLA |
| forehead | BrowSlider_R | -x | 0/2 | 25x32x21 | a few (237 mm²) | B | PLA |
| forehead | Eyebrow_L | +x | 0/2 | 57x16x24 | a few (50 mm²) | C | PLA |
| forehead | Eyebrow_R | -x | 0/2 | 57x16x24 | a few (50 mm²) | C | PLA |
| forehead | Forehead | -y | 0/0 | 129x141x70 | tree (2839 mm²) | B | PLA |
| cheek | Cheek_L | +z | 0/0 | 18x37x38 | a few (75 mm²) | B | PLA |
| cheek | Cheek_R | +z | 0/0 | 18x37x38 | a few (75 mm²) | B | PLA |
| cortex | Cortex | -z | 0/0 | 168x158x181 | tree (10151 mm²) | B | PLA |

## 3. The joint standard (read before gluing anything)
- **Pivots** (BUILD_STANDARD R1):
  - one Ø2 steel pin per axis, **glued in exactly one part** (2.0 bore, "glued in" column of §5); it runs in every other part (2.25 bore);
  - at most 1.0 mm of bare pin between parts;
  - each part seats on a **flat face square to the pin**: spot-faced where a curved or swept surface meets the pin (R7).
- **Gluing:**
  1. Ream the glue bore to 2.0.
  2. Assemble the running parts dry first, with a little grease on the running length.
  3. Then wick medium CA in from the glue side only.
  4. Keep the joint moving while it cures, with a 0.1 mm shim (paper) in the gap.
  - Use epoxy where CA could wick into a running bore.
- **Face nodes** (the hex bosses for the face plates and skin) are mounting points only, never pivots, and keep at least 1.5 mm of wall to any hole.
- **Snap balls:**
  - push the socket on square to its open face;
  - a drop of light grease;
  - swing them only within about 31°.
- **Rods:** pressed into 3.0 seats; carriages run in 3.2 bores.
  - The nose rods have short seats at the bottom anchor: add CA there.

## 4. Assembly order (tool access checked in this order by R6)
Each module is finished and hand-cycled on the bench before it goes on.
- **Order within a module:** inserts → servos (ear screws) → arms on horns (horn screw) → pins and linkages.
- **Order of modules:** jaw → base → core → eyes → nose → forehead → cheeks → cortex.

1. **Inserts first:**
   - Base 10, Core 12, EyeFrame 7 each, Forehead 4;
   - lever, slider and face-node inserts in the small parts as listed in §1.
2. **Jaw module (bench).**
   1. Gum servos (L/R) and the lip-c servo onto the Jaw floor brackets (self-tappers).
   2. Centre every servo (1500 µs) before fitting its horn.
   3. GumArms on their horns. The horn screw is reached **through the hole in the Jaw side wall**, on the servo shaft axis.
   4. Lip-c arm, rod and lever (pins: glued in the arm, lever and Jaw as listed).
3. **Base module (bench).**
   1. Both MG996Rs into the centre cradle, ears onto the bracket plates (4× M3×12 thread-forming each): lower one horn → left, upper one horn → right.
   2. Centre both (1500 µs). JawCrank on the lower horn and JawCrank2 on the upper horn, both pointing **straight forward** (upper one 44.5° turned with its linkage; pick the nearest spline tooth, trim in software).
   3. Hang the Jaw on its two hinge pins (high at the back, in the hangers), then JawLink (lower crank → lug under it) and JawLink2 (upper crank → lug ahead of it).
   4. Hand-cycle the jaw: it must not bind anywhere.
   5. Upper-lip servo, both smile servos, then their arms.
   6. Gum crescents and upper gum arms, the SmileDrive links (snap the sockets on), lip-up rod and lever.
4. **Core onto the Base:** 4× M3×10 from under the bridge, driver through the neck-floor holes.
   - Then the pan and tilt servos, the PanArm, the TieBar and the TiltCrank.
5. **Eye modules: build each side on the bench, in this order.**
   1. Slide the **yoke** into the eye's rear ring from the front.
   2. Push the 2 **tilt pins** in from outside the ring, through the ring's bosses (glued in the ring) into the yoke plates. Nothing else is in the way at this stage.
   3. Slide the ring and yoke back onto the **EyeFrame tongue** (through the rear cone).
   4. Drop the **pan pin** in through the 2.6 mm hole at the ring's top pole, through the yoke and the tongue (glued in the EyeFrame).
   5. Fit both **lid servos** into the wall windows, then the lid **pins** and **lids**: the upper lid inside, the lower lid outside, on one pin per side.
   6. Lid arms and rods.
   7. Press on the **eye cap** with its 2 dowels (epoxy). Do this last, after a hand-cycle, because the cap closes the pan-pin access.
   8. Hand-cycle blink, pan and tilt.
   9. Bolt the module to the spine side wall: 4× M3×10 from **inside** the spine box. Use a hex key through the spine's side window. Do the left module first, then the right.
   10. Snap the **TiltRods** onto the crank balls and the eye-lug balls.
6. **Nose.**
   1. Press the 2 long rods into the Base anchor and add CA.
   2. Slide on the NoseSlider; fit the bridge and tip, the nose servo arm and the link.
7. **Forehead.**
   1. Fit the 3 brow servos *before* their arms. The side servos sit 10 mm below the centre one, so a driver reaches their ear screws.
   2. Press the 6 brow rods (glue the centre 2). Fit the sliders, arms and links.
   3. Fit the eyebrows (inner pin in the centre slider) and the eyebrow arms (flat pads on the slider boss and under the brow knuckle).
   4. Bolt the roof to the spine bosses: 4× M3×12 from above.
8. **Cheeks:** 2× M3×8 each into the EyeFrame side bar.
9. **Cortex:** to the Forehead roof (4), spine back wall (4), neck block (2) and both EyeFrames (1 each).
10. **Wiring:**
    - leave a 7 mm free bend at each servo;
    - route along the walls to the tie slots, into the spine box through its side windows, then down through the 22 mm neck hole.
11. **Face plates and skin last,** on the hex face nodes.

## 5. Pin schedule (generated from the model; L/R joints counted × 2)
"Free end = yes" means the running part sits at an open end of the pin. It needs axial retention (open item 1).

| module | joint (parts on the pin) | glued in | pin length mm | qty | free end |
|---|---|---|---|---|---|
| jaw | GumArm/Gum | GumArm | 4 | 2 | yes |
| jaw | Jaw/JawCrankR | Jaw | 14 | 1 | yes |
| jaw | Jaw/JawIdlerR | Jaw | 14 | 1 | yes |
| jaw | Jaw/JawLink | Jaw | 17 | 2 | yes |
| jaw | Jaw/LipCLever | Jaw | 5 | 1 | yes |
| jaw | JawCrankF/JawLink | JawCrankF | 15 | 2 | yes |
| jaw | LipCArm/LipCRod | LipCArm | 10 | 1 | yes |
| jaw | LipCLever/LipCRod | LipCLever | 5 | 1 | yes |
| base | Base/JawIdlerF | Base | 20 | 1 | yes |
| base | Base/JawIdlerR | Base | 18 | 1 | yes |
| base | Base/LipUpLever | Base | 5 | 1 | yes |
| base | Base/NoseTip | Base | 12 | 1 | yes |
| base | GumUpper/Gum | GumUpper | 6 | 2 | yes |
| base | GumUpper/SmileArm | SmileArm | 9 | 2 | yes |
| base | LipUpArm/LipUpRod | LipUpArm | 10 | 1 | yes |
| base | LipUpLever/LipUpRod | LipUpLever | 10 | 1 | yes |
| base | SmileLink/SmileLow | SmileLow | 5 | 2 | yes |
| base | SmileLink/SmileUp | SmileUp | 5 | 2 | yes |
| core | PanArm/TieBar | TieBar | 5 | 1 | yes |
| core | TieBar/Yoke | TieBar | 8 | 2 | yes |
| eye | Eye/Yoke | Eye | 11 | 4 | yes |
| eye | EyeCap/Eye | Eye/EyeCap | 7 | 4 |  |
| eye | EyeFrame/LidLow/LidUp | EyeFrame | 9 | 4 | yes |
| eye | EyeFrame/Yoke | EyeFrame | 10 | 2 | yes |
| eye | EyebrowArm/Eyebrow | Eyebrow | 7 | 2 | yes |
| eye | LidLowArm/LidLowRod | LidLowArm | 4 | 2 | yes |
| eye | LidLowRod/LidLow | LidLow | 10 | 2 | yes |
| eye | LidUpArm/LidUpRod | LidUpArm | 4 | 2 | yes |
| eye | LidUpRod/LidUp | LidUp | 4 | 2 | yes |
| nose | NoseArm/NoseLink | NoseArm | 4 | 1 | yes |
| nose | NoseBridge/NoseSlider | NoseSlider | 13 | 1 | yes |
| nose | NoseBridge/NoseTip | NoseTip | 13 | 1 | yes |
| nose | NoseLink/NoseSlider | NoseLink | 4 | 1 | yes |
| nose | NoseSlider/SmileLow | NoseSlider | 10 | 2 | yes |
| nose | NoseSlider/SmileUp | NoseSlider | 10 | 2 | yes |
| forehead | BrowArm/BrowLink | BrowArm | 4 | 2 | yes |
| forehead | BrowCArm/BrowCLink | BrowCArm | 4 | 1 | yes |
| forehead | BrowCLink/BrowCSlider | BrowCLink | 4 | 1 | yes |
| forehead | BrowCSlider/Eyebrow | BrowCSlider | 16 | 2 | yes |
| forehead | BrowLink/BrowSlider | BrowLink | 4 | 2 | yes |
| forehead | BrowSlider/EyebrowArm | BrowSlider | 13 | 2 | yes |

Totals by length (Ø2 mm): 4 mm x16, 5 mm x8, 6 mm x2, 7 mm x6, 8 mm x2, 9 mm x6, 10 mm x11, 11 mm x4, 12 mm x1, 13 mm x4, 14 mm x2, 15 mm x2, 16 mm x2, 17 mm x2, 18 mm x1, 20 mm x1 = **70 pins**, 608 mm of rod.

## 6. Open items and known compromises
1. **Axial retention of running parts: decision needed.** On 66 joint ends the running part sits at the open end of the pin. Some are captured by their neighbours (e.g. the yoke inside the eye), but most link and arm joints could walk off the pin. Options are in the status report.
2. **Function coupon** (lever pair, rod and carriage, ball/socket variants, insert bosses) is still to be modelled. The fit coupon is ready.
3. **Head scale:** the model is 1:1 with the reference drawing (222 mm tall). A 1.10–1.25× scale-up was proposed and is undecided.
4. **Horizontal bores** on parts with no better orientation need reaming (print table, column 4).
5. **Accepted compromises:**
   - lid shells are 1.5–2.0 mm thick (low load, 5 perimeters);
   - the nose rods have short glued seats at the bottom anchor;
   - the Core, Base, Forehead, Jaw and Cortex need tree supports;
   - the MG996R ear pitch and horn hole radii are datasheet values: measure yours.
