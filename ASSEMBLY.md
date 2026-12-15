# HeadV4 assembly guide

Updated 2026-12-15. Nothing has been built yet: hole sizes are nominal until the fit coupon is printed.
Exploded views for every step are below the table, followed by a picture of the result after each step.

## Before you start

**Tools:** soldering iron (inserts), 2.5 mm hex key, small cross-head driver, CA glue or epoxy, flush cutters, servo tester.

**Three rules used in every step**
1. **Inserts first.** Heat-set every M3 insert into a part before anything is mounted on it.
2. **Pins.** Each pivot is a steel dowel: glue it in the part with the tight hole, let it cure, slide the moving part on, push a retaining washer on the end where listed.
3. **Horns.** Centre the servo (1500 us) before pressing its horn on, then fit the horn screw.

**Hardware**
| item | qty |
|---|---|
| MG996R servo | 2 |
| Micro servo (MG90S class) | 14 |
| M3 socket screws, skeleton | 48 (2 of them M3x12 jaw axles) |
| M3x8 countersunk, face plates | 51 |
| M3 heat-set inserts | one per M3 screw above |
| Servo ear screws / horn screws | 36 / 16 |
| F693ZZ flanged bearing 3 x 8 x 4 | 2 |
| 2 mm dowel pins | 62 (6 - 17 mm, cut from rod) |
| 3 mm dowel pins | 2 x 11 mm, 2 x 17 mm |
| Push-on retaining washers | 43 in all (up to 4 of them on the 3 mm pins) |
| 3 mm steel guide rods | nose and brow sliders (measure lengths from the printed parts) |

## Step by step

| # | Step | Parts | Hardware | Do this | Check before moving on |
|---|---|---|---|---|---|
| 0 | Fit coupon | `humanoid-head/headv3/out/print/00_FitCoupon.stl` | one of each pin, insert, bearing, servo | Try every fit; report the hole that works in each ladder | Sizes updated and parts re-exported |
| 1 | Jaw sub-assembly | Jaw, LipCArm, LipCLever, LipCRod, GumArm L/R | 3 micro servos, 2 bearings, pins 8 / 14 / 8 / 7 / 7 mm | Press a bearing into each jaw wall from outside, flange out. Screw in the centre-lip and two gum servos. Fit the arms, the lip lever and its rod | Lip lever and gum arms swing freely by hand |
| 2 | Base sub-assembly | Base, JawCrank, JawCrank2, JawLink, JawLink2 | 2 MG996R, 2 inserts in the hangers, 3 mm pins 2 x 11 mm | Inserts into the hangers from the inboard side. Screw both MG996Rs in. Cranks onto the horns, glue the crank pins, hang the links on them | Cranks turn the links without rubbing |
| 3 | Jaw onto Base | the two sub-assemblies | 2 x M3x12, 3 mm pins 2 x 17 mm | Lift the jaw between the hangers. One M3x12 through each bearing into the hanger, snug only. Glue the long pins through the links into the jaw lugs | Jaw swings its full travel with no binding |
| 4 | Lower face | LipUpArm / Rod / Lever, SmileArm, SmileDrive, SmileLink, SmileUp, SmileLow, Gum, GumUpper (L and R) | 3 micro servos, pins 8 - 16 mm | Upper-lip servo, lever and rod. Both smile servos and arms. Snap the smile drives onto their balls. Pin the smile bars and links, then the gum crescents | Each side moves on its own; nothing touches the jaw |
| 5 | Core sub-assembly | Core, PanArm, TiltCrank, NoseSlider, NoseArm, NoseLink | 3 micro servos, nose guide rods, pins 8 - 17 mm | Inserts into the Core. Pan, tilt and nose servos in. Press the nose rods in, slide the carriage on, fit the nose arm and link | Nose carriage slides end to end |
| 6 | Core onto Base | Core assembly, NoseBridge, NoseTip | 4 x M3, pin 17 mm | Sit the Core on the Base bridge, 4 screws from below. Fit the nose bridge and tip carriers | Core does not rock; nose still slides |
| 7 | Eye unit (x2) | EyeFrame, Yoke, Eye, EyeCap, LidUp, LidLow | pins 9, 9, 7, 7 (eye), 9, 9, 9 (frame) | Eye into the yoke with the two tilt pins from outside. Slide the yoke onto the frame tongue, fit the pan pin. Both lids onto their side pivots | Eye pans and tilts; lids swing clear of the eye |
| 8 | Lid drive (x2) | LidUpArm, LidUpRod, LidLowRod, TiltRod | 1 micro servo, pins 11 / 6 / 7 / 13 mm | Lid servo into the pocket behind the eye, shaft inboard. Two-pin horn on at the open position. Lower-lid rod on first, next to the horn; upper-lid rod outside it on the pin with the spacer. Rods onto the lid levers | Turn the horn 60 degrees: both lids close together and reopen |
| 9 | Eyes onto Core | both eye modules, TieBar | 8 x M3, pins 10 / 10 / 8 | 4 screws per side from inside the spine box. Pin the tie bar between the yokes and the pan arm. Snap the tilt rods onto the tilt crank | Both eyes pan and tilt together |
| 10 | Forehead | Forehead, BrowSlider L/R, BrowCSlider, BrowArm, BrowLink, BrowCArm, BrowCLink, Eyebrow, EyebrowArm | 3 micro servos, brow guide rods, 4 x M3, pins 7 - 10 mm | On the bench: servos in, sliders on their rods, arms and links pinned. Then 4 screws down into the Core roof | Each brow slides freely |
| 11 | Cheeks | Cheek L/R | 4 x M3 | 2 screws each into the eye frame side bar | - |
| 12 | Wire, test, close | Cortex | 12 x M3 | Tie the leads at the slots and take them out through the neck floor. Power up and run every motion. Then fit the shell: 4 to Core, 4 to Forehead, 2 to Base, 1 to each eye frame | Every servo moves its full range with the shell on |
| 13 | Face plates | 37 plates | 51 x M3x8 countersunk | Work from the inner layers out. Drop each plate onto its hex bosses, one screw per boss | Run the full animation: no plate touches another |

## Exploded views
Grey = already in place. Each coloured part has a dashed line to the spot it fits; the dot marks where it goes. Regenerate from `humanoid-head/headv3/` with `blender/exploded_views.py` then `blender/exploded_label.py`.

### Step 1 Jaw sub-assembly
![](humanoid-head/headv3/out/print/img/explode_01.png)

### Step 2 Base sub-assembly
![](humanoid-head/headv3/out/print/img/explode_02.png)

### Step 3 Jaw onto Base
![](humanoid-head/headv3/out/print/img/explode_03.png)

### Step 4a Upper lip
![](humanoid-head/headv3/out/print/img/explode_04.png)

### Step 4b Smile and gum (left shown, right the same)
![](humanoid-head/headv3/out/print/img/explode_05.png)

### Step 5 Core sub-assembly
![](humanoid-head/headv3/out/print/img/explode_06.png)

### Step 6 Core onto Base
![](humanoid-head/headv3/out/print/img/explode_07.png)

### Step 7 Eye unit (left shown)
![](humanoid-head/headv3/out/print/img/explode_08.png)

### Step 8 Lid drive (left shown, from behind)
![](humanoid-head/headv3/out/print/img/explode_09.png)

### Step 9 Eyes onto Core
![](humanoid-head/headv3/out/print/img/explode_10.png)

### Step 10a Forehead sub-assembly
![](humanoid-head/headv3/out/print/img/explode_11.png)

### Step 10b Forehead onto Core
![](humanoid-head/headv3/out/print/img/explode_12.png)

### Step 11 Cheeks
![](humanoid-head/headv3/out/print/img/explode_13.png)

### Step 12 Cortex shell
![](humanoid-head/headv3/out/print/img/explode_14.png)

### Step 13 Face plates
![](humanoid-head/headv3/out/print/img/explode_15.png)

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
| Jaw | Jaw 8, 17*, 17* - JawCrank 11* - JawCrank2 11* - LipCArm 14 - LipCLever 8 - GumArm x2 7 |
| Base / lower face | Base 8, 15 - LipUpArm 11 - LipUpLever 16 - SmileArm x2 12 - SmileLow x2 8 - SmileUp x2 8 - GumUpper x2 9 |
| Core / nose | TieBar 10, 10, 8 - NoseArm 8 - NoseLink 8 - NoseSlider 10, 10, 10, 10, 17 - NoseTip 17 |
| Eyes | EyeFrame x2 9, 9, 9 - Eye x2 9, 9, 7, 7 - LidUp x2 7 - LidLow x2 13 - LidUpArm x2 11, 6 |
| Forehead | BrowArm x2 8 - BrowLink x2 8 - BrowSlider x2 10 - BrowCArm 7 - BrowCLink 8 - BrowCSlider 8, 8 - Eyebrow x2 9 |

## How the joints are held
- Modules (Base, Core, eye frames, Forehead, cheeks, Cortex): M3 screws into inserts. No tabs or clips; hold each module in place while you start its screws.
- Eye unit: slides onto a tongue. Tilt rods and smile drives: printed snap ball joints.
- Face plates: hex boss in a hex recess, so one screw holds each boss and the plate cannot turn.
