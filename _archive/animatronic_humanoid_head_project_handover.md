# Animatronic Humanoid Head --- Project Handover & Engineering Brief

**Prepared:** 8 December 2026\
**Purpose:** Context handover for Google AI Studio or another
engineering assistant.

## 1. Project objective

Design and build an expressive, human-scale animatronic humanoid head
inspired by DeepFriedProps' **Valentine** and **Husk** builds. It will
be the physical face of a conversational AI system, combining
speech-synchronised mouth movement, expressive
eyes/eyelids/brows/cheeks, head movement, voice interaction and
lightweight vision.

The user already has **PolyAI Dialog RSN1** voice capability and a
lightweight vision model available or planned. Integrate with these
rather than assuming a new AI stack is needed.

The user wants to develop an **independent reverse-engineered design in
parallel** with DeepFriedProps' planned subscriber kit. Do not simply
wait for the kit or assume it has already been released.

Priorities: expressive range; robust repeatable motion; strong natural
jaw articulation; modular/serviceable construction; practical 3D
printing; safe AI integration.

**Budget is not confirmed.** A previous assistant floated
£1,000--£2,500, but the user did not confirm it. Do not treat this as an
approved budget. Confirm before creating a purchasing plan.

## 2. Known equipment and constraints

-   3D printer: **Bambu Lab X2D**.
-   Original blueprint references a 0.4 mm hardened nozzle. Verify the
    actual nozzle, build volume and material capability before final
    print settings.
-   Voice: **PolyAI Dialog RSN1**.
-   Vision: lightweight model available/planned; exact model, camera and
    host computer are unconfirmed.
-   Original controller candidate: ESP32 / ESP32-S3.
-   Intended scale: human-scale head. A table/bench-supported
    demonstration has been discussed; final support (table stand,
    pedestal, torso, etc.) is undecided.

## 3. Reference project and source findings

### DeepFriedProps

-   Initial Instagram reference:
    https://www.instagram.com/p/DgXn6a8BQwJ/
-   Two videos the user asked to inspect:
    -   https://www.instagram.com/p/DePQomgipds/?hl=en
    -   https://www.instagram.com/p/DcRF-QkirKg/?hl=en
-   Official YouTube channel: https://www.youtube.com/@deepfriedprops

**Access limitation:** Instagram blocked direct playback in the previous
assistant's browser environment. The assistant has NOT watched or
frame-analysed those two videos or all videos on the account. Do not
claim otherwise. The user can upload clips/screen recordings for
frame-by-frame analysis.

### Important user observation about the jaw

The user reports that in videos where the head rests on a table, the
mouth opens forcefully enough that the **upper head appears to lift or
rock with each spoken word**.

This is a critical performance clue, but its cause is unknown. Possible
explanations include jaw reaction torque, head centre of gravity/support
contact, compliant mounting, or a coupled structure. It does not prove
that the upper skull is intentionally actuated. Side/rear footage and
visible support points are needed to distinguish deliberate articulation
from whole-head rocking, flex or camera perspective.

Engineering implication: jaw actuator, hinge geometry, frame stiffness,
centre of gravity, table/pedestal support and vibration isolation must
be considered together. Do not copy instability as an expression.

### Patreon and planned kit

Relevant creator pages: - Membership:
https://www.patreon.com/deepfriedprops/membership - Husk Mk.2 prototype
drawing:
https://www.patreon.com/deepfriedprops/posts/husk-mk-2-165820896 -
Valentine Mk.2 progress:
https://www.patreon.com/deepfriedprops/posts/valentine-mk-2-166823653 -
Valentine Mk.2 ramble:
https://www.patreon.com/deepfriedprops/posts/valentine-mk-2-170079172 -
"New Plates":
https://www.patreon.com/deepfriedprops/posts/new-plates-176070132 -
"FIRE": https://www.patreon.com/deepfriedprops/posts/fire-169488662

The user supplied a comment exchange from the **New Plates** post: - A
commenter asked whether subscribers could get STL files, a BOM and build
instructions. - DeepFriedProps replied that files were not currently
available to subscribers because they were disorganised, but the creator
planned to develop a kit with files and a guide that would be available
to subscribers.

**Meaning:** a subscriber kit with files and a guide was planned. The
comment does not establish release date, price, exact contents,
licensing, or whether it includes editable CAD/STEP/Fusion source, STL
meshes, full BOM, wiring, firmware or complete build instructions. It
was not confirmed as available in that exchange. Re-check Patreon before
making any current availability claim.

A public membership listing previously appeared to show a **\$7/month**
support tier and benefits including behind-the-scenes material, Q&As and
digital downloads/3D models. This does not prove complete head CAD/STLs
are included. Verify current tier details before subscribing.

### Creator's disclosed actuator/control details (dated snapshots)

-   A Valentine Mk.2 progress post reported **18 servos in the head**
    and the addition of a second 16-channel PCA9685 I2C PWM driver.
-   A later "FIRE" post described changing the jaw for reliability and
    adding **four additional jaw servos**, requiring mouth/lower-nose
    servo repositioning. The creator described a planned configuration
    of **22 motors in the head plus 3 in the neck (25 total)**. This is
    a stated plan/update, not proof that all 25 were installed and
    operating.
-   A commenter suggested serial-bus servos and pose capture via servo
    feedback. The creator replied that they had not heard of serial-bus
    servos and would investigate. This does not show that the creator
    adopted them.
-   A controller-testing post mentioned FlySky FS-i6 and Pololu Maestro,
    later moving away from Maestro and using Bottango animation. Treat
    as historical experimentation, not necessarily the current stack.

### Technical drawing

The Patreon post "HUSK MK.2 PROTOTYPE V.1" appears to show multiple
technical views and lower facial mechanism detail. Previously noted
visible dimensions included 163.21 mm, 221.88 mm and 194.71 mm, but
their references and meaning were not established. Do not treat them as
overall head dimensions without inspecting the drawing. A drawing is not
the same as downloadable editable CAD or a complete STL kit.

## 4. Original blueprint --- proposal, not validated engineering

The user supplied `segmented_animatronic_head_blueprint.md`. It is an
initial proposal. Its use of the word "validated" must not be accepted
as proof. Reassess actuator sizing, kinematics, power, materials and
channel count independently.

### Proposed mechanical arrangement

-   Segmented rigid outer face plates, roughly 16--18 pieces.
-   Static forehead/cranium plus moving brow, eyelid, cheek,
    nasolabial/upper-lip, lower cheek/jaw-side and chin elements.
-   Dual spherical eyeballs with illuminated cyan iris rings.
-   Independent upper and lower eyelids.
-   Internal structural skull chassis.
-   Neck yaw, pitch and roll.
-   Rigid central spine/column to carry head weight.
-   Pushrods and ball links for neck movement.

Initial eye-spacing reference: **63 mm IPD**, eyes at ±31.5 mm from
centreline. This is a starting proportion, not a locked dimension.

### Original actuator concept

The source calls this an "18-DOF architecture" but enumerates M01--M17,
with M18 optional:

  ID         Zone               Function                                      Qty
  ---------- ------------------ ------------------------------------------- -----
  M01        Eyes               Horizontal gaze, initially ganged               1
  M02        Eyes               Vertical gaze, initially ganged                 1
  M03--M04   Upper eyelids      Blink/wink/wide-eye                             2
  M05--M06   Lower eyelids      Squint/micro-expression                         2
  M07--M08   Inner brows        Furrow/inner lift                               2
  M09--M10   Outer brows        Arch/surprise/scepticism                        2
  M11--M12   Cheeks/upper lip   Smile pull/sneer                                2
  M13        Jaw                Main mouth open/close                           1
  M14        Lower lip/chin     Lip curl/articulation                           1
  M15        Neck               Yaw                                             1
  M16--M17   Neck               Two proposed pitch/roll pushrod actuators       2
  M18        Eyes (optional)    Independent convergence/pan                     1

Count actual independent axes before calling it 18 DOF. Ganged eye axes
are not independent. Two neck pushrods do not automatically produce
independent pitch and roll without defined linkage geometry.

Original candidate examples: - EMAX ES08MA II / MG90S micro servos for
eyes, eyelids and brows. - JX PDI-1181MG or MG90D for cheek/upper lip. -
DS3225MG-class high-torque servos for jaw and neck.

These are candidates only. Do not purchase based only on advertised
stall torque.

### Original electronics proposal

-   ESP32-S3 DevKitC.
-   2 × PCA9685 16-channel PWM boards, distinct I2C addresses, up to 32
    PWM outputs.
-   GC9A01 round displays or WS2812B LED rings for eyes.
-   Separate actuator and logic power.
-   Host PC/Raspberry Pi-class computer for voice/vision, sending
    targets to the ESP32.

**Correction:** PCA9685 is a PWM signal generator, not a feedback servo
controller. Standard PWM hobby servos generally do not report actual
shaft position, load or temperature. Plan calibration, mechanical end
stops, fault detection and safe startup explicitly.

The source suggested a 5--6 V, 20 A actuator supply. This is only a
preliminary guess. Calculate current from selected actuators, realistic
simultaneous loading, wiring, connectors, fusing and duty cycle. Do not
size by average current alone.

### Original printing/mechanical suggestions

-   PETG-CF or ASA for structural chassis/brackets/gears.
-   PLA or ABS/ASA for cosmetic face plates.
-   0.12--0.16 mm layers and four wall loops for selected parts.
-   608ZZ bearings for larger pivots; MR105ZZ/MR63ZZ for small pivots.
-   M2/M3 threaded rods, clevises/ball links, heat-set inserts and
    machine screws.
-   Springs to counterbalance forward centre of gravity.

These are starting points, not validated specifications. Account for
layer orientation, creep, fatigue, temperature, print anisotropy,
bearing-seat tolerances and cyclic loads. Test printed load-bearing
parts before use.

### Original software proposal

``` text
Host computer
  PolyAI Dialog RSN1 audio -> phoneme/viseme extraction
  Camera + lightweight vision -> face/gaze tracking
                     |
             motion targets over serial
                     |
             ESP32-S3 motion controller
             - filtering/interpolation
             - safety limits
             - actuator interface
```

The initial idea was to extract jaw-open, lip-wide and lip-pucker from
generated PCM/phoneme timing; track the user's face/eyes; let eyes lead
head movement; smooth motion; and clamp each axis to calibrated safe
limits. These are sensible directions, but exact models, rates,
protocols and hardware remain open. Prefer actual speech/phoneme timing
over simple volume-based jaw motion.

## 5. Priority engineering problem: jaw and upper-head behaviour

Treat the jaw as a primary structural subsystem, not a cosmetic add-on.

Before choosing motors or finalising the skull, establish: 1. Jaw hinge
location and axis. 2. Required mouth opening angle and vertical travel.
3. Moving jaw/lower-face mass and centre of gravity. 4. Actuator
mounting envelope. 5. Linkage geometry and mechanical advantage through
full travel; avoid toggle/dead-centre conditions. 6. Whether one
actuator, multiple actuators or a mechanically synchronised arrangement
is justified. 7. Whether upper skull is rigidly fixed or intentionally
compliant/articulated. 8. Reaction loads into skull frame and
table/stand. 9. Mechanical stops and pinch-point protection. 10. Duty
cycle, speed, repeatability, noise, backlash and heat during speech.

### Jaw design rules

-   Do not select an actuator from stall torque alone. Obtain
    torque/speed/current/thermal/duty-cycle data.
-   Estimate torque from moving mass, centre-of-gravity offset and
    linkage geometry; add a justified safety factor.
-   Support the hinge structurally. Do not use the servo output shaft as
    the only bearing.
-   Use stiff mounts and supported pivots.
-   Do not rely on flexible printed parts for high-cycle load paths.
-   Size counterbalance springs only after measuring jaw mass and
    gravity torque.
-   Multiple actuators driving one jaw require synchronisation and
    load-sharing strategy. Avoid two position servos fighting each
    other.
-   Determine whether observed head rocking is intentional or an
    unwanted reaction.

**First prototype:** bench-mounted adjustable jaw/upper-skull rig, not
the complete face. Measure opening angle, force/torque proxy, current,
speed, temperature, frame deflection and vibration over repeated
speech-like cycles.

## 6. PWM versus serial-bus actuators

The creator has publicly mentioned PCA9685 PWM boards. The independent
design need not copy this.

### PWM hobby servos

Pros: inexpensive, common, simple.\
Cons: usually no position/load/temperature telemetry; harder
calibration/fault detection; commanded position does not prove achieved
position.

### Serial-bus smart servos

Worth evaluating. Depending on model they may provide
daisy-chain/shared-bus wiring, IDs, position feedback,
voltage/temperature/load telemetry and pose capture from readback.

Caveats: - capabilities differ by model; - protocol, voltage, baud rate
and adapter must match; - some are not readily back-drivable by hand; -
feedback does not remove backlash or mechanical compliance; - shared bus
needs robust addressing, timeouts and fault handling.

Candidate families previously discussed (not selected): **Feetech
STS/SMS** and **Dynamixel XL330**. Compare exact models for torque at
actual voltage, speed, dimensions, resolution, feedback fields,
supported modes, duty limits, stall protection, protocol, library
support, availability and price. Do not assume every model supports
current/torque control.

### Pose teaching

Manual posing plus feedback capture is attractive only if actuators are
back-drivable and expose position readback. Alternatives: software
sliders/knobs, disengageable linkages, a back-drivable teaching rig, or
command-and-readback pose capture. Bottango is worth investigating as an
animation authoring option, but do not assume it supports the final
selected smart-servo protocol.

Separate software into: 1. AI/voice/vision interpretation; 2. expressive
motion planning/animation; 3. deterministic actuator control and safety.

Expose logical channels (jaw, brows, eyes) rather than hard-coding AI
logic to servo IDs. Keep actuator mapping, direction, limits, offsets
and curves in a calibration/config file.

## 7. Suggested system architecture

``` text
[Host computer]
  PolyAI audio -> phoneme/viseme timing ----┐
  Camera/vision -> face/gaze target --------┤
  Conversation/emotion -> expression intent┤
                                            v
                             [Expression & Motion Engine]
                             - blend gaze, speech, emotion
                             - pose library/keyframes
                             - timing/easing/constraints
                             - priority arbitration
                             - per-axis calibration
                                            |
                                  serial/USB/etc.
                                            |
                             [Real-time Motion Controller]
                             - fixed-rate interpolation
                             - watchdog/comms timeout
                             - limits/rate limits
                             - emergency stop
                             - telemetry/faults
                                            |
                             [Actuator bus/interface]
                                            |
                             face and neck actuators
```

Use separate, properly fused actuator and logic power. Never route high
servo current through the microcontroller board. Establish
grounding/isolation from the chosen topology. Include physical emergency
stop or master actuator power cut-off, protected wiring, strain relief,
accessible connectors and safe power-up.

An ESP32-S3 may remain suitable, but select it only after confirming bus
electrical requirements, timing, actuator count, library support and
fail-safe behaviour.

## 8. CAD conventions and starting dimensions

Original blueprint proposals: - origin `(0,0,0)` at centre of skull neck
pivot; - eyes at X = ±31.5 mm (63 mm IPD); - nominal 2--3 mm gaps
between plates; - minimum 2 mm inter-plate clearance through full
travel; - plates at least 2.5 mm proud of internal mechanism.

These are starting conventions only. Derive actual head size, eye
diameter, plate thickness, gaps and pivots from reference proportions
and collision testing.

Use a parametric CAD model with a master skeleton; separate skull frame,
jaw, eyes, eyelids, brows, cheek/lip modules and neck; named joint
axes/travel limits; actuator envelopes; replaceable mounts; fastener
access; and motion/collision checks across full travel.

Design for serviceability: replace actuators without dismantling the
entire face wherever practical.

## 9. Safety and validation

This is a high-force moving mechanism near fingers and face surfaces.
Minimum requirements: - physical emergency stop / actuator power
isolation; - software travel, speed and acceleration limits; -
independent mechanical stops; - safe startup with outputs disabled until
calibrated; - watchdog and communication-loss behaviour; -
current/thermal monitoring where available; - fused branches, correctly
rated wires/connectors; - strain relief and protected moving cable
paths; - pinch-point guarding/safe access procedures; - supervised
testing and securely clamped fixtures.

Test in stages: 1. unloaded actuator; 2. single joint with real linkage;
3. jaw rig under realistic load; 4. one facial module; 5. coordinated
multi-axis test; 6. full head on secure stand; 7. long-duration
speech-like duty cycle; 8. AI integration after mechanical safety is
stable.

Log commanded/measured position, current/load, voltage, temperature,
faults and timestamps. Record front, side and rear test videos.

## 10. Open questions --- do not invent answers

1.  Confirm total budget and whether it includes host computer, camera,
    PSU, materials and finishing.
2.  Confirm final support: table stand, desk clamp, pedestal, torso,
    etc.
3.  Confirm target dimensions and exact appearance.
4.  Confirm continuous conversation duty cycle versus short demos.
5.  Identify exact voice output interface and availability of
    timestamped phonemes/visemes versus PCM only.
6.  Identify vision model, host computer and camera.
7.  Decide ganged versus independently controlled eyes.
8.  Prioritise facial DOFs for first functional version.
9.  Obtain the Instagram clips; assistant has not been able to play
    them.
10. Re-check Patreon kit status and contents before subscribing.
11. Determine whether the planned kit includes editable CAD, STL only,
    BOM, wiring, firmware and assembly guide.
12. Choose PWM or exact serial-bus models only after comparison and
    bench test.
13. Decide whether upper-head movement is desired expression or unwanted
    rocking.
14. Verify printer specifications and material constraints.

## 11. Recommended next work plan

### Phase A --- Evidence and requirements

Collect user-uploaded clips, especially side/rear jaw views. Build a
frame-by-frame reference sheet (neutral, opening, max opening, closing,
eye/brow states, head movement). Separate visible facts from inferred
mechanisms. Set dimensions, support, duty cycle, budget and expression
requirements.

### Phase B --- Actuator decision

Compare PWM and smart serial candidates against calculated loads.
Bench-test candidate jaw actuators for force, speed, current, heat,
noise, backlash, repeatability and feedback/pose capture. Select
controller and power architecture only after tests.

### Phase C --- Jaw demonstrator

CAD an adjustable jaw/upper-skull fixture. Test actuator and linkage
arrangements. Verify frame stability and understand any rocking. Freeze
jaw geometry only after measured validation.

### Phase D --- Facial modules

Build eyes/gimbals, eyelids, brows and cheek/upper-lip modules as
independent assemblies. Validate collision-free travel and plate gaps.
Separate cosmetic shells from load-bearing mechanisms.

### Phase E --- Neck and integration

Design neck support around measured head mass and centre of gravity.
Size actuators, bearings, frame, wiring and power from calculated loads.
Add E-stop, fusing, watchdogs and limits before autonomous operation.

### Phase F --- AI expression

Implement speech-to-viseme timing from PolyAI output, gaze tracking,
smooth eye-leading-head behaviour, expression blending and pose/keyframe
authoring. Keep deterministic motion control between AI and actuators.

## 12. Instructions to the next AI assistant

Act as a multidisciplinary robotics/mechatronics design partner:
mechanical engineer, embedded-control engineer, CAD planner and
prototyping advisor.

**Challenge this brief; do not blindly repeat it.** - Separate confirmed
creator statements, user observations, original-plan proposals and your
own inferences. - Never invent what is in inaccessible Instagram
videos. - Never claim the creator kit/CAD is available unless
verified. - Do not treat £1,000--£2,500 as confirmed. - Do not select
servos using stall torque alone. - Calculate loads, power, duty cycle
and safety margins. - Identify contradictions and missing dimensions
before final CAD. - Prefer small, instrumented prototypes over premature
full-head CAD. - Keep the design modular and maintain a BOM and revision
history.

For each major recommendation state: evidence/requirement;
assumptions/unknowns; calculations/data needed; validation test; risks
and alternatives.

For CAD/code, provide complete reproducible files, explicit units,
coordinate conventions, actuator/channel maps, calibration parameters
and test procedures. Do not call untested geometry/code
production-ready.

**Immediate priority:** develop the jaw/upper-skull mechanical
demonstrator and verify actuator options while collecting reference
clips and dimensions. Design the rest of the head around a proven jaw
mechanism.
