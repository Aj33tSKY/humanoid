# HeadV3 assembly guide (print-ready pass 1, 2026-12-12)

Source of truth: `headv3/rig.py` (geometry) + `headv3/hw.py` (hardware sizes). Fusion document: the active **HeadV3** tab.
STLs: `headv3/out/head/*.stl` (current parts only; superseded files are in `_superseded/`). Fit coupon: `headv3/out/print/00_FitCoupon.stl`.
Standard: `BUILD_STANDARD.md`. Audit: `AUDIT.md` (all fixed joints bolted, 0 blocked servo wire exits, 0 parts over the bed).

## 0. Print the fit coupon first (~16 g, 25 min)
One plate with every hole in the build. Check on your X2D + PLA before printing anything big:
| hole | should |
|---|---|
| 1.7 (and 1.6 / 1.8 neighbours) | M2 screw self-taps firmly, no cracking |
| 3.15 (and 3.1 / 3.2) | 3 mm OD brass tube presses in by hand / vice, does not spin |
| 3.4 | M3 screw slides through freely |
| 3.0 (and 3.2) | 3 mm steel rod: press-fit in 3.0, slides freely in 3.2 |
| 4.0 x 5 | M3 heat-set insert (M3 x 5 x 4.0 OD) goes in straight with the iron |
| 4.5 / 6.0 | screwdriver clears the horn centre screw |
| MG90S window (3 mm plate) | servo drops in with ~0.3 per side, ears sit flat, self-tappers grab |
| MG996R window (5 mm plate) | servo drops in; 4 inserts line up with its ear holes (48 x 10 assumed: **measure yours**) |
If a size is off, change the one constant in `hw.py`; every part follows.

## 1. Bill of materials (from the model)
| item | qty | note |
|---|---|---|
| MG996R servo | 2 | jaw rear + front (both on the left, in line) |
| MG90S servo (metal gear) | 16 | eyes 2, lids 4, brows 3, nose 1, lips 2, smile 2, gum 2 |
| M3 heat-set insert, M3 x 5 x 4.0 OD | 40 | buy 50 (4 of them short, 3-4 mm long, for the cortex roof points) |
| M3 SHCS | ~40 | M3x8 (cheeks, cortex), M3x10 (MG996R ears 8, Core->Base 4, EyeFrame->Core 8), M3x12 (Forehead roof 4) |
| M2 screws, pan head | ~75 | pins: 6-16 mm; length = stack + 2 |
| RC ball links, M2 (4.8 mm ball) | 2 links + 4 ball studs | smile drive, one per side: M2 threaded rod with a ball socket at each end; turn the sockets to set the length. Studs thread into the smile servo arm and the SmileUp stand-off |
| M2 nyloc nuts | ~10 | pins that pass through two brass bushings (lid/eye, gum crescent) |
| brass tube 3.0 OD x 2.1 ID | ~400 mm | cut to each part's thickness (72 bushings, 2-13 mm; the two eye bores are 42 mm) |
| steel rod 3 mm | 8 | 61 x2 (nose), 64 x2 (centre brows), 68 x4 (side brows) |
| 2.5 mm zip ties | ~20 | slot pairs on the eye walls and the bridge |
| servo extension leads | as needed | the harness goes out through the 22 mm hole in the neck floor |

## 2. Print list and orientation
Down = face on the bed (e.g. `-y` = the part's back face down). Supports estimated from downward faces steeper than 45 deg.
PLA, 0.4 nozzle, 0.2 layer, 4 walls on all structural parts (Base, Core, EyeFrame, Forehead, Jaw, cranks), 3 walls elsewhere, 25 % gyroid.

| module | part | down | size mm | supports |
|---|---|---|---|---|
| Base (root) | Base | -y | 104x155x72 | tree supports (4766 mm²) |
| Core (spine) | Core | -z | 80x156x123 | tree supports (3342 mm²) |
| Eye modules L/R | EyeFrame_L | -y | 63x106x86 | tree supports (741 mm²) |
| Eye modules L/R | EyeFrame_R | -y | 63x106x86 | tree supports (911 mm²) |
| Eye modules L/R | Eye_L | +y | 40x37x41 | none (0 mm²) |
| Eye modules L/R | Eye_R | +y | 40x37x41 | a few (109 mm²) |
| Eye modules L/R | Yoke_L | +z | 29x34x10 | a few (150 mm²) |
| Eye modules L/R | Yoke_R | +z | 29x34x10 | a few (150 mm²) |
| Eye modules L/R | LidUp_L | +y | 46x30x28 | a few (122 mm²) |
| Eye modules L/R | LidUp_R | -y | 46x30x28 | a few (127 mm²) |
| Eye modules L/R | LidLow_L | -x | 51x27x31 | a few (108 mm²) |
| Eye modules L/R | LidLow_R | +x | 51x27x31 | a few (108 mm²) |
| Eye modules L/R | LidUpRod_L | -x | 2x53x13 | none (0 mm²) |
| Eye modules L/R | LidUpRod_R | -x | 2x53x13 | none (0 mm²) |
| Eye modules L/R | LidLowRod_L | -x | 2x71x8 | none (0 mm²) |
| Eye modules L/R | LidLowRod_R | -x | 2x71x8 | none (0 mm²) |
| Eye modules L/R | LidUpArm_L | -x | 2x18x23 | none (0 mm²) |
| Eye modules L/R | LidUpArm_R | -x | 2x18x23 | none (0 mm²) |
| Eye modules L/R | LidLowArm_L | -x | 2x17x23 | none (0 mm²) |
| Eye modules L/R | LidLowArm_R | -x | 2x17x23 | none (0 mm²) |
| Eye modules L/R | PanArm | -z | 12x36x2 | none (0 mm²) |
| Eye modules L/R | TieBar | -z | 82x7x2 | none (0 mm²) |
| Eye modules L/R | TiltCrank | +z | 81x12x26 | none (29 mm²) |
| Eye modules L/R | TiltRod_L | +z | 3x23x9 | none (0 mm²) |
| Eye modules L/R | TiltRod_R | +z | 3x23x9 | none (0 mm²) |
| Eye modules L/R | Cheek_L | +z | 20x37x38 | a few (83 mm²) |
| Eye modules L/R | Cheek_R | +z | 20x37x38 | a few (118 mm²) |
| Forehead / brows | Forehead | -y | 129x141x70 | tree supports (2733 mm²) |
| Forehead / brows | BrowSlider_L | +x | 25x32x21 | a few (253 mm²) |
| Forehead / brows | BrowSlider_R | -x | 25x32x21 | a few (253 mm²) |
| Forehead / brows | BrowCSlider | +x | 31x44x40 | a few (370 mm²) |
| Forehead / brows | BrowArm_L | +x | 2x26x16 | none (0 mm²) |
| Forehead / brows | BrowArm_R | +x | 2x26x16 | none (0 mm²) |
| Forehead / brows | BrowCArm | -x | 2x26x16 | none (0 mm²) |
| Forehead / brows | BrowLink_L | -x | 2x16x29 | none (0 mm²) |
| Forehead / brows | BrowLink_R | -x | 2x16x29 | none (0 mm²) |
| Forehead / brows | BrowCLink | +x | 2x16x29 | none (0 mm²) |
| Forehead / brows | Eyebrow_L | -x | 56x15x23 | a few (60 mm²) |
| Forehead / brows | Eyebrow_R | +x | 56x15x23 | a few (60 mm²) |
| Forehead / brows | EyebrowArm_L | +z | 18x8x25 | none (24 mm²) |
| Forehead / brows | EyebrowArm_R | +z | 18x8x25 | none (24 mm²) |
| Nose | NoseSlider | -x | 38x34x51 | a few (381 mm²) |
| Nose | NoseArm | -x | 2x27x12 | none (0 mm²) |
| Nose | NoseLink | +x | 2x10x32 | none (0 mm²) |
| Nose | NoseBridge | +x | 13x14x27 | a few (190 mm²) |
| Nose | NoseTip | +y | 10x22x13 | a few (117 mm²) |
| Jaw | Jaw | -y | 101x120x34 | tree supports (815 mm²) |
| Jaw | JawCrankR | +x | 12x16x53 | none (0 mm²) |
| Jaw | JawCrankF | +x | 6x35x16 | none (0 mm²) |
| Jaw | JawIdlerR | -x | 12x16x53 | none (0 mm²) |
| Jaw | JawIdlerF | -x | 6x35x16 | none (0 mm²) |
| Jaw | JawLink_L | -x | 3x7x31 | none (0 mm²) |
| Jaw | JawLink_R | -x | 3x7x31 | none (0 mm²) |
| Lips | LipUpArm | -x | 2x12x20 | none (0 mm²) |
| Lips | LipUpRod | -x | 2x20x28 | none (0 mm²) |
| Lips | LipUpLever | +x | 37x21x17 | a few (188 mm²) |
| Lips | LipCArm | -x | 2x12x19 | none (0 mm²) |
| Lips | LipCRod | -x | 2x22x8 | none (0 mm²) |
| Lips | LipCLever | -x | 35x17x26 | a few (189 mm²) |
| Cheek / smile / gum L+R | SmileUp_L | -x | 43x22x43 | a few (47 mm²) |
| Cheek / smile / gum L+R | SmileUp_R | +x | 43x22x43 | a few (47 mm²) |
| Cheek / smile / gum L+R | SmileLow_L | -x | 30x17x41 | a few (49 mm²) |
| Cheek / smile / gum L+R | SmileLow_R | +x | 30x17x41 | a few (49 mm²) |
| Cheek / smile / gum L+R | SmileLink_L | +x | 22x15x16 | none (27 mm²) |
| Cheek / smile / gum L+R | SmileLink_R | -x | 22x15x16 | none (27 mm²) |
| Cheek / smile / gum L+R | SmileDrive_L | -y | 24x19x16 | none (0 mm²) |
| Cheek / smile / gum L+R | SmileDrive_R | -y | 24x19x16 | none (0 mm²) |
| Cheek / smile / gum L+R | SmileArm_L | +x | 5x27x39 | none (0 mm²) |
| Cheek / smile / gum L+R | SmileArm_R | -x | 5x27x39 | none (0 mm²) |
| Cheek / smile / gum L+R | Gum_L | -z | 18x61x12 | a few (128 mm²) |
| Cheek / smile / gum L+R | Gum_R | -z | 18x61x12 | a few (173 mm²) |
| Cheek / smile / gum L+R | GumUpper_L | -x | 29x41x26 | a few (344 mm²) |
| Cheek / smile / gum L+R | GumUpper_R | +x | 29x41x26 | a few (344 mm²) |
| Cheek / smile / gum L+R | GumArm_L | -x | 2x26x26 | none (0 mm²) |
| Cheek / smile / gum L+R | GumArm_R | -x | 2x26x26 | none (0 mm²) |
| Cortex shell | Cortex | -z | 168x158x181 | tree supports (10015 mm²) |

GuideRods are bought steel rods (not printed).

## 3. Assembly order
Each module is finished and tested by hand before it goes on. Inserts go in first, on the bench, before any servo.

1. **Inserts.**
   - **Base:** 8 for the MG996R ears, 2 for the cortex back legs.
   - **Core:** 4 roof bosses at the top corners, 4 feet, 4 on the back wall.
   - **EyeFrame L/R:** 4 each, on the face that meets the spine wall, plus 3 each in the side bar (2 cheek, 1 cortex).
   - **Forehead roof:** 4 short ones.
2. **Base + jaw module.**
   1. Screw both MG996Rs into the left cradle (4x M3x10 each, from the ear side).
   2. Centre both servos (1500 us), then fit the horns: rear arm hanging straight down, front crank pointing straight forward.
   3. Pin the rear arm to the Jaw's rear eye, and the front crank to the link, then the link to the jaw (M2 into the pilots, brass tubes in the moving eyes).
   4. Pin the idler twins on the right side to the hanger plates.
   5. Hand-cycle the jaw: it must not bind anywhere.
3. **Lower face on the Base.**
   1. Mount the upper-lip servo, the 2 smile servos and the lip-c / gum servos on their brackets.
   2. Fit the arms, rods, levers, smile bars, links and gum crescents.
   3. Zip-tie the leads to the bridge slots.
4. **Core onto the Base:** 4x M3x10 from under the bridge, through the bridge into the spine feet. Use a driver through the holes in the neck floor.
5. **Eye modules (do each side on the bench first).**
   1. Eye + yoke on the tongue.
   2. Lids on the side-bar pins.
   3. Both lid servos into the wall windows; arms + rods.
   4. Hand-cycle blink and pan.
   5. Bolt the module to the spine side wall: 4x M3x10 from **inside** the spine box. Use a hex key through the spine's side window.
   6. Fit the TieBar across both yokes, the PanArm and the TiltCrank/rods.
6. **Nose.**
   1. Press the 2 long nose rods into the Base anchor (CA glue: the seats are short, 3.6 / 2.6 mm).
   2. Slide on the NoseSlider and fit the bridge/tip.
7. **Forehead.**
   1. Press the 6 brow rods into the rail and the top bar. The side 4 have 8 mm seats; glue the centre 2.
   2. Fit the sliders and the brow servos; the nose rod tops go into the rail.
   3. Bolt the roof onto the spine bosses: 4x M3x12 from above.
8. **Cheeks:** 2x M3x8 each into the eye-frame side bar.
9. **Cortex:** bolts to the Forehead roof (4), the spine back wall (4), the neck block back (2) and both cheekbone tabs (2).
10. **Wiring:**
    - Every lead has a 7 mm free bend zone at the servo (audited).
    - Route along the walls to the tie slots, then into the spine box through its side windows, down through the 22 mm neck-floor hole.
11. **Face plates and skin:** last; they hang on the hex face nodes.

## 4. Known compromises (accepted in pass 1)
- Lids 2.0 / 2.3 mm and the gum crescent foot 1.9 mm: low-load moving shells, 5 perimeters at 0.4.
- Nose rods have short press-fit seats at both ends, so they are glued: the nose carriage travels right down to the anchor and there's no room for a boss.
- The Core, Base, Forehead and Cortex need tree supports in their best orientation (table above).
- MG996R ear spacing (48 x 10) and horn hole radii (10 / 14) are datasheet values: measure your servos and horns, then set `hw.py`.
