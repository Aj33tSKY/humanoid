# HeadV4 print pack

Generated 2026-12-15 from rig.py (skeleton, Fusion `HeadV4_skeleton`, filleted except the cortex) and the Blender plate pipeline.
Assumes a 250 mm bed; every part fits. PLA, 0.4 nozzle.

## Order
Files are also sorted into `out/print/by_order/` (0_coupon ... 9_face_plates). Assembly: `ASSEMBLY.md` at the top of the repo.
1. `out/print/00_FitCoupon.stl` - confirm pin, rod, insert, bearing and servo-window fits (regenerate with `blender/coupon_export.py`); put the confirmed numbers in hw.py and rebuild before printing anything else.
2. Jaw module (pilot assembly).
3. Remaining modules from the core outwards: base, core, eye, nose, forehead, cheek, cortex.
4. Face plates last (`out/print/plates/`, regenerate with `blender/print_export.py`).

## Skeleton parts by module (`out/print/skeleton/`)

**jaw** (10 parts, 91 cm3): GumArm_L, GumArm_R, Jaw, JawCrank, JawCrank2, JawLink, JawLink2, LipCArm, LipCLever, LipCRod

**base** (18 parts, 161 cm3): Base, GumUpper_L, GumUpper_R, Gum_L, Gum_R, LipUpArm, LipUpLever, LipUpRod, SmileArm_L, SmileArm_R, SmileDrive_L, SmileDrive_R, SmileLink_L, SmileLink_R, SmileLow_L, SmileLow_R, SmileUp_L, SmileUp_R

**core** (4 parts, 162 cm3): Core, PanArm, TieBar, TiltCrank

**eye** (24 parts, 123 cm3): EyeCap_L, EyeCap_R, EyeFrame_L, EyeFrame_R, Eye_L, Eye_R, EyebrowArm_L, EyebrowArm_R, Eyebrow_L, Eyebrow_R, LidLowRod_L, LidLowRod_R, LidLow_L, LidLow_R, LidUpArm_L, LidUpArm_R, LidUpRod_L, LidUpRod_R, LidUp_L, LidUp_R, TiltRod_L, TiltRod_R, Yoke_L, Yoke_R

**nose** (5 parts, 16 cm3): NoseArm, NoseBridge, NoseLink, NoseSlider, NoseTip

**forehead** (10 parts, 90 cm3): BrowArm_L, BrowArm_R, BrowCArm, BrowCLink, BrowCSlider, BrowLink_L, BrowLink_R, BrowSlider_L, BrowSlider_R, Forehead

**cheek** (2 parts, 6 cm3): Cheek_L, Cheek_R

**cortex** (1 parts, 291 cm3): Cortex

Skeleton total about 940 cm3 solid (about 1165 g of PLA at 100%; far less at the infill below).

### Print settings by part

The jaw servos lift everything above the hinge when the head stands on its jaw, so the upper head is printed light.

| Parts | Walls | Infill |
|---|---|---|
| Jaw, Base, JawCrank, JawLink (carry the jaw loads) | 4 | 30% gyroid |
| Core, EyeFrames, Forehead, Cheeks, Cortex and every small lever | 4 | 15% gyroid |
| Face plates | 3 | 15% gyroid |

Keep 4 walls on skeleton parts: the heat-set inserts and pin holes sit in the walls, not the infill.

## Face plates (`out/print/plates/`)

37 plates, 333 cm3 solid. 4 mm skins (skull shells and temple filler 3 mm). Print visible face up.

| plate | size mm | cm3 | mesh | notes |
|---|---|---|---|---|
| BrowC | 87 x 67 x 17 | 11.37 | remeshed |  |
| Brow_L | 84 x 61 x 18 | 12.07 | remeshed |  |
| Brow_R | 83 x 61 x 18 | 12.07 | remeshed |  |
| Chin | 74 x 52 x 20 | 11.92 | remeshed |  |
| Ear_L | 62 x 31 x 8 | 5.56 | welded |  |
| Ear_R | 62 x 31 x 7 | 5.53 | remeshed |  |
| Eyebrow_L | 83 x 27 x 20 | 6.39 | welded |  |
| Eyebrow_R | 83 x 27 x 20 | 6.39 | remeshed |  |
| JawFront_L | 68 x 54 x 40 | 11.74 | welded |  |
| JawFront_R | 68 x 54 x 40 | 11.74 | welded |  |
| JawSide_L | 67 x 32 x 14 | 4.89 | welded |  |
| JawSide_R | 67 x 32 x 14 | 4.89 | welded |  |
| LipLowC | 20 x 18 x 8 | 1.18 | remeshed |  |
| LipLow_L | 21 x 15 x 9 | 0.86 | remeshed |  |
| LipLow_R | 20 x 15 x 9 | 0.86 | remeshed |  |
| LipUpC | 23 x 23 x 8 | 1.18 | remeshed |  |
| LipUp_L | 34 x 12 x 13 | 1.17 | remeshed |  |
| LipUp_R | 34 x 12 x 13 | 1.16 | remeshed |  |
| NoseBridge | 44 x 33 x 18 | 6.53 | remeshed | thin 0.8 |
| NoseTip | 40 x 21 x 23 | 3.31 | remeshed | thin 0.2 |
| SideCheek_L | 56 x 21 x 22 | 3.49 | welded |  |
| SideCheek_R | 56 x 21 x 22 | 3.49 | welded |  |
| Skull | 169 x 125 x 58 | 70.97 | remeshed |  |
| SkullSide_L | 153 x 57 x 29 | 20.71 | remeshed |  |
| SkullSide_R | 153 x 57 x 29 | 20.72 | remeshed |  |
| SkullTemple_L | 54 x 39 x 9 | 5.86 | remeshed |  |
| SkullTemple_R | 55 x 40 x 9 | 5.88 | remeshed |  |
| SmileLow_L | 73 x 25 x 14 | 5.04 | welded |  |
| SmileLow_R | 73 x 25 x 14 | 5.04 | remeshed |  |
| SmileUp_L | 116 x 30 x 11 | 8.7 | remeshed |  |
| SmileUp_R | 116 x 30 x 11 | 8.71 | welded |  |
| Temple_L | 92 x 49 x 15 | 11.67 | remeshed |  |
| Temple_R | 93 x 49 x 15 | 11.7 | welded |  |
| UnderEye_L | 73 x 29 x 13 | 3.67 | welded |  |
| UnderEye_R | 73 x 29 x 13 | 3.75 | welded |  |
| Zygoma_L | 90 x 48 x 16 | 11.56 | remeshed |  |
| Zygoma_R | 89 x 41 x 16 | 11.55 | remeshed |  |

`remeshed` = the screw-mount booleans left a pinched edge, so the surface was rebuilt as one closed skin at 0.2 mm (0.3 mm for the large shells).

## Hardware

Skeleton screw lengths are an estimate from each joint's grip length plus a 4 mm insert; check against the parts before ordering.

| item | qty |
|---|---|
| M3x8 countersunk (face plates) | 51 |
| M3 heat-set insert, short (face nodes) | 51 |
| M3x12 (skeleton joints, by grip length) | 4 |
| M3x16 (skeleton joints, by grip length) | 28 |
| M3x8 (skeleton joints, by grip length) | 14 |
| M3 heat-set insert (skeleton joints) | 46 |
| servo ear screw | 40 |
| horn screw | 18 |
| DS3225 25 kg servo (jaw), with metal arm | 2 |
| micro servo (MG90S class) | 16 |
| 2 mm dowel pin, 7 mm | 9 |
| 2 mm dowel pin, 8 mm | 21 |
| 2 mm dowel pin, 9 mm | 14 |
| 2 mm dowel pin, 10 mm | 10 |
| 2 mm dowel pin, 11 mm | 3 |
| 2 mm dowel pin, 12 mm | 2 |
| 2 mm dowel pin, 14 mm | 3 |
| 2 mm dowel pin, 15 mm | 1 |
| 2 mm dowel pin, 16 mm | 1 |
| 2 mm dowel pin, 17 mm | 4 |
| 2 mm push-on retaining washer | 45 |

Pin lengths are rounded up to the next mm; cut from 2 mm rod. The 3 mm guide rods are not counted here.

## Update 2026-12-15 (supersedes the counts above where they differ)

- **Eyelids:** one micro servo per eye drives both lids through a two-pin horn (was two per eye). Micro servos: 14 (was 16). Lid rods are 5 mm wide; the lower-lid lever pin has a 4 mm spacer.
- **Jaw hinge:** 2 x F693ZZ flanged ball bearing (3 x 8 x 4 mm), pressed into the jaw walls from outside; axle = M3x12 socket screw into a heat-set insert in each hanger (insert goes in from the inboard boss face).
- **Jaw drive pins:** 3 mm dowels, {11: 2, 17: 2} (length mm: count); bores 3.0 glue / 3.25 run, to be confirmed on the coupon.
- **2 mm dowels now:** {6: 2, 7: 9, 8: 17, 9: 14, 10: 8, 11: 3, 12: 2, 13: 2, 14: 1, 15: 1, 16: 1, 17: 2} (length mm: count), 62 in all; push-on washers 43 (the ones on the 3 mm pins need the 3 mm size).
- **Screws:** 48 skeleton M3 (2 are the jaw axles), 36 servo ear screws, 16 horn screws.
- Skeleton STLs: 74 parts, filleted (cortex plain), Fusion sweep: 0 touches in all 10 poses (pan deck and gum washer reliefs added).
- Assembly guide: `ASSEMBLY.md` at the top of the repo.
- Lid layouts can be re-searched in seconds: `out/mv/venv/bin/python blender/lid_fast.py --plot` (after `blender/lid_cache.py` if the skeleton changed), exact check with `blender/lid_verify.py`.
