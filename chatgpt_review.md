Engineering review: turning the plan into buildable CAD and STLs
The key decision is this: we should start modelling immediately, but we should not yet commit to a fully detailed, print-ready head. We can build the parametric skeleton, mechanical interfaces, facial layout and first jaw prototype now. The final geometry must remain adjustable until the actuator and linkage tests establish the real dimensions.

I want to be clear about one limitation: the actual Gemini plan and sketch files aren't currently exposed to me as readable attachments in this turn. I can continue from the project context and the earlier review, but I won't invent drawing dimensions or claim to have checked individual sketch measurements. If you reattach the plan and sketches, I can do a proper line-by-line dimensional audit.
1. What I would approve, change and defer
Area	Engineering decision	Why
Parametric CAD workflow	Approve	We need one editable master model, not disconnected STL parts.
Full head shell	Start as a simplified envelope	Internal mechanisms and service access must determine the final shell.
Jaw mechanism	Prototype first	It is a high-load, high-motion mechanism and may determine the whole head architecture.
Eye mechanisms	Model as independent modules	Eye movement, eyelids and access need separate adjustment.
Servo positions	Use adjustable mounting interfaces	Do not freeze servo locations before testing actual actuators and linkages.
Neck	Model the mounting interface now; defer detailed neck	Head mass, centre of gravity and reaction loads are not yet known.
Cosmetic detail	Defer fine detail	It risks consuming time before the underlying geometry is proven.
Final STLs	Defer until assembly and motion checks pass	An STL can be dimensionally accurate but mechanically unusable.
The important research distinction is that DeepFriedProps' published material establishes that the creator has experimented with complex multi-servo heads, including an 18-servo head configuration and a later discussion of a planned 22-servo head plus three neck motors. It does not establish that our mechanism should use the same actuator layout. The creator's planned subscriber kit is also not a currently verified source of complete CAD files.

Our design should be based on what the mechanism needs to do, not on copying an assumed servo count.
2. The CAD system we should create
I recommend a single parametric master assembly with separate component files. Fusion 360 is a suitable choice because we need editable sketches, constraints, joints, parameters and an assembly hierarchy. If Gemini is producing OpenSCAD or another CAD scripting workflow, it should still follow this same architecture.
Proposed CAD assembly tree
HUMANOID_HEAD_MASTER
00 — Master skeleton and datums

Coordinate system, centreline, eye line, jaw pivot, skull envelope
01 — Structural chassis

Spine, cross-braces, mounting rails, bearing supports
02 — Jaw and lower face

Jaw carrier, pivot, linkage, actuator mounts, stops
03 — Eyes and eyelids

Eye carriers, pivots, eyelid leaves, linkages
04 — Brows and expression mechanisms

Independent adjustable mechanisms
05 — Outer shell and face plates

Removable cosmetic panels and service openings
06 — Neck and mounting interface

Load-bearing interface, cable route, future neck motion
07 — Fasteners, bearings and actuator envelopes

Real hardware models, clearances and collision checks
Establish the master coordinate system first
Do not begin by modelling individual facial parts from arbitrary sketch planes.

Set:
- X: left to right, with X=0 on the head centreline.
- Y: front to back, with a clearly documented front datum.
- Z: vertical, with a defined skull or neck mounting datum.
- Symmetry plane: the X=0 plane.
- Eye datum: a master horizontal plane defining eye centre height.
- Jaw pivot datum: a master axis that can be adjusted without rebuilding the whole model.
- Neck interface datum: the mechanical mounting plane at the base of the head.
Create named user parameters for every major dimension. For example:
Parameter	Purpose
head_width	Overall external width
head_depth	Overall front-to-back envelope
head_height	Skull envelope above neck interface
eye_spacing	Distance between eye centres
eye_diameter	Eye assembly size
jaw_pivot_x/y/z	Jaw pivot location
jaw_open_angle	Maximum design opening angle
jaw_link_length	Adjustable linkage length
servo_mount_spacing	Actuator mounting interface
shell_wall	Nominal shell thickness
service_clearance	Minimum access allowance
These are parameter names, not proposed dimensions. Populate them from verified measurements and actual hardware.

Critical rule: no major facial component should contain an unexplained hard-coded dimension that duplicates a master parameter.
3. The jaw: the first mechanism to engineer
This should be our first physical prototype, before we build the full skull.

Your observation of the Instagram videos is important: you report that the mouth opens forcefully enough that the upper head appears to lift or rock when the head is sitting on a table. We have not independently inspected those videos, so we should treat that as an observed behaviour to reproduce and investigate—not proof of a particular internal mechanism.

There are two separate engineering questions:
1. How do we create the required jaw opening, speed and force?
2. Why does the upper head move when the jaw actuates?
The second could be a reaction-force effect, a particular pivot arrangement, a coupled linkage, or movement of the whole assembly against its support. We must not assume the upper skull has its own actuator.
15
Model these parts as separate components
1. Fixed upper structural frame.
2. Lower jaw carrier.
3. Jaw pivot shaft.
4. Two pivot supports or bearings.
5. Actuator mounting bracket.
6. Actuator horn or crank.
7. Adjustable connecting link.
8. Mechanical opening stop.
9. Mechanical closing stop.
10. Replaceable linkage attachment points.
The jaw should be supported by a proper pivot shaft and bearing arrangement, not by the servo output shaft alone. The servo should drive the jaw through a linkage.
Why the linkage matters
A servo's advertised stall torque is not a safe continuous operating torque. The jaw mechanism must be designed around the actuator's usable operating torque, supply voltage, thermal limits, duty cycle, speed and the geometry of the linkage.

The effective force also changes through the movement. A linkage that is powerful near the closed position may have poor leverage near maximum opening, or vice versa.

We therefore need to calculate the required torque at multiple jaw angles—not just at the closed position.
Immediate CAD deliverable: a testable jaw rig
Build a small assembly containing only the jaw pivot, jaw arm, actuator placeholder and linkage. It should allow us to change:
- Pivot location.
- Actuator location.
- Actuator horn radius.
- Link length.
- Jaw attachment point.
- Maximum opening angle.
Run a motion study through the full range. Check for dead-centre positions, linkage inversion, collisions and poor leverage.

Do not print the whole head until this rig works. Print the jaw carrier, pivot supports, actuator bracket and linkage first. Use inexpensive replaceable pins or bolts during testing.
4. Design around real actuators, not guessed servo dimensions
The research points towards serial bus servos as a promising option for this build. They can provide position feedback and, depending on the model, additional telemetry. They can also make it easier to record and replay poses. However, a serial bus does not automatically make a servo more powerful, quieter, more backdrivable or safer.

The earlier research identified Feetech STS-series and Dynamixel XL330-family actuators as candidates worth investigating. Treat them as candidates, not selected parts.

Before designing a servo pocket, obtain the exact manufacturer's mechanical drawing and verify:
- Overall dimensions and mounting-hole positions.
- Output spline or horn interface.
- Rated operating voltage.
- Operating torque and speed at the intended voltage.
- Continuous or allowable load limits, where specified.
- Backlash and repeatability.
- Temperature limits and feedback capabilities.
- Communication protocol and electrical interface.
- Whether the servo can be replaced without dismantling the face.
Do not use a generic servo-shaped block as a substitute for a real actuator model. Import the manufacturer's STEP file if available. If not, build a simplified parametric envelope from the manufacturer's drawing and label it clearly as an envelope model.
Servo mounting design
Each actuator mount should have:
- Two or more positive locating features.
- Accessible fasteners.
- A way to adjust position during prototyping.
- Adequate clearance for the cable and connector.
- A replaceable mount or insert if the actuator changes.
- A load path into the structural chassis rather than a thin cosmetic shell.
Where practical, use slotted adjustment holes in the prototype brackets. Once the geometry is proven, replace the slots with accurately located mounting holes.
Power and control must be designed alongside the CAD
A multi-servo head can draw substantial current, especially when several actuators accelerate or hold position simultaneously. Do not plan to power all actuators from the controller board.

Keep the following conceptually separate:
- Logic and communications power.
- Actuator power distribution.
- Protective fusing.
- Emergency power isolation.
- Cable routing and strain relief.
- Controller and bus access.
The CAD should reserve physical space for connectors, cable bends, access to fasteners and removable electronics trays. A design that fits all the motors but leaves no way to plug them in is not a finished design.
5. Eye, eyelid and expression modules
Once the jaw rig is validated, the next CAD modules should be the eyes and eyelids.
Eyes
Create a replaceable eye carrier that allows adjustment of:
- Horizontal gaze.
- Vertical gaze.
- Eye spacing.
- Eye projection relative to the face.
- Mechanical stops.
- Cable routing.
Keep the left and right eye assemblies separate in the CAD tree, even if they share the same geometry. This allows mirrored parts but independent positioning and calibration.
Eyelids
Model the upper and lower eyelids as separate moving parts. Check the full movement against the eye surface and the surrounding face shell.

Do not design eyelids as thin cosmetic flaps attached directly to servo horns. They need supported pivots or linkages, controlled end stops and enough clearance to avoid scraping the eyeball.
Brows and mouth corners
These are lower priority than the jaw and eyes. Their mounts should be included in the chassis layout, but their detailed mechanisms can wait until the main facial geometry is stable.
6. Printability: design the parts for the Bambu printer
The printer's build volume, material limits and nozzle configuration must be confirmed against the actual machine profile before we split the head into printable sections. The earlier project information referred to a 256 × 256 × 260 mm build envelope and a 0.4 mm hardened nozzle; I would verify those values rather than treating them as a manufacturing guarantee.

For FDM parts, these are sensible starting points for prototypes, not universal final tolerances:
Feature	Initial design allowance
General moving-part clearance	0.3–0.5 mm per side
Close-fitting printed alignment feature	0.15–0.25 mm per side, test first
M3 clearance hole	Approximately 3.2–3.4 mm
M4 clearance hole	Approximately 4.2–4.4 mm
M3 heat-set insert pilot	Manufacturer-specific
M4 heat-set insert pilot	Manufacturer-specific
Actual fit depends on filament, orientation, shrinkage, calibration and feature geometry. Print a small tolerance coupon before applying one clearance value throughout the project.
Structural print rules
- Do not rely on thin printed threads for frequently serviced joints.
- Use heat-set inserts or captured nuts for repeated assembly.
- Use metal shafts and bearings at high-load pivots.
- Avoid placing layer lines across highly loaded pivot ears or thin brackets.
- Use fillets around structural transitions.
- Use ribs and boxed sections to resist bending.
- Keep cosmetic panels removable.
- Avoid large unsupported internal cavities that cannot be inspected or assembled.
- Split parts at natural mechanical and cosmetic boundaries, not just where they fit on the build plate.
For the jaw supports and actuator mounts, consider printing several orientations and testing them under load. A bracket that looks strong in CAD can fail along a layer interface.
Do not make the entire head a single shell
The head should be divided into:
- Structural chassis.
- Left and right shell panels.
- Removable rear access panel.
- Faceplate or mask sections.
- Lower face/jaw cosmetic covering.
- Eye and eyelid access panels.
This makes servicing, printing and later redesign much easier.
7. CAD validation gates before exporting STLs
A model is not ready for printing just because it looks right on screen.
Gate	Required check	Pass condition
1. Geometry	Dimensions and constraints	No unexplained dimensions; sketches fully constrained where appropriate
2. Assembly	Interfaces and fasteners	Parts locate without forced bending or guessed alignment
3. Motion	Jaw and facial travel	Full movement without collision or linkage singularities
4. Hardware	Actuator and bearing fit	Exact models or verified envelopes fit
5. Serviceability	Assembly and maintenance	Motors, screws and connectors can be accessed
6. Printability	Mesh and build orientation	No broken geometry, non-manifold meshes or impossible supports
7. Prototype	Physical fit test	Printed components assemble and operate as intended
Export STLs only from the validated component bodies. Keep the native parametric CAD files as the master source. Use STEP for exchange with other CAD tools and STL/3MF for printing.
8. What we can build immediately: the exact order of work
1. Create the master skeleton
   
   Build the centreline, datum planes, neck mounting plane, head envelope and eye datum. No cosmetic detail. Save the project as the master assembly.
2. Create a hardware library
   
   Import or model the exact servos, horns, bearings, shafts, fasteners, connectors and inserts under consideration. Keep candidate actuators in separate configurations.
3. Build the jaw mechanism as an independent assembly
   
   Add pivot, supports, jaw carrier, actuator mount, horn and adjustable linkage. Make all critical positions editable.
4. Run a jaw motion study
   
   Check the whole movement range, leverage, clearances and collision envelope. Calculate approximate required torque at several positions using an estimated jaw load and geometry.
5. Print the jaw test components
   
   Print the supports, jaw carrier, actuator bracket and linkage. Use real hardware for pivots and fasteners. Test fit and movement before refining.
6. Build the eye module
   
   Once the jaw envelope is established, position the eye carriers and eyelids in the master head assembly. Check collisions with the jaw and face.
7. Design the structural chassis
   
   Connect the validated modules with a rigid internal frame. Include cable routes, removable motor mounts and electronics access.
8. Design the external shell
   
   Fit the cosmetic shell around the actual mechanism. Split it into printable, removable panels.
9. Validate the complete assembly and export
   
   Check motion, service access, clearances, print orientation and mesh integrity. Export component STLs, a STEP assembly and a parts list.
9. The first prototype's acceptance criteria
Before moving on from the jaw rig, I would require the following:
- The jaw reaches the intended opening angle without binding.
- It closes consistently without relying on the servo to force the jaw against a hard stop.
- The pivot does not visibly flex or loosen under repeated operation.
- The linkage never reaches a dead-centre or over-centre condition.
- The actuator mount does not twist or crack.
- The mechanism can be assembled and disassembled without destroying printed parts.
- The actuator remains within its manufacturer's permitted operating conditions during repeated testing.
- The upper frame's movement under jaw reaction forces is understood and controlled.
The last point matters particularly for the behaviour you described. We should measure the movement of the upper frame relative to the jaw pivot and the table. That will tell us whether we need to design in controlled compliance, improve the support structure, or reproduce a deliberate rocking effect.
10. What Gemini should produce—not just describe
I would make Gemini's next deliverable a real CAD package, not another conceptual plan.
Required first CAD milestone
Start now
- Native parametric master CAD file.
- Master coordinate system and named parameters.
- Head envelope and internal datum skeleton.
- Jaw mechanism assembly with adjustable pivot and linkage.
- Exact actuator envelope models, clearly identifying unverified candidates.
- Jaw motion study and collision report.
- First prototype STL files for the jaw rig.
- STEP exports and a bill of materials.
- A list of unresolved dimensions and decisions.
Instructions to give Gemini
You can paste this directly into Google AI Studio:
Next engineering task: build the first CAD prototype
Act as a mechanical design engineer responsible for producing a manufacturable, parametric CAD model of our expressive animatronic humanoid head.

Do not produce another high-level concept plan. Begin building the CAD project.
Priority 1 — Master skeleton
Create a parametric master assembly with:
- Defined X/Y/Z coordinate system and centreline.
- Head envelope and neck mounting datum.
- Eye datum and adjustable eye spacing.
- Adjustable jaw pivot position.
- Named parameters for all major dimensions.
- Separate component files and a clear assembly hierarchy.
Do not invent missing dimensions. Mark unknowns as parameters and identify their required source.
Priority 2 — Jaw prototype
Create an independent jaw mechanism assembly containing:
- Fixed upper frame.
- Lower jaw carrier.
- Metal pivot shaft and bearing supports.
- Adjustable actuator mount.
- Actuator horn.
- Adjustable connecting linkage.
- Mechanical opening and closing stops.
- Replaceable mounting points.
Use exact manufacturer actuator dimensions where available. Otherwise use clearly labelled approximate envelope models.

Make the pivot location, horn radius, linkage length and jaw attachment point adjustable.

Run a motion study through the full jaw movement. Report collisions, dead-centre conditions, leverage changes and required actuator torque at multiple positions.

Do not assume the upper skull has a separate actuator. Investigate whether observed upper-head movement could result from jaw reaction forces.
Priority 3 — Manufacturing
Prepare a prototype version of the jaw assembly suitable for FDM printing.

Use metal hardware for high-load pivots and shafts. Design for heat-set inserts or captured nuts where appropriate. Make structural parts replaceable and serviceable.

Create a tolerance test coupon rather than assuming all printed clearances will fit.
Deliverables
Produce:
1. Native editable CAD source.
2. Master assembly.
3. Individual component models.
4. STEP exports.
5. Prototype STLs.
6. Assembly drawings.
7. BOM with actual part references where verified.
8. Motion study.
9. Dimensional and collision report.
10. Unresolved assumptions and required measurements.
Do not model cosmetic details or complete the outer head shell until the jaw prototype has passed its mechanical checks.

Important: distinguish verified source dimensions, engineering assumptions and proposed design dimensions. Never present an assumed measurement as a measurement taken from the reference drawing.
My recommendation
The most valuable thing we can do right now is get a working jaw mechanism into CAD and then into your printer. That gives us real measurements, real fit data and real mechanical behaviour. The rest of the head can then be built around proven components rather than a collection of speculative dimensions.

To finish the review properly, please reattach the Gemini Version 2.0 plan and the rough sketches. I can then produce a dimension-by-dimension correction list, identify contradictions between the plan and sketches, and specify exactly which CAD features and STLs should be created first. I would also like the manufacturer's model numbers or links for the actuators Gemini proposes, because that is the point at which we can turn the design from a concept into properly dimensioned engineering.