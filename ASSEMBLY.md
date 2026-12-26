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
| M3 socket screws, skeleton | 32: Base-Core 4 x M3x6, Core-eye frames 8 x M3x8 (from outside), Core-Forehead 4 x M3x10, cheeks 4 x M3x8, Cortex halves 8 x M3x10 + 2 x M3x8 (the Forehead roof pair) + 3 x M3x8 (joining the halves), plus 2 M3x12 jaw axles |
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
| 1 | Jaw sub-assembly | Jaw, LipCArm, LipCLever, LipCRod, GumArm L/R | 3 micro servos, 2 bearings, pins 8 / 13.5 / 8 / 6.5 / 6.5 mm | Press a bearing into each jaw wall from outside, flange out. Cut the thin top bar off ONE gum servo frame first (the two servos cannot both slide in from the middle: 3 mm between their backs, 10 mm needed). Slide the servo with the uncut frame in from the middle and screw it down, then drop the second servo into the cut frame from above. Screw in the centre-lip servo (gum servo screws: 37 mm of driver room, use the stubby driver). Fit the arms, the lip lever and its rod | Lip lever and gum arms swing freely by hand |
| 2 | Base sub-assembly | Base, JawCrank, JawCrank2, JawLink, JawLink2 | 2 DS3225 with their metal arms, 8 M3x8, 4 M3x6, 8 inserts in the servo plates, 2 inserts in the hangers, 3 mm pins 2 x 10 mm | Inserts into the hangers from the inboard side. Melt the 8 inserts into the two servo plates from the face the servo ears sit against, flush. Fit both servos with 4 M3x8 each, a washer under every head (the ear holes are larger than the screw), through the ears into those inserts (47 - 51 mm of tool room: use the L-key); these come out and go back as often as needed. Centre each servo, clamp its metal arm on the spline pointing down and back, then bolt the printed crank onto the arm with 2 M3x6 through the slot (heads sink flush). Glue the crank pins, hang the links on them | Cranks turn the links without rubbing |
| 3 | Jaw onto Base | the two sub-assemblies | 2 x M3x12, 3 mm pins 2 x 16 mm | Lift the jaw between the hangers. One M3x12 through each bearing into the hanger, snug only. Glue the long pins through the links into the jaw lugs. Stick a 0.5 mm felt or silicone pad on each rest pad (the flat on the inside of each jaw wall, under the foot on the hanger) | Jaw swings its full travel with no binding; closed, both pads touch their feet together |
| 4 | Lower face | LipUpArm / Rod / Lever, SmileArm, SmileDrive, SmileLink, SmileUp, SmileLow, Gum, GumUpper (L and R) | 3 micro servos, pins 7.5 - 15.5 mm | Upper-lip servo, lever and rod; fit its horn screw **before** the smile bars go on (afterwards only 19 mm of room). Both smile servos and arms: their ear screws have only 25 mm of driver room, the tightest in the head, so use the right-angle holder. Snap the smile drives onto their balls. Pin the smile bars and links, then the gum crescents | Each side moves on its own; nothing touches the jaw |
| 5 | Core sub-assembly | Core, PanArm, TiltCrank, NoseSlider, NoseArm, NoseLink | 3 micro servos, 2 nose guide rods 73.8 mm, pins 7 - 16.5 mm | Inserts into the Core. Pan, tilt and nose servos in. Press the nose rods in, slide the carriage on, fit the nose arm and link | Nose carriage slides end to end |
| 6 | Core onto Base | Core assembly, NoseBridge, NoseTip | 4 x M3x6, pin 16.5 mm | Sit the Core on the Base bridge, 4 screws from below. Fit the nose bridge and tip carriers | Core does not rock; nose still slides |
| 7 | Eye unit (x2) | Eye, Yoke, EyeCap, EyeLight, LidUp, LidLow, EyeFrame, TiltSleeve | per eye: 8 pins (8, 8.5, 8.5, 9, 7, 7, 8, 8 mm), 2 x M2 rod ends, M2 threaded rod 37 mm, LED board | **Follow the picture steps 7.1 to 7.11 below** | Eye turns and tilts; both lids swing without rubbing |
| 8 | Lid drive (x2) | LidUpArm, LidUpRod, LidLowRod | 1 micro servo, pins 10.5 / 6 / 6.5 / 12 mm | Lid servo into the pocket behind the eye, shaft inboard. Two-pin horn on at the open position. Lower-lid rod on first, next to the horn; upper-lid rod outside it on the pin with the spacer. Rods onto the lid levers | Turn the horn 60 degrees: both lids close together and reopen |
| 9 | Eyes onto Core | both eye modules, TieBar | 8 x M3x8, pins 9.5 / 9.5 / 7.5, 2 x 12 mm (tilt bar ends) | 4 screws per side **from the outside**: through the eye frame's flat plate into the inserts in the side of the Core. Pin the tie bar to the two yoke arms and the pan arm. Put the free ball of each tilt rod on the end of the tilt bar with a 12 mm pin, glued in the bar and the ball | Both eyes pan and tilt together |
| 10 | Forehead | Forehead, BrowSlider L/R, BrowCSlider, BrowArm, BrowLink, BrowCArm, BrowCLink, Eyebrow, EyebrowArm | 3 micro servos, brow guide rods 4 x 81.6 + 2 x 76.8 mm, 4 x M3x10, pins 6.5 - 9 mm | On the bench: servos in (outer brow servos: they slide in from the outer side; if the front ear catches on the slanted post, file the BACK face of the post (not the servo): a wedge 7 mm tall, starting level with the ear's screw hole and 1.8 mm deep at its top; centre brow servo: 36 mm of driver room), sliders on their rods, arms and links pinned. Then 4 screws down into the Core roof | Each brow slides freely |
| 11 | Cheeks | Cheek L/R | 4 x M3x8 | 2 screws each into the eye frame side bar | - |
| 12 | Wire, test, close | Cortex_L, Cortex_R | 8 x M3x10, 2 x M3x8 (roof pair), 3 x M3x8 + 3 inserts (centre joints) | Tie the leads at the slots and take them out through the neck floor. Power up and run every motion. Then fit the shell, which is two halves. Slide Cortex_L (on your left as you face the robot) on from its side, held about 1 mm off the skeleton, then Cortex_R the same way: its joint disks go over the outside of the left ones. Start every screw before tightening any. Join the halves with 3 M3x8 from outside: crown, front of the crown, lower back. Then 4 to the Core back wall, 2 down into the Forehead roof, 2 to the Base back, 1 into each eye frame side bar. Every screw sits beside the boss its strut lands in and is open to a straight driver | Every servo moves its full range with the shell on |
| 13 | Face plates | 37 plates | 51 x M3x8 countersunk | Work from the inner layers out. Drop each plate onto its hex bosses, one screw per boss | Run the full animation: no plate touches another |

## Which rod is which

Measure the printed part end to end. Blender's Dimensions panel gives height and depth of a tilted part, not its length.

| Part | Length | End width | Pin hole to pin hole | Qty |
|---|---|---|---|---|
| BrowLink L / R | 24.0 | 8.4 | 15.6 | 2 |
| LipCRod | 26.5 | 7.2 | 19.3 | 1 |
| SmileLink L / R | 30.1 | 7.0 | - | 2 |
| NoseLink | 34.8 | 8.4 | 26.4 | 1 |
| BrowCLink | 37.2 | 8.4 | 28.8 | 1 |
| **LipUpRod** | **39.8** | **7.2** | **32.6** | 1 |
| JawLink, JawLink2 | 41.7 | 9.6 | 32.1 (3.5 mm holes) | 2 |
| LidLowRod L / R | 64.7 | 6.2 | 58.5 | 2 |
| LidUpRod L / R | 76.3 | 6.2 | 70.1 | 2 |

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


### Step 7 Eye unit (do this twice)

The pictures show the eye on **your left as you face the robot** (parts ending in `_L`). The other eye (`_R`) is the mirror image: same steps, and the lid levers are again on the nose side.

To tell the two rings apart: hold the ring facing you with the small hole on top. On both eyes, the upper of the two cap-pin holes is on the **ear** side.

![](humanoid-head/headv3/out/print/img/eye/s_parts.jpg)

**About glue:** each pin is glued in one part and turns freely in the other. Fit each pin dry first. If it will not slide, clear the hole by twisting a spare piece of 2 mm rod in it.

#### Before you start: fix two print faults

**A. Black cap: sand off two bumps.** They stick out by up to 0.8 mm and rub the upper lid. Sand or slice them level with the ball. The ring has a much smaller one (0.3 mm) next to each; smooth those too.

![](humanoid-head/headv3/out/print/img/eye/s0a.jpg)

**B. White light plug: use the new version.** The first one cannot go into the cap, because its two notches do not run all the way through. Either cut both notches through to the front with a knife, or print `out/print/sliced/PLA_EyeLight_WHITE_FULL_NOTCH_both_eyes.gcode.3mf` (in `humanoid-head/headv3`).

Put the LED board in the round pocket with the LED facing the cap and the wires in the groove. Line the notches up with the two round bosses and push the plug in.

![](humanoid-head/headv3/out/print/img/eye/s0b.jpg)

**LED boards not here yet?** Do every step now but leave the cap off. You can add it later: roll the upper lid up and the lower lid down by at least 30 degrees and push the cap on from the front.

#### 7.1 Make the tilt rod

![](humanoid-head/headv3/out/print/img/eye/s1.jpg)

- Cut the M2 threaded rod to about 37 mm.
- Push it through the green TiltSleeve and screw a rod end onto each end until both are tight against the sleeve.
- Hole to hole should measure about 54.4 mm. Make both eyes' rods the same length.

#### 7.2 Tilt rod onto the eye ring

![](humanoid-head/headv3/out/print/img/eye/s2.jpg)

- Hold the ring with the small 2.6 mm hole at the top and the short post at the bottom. The wide flat opening is the front.
- Feed the rod out through the back and sit one ball on the post.
- Push the **8 mm** pin down through the ball into the post. **Glue it in the post and the ball**, but keep glue out of the plastic around the ball: the rod must still wobble.

#### 7.3 Yoke into the ring

![](humanoid-head/headv3/out/print/img/eye/s3.jpg)

- Turn the yoke so the long arm is at the **top** and the side with no hole through it is at the bottom.
- Push it in from the front, long arm first, until its side holes line up with the ring's side holes.

#### 7.4 Two tilt pins

![](humanoid-head/headv3/out/print/img/eye/s4.jpg)

- Push an **8.5 mm** pin in from each side until it is flush with the ring.
- **Glue in the ring only.** Put the drop on the last 2 mm of the pin, at the outside.
- Check: the ring nods up and down on the yoke by itself.

#### 7.5 Slide the eye onto the frame

![](humanoid-head/headv3/out/print/img/eye/s5.jpg)

- The middle bar of the frame is the tongue. Slide the eye straight back so the tongue goes between the yoke's top and bottom plates.
- The tilt rod goes underneath the tongue.

#### 7.6 Pan pin

![](humanoid-head/headv3/out/print/img/eye/s6.jpg)

- Line up the three holes by looking down through the top of the ring.
- Drop the **9 mm** pin through. It stops on the closed bottom of the yoke. **No glue.** The front cap and lid keep it covered.
- Check: the eye turns left and right, and still nods.

#### 7.7 Front cap

![](humanoid-head/headv3/out/print/img/eye/s7.jpg)

- Glue the two **7 mm** pins into the ring's front face, leaving about 2 mm sticking out. Let them dry.
- Bring the LED wires out through the back of the ring, beside the yoke. Leave slack so the eye can turn.
- Push the cap on, light plug already inside. **No glue**, so you can take it off to reach the LED.

#### 7.8 Upper lid

![](humanoid-head/headv3/out/print/img/eye/s8.jpg)

- The lever goes on the **nose side**.
- Lower it straight down over the eye until its two ears line up with the holes in the side bars.

#### 7.9 Lower lid

![](humanoid-head/headv3/out/print/img/eye/s9.jpg)

- The lever with the round post goes on the **nose side**, pointing backwards.
- Raise it straight up. Its ears go **between** the upper lid's ears and the side bars.

#### 7.10 Two lid pins

![](humanoid-head/headv3/out/print/img/eye/s10.jpg)

- Push an **8 mm** pin in from the outside of each side bar, through lower lid, then upper lid. It must stop before it touches the eye.
- **Glue in the side bar only.** Both lids must turn freely on the pin.

#### 7.11 Check before Step 8

![](humanoid-head/headv3/out/print/img/eye/s11.jpg)

- Eye turns left and right and nods up and down with no scraping.
- Both lids swing by hand over the eye without touching it.
- The yoke arm and tilt rod hang loose for now. They are connected in Step 9.

### Step 8 Lid drive (left shown, from behind)
![](humanoid-head/headv3/out/print/img/explode_09.jpg)

#### Close-ups
![](humanoid-head/headv3/out/print/img/detail_09_1.jpg)

Shown: 2 x servo screw (from the body side); 2 mm pin, 10.5 mm, glue in LidUpArm; 2 mm pin, 6 mm, glue in LidUpArm.

![](humanoid-head/headv3/out/print/img/detail_09_2.jpg)

Shown: 2 mm pin, 6.5 mm, glue in LidUp; 2 mm pin, 12 mm, glue in LidLow.


### Step 9 Eyes onto Core

**The screws go in from the outside**, through the four holes in the eye frame's flat plate, into inserts in the side of the Core: 4 x M3x8 per side. The close-ups below are older and still show them coming from inside the Core: use their hole positions only.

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
The shell is now two halves, Cortex_L and Cortex_R; the pictures still show the older one-piece shell, with the same 10 skeleton screws. Three more M3x8 join the halves on the centre line. The close-ups show 4 of the 10 screws (lower back, cheekbone, upper back); the roof pair and the rest follow the same pattern: screw through the tab, beside the strut boss, into an insert.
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
| Eyes | EyeFrame x2 9, 8, 8 - Eye x2 8.5, 8.5, 8, 7, 7 - TiltBar 12, 12 - LidUp x2 6.5 - LidLow x2 12 - LidUpArm x2 10.5, 6 |
| Forehead | BrowArm x2 7.5 - BrowLink x2 7 - BrowSlider x2 9 - BrowCArm 6.5 - BrowCLink 7 - BrowCSlider 7.5, 7.5 - Eyebrow x2 9 |

## How the joints are held
- Modules (Base, Core, eye frames, Forehead, cheeks, Cortex): M3 screws into inserts. No tabs or clips; hold each module in place while you start its screws.
- Eye unit: slides onto a tongue. Tilt rods: M2 metal rod ends on glued 2 mm pins. Smile drives: pinned joints.
- Face plates: hex boss in a hex recess, so one screw holds each boss and the plate cannot turn.
