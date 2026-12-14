# Motion decode — how the original moves, and what that means for our design

Purpose: design every mechanism from the **motion it must produce**, then place motors and build the frame around the pivots and guides. Do not place parts to match the drawing's outline. The v2 skeleton (`husk_skeleton_viewer.html`) is kept only as a **layout reference**, because its mechanisms were placed to match the sketch, not derived from function.

Evidence: the bare-skeleton screen recording (94 s). Windows were chosen automatically for a quiet camera with local motion (`analysis/motion_track.py`, plus phase-correlation screening). Tags: [O] observed in a quiet-camera window, [I] inferred, [?] open.

## 0. Limits of the footage
- Automatic motion decomposition (feature tracking, camera removal, clustering of trajectories) **failed on this clip**. It is a handheld screen recording of a phone video: after a homography fit, residual camera motion is still 100–300 px, larger than the face motions. The tool is kept for tripod footage.
- I used instead short **frame pairs in which the camera moved less than 1.5 px between frames**, compared per region against rigid neighbouring parts. This gives reliable *direction and topology* of motion, but only rough amplitudes.
- **A 1–2 minute tripod clip, front and side, ideally slow-motion, would let the tracker give real amplitudes, speeds and coupling.** It is the highest-value missing input.

## 1. The big finding: the jaw is grounded and the skull moves
[O] In two separate quiet windows (80.3→80.5 s and 82.65→82.72 s), the **base plate, the two micro servos on the base and the lower-lip hex cluster stay fixed** while everything above rises, opening the mouth gap.
[O] At about 50 s the whole head rocks strongly. In an earlier clip the chin cup rests on the table.
[I] So the lower jaw is the **ground link**, fixed to the stand, and **the skull pivots on the jaw hinge**, lifted by the single standard-size servo. That explains why only one servo is large: it carries the skull's weight, about 1 kg at roughly 60 mm, or about 0.6 N·m.
Why it is a good design:
- The chin never moves, so the head looks planted. Opening the mouth also tilts the head back slightly, as real people do.
- Gravity preloads the hinge closed, which removes backlash at the lips.
- The heavy parts (eyes, brows, rack) ride on the big servo, and the lower-lip servos can stay fixed on the base, so their cables never flex.

**Design consequence for us:** the frame's root is the base and jaw. The skull is one rigid module on a hinge with bearings and a standard servo. Hinge position and a counterbalance spring are the first engineering decisions. A spring can cut the servo's static load to near zero and lets a smaller servo run faster. Plan G2 bench tests still apply.

## 2. Brows and forehead: crank-slider carriages on brass-rod guides
[O] Pairs of vertical brass rods with printed blocks riding on them. Each brow arc (curved band over the eye) connects to a Y-shaped glabella plate at its inner end and, through a short link, to a slider at its outer end. Servos sit at the top of the skull. 41.1→41.3 s shows the arcs and the glabella moving.
[I] There are three carriages: glabella (shared inner ends), outer L and outer R. Each is driven by a micro servo above through horn plus link, which is a crank-slider. Three actuators give raise, frown (centre down), sad (centre up with outers down) and asymmetric brows.
Why it is a good design: the travel is a straight vertical line, the servos sit in the skull dome where there is space, and the guide rods double as structure.

**Our design:**
- **Bushing ratio:** 2 × Ø3 mm brass rods per carriage running in brass-tube bushings with a bushing length-to-spacing ratio of at least 1.5. This avoids the lock-up described in the creator's comment thread.
- **Pin and slot:** each arc is fixed to its carriage with one pin plus one slot, so the arc can tilt without binding.
- **Travel:** roughly ±8 mm vertical. [?] to be measured.

## 3. Eyes and lids
[O] Black hemispherical upper and lower lid shells close independently: there are half-lid squints and full blinks at 63 s and 82.8→83.0 s. The eyeballs are clear domes with **bright animated graphics** inside.
[I] The irises look like round displays (GC9A01-type 1.28" round LCD behind a lens) rather than LEDs. Part of the gaze may be rendered on screen. [?] Physical pan/tilt is seen in the drawing (rear bearing, rack servos) but not yet measured in video.
**Our design:**
- **Lids:** concentric upper and lower shells on one axle through each eye centre, each driven by a short horizontal pushrod from a servo behind, with a 0.6 mm FDM gap.
- **Eyeball:** a display-in-dome eyeball changes the eye module: no LED, a display cable through the gimbal, and about 20 g extra per eye on the pan/tilt.

## 4. Mid-face: nose and cheeks
[O] The textured nose-bridge plate has a **knuckle hinge at its lower end**. Long textured paddle links pivot on hex nodes across the cheeks.
[I] The cheek paddles are levers that lift the cheek and upper-lip-corner region. Because the skull moves relative to the grounded jaw, some cheek and lip motion may be produced passively by the skull lift alone, if links run from skull to jaw. [?] Not yet seen clearly enough to confirm. This needs the tripod clip.

## 5. Lower lip and mouth corners
[O] A lower-lip cluster of hex nodes with **small coil springs between nodes**. Thin flat textured strips run from the cluster up and back. Two micro servos lie horizontally on the base with their outputs facing sideways. A large C-shaped arm runs down the side.
[I] The two base servos shape the lower lip (L/R, curl or pout), and the springs keep the cluster loaded and quiet. The strips connect the grounded lip cluster to the moving skull, so **skull lift stretches and bends the lips automatically**: secondary motion with no extra servo.
**Our design:** lip cluster nodes on M2 pins with a spring return. Flexure strips in PETG, to be tested with coupons at 1.0 / 1.5 / 2.0 mm × 6 / 8 mm. The strips must be anchored so skull travel puts them in bending, not compression, to avoid buckling. Their anchor points are found by kinematic synthesis once the hinge is fixed.

## 6. Neck
[O] The whole head rocks and tilts, and stands on a base with curved legs. [?] Whether a separate neck servo exists, or whether this is the skull-lift servo plus hand motion, is unresolved.

## 7. Method from here (motion-first)
For each module:
1. **Target motion:** output points, path, travel, speed and coupling.
2. **Mechanism choice:** crank-slider, four-bar or five-bar, chosen for transmission angle, linearity and backlash.
3. **Actuator placement:** where it has space and a short, stiff load path, and keeps cables still.
4. **Frame:** carries only those pivots and guides.
5. **Verification:** kinematics and torque checked in the harness, then a clearance sweep.
6. **Print and bench:** print the module and test it.

Module order, which follows the load path:
1. **Base + grounded jaw + skull hinge + lift servo + counterbalance.** This is the root of the frame.
2. **Lower lip and corners with strips and springs.** These depend on where the hinge is.
3. Brows on slider carriages.
4. Lids and eyes, including choosing a display or LED eye.
5. Cheeks and nose.
6. Plates.
