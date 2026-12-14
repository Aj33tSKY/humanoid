# Audit findings: what to fix in the modular rebuild (2026-12-12)

Read alongside the generated `AUDIT.md` (`headv3/audit.py` + `audit_fusion.py`). Printer: Bambu X2D, PLA, 0.4 nozzle. Fastener preference: M3 screws into heat-set inserts.

## Structure (static skeleton)
1. **The Cortex is the only real hub.** Core, Forehead and NeckBlock are bolted only to the Cortex shell, with M3 clearance holes on both sides (nut needed, no inserts). These direct joints only touch, with no fastener:
   - Core and Forehead
   - Core and JawMount
   - JawMount and NeckBlock
   - Forehead and GuideRods
   - GuideRods and JawMount

   Without the shell the skeleton falls apart, and the shell can't come off for service.
2. **No heat-set inserts in the structure yet.** The only 4.0 mm insert holes are the face nodes. The cheeks use M3 clearance into a 2.6 mm pilot (self-tapping into PLA).
3. **JawMount is one big welded part:** bridge plate, 7 servo brackets, the nose-rod anchor, the lip lever post and 4 hex struts to other modules. Core (12 struts) and Cortex (61 struts, a lattice by design) are similar. These are the "branches".
4. **GuideRods** are 8 separate 3 mm rods (bought steel rod, not printed). Fine, but each rod end needs a defined seat and retention.

## Servos
5. **MG996R ears (jaw_r, jaw_f)** are drilled 2.1 mm (M2). The real ear holes are about 4.5 mm and want M3 (or M4) through-bolts with nuts or inserts.
6. **All 16 MG90S** are held by 2 ear screws (M2 self-tap, 2.1 mm) through a window plate. OK as a pattern, but there's no screwdriver-access check yet, and the brackets are welded into the big parts.
7. **Wire exits:** the 7 mm bend zone at every servo's cable end is clear (0 of 18 blocked), but no cable routing or harness channels exist yet.

## Moving parts
8. **Smile bar ends:** the SmileLink pins (B1 on SmileUp, B2 on SmileLow) sit exactly where the face nodes are. The bars carry only the node's 4.0 mm insert hole and no pin hole or bushing. Needs a pin-plus-node detail (node offset, or a shoulder screw through the node).
9. **Thin features under 2.4 mm:**
   - SmileLow: one 0.6 mm feature.
   - Gum: 1.9 mm and 2.0 mm.
   - LidLow, Yoke: 2.0 mm.
   - LidUp, NoseBridge, JawMount: 2.3 mm.
   - All servo arms and links are 2.5 mm (ARM_T): weak in PLA for the MG996R jaw arms. Make them 4 mm or more.
10. **Horn interface:** good. The arms clamp the supplied horns (centre screw plus 2 horn screws), so there are no printed splines.

## Size
11. **Print size:** the largest part is the Cortex at 168 × 158 × 181 mm. Everything fits the X2D.

## Not covered yet (next audit additions)
- Print orientation and overhangs per part.
- Screwdriver access to every screw.
- Assembly and disassembly order per module.
- Cable routing.
