# Agent reference

For coding / CAD agents working in this repo. The user-facing plan is `BUILD_PLAN.md`; keep that file short and move detail here.
Sections 1-5 describe the current design and are authoritative. Sections 6-11 are carried over from the 9 Dec master plan: still-valid guidance for work that has not started. They are targets and advice, not tested facts.

## 1. Current design in one page
- Working tree: `humanoid-head/headv3/`. Older trees (`headv2/`, `_archive_v3/`, `humanoid-head/docs/`, `cad/`, `sim/`, `hh/`) are history; do not build on them.
- Source of truth: `rig.py` (geometry as ops lists) + `hw.py` (hardware sizes, one constant per fit) + `layout.py`. Everything else is generated.
- Frame: x lateral (+x = head's left), y forward, z up; eye centre at y = 0, z = 0. Model units x `SC` (1.2) = mm. Hardware never scales: `hw.py` is in mm and `rig.py` divides by `SC` on import.
- Servos: 2 x DS3225 25 kg (jaw, twin; changed from MG996R on 2026-12-15 for speech speed and table-top talking) + 14 micro: eye pan, eye tilt, lid L/R, brow L/R/centre, nose, upper lip, centre lip, smile L/R, gum L/R.
- Pivots: 2 mm dowel glued in one part (`PIN_FIX`), running in the other (`PIN_RUN`), push-on washer where DRC rule R8 asks. Jaw crank/link pins are 3 mm (holes tagged `'p3'`). Jaw hinge: F693ZZ bearing + M3x12 axle into an insert.
- Module joints: M3 into heat-set inserts, 3.4 clearance, 3.2 deep counterbore in ~4.8 mm walls (no room for a recess around the screw: a locating ring there breaks through).
- Face plates: generated in Blender from an AI-made master head mesh (git-ignored), each on hex-boss nodes with one countersunk M3x8.
- Fusion document: `HeadV4_skeleton` (filleted, cortex left plain). Never write to the user's other Fusion documents.

## 2. Commands
Blender = `/Applications/Blender.app/Contents/MacOS/Blender`; venv python = `headv3/out/mv/venv/bin/python` (numpy, scipy, cv2). Run from `headv3/`.

| Task | Command | Time |
|---|---|---|
| Solve the rig | `python3 rig.py` | seconds |
| Rules check (pins, washers, connectivity) | `python3 drc.py` | seconds |
| Pin joints stay together in all poses | `python3 joint_check.py` | seconds |
| Full skeleton + plate pipeline | `sh blender/fast_check.sh view 30` | ~2 min |
| Torque margins | `PLATE_G=14 Blender -b out/gen/plates_tripo_rig.blend --python blender/torque.py` | ~10 s |
| Plate STLs | `Blender -b out/gen/plates_tripo_rig.blend --python blender/print_export.py` | ~1 min |
| Animation file | `Blender -b out/gen/plates_tripo_rig.blend --python blender/gen_anim.py` | ~5 s |
| Fit coupon STL | `Blender -b --python blender/coupon_export.py` | ~5 s |
| Tool room at every fastener | `python3 drc.py` then `Blender -b out/gen/plates_tripo_rig.blend --python blender/access_check.py` -> `out/access.json` (STLs + servos; own part counts as an obstacle); pictures `blender/access_views.py` + `exploded_label.py accessv` | ~10 s |
| Assembly pictures | `blender/assembly_shots.py`, `blender/exploded_views.py`, `blender/detail_views.py` (close-ups with hardware from `fasteners.json` + `drc.json`), then `blender/exploded_label.py` and `blender/exploded_label.py detail` | ~20 s |
| Lid layout search | `blender/lid_cache.py` (once per skeleton change), `lid_fast.py`, `lid_verify.py` | ~15 s each |

`fast_check.sh` must end with: 0 unsolved, mounts all ok, no holes or countersinks uncut, `NEW vs baseline 0`, no skeleton pair below 0, `SH pairs 0`, hole check 0 missing.

Fusion (via MCP): calls time out at ~60 s but Fusion keeps working; scripts write marker files in `out/` (`fbuild_done.txt`, `fpolish_done.txt`, `sweep_done.txt`). Order: incremental build (`polish_all.rebuild_changed`) -> fillets -> sweep (`sweep_run`) -> export. Build and sweep in separate calls: a script that raises rolls back everything it did.

## 3. Design rules (from the user)
- Motion first: derive mechanisms from the motion wanted; copy the reference topology; do not overbuild.
- Appearance first: the master head mesh sets the form; change the skeleton to suit the plates, not the reverse.
- Plates keep their full shape; resolve hits by layering one over another, never by trimming to slivers.
- Servos sit inboard and central; arms reach out.
- Every screw point must be real, aligned, perpendicular and reachable with a driver.
- May redesign a poor mechanism, but check servo torque: margin (stall / need) at least 3.
- Ask with numbers before deviating from a mechanism the user chose. Look for smarter geometry before offering a compromise.
- Checks and searches must run in seconds, not minutes. Build a fast tool (occupancy grid, vectorised) before a slow exact one.
- Do not fillet the cortex. Nothing is printed until the user approves.
- Zero touches in the Fusion sweep is the bar.

## 4. Repository rules
- Public repo. Third-party material stays local and git-ignored: `Head_v2/`, `reference_material/`, reference screenshots and anything derived from them, the AI master mesh, `out/mv/`.
- Commit and push only when asked. Commit messages end with the co-author line.
- Regenerable scratch is ignored (`out/print/plates/*.stl`, `out/print/by_order/`, lid caches, `*_done.txt`).

## 5. Known gaps in the current design
- Guide-rod lengths are not tabulated.
- STLs are in assembly position, not print orientation (`print_table.py` and `out/print_table.md` are from 13 Dec and stale).
- `out/print/README.md` plate table predates the solid nose plates.
- No locating features between modules.
- No neck, stand, controller, wiring route sizes or RGB iris.

## 6. Performance targets (unverified design targets)
| Capability | Target |
|---|---|
| Blink | close in 130 ms or less, hold 20-40 ms, open 200-300 ms |
| Eye saccade | 300 deg/s or more; pan about +/-30 deg, tilt -25 to +20 deg |
| Jaw | speech band 4-5 Hz at about +/-6 deg; no slam at the stops |
| Control rate | host to controller 60 Hz; controller interpolation 100-200 Hz |
| Lip sync | mouth motion within 100 ms of audio after compensation |
| Life | jaw 100,000 cycles, lids 250,000 blinks, no cracked parts |
| Service | any one servo replaceable in 15 min |
| Duty | demo use; soak test 2 h |

Servo speed, not torque, may limit the jaw and the blink: check loaded speed on the bench before trusting these.

## 7. Electronics outline (not designed; all 16 servos are now PWM)
- Chosen 16 Dec 2026 (exact list in `BUILD_PLAN.md`, "Electronics"): one ESP32-S3-DevKitC-1 on its own USB power; three PCA9685 boards (7 + 7 micro servos, jaw pair) with logic at 3.3 V. No servo bus: the jaw uses DS3225 PWM servos.
- Two regulated mains adapters, no converters: 5 V 10 A for the micro servos, 6 V 5 A for the jaw pair. Positives separate, all negatives at one point, both adapters on one switched strip. Torque margins were computed at 5 V stall figures.
- Each board keeps its fitted 1000 uF capacitor; power enters by the V+ header pins. No discrete fuses (optional 5 A PPTC per board). 18 AWG trunks, 22-26 AWG branches, strain relief.
- The Mac is the host: it owns audio, vision and the dialogue system and sends targets over USB.
- Firmware loop: fixed rate; targets in at 60 Hz; per-axis speed and acceleration limits; clamp to soft limits; write. States: boot (outputs off) -> handshake -> calibrated -> armed -> run, with safe-rest and fault.
- Watchdog: host silent for 250 ms -> glide to neutral over 1 s; silent for 2 s -> outputs off.
- Calibration file per axis: channel, direction, offset, soft min/max, hard min/max, max speed, max acceleration, neutral. Find ends at reduced speed; refuse to arm if the file changed since calibration.

## 8. Safety and thermal
- Soft stop first (glide to rest, then outputs off); a hard power cut only as the last resort.
- Test with the head clamped, supervised, hands out of the jaw while powered, stop button within reach.
- Limit jaw closing force in software.
- PLA softens at about 55-60 C. Log servo case temperature under speech duty; target 60 C or less; add vents or a small fan in the cranium if needed. Iris LEDs can heat the eyeballs.

## 9. Expression software outline
- The dialogue layer speaks in logical channels (`jaw`, `brow_L`, `lid_R`, `gaze_x`), never servo numbers. One mapping file turns channels into servo commands.
- Layers blended by priority: idle life (blinks every 2-10 s, about 10 % double blinks, micro-saccades, small twitches) -> gaze (eyes lead, lids follow eye pitch) -> speech (jaw and lips from phoneme or audio-energy timing, slight anticipation) -> emotion presets -> reflexes. Blink overrides the lids; speech owns the jaw.
- Emotion presets are channel vectors with onset, hold and decay; add small asymmetry (a few percent, 10-30 ms left/right offset) so motion does not look mechanical.
- Motion shaping: minimum-jerk for planned gestures, a critically damped tracker for reactive ones, small overshoot and settle on lids and brows.
- Sync: measure command-to-motion latency, then delay audio playback by the mouth latency.
- Servo noise reaches the microphone: place it away from the head or gate it during large moves.
- Channel changes from the 9 Dec plan: both eyes share pan and tilt (no convergence), one servo per eye closes both lids, three brow channels, no neck.

## 10. Test plan
1. Per servo: unloaded sweep, then with its real linkage; temperature rise; jitter at hold.
2. Staged: single joint -> jaw under load -> one face module -> several axes together -> full head clamped -> long speech-duty run.
3. Log every crack, slip or overheat and turn it into a rule or a design change.

## 11. Risks still open
| Risk | Mitigation |
|---|---|
| Jaw or blink too slow | Bench-test loaded speed; change lever ratio or servo |
| Brownout when many servos start together | Rail sizing, capacitors, staggered motion onset, logging |
| Lid-to-eye gap on FDM | Coupon and pilot print; gap is 0.6 mm or more by design |
| Wear of printed bores on steel pins | Wear check during the jaw pilot |
| Plates touching at expression extremes | Motion clearance check in the pipeline; re-check on the real head |
| Heat inside the plated head | Vents, fan, temperature logging |
| Licence of the reference creator's files | Design independently; use nothing of theirs without checking the licence |

## Sources carried over
- Printer: Bambu Lab X2D, 256 x 256 x 260 mm single nozzle, 235.5 x 256 x 256 mm dual nozzle (from published specs, checked 9 Dec).
- User decisions of 9 Dec that still hold: scale is proportionate rather than human-exact; PLA and PETG only, no resin service; the Mac is the host; demo duty.
- Dropped from the old plan because the design moved on: the 22 + 3 channel map, bus-servo jaw and neck, the Build123d / YAML pipeline, the source audit and drawing-dimension tables, phases P0-P7 and gates G0-G8. All are in git history (`BUILD_PLAN.md` before 15 Dec 2026).

## Construction checks added 2026-12-16 (ball joints, loose pieces, rough parts)
- `blender/joined_check.py` (in `fast_check.sh`, ~8 s): the four ball-joint pairs with their real socket cavities in 118 poses. Wants 0 hits and neck swing under 28 deg (rim at 31). The preview sweep still skips these pairs; the Fusion sweep no longer does.
- `blender/pieces_check.py` (in `fast_check.sh`, ~3 s): every printed part must be one piece.
- `blender/rough_check.py` (run after a Fusion export, ~5 s): loose shells, walls under 0.45 mm and slits under 0.3 mm in the exported STLs.
- `fusion_export.py` (`go(msg)`): re-exports every STL, lists any part with more than one body, writes the f3d and saves. `fusion_sweep_extra.py` (`go(0, True)`): Fusion sweep of the animation's extreme poses.
- rig.py reads `node_moves.py` from the file on every load. Fusion's interpreter caches a plain import, which had left five parts built with old node seats.
- Ball joints: necks lie in the plane of the part that carries them and the link meets them square (smile arm tip, SmileUp post). Socket housing r 4.2.

## Real-world clearance (2026-12-16)
- `blender/clear_check.py` (last step of `fast_check.sh`; skeleton-only without a blend file, ~30 s): every pair, static and moving, over `rig.range_states()` (axis ends, corner poses covering every three-axis combination, 32 mixed samples) + the animation keys. Rule `rig.clear_need`: moving pair 0.4 mm + the gap lost when each servo sits 5 % of its stroke off, cap 1.5; static pair touching or >= 0.2 mm. `NP` env = processes (default 2). `ONLY=a,b` limits pairs.
- `blender/pair_scan.py` (gap over a two-axis grid) and `blender/sweep_zone.py` (where a plate enters a part); `+Name` rebuilds that part from rig.py to try a change without the pipeline.
- `gen_relief.py` uses the same pose set, never digs within 8 mm of a plate's own screw seat, and eases hidden plate rims up to 1.2 mm away from skeleton parts.
- `pieces_check.py` can miss a thin loose sliver; Fusion's export `split` list is the authority.

## Assembly-path check (2026-12-16)
- `blender/void_check.py` (~10 s, run AFTER a Fusion export: it reads `out/print/skeleton/*.stl`): parts are unions of solids, so a bar or strut can be joined straight through a space that assembly needs and no collision check sees it. It tests (1) every cut of every part is still empty in the STL (`REFILLED`; `by order` = a later solid fills it on purpose), (2) every ball socket: ball space, the ball's way in above the open face, the neck's swing cone, (3) every bore has a free end: screws (M3 clearance / counterbore) need head room r 3.0 mm for 6 mm past every printed part, pins / inserts / pilots past their own part. It also shows a stale STL (rig changed, part not rebuilt).
- Rules that came out of it: `socket_ops` cuts the ball's entry cylinder last; `cage_ops` drills every bore last and lands each leg in a boss beside the screw (`cage_tabs`), never on it; a screw near a wall needs its head radius (2.75 mm) + clearance to that wall.
- `fusion_head.build_part`: the NO_POLISH path (Cortex) now skips cuts that find nothing to cut, like the polished path.
- `drc.fasteners` (2026-12-16): M3 screws record the head end (`b`, `p`, `d` point out of the head); servo ear screws go in from the servo-BODY side (the bracket plate is on the shaft side of the ears). The old Fusion access test (`drc_fusion`) ignored the fastener's own parts and tested ear screws from the shaft side.
