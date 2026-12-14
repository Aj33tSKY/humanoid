# Head v3 (Husk-based, functional design) - status

Layout: `headv3/layout.py` (dims from reference_material/Sketches.png HUSK MK.2 + video review).
Frame: origin between the eye centres, x = head's left, y = forward, z = up, mm.

## Full skeleton - built 2026-12-11
- Source of truth: `headv3/rig.py` (all geometry as primitive ops + kinematics + poses, pure python, `python3 rig.py` self-test).
- Fusion builder: `headv3/fusion_head.py` -> `stage(0..5)`, `sweep([states])`, `finish()`. Jaw module from `headv3/fusion_jaw.py`.
  Direct-modeling document (no history; ~17 s full rebuild). Never saved to cloud.
- Output (local): `headv3/out/HeadV3.f3d`, STLs per printed part in `headv3/out/head/`.
- 63 components, 19 servos (1 MG996R + 18 MG90S-size):

| Mechanism | Servos | How |
|---|---|---|
| Jaw | MG996R | four-bar: 10 mm crank + 27.4 mm rear swing links; 65 deg servo -> 20.3 deg jaw |
| Eye pan | 1 | pan yokes on fixed tongues; 26 mm levers + tie bar + 26 mm servo arm = parallelogram (servo angle = eye angle, +-25) |
| Eye tilt | 1 | 16 mm crank + crossbar, ball-link rods (30.7 mm) to lugs on the eyes; +-20 (small pan coupling, solver gives the servo map) |
| Upper lids | 2 | spherical shell on the eye axis, hub + lever (12 mm, back) + rod 41.6 + 14 mm arm: 51 deg servo to close |
| Lower lids | 2 | shell + tube hub + lever (down) + horizontal rod 49.9 + 10 mm arm: 58 deg servo |
| Brows, cheeks, upper lip | 6 | direct arms with hex skin-anchor posts |
| Lower lip | 2 | on the jaw, shafts forward, arm swings the anchor up/down |
| Mouth corners | 4 | two-servo five-bar per side (arms 15, links 41.4 / 38.2), corner range ~15 x 14 mm |

- Ground: Core (keel plate + 2 eye frames + 12 servo brackets with struts, one body) and JawMount (bridge plate,
  MG996R tabs, link hangers, idler, + lip-up / mouth-corner brackets, one body).
- Pins: M2 in 2.1 holes, 3 mm brass bushings in 3.15 holes in moving parts; lid hubs run in a 10.4 journal.
- Interference check (Fusion analyzeInterference, coincident faces excluded): 0 clashes in 11 poses - rest,
  jaw open with lower lip +-30, all 4 pan/tilt corners with blink, all face arms at +-20, mixed mouth/jaw/blink.

## Open items
- Skin anchor positions are first guesses - move them to match the Husk skin panels when those exist.
- Tilt rods are modelled as plain rods: buy M2 ball links. Pins/screws not modelled.
- Keel is a plain plate: neck mount, skull shell attachment points and lightening come later.
- Horn screw patterns assumed (centre + 2 along the arm); check against the actual horns.

## 2026-12-11 — rebuild v2 (reference-driven), in progress
Done (all clash-free in Fusion, direct-modeling doc 'HeadV3', not yet exported):
- Forehead: rods tilted 22°, ±10 mm travel; 3 servos high in the forehead box (brow L/R, centre); front swept like a brow ridge (12° over the eyes, 40° past the rods), tapered shield outline. Backups: headv3/rig_v1_backup.py, rig_v2a..d_backup.py.
- Nose: own slider on the short rods below the rail, own servo ('nose', between the eyes, strut to the pan bracket); hinged nose tip pitched by a link to the nose bracket (−30°..+12°).
- Lids: levers on the inner ears; UL/LL servos behind each eye inboard; outer side of the eye is a plain pivot.
- Cortex: snug hex-tube skull frame, open back, bolted to roof (4), eye frame cheekbone (2), spine back, neck block back.
- Smile lines: 2 flat parallel bars per cheek, in a cheek plane wrapped 60° back. Outer ends pivot on CheekFrame hubs; CheekFrame is a ground part per side, strutted to a pad under the eye frame's outer side bar. Inner ends are slotted over pins on the nose wings, so the nose servo drives them.
- Upper lip servos now face forward (w +y) below the nose. Their arms swing in the frontal plane, which frees the cheek volume.
Next: lower lip on 3 servos (2 angled sides + centre), orbital/cheek frames, cheek + upper lip + mouth corners inboard, lower lip on 3 servos (2 angled sides + centre) on the jaw; full sweep; local export.
- 2026-12-11 revision after user review:
  - The nose front is now a tapered plate: 5 mm wide at the bridge, widening to 14 mm at the alae.
  - The tip hinge sits 12 mm lower. The tip itself is 13 mm long and tilts from −30° to +6°.
  - The smile-bar pins moved to the alae. The bars now run from beside the nose (z ≈ −13) down and outward to pivots at about (32, 36, −41) and (32, 39, −48), in a cheek plane turned 40° back, clear of the eyes.
  - Upper-lip travel is now −20..+16°; past +16° the two arms meet.
- 2026-12-11 second revision:
  - The smile bars now hinge on pins behind the nose's alar tabs (x 12), so they tuck under the nose. Their outer ends are slotted over the cheek-frame pins.
  - The bars lie in a cheek plane turned 25° back, at 70° (wide spread). Each is 36 mm long, and the gap between the two in a pair is about 12 mm. They swing about ±13.6° over the nose's travel.
  - The nose-tip link is now on the centreline, between the clevis fingers. It works a 10 mm lever pointing down and back, and the tip tilts from −38° to +16°.
  - Backup before this revision: headv3/rig_v2h_backup.py.

## 2026-12-11 — lower face + jaw redesign (backup: rig_v2i_backup.py, fusion_head_v2i_backup.py)
- Jaw: four-bar + single MG996R replaced. Two MG996R (`jaw` servo, L/R) on the JawMount bridge, shafts on the hinge axis (y -55, z -72), direct drive. Jaw = flat tray (z -124..-120) + side plates with round hinge lobes on the horns; range 0..28 deg. Built from rig.py ops (fusion_jaw.py no longer used by stage 0).
- Lips: deep servo -> arm -> pushrod -> lever on a pivot post, each chain in one vertical plane (CHAINS in rig.py).
  - lip_up: one central servo on the bridge, one curved upper lip with 3 hex nodes.
  - lip_c + lip_s (L/R): 3 lower-lip pieces, servos lying on the jaw tray; side pieces angled 35 deg along the mouth curve.
- Cheek servo axis turned 35 deg inward; arm sweeps toward the face (pad CHEEK_A).
- Clash sweep (rest, all-low, all-high, two mixed poses): clean.

## 2026-12-11 (later) — jaw five-bar + lips rework (backup: rig_v2j_backup.py, fusion_head_v2j_backup.py)
- Jaw is now a five-bar per the side-profile reference (Screenshot 2026-12-11 at 22.28.22): rear MG996R `jaw_r` (left) cranks the rear pin J1 (crank 26 mm); front MG996R `jaw_f` (right) cranks L (24 mm) + link (16 mm) to the front pin J2. Both sides carry cranks/links; the side without a motor runs on idler plates. 2 DOF: jaw_r -20..0, jaw_f 0..30 -> jaw drops up to ~55 mm at the chin and tilts up to ~60 deg. Do not allow over-close (jaw_f < 0 with jaw_r > 0) — it drives into the skull.
- Lower lip: 3 micro servos lying on the jaw floor, bodies inboard, horns/arms outboard; pushrods run back over the horns to levers on posts. Centre piece (1 hex node) + 2 angled side bars (lever outboard at x 31-34, bar angled in to a node at x 14).
- Upper lip: one curved bar (3 nodes), lever on the centre line, servo deep and central; its bracket arm is the lever post, strutted under the left corner servos into the bridge.
- Mouth corners: servos moved up and inboard (bodies x 0.6-23, horns out at x 29); links outboard of the arms; corner node at (y 14, z -64).
- Clash sweep (rest, all-low, all-high, 4 mixed incl. full jaw open with lips/corners at extremes): clean.
- Still inverted (body outboard of horn): lid_up, lid_low, brow servos — next.

## 2026-12-12 — lower lip / chin panels / longer jaw (backup: rig_v2k_backup.py)
- Lower lip is ONE curved bar (3 hex nodes) on the centre servo `lip_c` only (user correction).
- The 2 side jaw servos now drive angled chin-side panels (`chin` chain, parts ChinArm/ChinRod/ChinLever): panel faces out/forward/down at (±38, 40, -97), ±25 deg.
- Lower face lengthened: jaw pins dropped 12 mm (rear crank 37.7, front link 26.1), floor z -116..-112; jaw_f range 0..40 -> chin drops up to ~70 mm.
- Jaw floor is long and tapered to a pointed chin (node at y 52-58).
- Clash sweep (7 poses incl. full open + extremes): clean.

## 2026-12-12 (later) — narrow pointed jaw, skull-close nose/smile, profile check (backup: rig_v2l_backup.py)
- Jaw narrowed and pointed:
  - Both MG996R shafts at x ±36 (was ±44); the front motor is dropped and offset (`jaw_f` shaft (-36, -5, -88.5)) so the bodies don't collide.
  - Planes: jaw sides x 36.5–40.5 (was 44.5–48.5). The front crank rides directly on its horn at x 39–43, the rear crank is at 43.5–47.5 and the link at 48–50.5 (overall width was ±60.5, now ±50.5).
  - The left front idler is an outboard hanger at x 51–53.5 with an axle.
  - New five-bar: J1 (-40, -113), G2 (-5, -88.5), L (-24.9, -90.2), J2 (-18, -109). Ranges: jaw_r -12..0 (jaw retract), jaw_f 0..40 (about 36° open).
  - The floor drops to z -122..-118 and tapers steadily (x ±40.5 at the back, then ±33 at y 8, ±20 at y 28, a point at y 40). The chin node is at y 37–43.
- Lower-face servos re-laid inside the narrow jaw:
  - lip_c servo at (9.5, 11, -110.5).
  - chin servos at (±30, -18, -110.5), arm at 30°; the chin panels sit outside the jaw sides at (±32, 24, -106).
- Nose module on its own steeper rods (NOSE_TILT 6° vs the forehead's 22°, pivoting at the brow rail):
  - The nose drops near-vertical below the nasion, close to the skull.
  - Tip mechanism T moved from y 57 to y 36 (21 mm back). Nose link 25.5, slide -3..+8 mm, range -10..+25.
- Smile bars swept back (SM_PHI 30°, on the nose rods):
  - Cheek pivots K moved from y 34–39 to y 8–10 (about 26 mm back), at x 48.
  - The cheek-frame hubs sit 10.5 mm behind.
- Mouth lowered for proportion:
  - Upper lip L z -68 (was -62), y 36; lower lip -84 (was -78), y 35.
  - Upper-lip lever flipped: rod pin below the pivot, a parallelogram, ±25° linear, clear of the nose tip.
- Mouth corners re-solved:
  - The links now run inboard (x 23.6–28.4, over the corner-servo bodies), behind the smile bars.
  - Corner node at (10, -68), x 19–23.6. Arms at -15° / -135°; transmission ≥ 54°, travel about 17 mm.
- Profile (eye centre z 0, cornea y 20):
  - Nose-tip mechanism about y 36–42, z -48.
  - Upper lip y 36–39, z -68; lower lip y 35–38, z -84; chin point y 40–43, floor z -122.
  - The lips sit about 3–5 mm behind the nose-tip-to-chin line (E-line), as in a normal profile.
  - Stomion is about 1/3 down the lower face (subnasale ≈ -52 to menton -122).
- Clash sweep: clean in 7 poses (rest, all-low, all-high, 4 mixed, including full open with extremes).
  - Ranges trimmed to get there: lip_c -15..15, nose -10..25, jaw_r -12..0.
- Exported locally to out/HeadV3.f3d and out/head/*.stl (98 occurrences).
- Motion playback: `animate(names, fps=12, speed=1.0, frames_dir=None)` in fusion_head.py plays keyframed sequences live in the viewport (SEQS: blink, look, talk, smile, frown, sneer, surprise, jaw, servos). Only moved parts are updated (about 4 ms per part set); about 8 fps. It resets to rest at the end and saves nothing. With `frames_dir` it also saves PNG frames for a video.

## 2026-12-12 — nose simplified to match the reference (backup: rig_v2m_backup.py)
- Reference re-read: Sketches.png front view and A-A section, plus Screenshot 2026-12-12 at 13.05.36. The nose is one straight bar with hex nodes, and the smile lines are plain bars hinged on the nose sides with free hex ends.
- Nose: the NoseSlider front is now one straight bar on the nose rods (x ±3–4) with a bridge node at z -18 and a tip node at z -42. It has two cross arms carrying the smile pivots at x ±13.5, z -22.5 and x ±12.4, z -45.
  - Removed: the hinged nose tip, the tip link, the clevis fingers on the pan bracket, the alar wing plate, and the whole CheekFrame (hubs, struts, elbow).
- Smile lines (2 per side): plain bars pinned on the cross arms, running down and out about 45° in a cheek plane turned back 30°, each ending in a free hex node for the skin.
  - Long bar: 51 mm, to (47, 12, -57).
  - Short bar: 31 mm, to (33, 21, -66), beside the mouth corner.
  - They ride up and down with the nose; the hinge leaves their angle to the skin, as in the reference.
- 94 parts. Clash sweep clean in 7 poses. Exported locally; the retired STLs moved to out/head_retired/.

## 2026-12-12 — nose tip + smile-line drive, servo cut (rig_v2n_backup.py = before)
- **Nose tip:** a block hinged (x axis) under the nose bar at s −72. It sticks out a little, slides with the angled nose rod, and pitches about −18°..+20°. A small rod links it to a short lever on each lower smile bar.
- **Smile lines:** on each side, two bars pinned on the nose cross arms. Their lower joints are tied by a coupler (SmileLink), making a four-bar that rides on the nose. One `smile` servo per side (body inboard at ~(29, 5, −50)) drives the lower joint through SmileArm and SmileDrive. Range ±30.
- **Removed:**
  - the cheek servo and Cheek arm (the cheekbone is now static);
  - `corner_up`/`corner_lo` and the MouthArm/MouthLink five-bar.
  - Net: 2 servos per side, down from 3. Stale STLs are in `out/head_retired/`.
- The lip_up strut was dropped to z −64 under the smile servo. The lower nose cross arm stands proud (t 6.5–9) so the tip lever turns under it.
- All 7 sweep poses are clean (mc1/mc2/cheek were replaced by `smile`). The animate SEQS were updated.

## 2026-12-12 (later): long nose rods, jaw motors at the back, gums (backup: rig_v2o_backup.py)
- **Nose:** two long rods at x ±6 either side of the nose bar, from the brow rail (s −2) to a fixed lower anchor (s −62). The anchor merges into the upper-lip servo bracket. The nose carriage (upper block with the servo lug, lower block at s −52, and the nose bar) slides along them.
- **Jaw:** both MG996Rs are at the back, just in front of the neck block, with their bodies pointing forward:
  - jaw_r (left) shaft at y −66, z −62;
  - jaw_f (right) shaft at y −56, z −88.
  - Re-solved five-bar: J1 (−70,−102), J2 (−36,−110), L (−32,−80). JAW_F_SIGN −1. Minimum transmission angle 71°; the jaw opens about 29° at jaw_f 40.
  - Both bracket back tabs end flush on the neck block front plate for support. Further back isn't possible: the bracket ears already reach y −83.
- **Gums:**
  - The chin chain is removed, and the old chin-servo spot on the jaw floor, (±30, −20, −110.5), now holds the `gum` servo.
  - Its arm carries the foot of a crescent (`Gum`, 50 mm pin-to-pin, bulging up, with a face-panel hex node).
  - A `GumLink` rod (38 mm) runs from the crescent head up to a stand-off pin on the smile line's lower joint.
  - Crescent and link sit folded when closed and open out as the jaw drops. The smile servo plus the gum servo steer it.
- All 7 sweep poses plus 2 extra gum and jaw poses are clean.

## 2026-12-12 (evening): gums as folding arms, upper servos deep (backup: rig_v2q_backup.py)
- Each side has a folding pair of flat arms, all in the side (YZ) plane on x-axis pins:
  - The upper servo (still named `smile` in code) sits at x 31.1, y −8, z −70, with its body inboard to x ≈ 3.
  - Its arm drives `GumUpper` down to an elbow at the mouth corner (y 28, z −88).
  - The elbow joins `Gum` (the crescent), whose foot pins to the arm of the `gum` servo on the jaw (moved back to y −40).
  - Closed: folded, about 58°. Jaw open: unfolds to about 96°.
- The smile lines' lower joint is not driven for now (SmileDrive/GumLink removed); the four-bar just rides the nose. Linking it is still to do.
- The upper-lip bracket strut now drops in front of the left upper servo into its bracket. The upper servo bracket's strut goes to the bridge extension.
- Sweeps are clean at rest, low and high limits, lip extremes, and smile ±30 × gum ±25 × nose × jaw-open combos.
- Revision (backup rig_v2r_backup.py):
  - Upper servos moved back and up, to shaft (y −20, z −54).
  - Gum arms angle inward: the elbow bosses sit at x 21.6–28.5, against 34–39 before. Pins stay x-axis.
  - The upper arm's top boss is tucked inside the servo arm.
  - The crescent runs outboard past the jaw side, then eases in.
  - Upper servo strut goes back to the bridge at (±22, −42, −46); the upper-lip strut lands on the left upper servo bracket.
  - Sweeps clean.
- Revision (backup rig_v2s_backup.py):
  - Both upper and jaw gum servo arms are 18 mm (were 12). Fold: 64° closed → 109° open. Gum range −20/+25: at −25 with the jaw fully open the arms go straight.
  - The smile lines are driven again by `SmileDrive`, a flat link with ball ends from the upper servo arm tip (outer stud, shares the gum-arm pin) to a ball stud standing 12 mm behind a 15 mm lug on SmileLow (bell-crank at B2).
    - At smile +30 the joint moves about 5 mm up and 5 mm out. The −30 side barely moves; that's the toggle side.
  - Nose-tip lug raised to 13 mm and the link moved to x 10.9, to absorb the larger SmileLow swing.
  - Sweeps clean.
- Revision (backup rig_v2t_backup.py):
  - Upper servo arm 26 mm at −10° rest, as a 2-lobe horn: the gum arm on the 26 mm lobe tip via a 5 mm spacer (top boss x 24.7–27.2); the smile link on an 18 mm lobe 20° lower.
  - Jaw gum arm 24 mm at 45°. Elbow (y 30, z −92).
  - Ranges: smile −8/+30 (the frown side hits the link toggle), gum ±25.
  - Travel at full range, upper servo (gum elbow) 4.5 → 15.8 mm; gum servo (crescent) 15° → 25°.
  - Smile-line joint stays about 7 mm at +30: the smile bars collide beyond that.
  - Sweeps clean.
- Eyebrows (backup rig_v2u_backup.py):
  - Each side has a curved arc on the forehead surface (`Eyebrow`, x 12–50, peak node at x 28). Its inner end pins on a V-hanger under the centre (brow_c) carriage.
  - A flat `EyebrowArm` runs from the outer (brow) carriage's hex-node pin down to the arc at x 46.
  - Pins are square to the forehead, so the brow moves flat in (x, s).
  - Tilt is about ±19° with one carriage moving and up to ±40° with them opposed: centre up = sad, centre down = angry.
  - New sad / angry sequences; frown furrows the inner brow. Sweeps clean.
  - Widened eyebrows: they now span x 12–60, past the outer eye edge (57.5), with a 25° temple wrap and a peak node at x 32.
  - Layer order out from the forehead: carriage node, EyebrowArm (b 14.8–17.3), Eyebrow (b 19–21.5). The brow front stays clear for face plates.
  - The arm pin is on the brow at x 50. Tilt is about ±16° with one carriage moving and up to about 39° with them opposed.

## 2026-12-12 (late): two-plate knee nose built + checked (backups: rig_v2v_backup.py = before knee, rig_v2w_backup.py = knee before clash fixes)
- Mechanism (from the extended-nose screenshot 17.13.50): `NoseBridge` hinges on the nose-bar knuckle (H) and rides with the slider; `NoseTip` hinges to it at the knee (K), and its bottom sits on a fixed pin (F) on a bracket hanging from the nose-rod anchor (in JawMount). NoseTipLink and the SmileLow lug are removed, so smiling no longer moves the tip.
  - Knee bend: 118° at nose −10 (folded forward), 99° at rest, 20° at nose 25 (nearly straight). The knee point moves y 50.6 → 42.2.
- Fixes during the build:
  - The bracket now starts low in the anchor block (s −63, b −7, r2); it used to clip the nose-rod ends and the slider at nose −10.
  - Face nodes stand 4.2 mm proud (`NK_OFF`) on webs (bridge: cheek planes; tip: centre plane), so the middle clears the r3.5 pin bosses.
  - **Bug:** `poses()` filed NoseBridge as _L/_R, so it never moved in Fusion. It is now a central part, like NoseTip.
  - **Bug:** the Eyebrow/EyebrowArm parts weren't in any stage list; added 'Eyebrow' to the face stage.
- Sweeps are clean at rest, nose −10/10/25, all-low, all-high, and nose extremes × smile/gum/jaw open/lip combos.
- **Pre-existing, open:** LipUpLever ↔ LipCLever, 2.7 mm³ at x −3, y 22–26, z −75 when jaw_r −12 and lip_c −15 happen together (lip_c −10 is clean).
- 92 parts. Exported out/HeadV3.f3d and out/head/*.stl; the NoseTipLink STLs moved to out/head_retired/.

## 2026-12-12 (night): lip trim, more nose travel, reference nose profile (backups rig_v2x = before travel, rig_v2y = before profile)
- **Lip clash fixed:** a corner is trimmed off the LipCLever centre hex node (x < −1.3, top 1.7 mm). The upper-lip lever's rod-pin boss passes there at jaw_r −12 + lip_c −15. That boss itself can't be trimmed: the clash reaches 1.2 mm from its M2 pin.
- **Nose profile** (Screenshot 18.01.19; the old nose was too long and pointy):
  - The bridge hinge H moved up to s −52 on a stub (b 14), in place of the bar's old bridge hex node, which was removed.
  - NoseBridge is 25.1 mm long, sloping down to a low tip K0 (y 46, z −45).
  - The NoseTip piece is 13.9 mm and hooks back to a fixed pin F (y 33, z −50). F is behind the tip, so the pin is far from the face.
  - The JawMount bracket runs straight from the anchor (s −63, b −7) to F.
- **Nose travel:** range −20..26 (was −10..25); slider stroke 14.1 mm (was 10.8).
  - The lower bushing block moved up 3 mm (s −49), with its back trimmed to b −3.5 to clear the Core at the top.
  - Tip K moves from (46.9, −51.0) at −20 through (46.0, −45.0) at rest to (40.0, −37.9) at 26; knee bend 110° → 84° → 33°.
  - The top is set by the smile linkage: at nose ≥ 28 with smile 30, GumUpper grazes SmileLink and SmileDrive grazes SmileArm.
- Sweeps are clean at rest, nose −20/10/26/28, all-low, all-high, the lip pose, and nose extremes × smile/gum/jaw/lip combos. Exported.

## 2026-12-12 (night, 2): smaller nose to the reference proportions (backup rig_v2z_backup.py)
- Nose size:
  - NoseBridge is 22 mm, leaning forward at 72° (was 25 mm at 75°).
  - NoseTip is a small L: an 11 mm reach back+down 30° to the fixed pin, plus a front face dropping 4.5 mm below the knee pin, which carries the face node (r3.5).
  - Knee, H and F bosses are r2.8 (were r3.5); NK_OFF is 3.5; the bridge face node is r4.5.
- Position:
  - The tip is at (46.2, −41.7): 3.3 mm higher than before, same forward position.
  - F is at (36.6, −47.2), 19 mm above the upper-lip top (was 16).
  - The JawMount bracket gets its dogleg back via sbn(−84, 3), so it stays under the path of the lower smile cross arm.
- Constraint: F must stay out of that cross arm's path (s −73.6..−52.5 at b ≤ 9 over the range). That caps a small nose at **nose −20..20**, a 12.3 mm stroke (was 14.1 with the bigger nose; the original was 10.8). Knee bend: 112° → 78° → 18°.
- Sweeps are clean at rest, nose −20/10/20, all-low, all-high, and the mixed combos. Exported.

## 2026-12-12 (night, 3): standard face-plate nodes + static cheekbones (backups rig_v3a_backup.py, fusion_head_v3a_backup.py)
- **Node standard** (docs/FACE_NODES.md): `face_node(P, n)`. Hex 9 mm across flats × 5 mm, with a 6.5 × 1.0 mm inset pocket and a Ø4.0 hole for an M3 short heat-set insert.
  - The pocket and hole ops are flagged `late`, and `P()` moves them to the end of each part.
  - All 27 face nodes now use it.
  - `python3 rig.py nodes` writes out/face_nodes.json for Blender.
- **Cheek (new, static, L/R):**
  - Bolts to the eye frame's outer side bar with 2× M3 at y −16/−8 (Ø3.4 in the cheek, Ø2.6 pilots in Core).
  - Hex struts (6 mm across flats) start outboard of the side bar and carry 3 nodes: temple (71, 10, −2), apex (54, 17, −30) and lower (66, 2, −48).
- **Fixes for the larger nodes:**
  - NoseTip front face drops 7 mm (was 4.5), so its node sits below the knee.
  - NoseBridge node moved 30% down from H (was the midpoint), so it clears the tip node at nose 20.
  - The lower lip's centre node moved down 2.5 mm, which replaces the corner trim (upper-lip lever pin boss).
  - Cheek lower node moved outboard, clear of the SmileUp end at nose −20 + smile 30.
- 94 parts. Sweeps are clean at rest, all-low, all-high, the nose range, eye pan/tilt/blink extremes, the lip pose, brow extremes, and the smile/gum/jaw/nose combos. Exported.

## 2026-12-12 (night, 4): reference-style cheekbone + gum-arm cheek node (backup rig_v3b_backup.py)
- **Cheek:** the triangle of struts is replaced by the reference shape.
  - A flat strap (7 × 3 mm) runs from the bolt plate down the side of the face to the lower node.
  - A flat arm leaves the strap 55% of the way down and goes in under the eye to the apex node.
  - Nodes: temple (71.2, −6, 2) on top of the bolt plate, apex (54, 17, −30), lower (66, 2, −48).
- **Gum node** moved to the outer face of the gum arm, facing out and forward, so it carries the lower-cheek plate (reference 14.35.27).
- 94 parts. Sweeps are clean at rest, all-low, all-high, the gum/smile/jaw/nose combos and the eye extremes. Exported, and face_nodes.json is regenerated.

## 2026-12-12 (night, 5): cheek trimmed + reference "C" upper gum arm (backup rig_v3c_backup.py)
- **Cheek:** the temple and lower nodes are gone; the grey frame's hexes will take the temple role. One apex node, tucked in to (56, 9, −28). The strap runs down the side of the head and bends in under the eye.
- **Smile servos 22 mm outboard** (`SM_DX`, horn plane x ~55.6), from the reference video (23.13.12.mov, side views around 24–27 s).
- **GumUpper is now the reference "C":**
  - Top pin outboard of the servo arm tip.
  - Drops down the outer side of the face, outside the smile bars, to (y 13.6, z −91).
  - Bottom leg runs forward and in, under the smile bars, to the unchanged elbow at the mouth corner.
  - The lower-cheek node sits at the top of the C, at front centre (64, 16, −65).
- **Supporting changes:** the smile-drive ball stud moved to the inner face of the servo arm, 4 mm off. The JawMount strut now continues to the moved bracket. The gum crescent node is back on its inner face.
- 94 parts, 25 face nodes. Sweeps are clean at rest, all-low, all-high and the smile/gum/jaw/nose/lip combos. Exported.

## 2026-12-12 (night, 6): upper gum arm reshaped as a C under the smile lines (backup rig_v3d_backup.py)
- **Topology unchanged (user confirmed):** one servo per side. Its arm carries the C, the smile drive link and the gum elbow, as read from the two reference videos.
- **Smile servo:** `SM_DX` 22 → 14. The arm hangs at −56° (was −10°), so its tip stays under the smile bars' ends through nose −20 + smile 30.
- **GumUpper:** a smooth Bezier C (`gu_pt`). It runs from the arm-tip pin (outboard of the arm), down and back under the smile lines' ends (x 51.6), then sweeps forward and in to the unchanged mouth-corner elbow. Two lower-cheek face nodes sit at f 0.2 and f 0.55.
- 94 parts, 27 face nodes. Sweeps are clean at rest, all-low, all-high and the smile/gum/jaw/nose combos. Exported.

## 2026-12-12 (night, 7): back to the straight '<' gum arms, placed like the reference (backup rig_v3e_backup.py)
- **Reference** (user's circled frame, Desktop Screenshot 19.49.29): the upper gum arm runs straight from the side of the face, outboard of and behind the smile lines' ends, down and in UNDER them to the mouth corner. The crescent then goes back down to the jaw servo. The C experiments are dropped.
- **Smile servo:** `SM_DX` 22, so the horn sits at the side of the face. The arm hangs at −48°, so the gum arm's top sits low and behind the smile ends. The gum-arm top boss is inboard of the arm tip again, as originally, with a 2 mm washer gap.
- **Smile drive (reference):** the lug and stud under SmileLow are gone. A 25 mm ball-link runs from the servo arm (19 mm radius, 42° up-back) to a stud 12 mm up SmileUp from its lower end. The solve drives SmileUp, and the coupler places SmileLow.
- **Smile bracket:** a low pad (a 4–16, v 8–14) takes the JawMount strut, and vpad is 2.5/2.5, so the drive link clears it at full smile.
- **Lower-cheek node:** one per side on GumUpper, 30% down from its top.
- 94 parts, 25 face nodes. Sweeps are clean at rest, all-low, all-high and every smile/gum/jaw/nose combo tried, including nose −20 + smile 30. Exported.

## 2026-12-12 (night, 8): reference jaw: two in-line MG996Rs, right-angle arms, U-tray (backups rig_v3f_backup.py = old five-bar, rig_v3g_hinge_backup.py = rejected single-motion hinge)
- **Reference** (20.13.07 / 20.14.34): both jaw motors are on one side, rear and front. The rear servo's arm hangs straight down and carries the jaw's rounded rear end. The front servo's arm points straight forward, with a short link straight down to the jaw. The arms sit at 90 degrees. A mirrored single-motion hinge with diagonal arms was tried first and rejected ("very weird angles").
- **Motors:** both MG996Rs are on the left (+x) side, shafts at x 36, bodies forward. `jaw_r` sits rear and high at (y −66, z −62). `jaw_f` sits ahead and below at (−56, −88). The raised front motor in the reference doesn't fit: the smile servo (moved outboard on night 7) occupies that space. The front motor's strut rises ahead of the rear body to a small tab on the bridge.
- **Geometry:** rear arm 40 mm straight down: G1 (−66, −62) to J1 (−66, −102). Front crank 22 mm straight forward: G2 (−56, −88) to L (−34, −88). Link 24 mm straight down to J2 (−34, −112).
- **Range:** jaw_f 0..40 opens up to 28 degrees; jaw_r −12..0 retracts. Transmission angle is at least 57 degrees.
- **Right side:** matching crank/arm/link parts on idler pins, carried by hangers from the bridge, so both sides look the same.
- **Jaw (U-tray):** floor plus side walls: a hull of the two pin eyes and the floor edge (r 5), a 6.5 mm hinge eye, round rear end. The chin node is kept.
- **Gum fix, kept:** at nose −20 + smile 30 + gum −25, the SmileLow end touched GumUpper. The strip now runs 1.8 mm low (`GU_DROP`), and its node is at 45%.
- 94 parts, 25 face nodes. Sweeps clean: jaw corners, all-high, all-low and mixed corner combos. Exported.

## 2026-12-12 (night, 9): print-readiness phase started (backup rig_v3h_preprint_backup.py)
- **Audit tooling:** `headv3/audit.py` + `audit_fusion.py`, writing docs/AUDIT.md. The standard is in docs/BUILD_STANDARD.md, the hardware helpers in `headv3/hw.py`, and progress in docs/PRINT_PROGRESS.md.
- **Base:** NeckBlock + JawMount are now one part, `Base`. The Core spine gets feet with 4 inserts and bolts to the Base from below.
- **Forehead:** its roof bolts to 4 spine corner bosses.
- **Servo mounts:** MG996R brackets are 5 mm with 4x M3 inserts each. MG90S brackets are 3 mm with 1.7 pilots.
- **Jaw arms:** rebuilt to the standard. Idler twins are now separate parts (JawIdlerR/F).
- **Small fixes:** front jaw strut trimmed (it hit smile servo L); lip_c bracket vpad cut (it touched LipCLever at lip_c +15).
- 93 parts, sweeps clean.

## 2026-12-12 (night, 10): print-ready pass 1 complete (backups rig_v3i/j/k_*)
- **Struts gone (except the cortex lattice):**
  - Core: lid walls, pan deck, nose web.
  - Base: webs for the smile and upper-lip brackets.
- **Core split:** Core (spine + central brackets) and EyeFrame_L/R (eye + lids module), bolted 4x M3 each side.
- **Inserts at every fixed joint:** cheek, cortex (Base back, spine back, roof, cheekbone), roof->spine, Core->Base, EyeFrame->Core.
- **Thicker parts:**
  - MG90S arms 2.5 x 7 (width carries the torque); horn screw access holes 4.5.
  - M2 pilots 1.7 everywhere.
  - Yoke 2.5, NoseBridge 3, smile pin boss OD 7, gum 2.4.
- **Rods:** side brow rods sit on 8 mm seats.
- **Wiring:** tie slots added.
- **New:** `audit_print.py` (orientation + overhang per part, out/print_orient.json), `coupon_ops()` with out/print/00_FitCoupon.stl, docs/ASSEMBLY.md.
- 95 parts (76 printed), sweeps clean, STLs in out/head (stale ones moved to `_superseded`).

## 2026-12-12 (night, 11): face parts cleanup (backup rig_v3l_preclean_backup.py, fusion_head_v3k_backup.py)
- New `sweep` op + `bar()` helper: a smooth swept bar through 3D points (Fusion fitted spline + sweep) with optional round end bosses.
- Eyebrow: one swept bar (was 16 chained strips: the "bead string" look).
- Gum crescent: one swept bar at 2.4 (was 8 chained strips).
- Cheek: strap + arm are clean bars with a 9 mm elbow boss (no seam slivers).
- Upper and lower lip: one 8 mm band behind the 3 hex nodes (was a hull with thin necks between the nodes).
- Nose cross-arm pin bosses: OD 7.5, engulfing the arm ends (no crescent seams).
- Sweeps clean, audit unchanged, STLs re-exported.
- Smile drive: the printed link floated (its ball studs were never modelled). It is now bought hardware: an M2 RC ball link and 2 ball studs per side (HW_* parts, not printed). The SmileUp stand-off gets an M2 pilot for its stud. The sweep skips the by-design ball/stud contacts (rig.JOINED).
- Base: 5 mm chamfer on the jaw_f bracket's front-bottom corner (lower gum grazed it at gum +25 with jaw_r -12).
- Check: all 74 printed parts are 1 body / 1 lump / 1 shell. A 9-state sweep is clean and the STLs are re-exported.

## 2026-12-13: polish pass, designed-as-one (backups rig_v3n/v3o_*, fusion_head_v3n_precrashfix_backup.py)
- The pipeline follows standard practice: solids, then one joined body, then fillets (inside-join blend r1.0, outside edge break r0.4), then every fit feature (holes, windows, slots, node pockets) cut last so fits stay exact. Bed-face edges stay sharp (slicer elephant-foot compensation).
- Swept bars have a rounded profile drawn in the sketch (r0.6), so there are no 3D fillets on spline edges.
- Fillets go only on straight or circular edges between flat or cylindrical faces. Attempts are bounded: 1 per part, then 1 per chunk of 24, then each edge once (skipped on frames with over 120 edges).
- Solids that are built over an earlier cut keep their place after it (automatic probe, cached in out/post_solids.json). The geometry before polishing is identical to the old build order (volumes checked).
- Redesigns for intent: the cheek is one side plate (hull round both bolts and the elbow) plus a swept arm, 3.0 mm thick. The nose cross-arms are one stadium pad per arm with the angled pin boss trimmed flush at the front. The eyebrow is a bar 0.3 mm inside round knuckles at both pivots and the tip.
- Cortex lattice nodes stay crisp by design (multi-tube nodes); its outside edges are broken.
- Reliable build: polish_all.py builds one part per call with a crash-safe log (out/build_log.json); a part that crashed reruns in safe mode. Checkpoints are saved to Fusion "Default Project / HeadV3_polished" (never over the user's HeadV3 / HeadV31).
- Verified: the 9-state sweep is clean; the audit is at baseline (only press-fit GuideRods are touch-only); 74 STLs and out/HeadV3.f3d are re-exported. audit_fusion now treats NaN distance (coincident faces) as touching.

## 2026-12-13: pins, snap balls, design-rule check, buildability
Fusion checkpoint: **HeadV3_polished** (cloud). Guide: `ASSEMBLY.md` (pass 2). Print research: `PRINT_RESEARCH.md`.

**Design changes:**
- **Pivots:** all Ø2 dowels: glued in one part (2.0), running in the rest (2.25). No M2 screws or brass tube.
- **Spatial joints:** printed snap-fit balls (TiltRod, SmileDrive); RC ball links removed.

**Design-rule checks**, run after every change: `drc.py` (R1–R4), then `drc_fusion.py` in Fusion: `drc_fusion` (R5 walls, R6 tool access) and `drc_square` (R7 square bearing seats). Everything passes, and the 10-state sweep is clean.

**Geometry fixes from the checks:**
- centre-brow rods ±9 → ±14;
- nose rods ±6 → ±4.5, with r3 bosses at the anchor;
- side brow link 24 → 13 (side servos 10 mm lower, for screw access);
- gum servo moved back 5.5 mm, with a driver hole in the Jaw wall;
- eyeball split into a rear ring and a front cap; the pan pin goes in through a 2.6 mm top-pole hole;
- yoke ends shortened;
- 1 mm pan-deck relief over the tilt crossbar;
- eyebrow arm given flat pads, plus spot faces on the eyebrow and the upper-lid ears;
- tilt crank 17.6 (±30° swing).

**Tooling fixes:**
- drc_fusion purges cached modules, because Fusion kept a stale rig;
- finish() exports hidden parts;
- new fit coupon with 0.05 mm hole ladders.

**Open:**
- axial retention of running parts (66 free joint ends);
- the function coupon;
- the scale decision (1:1 now; 1.10–1.25× proposed);
- user approval before any print.

## 2026-12-13 (later): v3w - 1.2x scale, twin centred jaw servos, review fixes
Fusion checkpoint: **HeadV3_polished** "v3w". STLs: `headv3/out/head/` (77; old jaw STLs moved to `out/head_stale/`).

**Scale 1.2x** (`rig.SC`): every printed length x1.2; bought hardware (servos, horns, pins, screws, inserts) stays real size.

**Jaw (reference layout, from the user's screenshots):**
- 2 MG996R stacked on the centre line (bodies straddle x = 0), horns out to opposite sides, each on its own side's crank.
- Hinge moved high and back (TMJ), level between the two shafts: the right linkage is the left one turned 44.5 deg about the hinge, so both servos drive the jaw identically (same JawCrank / JawLink shape, zero mismatch).
- 12 mm crank (real) straight forward, ~19 mm link; lower lug right under its horn, upper lug just ahead of its servo.
- 79 deg servo -> 23.7 deg jaw = 3.3x leverage per servo; ~4x the old single-servo jaw torque in total. Same chin drop as before.
- Jaw = U: tall side plates (hinge at the top-back, lug boss), floor, chin, low rear tie wall. The jaw walls are the widest part.

**Review fixes (REVIEW_2026-12-13):** C1 eye tilt drift (ball on the pan axis: L/R 1.1 deg), C2 nose knee, C3 roof bosses, H1 chin node on the floor, H2 captive pan pin, H3 face gaps (R1d), H4 nose rods anchored in the Base, H5 MG996R thread-forming screws, H6 print orientations, H9 lip-up re-phase, M11 short roof inserts.

**New rules:** R1d washer gaps (>=0.35 glue/run, >=0.3 run/run); R8 axial retention: 42 push-on Ø2 washers, and 5 pin ends held by a neighbour that sweeps past (no room for a washer: PanArm/TieBar, LipUpArm/LipUpRod, GumArm/Gum, GumUpper/SmileArm, BrowCArm/BrowCLink).

**Scale fallout fixed:** roof/bracket overlaps, brow bracket gap, lip-up rod vs servo case (rod 1.25 out), smile bracket tab vs SmileDrive, smile webs reconnected to the bridge.
**Ranges:** jaw 0..79, lip_up -18..20, lip_c -10..15 (the lips press together beyond that).

**Checks:** rig self-test OK, drc R1-R8 clean, R4 no floating parts, drc_fusion walls 0 / access 0, drc_square 0, sweep 10 states 0 interferences, every printed part one body.

**Open:** user review of the full assembly before any print; H7 SmileDrive pull-out, H8 skin force, H10 assembly order; GumUpper/SmileArm end has only neighbour retention; pin schedule table in ASSEMBLY.md §5 needs regenerating at the new lengths.
