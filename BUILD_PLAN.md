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

**Hardware (exact quantities; add spares on top)**

| Item | Exact spec | Qty |
|---|---|---|
| Large servo | DS3225, 25 kg, 25T, with its 25T metal clamp arm | 2 |
| Micro servo | MG90S class, metal gear, with its supplied ear screws and horn screw | 14 |
| Flanged bearing | F693ZZ, 3 x 8 x 4 mm | 2 |
| Heat-set insert | M3, for a 4.0 mm hole, 4.0 mm long or shorter (the two jaw-hanger bores are only 4.2 mm deep) | 91 |
| Socket head cap screw M3x6 | DIN 912 | 16 |
| Socket head cap screw M3x8 | DIN 912 | 14 |
| Socket head cap screw M3x10 | DIN 912 | 12 |
| Socket head cap screw M3x12 | DIN 912 | 2 |
| Countersunk screw M3x8 | DIN 7991, hex socket | 51 |
| Washer M3 | DIN 125, 7 mm outside diameter | 8 |
| Brass rod, 2 mm | round, drawn (CuZn39Pb3 / CZ121 or similar), cut to the pin list below | 62 pieces, 550 mm in total: buy 1 m |
| Brass rod, 3 mm | same, for the 8 guide rods | 8 pieces, 627.6 mm in total: buy 1 m |
| Steel dowel pin 3 x 10 mm | hardened, ISO 8734 / DIN 6325, bought to length | 2 |
| Steel dowel pin 3 x 16 mm | hardened, ISO 8734 / DIN 6325, bought to length | 2 |
| Pin collar, 2 mm | printed: `out/print/00_PinCollars.stl`, 5 mm outside diameter, 0.8 mm thick | 39 |
| Pin collar, 3 mm | printed, same file | 2 |
| Stick-on felt or silicone pad | 0.5 mm thick, about 6 x 8 mm (closed-mouth rests) | 2 |

**Where each screw goes**

| Screw | Qty | Where |
|---|---|---|
| M3x6 | 4 | Base to Core (heads in counterbores) |
| M3x6 | 8 | Core to eye frames, 4 per side (heads in counterbores inside the spine box) |
| M3x6 | 4 | jaw crank plates onto the DS3225 metal arms |
| M3x8 | 8 | DS3225 ears into the Base inserts, each with an M3 washer |
| M3x8 | 4 | cheeks to eye frames, 2 per side |
| M3x8 | 2 | Cortex to Forehead roof |
| M3x10 | 4 | Core to Forehead |
| M3x10 | 4 | Cortex to Core back wall |
| M3x10 | 2 | Cortex to Base back |
| M3x10 | 2 | Cortex to eye frames, 1 per side |
| M3x12 | 2 | jaw axles, through the bearings into the hangers |
| M3x8 countersunk | 51 | face plates, one per plate node |

**Where each insert goes:** 30 at the module joints above (every M3x6 / M3x8 / M3x10 except the 4 crank screws), 8 in the Base servo plates for the DS3225 ears, 2 in the jaw hangers, 51 in the plate nodes. The Base also has 10 plain 3.4 mm holes and 4 counterbores that are not used: leave them empty.

**Guide rods (3 mm brass rod, press fit in the frame, sliding fit in the slider)**

| Cut length (mm) | Qty | For |
|---|---|---|
| 81.6 | 4 | outer brow sliders, 2 rods per side |
| 76.8 | 2 | centre brow slider |
| 73.8 | 2 | nose slider |

Cut within +0 / -0.5 mm and deburr both ends. Total 627.6 mm.

**3 mm steel dowel pins (bought to length, not cut)**

| Size | Qty | Glued into |
|---|---|---|
| 3 x 10 mm | 2 | JawCrank x1, JawCrank2 x1 |
| 3 x 16 mm | 2 | Jaw x2 (one per jaw link) |

**2 mm brass pins** (L/R = one on each side, already counted in Qty)

| Cut length (mm) | Qty | Glued into |
|---|---|---|
| 6 | 2 | LidUpArm L/R x2 |
| 6.5 | 5 | LidUp L/R x2, GumArm L/R x2, BrowCArm x1 |
| 7 | 9 | Eye L/R x4, BrowLink L/R x2, BrowCLink x1, NoseArm x1, NoseLink x1 |
| 7.5 | 9 | TieBar x1, SmileUp L/R x2, SmileLow L/R x2, BrowArm L/R x2, BrowCSlider x2 |
| 8 | 7 | Base x1, EyeFrame L/R x4, LipCLever x1, Jaw x1 |
| 8.5 | 6 | Eye L/R x4, GumUpper L/R x2 |
| 9 | 6 | EyeFrame L/R x2, BrowSlider L/R x2, Eyebrow L/R x2 |
| 9.5 | 2 | TieBar x2 |
| 10 | 4 | NoseSlider x4 |
| 10.5 | 2 | LidUpArm L/R x2 |
| 11 | 3 | LipUpArm x1, SmileArm L/R x2 |
| 12 | 2 | LidLow L/R x2 |
| 13.5 | 1 | LipCArm x1 |
| 15 | 1 | Base x1 |
| 15.5 | 1 | LipUpLever x1 |
| 16.5 | 2 | NoseSlider x1, NoseTip x1 |

Cut pins within +/- 0.3 mm and deburr. Each pin is glued into the part named and runs free in the others.

**Pin collars (in place of push-on washers).** A moving part on the free end of a pin is kept on by a printed collar glued to the pin tip with a drop of CA: slide the part on, slide the collar on until it is 0.3 mm clear of the part (a strip of paper as a feeler), then glue collar to pin only. The collar sits inside the space the clearance checks already reserve round every pin end. `00_PinCollars.stl` holds three blocks of 45 for 2 mm pins with bores 2.0 / 2.1 / 2.2 mm (left to right) and a back row of 4 + 4 + 4 for 3 mm pins with bores 3.0 / 3.1 / 3.2 mm: use the block that pushes on snugly.
- 2 mm (39): Base x1, TieBar x1, LidUp L/R x2, LidLow L/R x2, LidUpArm L/R x2, LipUpLever x1, LipCArm x1, LipCLever x1, Jaw x1, SmileUp L/R x2, NoseSlider x5, SmileLow L/R x2, GumArm L/R x2, GumUpper L/R x2, SmileArm L/R x2, BrowArm L/R x2, BrowLink L/R x2, BrowSlider L/R x2, BrowCLink x1, BrowCSlider x2, NoseArm x1, NoseLink x1, NoseTip x1.
- 3 mm (2): Jaw x2.
- No collar: the JawCrank and JawCrank2 pins end flush with their links (no room beyond them). Each link is held at its other end by the collared jaw pin.

**Tools:** soldering iron for the inserts, 2.5 mm hex key, small cross-head driver, CA glue or epoxy, flush cutters, a servo tester.

### Electronics (stage 4)

Two mains adapters, one per servo rail, no voltage converters. Three PWM boards share out the servo power. Fuse ratings, stall currents and lead lengths below are estimates, not measured.

| Item | Exact spec | Qty | Use |
|---|---|---|---|
| Controller | ESP32-S3-DevKitC-1, N16R8 (16 MB flash, 8 MB PSRAM) | 2 | One in use, one spare. Powered by its own USB lead from the host |
| PWM board | PCA9685, 16-channel, 12-bit (clone boards are fine), with a 1000 uF capacitor fitted | 4 | Three in use, one spare |
| Micro servo adapter | 5 V, 10 A, regulated (switching), 5.5 x 2.1 mm centre-positive plug | 1 | Boards 1 and 2 |
| Jaw adapter | 6 V, 5 A, regulated (switching), 5.5 x 2.1 mm centre-positive plug | 1 | Board 3 |
| Barrel socket to screw terminal | female, 5.5 x 2.1 mm | 1 | Jaw adapter only |
| Switched power strip | any | 1 | Both adapters plug in here; its switch is the stop switch |
| Lever connector, 5-way | Wago 221 style, takes 18 AWG | 1 | The one ground point |
| Lever connector, 3-way | Wago 221 style, takes 18 AWG | 1 | Splits 5 V positive to boards 1 and 2 |
| Trunk wire | 18 AWG stranded silicone, red and black | 2 m each | Adapters to boards, ground links |
| Branch wire | 22 AWG stranded silicone, red, black and one signal colour | 5 m each | Lead repairs and extensions made by hand |
| Servo extension leads | 3-pin, 2.54 mm, 26 AWG: 15 cm x 8 and 30 cm x 10 | 18 | Lengths not measured in the model; adjust after a dry fit |
| Jumper wires | female-to-female, 2.54 mm, 20 cm | 1 pack of 40 | ESP32 to the boards |
| USB data cable | to suit the controller's socket | 1 | Host to ESP32 |
| Heat-shrink tubing, cable ties | 2 - 6 mm assorted; 2.5 x 100 mm | 1 pack each | Joints and strain relief |
| Optional: resettable fuse | PPTC, through-hole, 5 A hold, 16 V or more | 3 | In the positive wire to each board |
| Optional: capacitor | 2200 uF, 16 V electrolytic | 2 | Only if servos twitch or the controller resets |

**Which servo goes where**

| Board | Address pad | Servos | Power |
|---|---|---|---|
| 1 | none bridged | 7 micro servos | 5 V adapter |
| 2 | A0 bridged | 7 micro servos | 5 V adapter |
| 3 | A1 bridged | 2 jaw servos (DS3225) | 6 V adapter |

**Wiring rules**

- Feed servo power into each board through the V+ and GND header pins, not the screw terminal: on some clone boards the terminal is limited to about 0.5 A.
- 5 V adapter: test it with the plug on, then cut the plug off (a barrel plug is only good for about 5 A) and clamp the wires into the lever connectors. Find positive with a multimeter, not by wire colour.
- 5 V positive goes to the 3-way connector, then one 18 AWG wire to each of boards 1 and 2. The 6 V positive goes from the screw-terminal socket straight to board 3. The two positives never touch.
- Every negative meets at the 5-way connector: 5 V adapter, 6 V adapter, and one 18 AWG wire to the GND of each board. The ESP32 ground reaches it through the boards' logic wires.
- Board logic: VCC from the ESP32's 3.3 V pin, plus GND, SDA and SCL, shared by all three boards.
- Before connecting any servo, measure both adapters: under 6.0 V on the micro rail, under 6.8 V on the jaw rail.
- Check the capacitor on each board is marked 10 V or more; replace a 6.3 V one on board 3 with a 16 V one, stripe to GND.
- If a board feels warm after a few minutes of motion, move some of its servos to the spare board.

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
- **Jaw speed at 6 V.** The jaw servos run at 6 V, not their 6.8 V maximum. If speech looks slow on the bench, give the jaw pair a 6.8 V supply.

## History

This file replaces the 9 Dec "master build plan v3.0", which described an earlier approach (22 head servos, a different CAD tool, bus servos). That version is in git history. The parts of it that still apply were moved to `AGENT_REFERENCE.md`.

The older planning documents (handover, review, blueprint, the Onshape plan and the empty component list) are in `_archive/`.
