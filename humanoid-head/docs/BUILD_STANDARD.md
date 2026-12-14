# headv3 build standard (print-ready parts)

Bambu X2D, PLA, 0.4 nozzle, 0.2 mm layers, 3 walls, 25 % gyroid infill (structural parts 40 %).
Every number here lives in `headv3/hw.py`. Parts use the helpers there; nothing is hand-sized.
A value marked *(coupon)* is confirmed by the fit coupon before the first real print.

## Fasteners
| use | hardware | printed feature |
|---|---|---|
| structural joint (module to module, bracket to frame) | M3 socket-head cap screw (SHCS) + M3 heat-set insert, short (M3 × 4 mm long, ~5 mm OD) | insert hole Ø4.0 × 5.0 deep *(coupon)*; boss OD ≥ 8.0; clearance Ø3.4; counterbore Ø6.2 × 3.2 |
| MG996R mount | 4 × M3 × 10 SHCS through the ears into inserts | ear pattern 48.0 × 10.0 *(measure your servo)* |
| MG90S mount | the 2 self-tapping screws supplied with the servo | Ø1.7 pilot, ≥ 6 mm of material |
| pivot (every hinge / arm joint) | **Ø2 mm steel dowel pin** (ISO 2338 / 8734, or 2 mm silver-steel rod cut to length), **glued in exactly one part** | glue bore Ø2.0 in the part that carries the pin (CA or epoxy) *(coupon)*; running bore Ø2.25 in every part that turns on it *(coupon)*; eye OD ≥ 6.0 round any pin bore; ≤ 1.0 mm bare pin between parts on one pin (spacer bosses otherwise). No brass tubes, no screws as axles. Pins are modelled (`HW_Pins_*`) and listed by length in the BOM |
| spatial joint (link that also twists: eye tilt rods, smile drive) | **printed snap-fit ball joint**, no bought parts | Ø6 ball on a Ø3 neck printed on the arm / lug / crank; the link's socket (Ø9.2 housing, Ø6.1 cavity, open face 1.5 past the ball centre = Ø5.3 lip, 2 × 0.8 slots) snaps on by hand; ~31° swing before the neck meets the rim |
| servo arm to horn | the horn's own screws (2 × M2 self-tap) + horn centre screw | Ø1.5 pilots on the horn-arm line; Ø5.5 driver access hole over the centre screw |
| guide rods | 3 mm steel rod | Ø3.0 press seat (fixed end) *(coupon)*, Ø3.2 slide (bushing) |
| face plates | M3 heat-set (short) in the standard face node | unchanged (`FACE_NODES.md`) |

Face nodes are mounting points only: a node's insert hole is never a pivot, and every node keeps ≥ 1.5 mm of material to any hole or pin bore (checked).

Rules:
- Every structural joint has **at least 2 screws plus a locating feature** (a boss in a pocket, or a step), so parts register by hand and can't rotate.
- Inserts go into the part that stays put. Screws are driven from the side you can reach when the module is assembled.
- No screw relies on the face plates or the cortex shell being present.

## Walls and sections (PLA)
| feature | minimum |
|---|---|
| load-bearing wall / plate | 3.0 mm (absolute floor 2.4 = 3 perimeters) |
| servo bracket ear plate (MG90S / MG996R) | 3.0 / 5.0 (holds the inserts) |
| servo arm on a horn: MG90S / MG996R | 2.5 / 5.0 thick, ≥ 7 wide (torque bends the arm in its plane, so width carries it: ~10 MPa at MG90S stall). MG996R arms are 5–6 so their M2 pin pilot gets thread |
| link (pin to pin) | 3.0 thick, 7.0 wide |
| material around any hole | 2.0 radial (boss OD = hole + 4.0) |
| pin eye on a moving part | OD 7.0 around a Ø3.15 seat |

## Fits (per side unless noted)
| fit | clearance |
|---|---|
| servo body in a window or pocket | 0.30 |
| module locating boss in pocket | 0.15 |
| sliding parts (rod bushing) | Ø + 0.2 |
| running clearance between moving parts | ≥ 1.0 (washer gap 0.5 where they share a pin) |
| static clearance (anything that never moves) | ≥ 0.5 |

## Print rules
- Each part has one flat datum face that goes on the bed. Chamfer 0.4 on bed edges (elephant foot).
- Overhangs ≤ 45°. Bridges ≤ 15 mm. Horizontal holes ≤ Ø6 need no support; larger ones get a teardrop top.
- Pins and bushing seats are printed with their axis vertical where possible (round, accurate).
- Max part size: anything fits the X2D; parts stay below 180 mm.

## Servo cables
- Every servo cable leaves the case through a clear 7 mm bend zone (checked by the audit).
- Cable channels are 5 × 3 mm with a tie-wrap point every ~40 mm, leading to the harness exit in the NeckBlock (Ø22 hole).
- Dupont connectors (3-pin, about 8 × 3 × 14 mm) must pass every channel, or live outside the head below the neck.

## Access and service
- Every screw has a straight, clear tool path (Ø7 mm, ≥ 60 mm long, or open to the outside).
- Every servo comes out by removing only its own bracket screws plus its horn screw: no neighbouring module is taken apart.
- Assembly order per module is listed in `ASSEMBLY.md` (written as modules are finished).

## Design-rule check (automatic: `python3 drc.py`, then `drc_fusion.py` in Fusion)
| rule | what it catches |
|---|---|
| R1 | every pin axis has a glue bore and running bores only; no bare pin span > 1.0 mm; no pivot bore without a partner |
| R2 | face node merged with a hole, or a node insert hole used as a pivot |
| R3 | two holes in one part closer than 1.5 mm edge to edge (0.9 between small screw pilots) |
| R4 | any part not connected to the Base through pins, screws, rods, ball joints or mounts (floating) |
| R5 | less than a full 1.5 mm (pin bores) / 1.2 mm (others) ring of material round a hole where it runs through material |
| R6 | a screw, servo ear screw, horn screw or pin whose straight tool corridor is blocked by a part already fitted at that step (bench steps: that module only; module-to-module steps: everything fitted so far) |
| R7 | a bearing seat out of square: where two parts meet on one pin, the bore's end edge must be a circle square to the pin (flat seat, or a surface of revolution about the pin). Fix with a flat pad or a spot face, never by tilting the pin (`drc_square`) |
| R1d | face washer gap along every pin: >= 0.35 between a glue part and a running part, >= 0.3 between two running parts (forks and 'cap' pins exempt; 'captive' pins may have no glue bore) |
| R8 | axial retention: a running part at an open pin end gets a push-on Ø2 washer (pin 1.2 longer), unless a neighbour sits/sweeps within the washer envelope over the sweep grid (it is then the stop) |
| scale | `rig.SC` = 1.2: printed geometry is modelled in model units and scaled; bought-hardware sizes are divided by SC so they come out real |

## Checks before any print (all must pass)
1. `audit.py`: no floating bodies, no touch-only static joints, no thin features, no blocked wire exits, every screw has an access path.
2. Clash sweeps across the motion grid (all corners plus mixed combos).
3. Every part in its print orientation: no overhang over 45° without a designed support face.
4. Full assembly reviewed by the user.
