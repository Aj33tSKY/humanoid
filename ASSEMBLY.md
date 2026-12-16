# HeadV4 assembly guide

Updated 2026-12-16. Nothing has been built yet: hole sizes are nominal until the fit coupon is printed.
Exploded views for every step are below the table, followed by a picture of the result after each step.

## Before you start

**Tools:** soldering iron (inserts), 2.5 mm hex key as an L-key with a short arm (ball end helps), small cross-head driver plus a stubby one (under 30 mm long) or a right-angle bit holder, CA glue or epoxy, flush cutters, servo tester.

**Three rules used in every step**
1. **Inserts first.** Heat-set every M3 insert into a part before anything is mounted on it.
2. **Pins.** Each pivot is a 2 mm brass pin (the four jaw pins are 3 mm steel dowels): glue it in the part with the tight hole, let it cure, slide the moving part on, then where a collar is listed slide a printed pin collar on until it is 0.3 mm clear of the part and glue the collar to the pin tip with a drop of CA.
3. **Horns.** Centre the servo (1500 us) before pressing its horn on, then fit the horn screw.
4. **Servo ear screws go in from the body side.** Every servo hangs under its bracket plate with the shaft poking through; the two screws pass up through the ears into the plate, so the driver runs alongside the servo body. Fit them before anything is mounted behind the servo.

**Hardware**
| item | qty |
|---|---|
| DS3225 25 kg digital servo (jaw), with its 25T metal arm | 2 |
| M3x6 socket screws, crank plates onto the servo arms | 4 |
| Micro servo (MG90S class) | 14 |
| M3 socket screws, skeleton | 32: Base-Core 4 x M3x6, Core-eye frames 8 x M3x6, Core-Forehead 4 x M3x10, cheeks 4 x M3x8, Cortex 8 x M3x10 + 2 x M3x8 (the Forehead roof pair), plus 2 M3x12 jaw axles |
| M3x8 socket screws + M3 washers, jaw servo ears | 8 + 8 |
| M3x8 countersunk, face plates | 51 |
| M3 heat-set inserts, for a 4.0 mm hole, 4.0 mm long or shorter | 91: one per M3 screw above (the 4 crank screws excepted: they go into the metal servo arms) |
| Servo ear screws (supplied self-tappers, micro servos only) / horn screws | 28 / 16 |
| F693ZZ flanged bearing 3 x 8 x 4 | 2 |
| Stick-on felt or silicone pad, 0.5 mm, about 6 x 8 mm (closed-mouth rests) | 2 |
| 2 mm brass pins | 62, cut from brass rod, 6 - 16.5 mm: exact cut list in BUILD_PLAN.md |
| 3 mm steel dowel pins, bought to length | 2 x 3 x 10 mm, 2 x 3 x 16 mm |
| Printed pin collars (`00_PinCollars.stl`) | 39 for 2 mm pins, 2 for 3 mm pins |
| 3 mm brass guide rods | 4 x 81.6 mm (outer brow sliders), 2 x 76.8 mm (centre brow slider), 2 x 73.8 mm (nose slider) |

## Step by step

| # | Step | Parts | Hardware | Do this | Check before moving on |
|---|---|---|---|---|---|
| 0 | Fit coupon | `humanoid-head/headv3/out/print/00_FitCoupon.stl` | one of each pin, insert, bearing, servo | Try every fit; report the hole that works in each ladder | Sizes updated and parts re-exported |
| 1 | Jaw sub-assembly | Jaw, LipCArm, LipCLever, LipCRod, GumArm L/R | 3 micro servos, 2 bearings, pins 8 / 13.5 / 8 / 6.5 / 6.5 mm | Press a bearing into each jaw wall from outside, flange out. Screw in the centre-lip and two gum servos (gum servo screws: 37 mm of driver room, use the stubby driver). Fit the arms, the lip lever and its rod | Lip lever and gum arms swing freely by hand |
| 2 | Base sub-assembly | Base, JawCrank, JawCrank2, JawLink, JawLink2 | 2 DS3225 with their metal arms, 8 M3x8, 4 M3x6, 8 inserts in the servo plates, 2 inserts in the hangers, 3 mm pins 2 x 10 mm | Inserts into the hangers from the inboard side. Melt the 8 inserts into the two servo plates from the face the servo ears sit against, flush. Fit both servos with 4 M3x8 each, a washer under every head (the ear holes are larger than the screw), through the ears into those inserts (47 - 51 mm of tool room: use the L-key); these come out and go back as often as needed. Centre each servo, clamp its metal arm on the spline pointing down and back, then bolt the printed crank onto the arm with 2 M3x6 through the slot (heads sink flush). Glue the crank pins, hang the links on them | Cranks turn the links without rubbing |
| 3 | Jaw onto Base | the two sub-assemblies | 2 x M3x12, 3 mm pins 2 x 16 mm | Lift the jaw between the hangers. One M3x12 through each bearing into the hanger, snug only. Glue the long pins through the links into the jaw lugs. Stick a 0.5 mm felt or silicone pad on each rest pad (the flat on the inside of each jaw wall, under the foot on the hanger) | Jaw swings its full travel with no binding; closed, both pads touch their feet together |
| 4 | Lower face | LipUpArm / Rod / Lever, SmileArm, SmileDrive, SmileLink, SmileUp, SmileLow, Gum, GumUpper (L and R) | 3 micro servos, pins 7.5 - 15.5 mm | Upper-lip servo, lever and rod; fit its horn screw **before** the smile bars go on (afterwards only 19 mm of room). Both smile servos and arms: their ear screws have only 25 mm of driver room, the tightest in the head, so use the right-angle holder. Snap the smile drives onto their balls. Pin the smile bars and links, then the gum crescents | Each side moves on its own; nothing touches the jaw |
| 5 | Core sub-assembly | Core, PanArm, TiltCrank, NoseSlider, NoseArm, NoseLink | 3 micro servos, 2 nose guide rods 73.8 mm, pins 7 - 16.5 mm | Inserts into the Core. Pan, tilt and nose servos in. Press the nose rods in, slide the carriage on, fit the nose arm and link | Nose carriage slides end to end |
| 6 | Core onto Base | Core assembly, NoseBridge, NoseTip | 4 x M3x6, pin 16.5 mm | Sit the Core on the Base bridge, 4 screws from below. Fit the nose bridge and tip carriers | Core does not rock; nose still slides |
| 7 | Eye unit (x2) | EyeFrame, Yoke, Eye, EyeCap, LidUp, LidLow | pins 8.5, 8.5, 7, 7 (eye), 9, 8, 8 (frame) | Eye into the yoke with the two tilt pins from outside. Slide the yoke onto the frame tongue, fit the pan pin. Both lids onto their side pivots | Eye pans and tilts; lids swing clear of the eye |
| 8 | Lid drive (x2) | LidUpArm, LidUpRod, LidLowRod, TiltRod | 1 micro servo, pins 10.5 / 6 / 6.5 / 12 mm | Lid servo into the pocket behind the eye, shaft inboard. Two-pin horn on at the open position. Lower-lid rod on first, next to the horn; upper-lid rod outside it on the pin with the spacer. Rods onto the lid levers | Turn the horn 60 degrees: both lids close together and reopen |
| 9 | Eyes onto Core | both eye modules, TieBar | 8 x M3x6, pins 9.5 / 9.5 / 7.5 | 4 screws per side from inside the spine box: heads sit in counterbores on the inner wall, 65 mm of room across the box, so use the L-key through the front windows, short arm on the screw. Pin the tie bar between the yokes and the pan arm. Snap the tilt rods onto the tilt crank | Both eyes pan and tilt together |
| 10 | Forehead | Forehead, BrowSlider L/R, BrowCSlider, BrowArm, BrowLink, BrowCArm, BrowCLink, Eyebrow, EyebrowArm | 3 micro servos, brow guide rods 4 x 81.6 + 2 x 76.8 mm, 4 x M3x10, pins 6.5 - 9 mm | On the bench: servos in (centre brow servo: 36 mm of driver room), sliders on their rods, arms and links pinned. Then 4 screws down into the Core roof | Each brow slides freely |
| 11 | Cheeks | Cheek L/R | 4 x M3x8 | 2 screws each into the eye frame side bar | - |
| 12 | Wire, test, close | Cortex | 8 x M3x10, 2 x M3x8 (roof pair) | Tie the leads at the slots and take them out through the neck floor. Power up and run every motion. Then fit the shell: 4 to the Core back wall, 2 down into the Forehead roof, 2 to the Base back, 1 into each eye frame side bar. Every screw sits beside the boss its strut lands in and is open to a straight driver | Every servo moves its full range with the shell on |
| 13 | Face plates | 37 plates | 51 x M3x8 countersunk | Work from the inner layers out. Drop each plate onto its hex bosses, one screw per boss | Run the full animation: no plate touches another |

## Hard-to-reach fasteners
Tool room was measured at every screw and pin at the moment it is fitted (`blender/access_check.py`): a straight path out of the screw head, as wide as the head for the screw's own length and as wide as the driver beyond, until it meets a printed part or a servo that is already in place. 60 of 75 fasteners (left side and centre; the right side mirrors the left) are open to an ordinary driver. The rest are below, tightest first. Orange bar = free tool room, red disc = what stops the tool, dark dot = screw head.

| # | Step | Fastener | Tool room | What is in the way | How to do it |
|---|---|---|---|---|---|
| 1 | 4 | Upper-lip horn screw (LipUpArm) | 19 mm | SmileUp bar | Fit this screw before the smile bars go on |
| 2 | 4 | Smile servo ear screws, 2 per side | 25 mm | Base | Right-angle bit holder or offset driver; fit before the smile arm |
| 3 | 10 | Centre brow servo ear screws, 2 | 36 mm | Forehead | Stubby driver |
| 4 | 1 | Gum servo ear screws, 2 per side | 37 mm | Jaw wall | Stubby driver |
| 5 | 2 | Rear jaw servo ear screw (M3x8), 1 | 47 mm | Base | L-key |
| 6 | 2 | Front jaw servo ear screws (M3x8), 2 | 51 mm | Base | L-key |
| 7 | 10 | Centre brow horn screw (BrowCArm) | 58 mm | Forehead | Stubby driver |
| 8 | 9 | Core to eye frame M3, 4 per side | 65 mm | opposite Core wall | Inside the spine box: L-key through the front windows. The side windows do not line up with these screws |

Ratings used, M3 screws: **open** = 80 mm or more, **short tool** = 45 - 80, **L-key only** = 25 - 45, **very tight** = 14 - 25, **blocked** = under 14 (the screw cannot be put in). Servo and horn screws: open = 60 or more, short tool = 30 - 60, very tight = 10 - 30, blocked = under 10. Nothing is blocked. The check only looks along the screw axis: it does not know whether a hand fits around the tool.

![](humanoid-head/headv3/out/print/img/access_01.jpg)

![](humanoid-head/headv3/out/print/img/access_02.jpg)

![](humanoid-head/headv3/out/print/img/access_03.jpg)

![](humanoid-head/headv3/out/print/img/access_04.jpg)

![](humanoid-head/headv3/out/print/img/access_05.jpg)

![](humanoid-head/headv3/out/print/img/access_06.jpg)

![](humanoid-head/headv3/out/print/img/access_07.jpg)

![](humanoid-head/headv3/out/print/img/access_08.jpg)

## Exploded views
**How to read the close-ups.** Only the parts being joined are shown, each in its own colour (key at top left). Hardware is drawn pulled out along the line it goes in on; the dot marks its hole.

| colour | what | how it goes in |
|---|---|---|
| brass | M3 heat-set insert | Melt it into its hole with the soldering iron before anything else, flush with the surface. It always sits in the part the screw does *not* pass through |
| red | M3 screw | Passes through the part named in the label and threads into the insert in the other part. The two parts are drawn lifted apart so you can see the insert between them |
| blue | pin (2 mm brass, 3 mm steel) | Push through the loose hole, glue into the tight hole of the part named. Lengths are the cut lengths |
| green | servo screw | From the servo-body side, through the ear into the bracket plate above it. Micro servos: the supplied self-tapper into a printed pilot hole. Jaw servos: M3x8 into a heat-set insert |
| grey | bearing | Press in from outside, flange outside |

Left-side parts are shown; the right side is a mirror image. Horn screws and pin collars are not drawn.

Grey = already in place. Each coloured part has a dashed line to the spot it fits; the dot marks where it goes. Labels that end in SHORT TOOL / VERY TIGHT carry the measured tool room from the section above. Regenerate from `humanoid-head/headv3/` with `python3 drc.py`, `blender/access_check.py`, `blender/access_views.py`, `blender/assembly_shots.py`, `blender/exploded_views.py`, `blender/detail_views.py`, then `blender/exploded_label.py`, `blender/exploded_label.py detail` and `blender/exploded_label.py accessv`.

### Step 1 Jaw sub-assembly
![](humanoid-head/headv3/out/print/img/explode_01.jpg)

#### Close-ups
![](humanoid-head/headv3/out/print/img/detail_01_1.jpg)

Shown: 2 x servo screw (from the body side); 2 mm pin, 13.5 mm, glue in LipCArm; 2 mm pin, 8 mm, glue in LipCLever; 2 mm pin, 8 mm, glue in Jaw.

![](humanoid-head/headv3/out/print/img/detail_01_2.jpg)

Shown: 3 x servo screw (from the body side) - SHORT TOOL: 37 mm tool room.

![](humanoid-head/headv3/out/print/img/detail_01_3.jpg)

Shown: servo screw (from the body side) - SHORT TOOL: 37 mm tool room.


### Step 2 Base sub-assembly
![](humanoid-head/headv3/out/print/img/explode_02.jpg)

#### Close-ups
![](humanoid-head/headv3/out/print/img/detail_02_1.jpg)

Shown: 3 x M3x8 screw through the servo ear into a heat-set insert (from the body side); M3x8 screw through the servo ear into a heat-set insert (from the body side) - SHORT TOOL: 47 mm tool room; 3 mm pin, 10 mm, glue in JawCrank.

![](humanoid-head/headv3/out/print/img/detail_02_2.jpg)

Shown: 2 x M3x8 screw through the servo ear into a heat-set insert (from the body side); 2 x M3x8 screw through the servo ear into a heat-set insert (from the body side) - SHORT TOOL: 51 mm tool room; 3 mm pin, 10 mm, glue in JawCrank2.


### Step 3 Jaw onto Base
![](humanoid-head/headv3/out/print/img/explode_03.jpg)

#### Close-ups
![](humanoid-head/headv3/out/print/img/detail_03_1.jpg)

Shown: 3 mm pin, 16 mm, glue in Jaw.

![](humanoid-head/headv3/out/print/img/detail_03_2.jpg)

Shown: 3 mm pin, 16 mm, glue in Jaw.


### Step 4a Upper lip
![](humanoid-head/headv3/out/print/img/explode_04.jpg)

#### Close-ups
![](humanoid-head/headv3/out/print/img/detail_04_1.jpg)

Shown: 2 x servo screw (from the body side); 2 mm pin, 8 mm, glue in Base; 2 mm pin, 11 mm, glue in LipUpArm; 2 mm pin, 15.5 mm, glue in LipUpLever.


### Step 4b Smile and gum (left shown, right the same)
![](humanoid-head/headv3/out/print/img/explode_05.jpg)

#### Close-ups
![](humanoid-head/headv3/out/print/img/detail_05_1.jpg)

Shown: 2 x servo screw (from the body side) - VERY TIGHT: 25 mm tool room; 2 mm pin, 7.5 mm, glue in SmileUp; 2 mm pin, 7.5 mm, glue in SmileLow; 2 mm pin, 6.5 mm, glue in GumArm; 2 mm pin, 11 mm, glue in SmileArm.

![](humanoid-head/headv3/out/print/img/detail_05_2.jpg)

Shown: 2 mm pin, 8.5 mm, glue in GumUpper.


### Step 5 Core sub-assembly
![](humanoid-head/headv3/out/print/img/explode_06.jpg)

#### Close-ups
![](humanoid-head/headv3/out/print/img/detail_06_1.jpg)

Shown: 2 x servo screw (from the body side); 2 mm pin, 7 mm, glue in NoseArm; 2 mm pin, 7 mm, glue in NoseLink.

![](humanoid-head/headv3/out/print/img/detail_06_2.jpg)

Shown: 3 x servo screw (from the body side).

![](humanoid-head/headv3/out/print/img/detail_06_3.jpg)

Shown: servo screw (from the body side).


### Step 6 Core onto Base
![](humanoid-head/headv3/out/print/img/explode_07.jpg)

#### Close-ups
![](humanoid-head/headv3/out/print/img/detail_07_1.jpg)

Shown: 2 x M3 screw through Base; 2 x heat-set insert (melt in first).

![](humanoid-head/headv3/out/print/img/detail_07_2.jpg)

Shown: 2 x M3 screw through Base; 2 x heat-set insert (melt in first).

![](humanoid-head/headv3/out/print/img/detail_07_3.jpg)

Shown: 2 mm pin, 15 mm, glue in Base; 2 mm pin, 16.5 mm, glue in NoseTip.


### Step 7 Eye unit (left shown)
![](humanoid-head/headv3/out/print/img/explode_08.jpg)

#### Close-ups
![](humanoid-head/headv3/out/print/img/detail_08_1.jpg)

Shown: 2 mm pin, 9 mm; 2 x 2 mm pin, 8 mm, glue in EyeFrame; 2 x 2 mm pin, 8.5 mm, glue in Eye; 2 x 2 mm pin, 7 mm, glue in Eye.


### Step 8 Lid drive (left shown, from behind)
![](humanoid-head/headv3/out/print/img/explode_09.jpg)

#### Close-ups
![](humanoid-head/headv3/out/print/img/detail_09_1.jpg)

Shown: 2 x servo screw (from the body side); 2 mm pin, 10.5 mm, glue in LidUpArm; 2 mm pin, 6 mm, glue in LidUpArm.

![](humanoid-head/headv3/out/print/img/detail_09_2.jpg)

Shown: 2 mm pin, 6.5 mm, glue in LidUp; 2 mm pin, 12 mm, glue in LidLow.


### Step 9 Eyes onto Core
![](humanoid-head/headv3/out/print/img/explode_10.jpg)

#### Close-ups
![](humanoid-head/headv3/out/print/img/detail_10_1.jpg)

Shown: 3 x M3 screw through Core - SHORT TOOL: 65 mm tool room; 3 x heat-set insert (melt in first).

![](humanoid-head/headv3/out/print/img/detail_10_2.jpg)

Shown: 3 x M3 screw through Core - SHORT TOOL: 65 mm tool room; 3 x heat-set insert (melt in first).

![](humanoid-head/headv3/out/print/img/detail_10_3.jpg)

Shown: M3 screw through Core - SHORT TOOL: 65 mm tool room; heat-set insert (melt in first).


### Step 10a Forehead sub-assembly
![](humanoid-head/headv3/out/print/img/explode_11.jpg)

#### Close-ups
![](humanoid-head/headv3/out/print/img/detail_11_1.jpg)

Shown: 2 x servo screw (from the body side) - SHORT TOOL: 36 mm tool room; 2 mm pin, 7.5 mm, glue in BrowArm; 2 mm pin, 7 mm, glue in BrowLink; 2 mm pin, 6.5 mm, glue in BrowCArm; 2 mm pin, 7 mm, glue in BrowCLink.

![](humanoid-head/headv3/out/print/img/detail_11_2.jpg)

Shown: 2 x servo screw (from the body side); 2 mm pin, 7.5 mm, glue in BrowArm; 2 mm pin, 7 mm, glue in BrowLink.

![](humanoid-head/headv3/out/print/img/detail_11_3.jpg)

Shown: 2 x 2 mm pin, 7.5 mm, glue in BrowCSlider; 2 mm pin, 9 mm, glue in Eyebrow.


### Step 10b Forehead onto Core
![](humanoid-head/headv3/out/print/img/explode_12.jpg)

#### Close-ups
![](humanoid-head/headv3/out/print/img/detail_12_1.jpg)

Shown: 2 x M3 screw through Forehead; 2 x heat-set insert (melt in first).

![](humanoid-head/headv3/out/print/img/detail_12_2.jpg)

Shown: 2 x M3 screw through Forehead; 2 x heat-set insert (melt in first).


### Step 11 Cheeks
![](humanoid-head/headv3/out/print/img/explode_13.jpg)

#### Close-ups
![](humanoid-head/headv3/out/print/img/detail_13_1.jpg)

Shown: 2 x M3 screw through Cheek; 2 x heat-set insert (melt in first).

![](humanoid-head/headv3/out/print/img/detail_13_2.jpg)

Shown: 2 x M3 screw through Cheek; 2 x heat-set insert (melt in first).


### Step 12 Cortex shell
The close-ups show 4 of the 10 screws (lower back, cheekbone, upper back); the roof pair and the rest follow the same pattern: screw through the tab, beside the strut boss, into an insert.
![](humanoid-head/headv3/out/print/img/explode_14.jpg)

#### Close-ups
![](humanoid-head/headv3/out/print/img/detail_14_1.jpg)

Shown: 2 x M3 screw through Cortex; 2 x heat-set insert (melt in first).

![](humanoid-head/headv3/out/print/img/detail_14_2.jpg)

Shown: M3 screw through Cortex; heat-set insert (melt in first).

![](humanoid-head/headv3/out/print/img/detail_14_3.jpg)

Shown: M3 screw through Cortex; heat-set insert (melt in first).


### Step 13 Face plates
![](humanoid-head/headv3/out/print/img/explode_15.jpg)

## Assembled result after each step
Orange = fitted in this step, blue = servos, grey = earlier steps.

| | |
|---|---|
| **1 Jaw sub-assembly** ![](humanoid-head/headv3/out/print/img/step_01.png) | **2 Base sub-assembly** ![](humanoid-head/headv3/out/print/img/step_02.png) |
| **3 Jaw onto Base** ![](humanoid-head/headv3/out/print/img/step_03.png) | **4 Lower face** ![](humanoid-head/headv3/out/print/img/step_04.png) |
| **5 Core sub-assembly** ![](humanoid-head/headv3/out/print/img/step_05.png) | **6 Core onto Base** ![](humanoid-head/headv3/out/print/img/step_06.png) |
| **7 Eye unit** ![](humanoid-head/headv3/out/print/img/step_07.png) | **8 Lid drive (from behind)** ![](humanoid-head/headv3/out/print/img/step_08.png) |
| **9 Eyes onto Core** ![](humanoid-head/headv3/out/print/img/step_09.png) | **10 Forehead** ![](humanoid-head/headv3/out/print/img/step_10.png) |
| **11 Cheeks** ![](humanoid-head/headv3/out/print/img/step_11.png) | **12 Cortex shell (from behind)** ![](humanoid-head/headv3/out/print/img/step_12.png) |
| **13 Face plates** ![](humanoid-head/headv3/out/print/img/step_13.png) |  |

## Pin lengths by part
Length in mm of each dowel, listed under the part it is glued into. `*` = 3 mm dowel, the rest 2 mm. `x2` = same again on the right side.

| module | pins |
|---|---|
| Jaw | Jaw 8, 16*, 16* - JawCrank 10* - JawCrank2 10* - LipCArm 13.5 - LipCLever 8 - GumArm x2 6.5 |
| Base / lower face | Base 8, 15 - LipUpArm 11 - LipUpLever 15.5 - SmileArm x2 11 - SmileLow x2 7.5 - SmileUp x2 7.5 - GumUpper x2 8.5 |
| Core / nose | TieBar 9.5, 9.5, 7.5 - NoseArm 7 - NoseLink 7 - NoseSlider 10, 10, 10, 10, 16.5 - NoseTip 16.5 |
| Eyes | EyeFrame x2 9, 8, 8 - Eye x2 8.5, 8.5, 7, 7 - LidUp x2 6.5 - LidLow x2 12 - LidUpArm x2 10.5, 6 |
| Forehead | BrowArm x2 7.5 - BrowLink x2 7 - BrowSlider x2 9 - BrowCArm 6.5 - BrowCLink 7 - BrowCSlider 7.5, 7.5 - Eyebrow x2 9 |

## How the joints are held
- Modules (Base, Core, eye frames, Forehead, cheeks, Cortex): M3 screws into inserts. No tabs or clips; hold each module in place while you start its screws.
- Eye unit: slides onto a tongue. Tilt rods and smile drives: printed snap ball joints.
- Face plates: hex boss in a hex recess, so one screw holds each boss and the plate cannot turn.
