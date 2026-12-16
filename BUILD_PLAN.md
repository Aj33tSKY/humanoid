# Animatronic head: build plan

A 3D-printed, servo-driven expressive head in the style of the Husk / Valentine Mk.2, designed independently from public footage. About 1.2x human scale, 16 servos, 74 printed skeleton parts and 37 face plates.

Updated 15 Dec 2026. Detailed engineering notes, commands and rules live in [`AGENT_REFERENCE.md`](AGENT_REFERENCE.md).

![Assembled head](humanoid-head/headv3/out/print/img/step_13.png)

## Where things stand

| Area | Status |
|---|---|
| Skeleton and mechanisms (CAD) | Done. Interference sweep clean in every pose |
| Face plates (CAD) | Done. 37 plates, 51 screw mounts |
| Print files | Ready: `humanoid-head/headv3/out/print/by_order/` |
| Assembly guide | Ready: [`ASSEMBLY.md`](ASSEMBLY.md), with exploded views |
| Printing | Not started. Fit coupon is first |
| Electronics and firmware | Not started |
| Expression software | Not started |
| Neck and stand | Not designed. The head has a flat base for now |

Nothing has been printed or bench-tested yet. Every fit is nominal until the coupon is checked.

## What the head does

| Motion | Servos | Notes |
|---|---|---|
| Jaw | 2 x DS3225 (25 kg) | Twin drive, bearing hinge, geared for speech speed |
| Eyes pan / tilt | 1 + 1 micro | Both eyes move together |
| Eyelids | 2 micro | One per eye closes both lids; each eye can wink |
| Brows | 3 micro | Left, right, centre |
| Nose | 1 micro | |
| Upper lip / centre lip | 1 + 1 micro | |
| Smile | 2 micro | Left and right |
| Gum / lower cheek | 2 micro | Left and right |

## The plan

| # | Stage | You do | Done when |
|---|---|---|---|
| 1 | **Fit coupon** | Print `0_coupon`, try every pin, insert, bearing and servo in it, report which holes fit | Hole sizes updated and all parts re-exported |
| 2 | **Jaw pilot** | Print the jaw parts and the Base, build steps 1-3 of the assembly guide | Jaw swings freely by hand, then under servo power |
| 3 | **Rest of the skeleton** | Print folders `2_base` to `8_cortex`, build steps 4-12 | Every motion runs by hand with no binding |
| 4 | **Electronics** | Wire the servos to a controller and power supply | Each servo moves to commanded angles within its limits |
| 5 | **Face plates** | Print `9_face_plates`, build step 13 | Full animation runs with no plate touching another |
| 6 | **Expressions** | Calibrate and tune | Blink, gaze, speech and emotion presets play back |
| 7 | **Later** | RGB iris lights, neck and stand, voice and vision | - |

Stages 1-3 and 5 are fully designed. Stages 4 and 6 have an outline in the reference file but no finished design. Stage 7 is ideas only.

## What you need

**Printer:** Bambu Lab X2D, 0.4 mm nozzle. The largest part (cortex shell, 190 x 163 x 217 mm) fits the 256 mm bed.

**Filament:** PLA for everything by default. PETG is the safer choice for the Base, Jaw, jaw cranks and jaw links, which sit next to the two large servos.

**Hardware**

| Item | Qty |
|---|---|
| DS3225 25 kg digital servo, with 25T metal arm | 2 |
| Micro servo, MG90S class, metal gear | 14 |
| M3 socket screws (skeleton) | 48 |
| M3x8 countersunk screws (face plates) | 51 |
| M3 heat-set inserts | about 100 |
| F693ZZ flanged bearing, 3 x 8 x 4 mm | 2 |
| Stick-on felt or silicone pads, 0.5 mm (closed-mouth rests) | 2 |
| 2 mm steel dowel rod | 62 pins, 6-17 mm |
| 3 mm steel dowel rod | 4 pins, plus the nose and brow guide rods |
| Push-on retaining washers | 43 |
| Servo ear screws and horn screws | come with the servos |

Buy a few spares of everything. Exact pin lengths per part are in the assembly guide.

**Tools:** soldering iron for the inserts, 2.5 mm hex key, small cross-head driver, CA glue or epoxy, flush cutters, a servo tester.

**Not chosen yet:** servo controller, power supply, wiring. See stage 4 in the reference file before buying.

## Where to find things

| What | Where |
|---|---|
| Print files, sorted in print order | `humanoid-head/headv3/out/print/by_order/` |
| Step-by-step assembly with pictures | [`ASSEMBLY.md`](ASSEMBLY.md) (top level) |
| Part list and plate sizes | `humanoid-head/headv3/out/print/README.md` |
| Animation to preview every motion | `humanoid-head/headv3/out/gen/head_anim.blend` (open in Blender) |
| CAD source | `humanoid-head/headv3/rig.py` and `hw.py`; Fusion archive `out/print/HeadV4_skeleton.f3d` |
| Engineering reference for agents | `AGENT_REFERENCE.md` |

## Open decisions

- **Locating pegs between modules.** Modules are held by screws only. Pegs would make them self-locate; they need a per-joint design before stage 3.
- **One lid servo for both eyes.** Possible with a cross shaft, saving one servo but losing the wink. Parked.
- **RGB iris light.** Wanted; not designed.
- **Controller and power.** To be chosen at stage 4.

## History

This file replaces the 9 Dec "master build plan v3.0", which described an earlier approach (22 head servos, a different CAD tool, bus servos). That version is in git history. The parts of it that still apply were moved to `AGENT_REFERENCE.md`.

The older planning documents (handover, review, blueprint, the Onshape plan and the empty component list) are in `_archive/`.
