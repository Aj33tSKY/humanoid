# Print research: animatronic head on a Bambu X2D (PLA, 0.4 mm)

Researched 2026-12-13. Scope: about 60 to 80 small and medium functional parts. The joint scheme is fixed: Ø2 dowel pivots (2.0 glue bore / 2.25 running bore), Ø3 rod slides (3.0 press / 3.2 running), R3 snap-fit balls, M3 heat-set inserts, and MG996R / 9 g servos on ear screws.

Confidence tags: **[src]** comes from the cited source. **[practice]** is common maker practice or engineering judgement, not a tested number. **[unsure]** could not be verified. Treat it as a hypothesis for the coupons to settle.

---

## 0. The printer: Bambu Lab X2D (confirmed real)

The X2D is a real product, launched around April 2026. Bambu's own pages (bambulab.com/en/x2d) returned HTTP 403 to my fetcher, so the specs below come from launch coverage and reviews that reproduce Bambu's table.

| Item | Value | Source |
|---|---|---|
| Build volume, main nozzle | 256 × 256 × 260 mm | [engineering.com](https://www.engineering.com/?p=147752), [Notebookcheck review](https://www.notebookcheck.net/Bambu-Lab-X2D-Combo-review-Dual-nozzle-3D-printer-tested.1311491.0.html) |
| Build volume, dual / auxiliary nozzle | 235.5 × 256 × 256 mm | same |
| Extruders | Main: direct drive. Auxiliary: Bowden | Notebookcheck |
| Max temps | Nozzle 300 °C, bed 120 °C, chamber actively heated to 65 °C | Notebookcheck |
| Enclosure | Fully enclosed CoreXY, HEPA + activated-carbon exhaust filtration | Notebookcheck |
| Material feed | AMS 2 Pro (Combo). TPU only through the main nozzle, fed directly. The AMS and the auxiliary nozzle do not take TPU (Bambu's statement, which the reviewer partly contradicts) | Notebookcheck |
| Price | $649 machine, $899 Combo | [3D Printing Industry](https://3dprintingindustry.com/news/bambu-lab-launches-x2d-dual-nozzle-3d-printer-targeting-reduced-post-processing-and-material-waste-251005/) |

What this means for the build:
- **Size is no constraint.** The longest 150 to 220 mm frame parts fit even in dual-nozzle mode (235.5 mm in X). Keep the longest parts along Y if you use both nozzles.
- **Dual nozzle is useful mainly for support interfaces.** Print the bulk in PLA from one nozzle and only the support interface in PETG from the other (section 8). That gives clean undersides on eye shells and brow bars with little purge waste.
- **Leave chamber heating off for PLA.** On enclosed Bambu machines the usual guidance is to open the door or top lid for PLA, to avoid heat creep and softened walls. **[unsure]**: I could not fetch Bambu's X2D-specific wording. Follow the PLA prompt the printer or slicer shows you.
- **Nozzle hardness [unsure].** I could not confirm whether the stock X2D nozzle is hardened steel. CF-filled filaments (PETG-CF, PA-CF) need a hardened nozzle. Check before printing any CF part.
- The advice below also applies to the H2D, X1C and P1S. The only differences are build volume, and on the X1C/P1S, no second nozzle for interface material.

---

## 1. Orientation rules by part type

General rule: layer bonds are the weak direction. Across layers, tensile strength drops about 20 to 30% and elongation at break about 50% ([Fictiv](https://www.fictiv.com/articles/how-to-design-snap-fit-components)). Upright PLA samples are consistently weaker and less ductile than flat or on-edge ones ([review, Cambridge Core](https://www.cambridge.org/core/product/14A931B5AD3C878BE40B65FF039B4B43/core-reader)). So: **orient every part so that the bending stress runs along the layers, never across them.**

| Part type | Orientation | Why |
|---|---|---|
| Thin flat arms and levers (2.5 mm) | **Flat on the bed**, the 2.5 mm thickness along Z | Bending happens in the arm's plane, along the extruded lines. Pivot bores come out vertical, which makes them the roundest and most accurate holes. Never print a lever on its edge or standing up. |
| Link rods | Flat, rod axis horizontal | A rod printed vertically is a stack of discs and snaps at the first side load. |
| Pivot bores (Ø2.0 / 2.25) | **Bore axis vertical** wherever possible | Vertical holes are true circles: they can be compensated and reamed predictably. A horizontal bore gets a sagging or flat top, so give it a teardrop (section 2). |
| Rod bores (Ø3.0 press, Ø3.2 running) | Vertical if the part allows. On a carriage, use a horizontal teardrop only if a vertical bore would put the carriage's bending load across layers | Same as above. On carriages, make the bore at least about 1.5× the rod Ø long to resist "drawer" binding **[practice]**. |
| Snap-fit ball on neck (R3 ball, R1.5 neck) | **Neck axis horizontal**, lying flat with the ball split by the layers | A Ø3 neck printed vertically is about 15 layer-bonded discs and is the most likely part in the head to snap. Lying flat, the neck's bending runs along the layers. The ball gets slight stair-steps top and bottom, which you sand or run in. Print at 0.12 mm layers. |
| Snap-fit socket (R3.05, open face, two 0.8 mm slots) | **Cavity axis horizontal, slots lying in the XY plane** (the two petals one above the other) | The petals are short cantilevers along the socket axis. With the axis horizontal, their root bending stress runs along the layers. With the axis vertical, it runs across the layers, and Fictiv says to halve the allowable strain in that case. Cost: the top of a 6.1 mm spherical cavity is a small overhang, so expect slight sag and size it on the coupon. Print both orientations on the coupon and keep the one that survives 20 snap cycles. |
| Eye shells (R20/R16), front cap | **Split face down, dome up**, no outside supports | The outer cosmetic surface needs no support. The inner ceiling near the pole (inside R16) is an internal overhang. Either accept a little sag (hidden) or use internal tree supports with a PETG interface. |
| Eye shells, rear ring | Split face down | Flat seating face, no supports. |
| Curved swept brow bars | Lay the plane of the curve on the bed | The sweep then runs along the layers. If the curve is truly 3D, consider splitting the part or adding a flat datum face in CAD rather than standing it up. |
| Frame and skeleton (150 to 220 mm) | Largest flat face down; insert holes vertical where possible | Stiffness comes from walls. Long PLA parts barely warp on textured PEI. |
| Jaw tray | Floor down | Servo ear bosses and insert holes come out vertical. |
| Hex face nodes | Hex face down, insert or screw hole vertical | Small footprint, so add a brim. |

**Load direction versus layer lines, in short:** levers and snap petals must flex *within* a layer plane. Anything that peels layers apart (a vertical neck, a vertical snap petal, a boss loaded sideways) will be the first to fail.

---

## 2. Hole accuracy: what 2.0 / 2.25 / 3.0 / 3.2 mm holes actually become

### Measured shrinkage on Bambu machines (PLA, vertical holes)

User measurements in the [Bambu forum "printed holes come out smaller" thread](https://forum.bambulab.com/t/did-you-know-printed-holes-can-come-out-smaller-than-designed/261780) **[src]**:

| Designed | PLA result | PETG result |
|---|---|---|
| 1.0 mm | 0.56 | 0.28 |
| 2.0 mm | **1.74** | 1.60 |
| 5.0 mm | 4.83 | 4.78 |

Another user in the same thread measured an average of about 0.2 mm undersize from 2 to 200 mm.

Extrapolated expectations for this design. These are interpolations, **[unsure]** until the coupon confirms them:

| Feature | Designed | Likely as-printed (PLA, vertical) | Consequence |
|---|---|---|---|
| Pin glue bore | 2.00 | ~1.75–1.80 | Pin will not enter. Must be compensated or drilled. |
| Pin running bore | 2.25 | ~2.00–2.05 | **Binds** on a Ø2.00 pin. Must be fixed. |
| Rod press bore | 3.00 | ~2.80–2.85 | Too tight to press without cracking a thin part. |
| Carriage running bore | 3.20 | ~3.00–3.05 | Will bind. |

Other causes from the same thread: the polygon facets of a coarse STL shrink round holes, so export fine STL or import STEP. Flow calibration matters too.

### The X-Y hole compensation setting in Bambu Studio

- Location: Process → Quality. "X-Y hole compensation" (holes) and "X-Y contour compensation" (outer outlines) are separate settings, in mm, default 0. A positive value enlarges holes ([Bambu wiki](https://wiki.bambulab.com/en/software/bambu-studio/xy-hole-contour-compensation), summarized from search because the page refused my fetcher).
- The value applies to the **radius**: +0.1 opens the diameter by about 0.2 mm ([Kingroon/Orca explainer](https://kingroon.com/blogs/3d-print-101/understanding-orca-slicer-hole-compensation)).
- It acts only on **closed holes in the XY plane**, i.e. vertical holes, and applies **the same offset to every hole regardless of size** ([forum thread above](https://forum.bambulab.com/t/did-you-know-printed-holes-can-come-out-smaller-than-designed/261780)). Small holes shrink more than large ones, so one global value cannot fix 2.0 and 4.0 mm insert holes together.
- A separate "auto circle contour-hole compensation" exists, which Bambu says may not behave as expected with non-Bambu filaments ([wiki](https://wiki.bambulab.com/en/software/bambu-studio/manual/auto-circle-contour-compensation)).

**Recommendation:** leave slicer hole compensation at **0**. Put measured per-diameter corrections into the CAD hole table instead: the existing `features.py` hole-table / `drill_x` workflow is the right place. Then hand-ream the critical bores anyway. This keeps the result predictable and independent of the slicer version.

### Horizontal holes

- Without support, the top of a horizontal hole sags or flattens. Prusa moderators suggest printing at 45°, using supports, or using hex or diamond holes ([Prusa forum](https://forum.prusa3d.com/forum/prusaslicer/horizontal-holes-2/)). Overhangs of about 45 to 60° print cleanly ([Prusa KB, modeling with 3D printing in mind](https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135)).
- **Design rule [practice]:** for any horizontal pin or rod bore, model a **teardrop** (45° point upward) or a flat-top "bridged" diamond, and ream it round afterwards. A 2 to 3 mm teardrop leaves only a small tip of material, which the drill removes.

### Reaming

- Use a **hand pin vise or a drill at very low RPM**. Fast drilling melts PLA and leaves the hole oversize and gummy **[practice]**.
- Suggested bits, to confirm on the coupon:
  - Glue bore: 2.0 mm, for a slip fit with CA.
  - Running bore: 2.1 or 2.2 mm. Running clearance of about 0.1 to 0.2 mm matches the forum's "0.2 mm gap = spinning cylinder" rule of thumb.
  - Rod press bore: 2.9 mm, for a light press.
  - Carriage bore: 3.1 or 3.2 mm.
- Having a set of 0.1 mm-step drills from 1.8 to 3.3 mm makes this routine.

### Calibration and tolerance-coupon procedure (do this before the full print)

1. Run the printer's built-in calibration plus Bambu Studio's flow-dynamics and flow-rate calibration for the exact PLA spool you will use.
2. **Hole coupon.** Print a 3 mm-thick plate, flat, in the lever profile (section 3a):
   - vertical holes 1.80–2.50 mm in 0.05 steps;
   - vertical holes 2.80–3.50 mm in 0.05 steps;
   - M3 insert holes at 3.9 / 4.0 / 4.1 / 4.2 / 4.3;
   - the same 2.0/2.25/3.0/3.2 holes as horizontal teardrops in a 10 mm block.
   Engrave the size next to each hole.
3. Measure with the **actual pins and rods**, not calipers alone: find the hole where a Ø2 pin slides freely, where it is a light push, and where it must be pressed. Record designed → actual in the hole table.
4. **Function coupons:**
   - one lever pair on a pin (glue bore + running bore);
   - one rod and carriage;
   - three ball/socket pairs (socket R3.00 / 3.05 / 3.10, and slots 0.6 / 0.8 / 1.0), each in both socket orientations;
   - two insert bosses with 1.6 and 2.4 mm walls;
   - one MG996R ear-mount bracket.
5. Snap each ball 20 times, swing it through its 31° range, and pull-test by hand. Leave a lever loaded with a small weight for 48 h to see creep.
6. Freeze the hole table, then print the pilot module (section 7).

---

## 3. Bambu Studio settings for strong functional parts

Principles:
- **Walls beat infill.** CNC Kitchen's hook tests found more perimeters raise strength far more than more infill. Thicker extrusion widths can beat extra perimeters: 2 walls at double width failed at ~39 kg, 4 normal walls at ~33 kg, 2 normal walls at ~20 kg ([CNC Kitchen, extrusion width](https://cnckitchen.com/blog/the-effect-of-extrusion-width-on-strength-and-quality-of-3d-prints)).
- **Creep depends on layer height, infill percentage and infill pattern** ([Polymers 2020, PLA tensile creep](https://pmc.ncbi.nlm.nih.gov/articles/PMC7764475/)). Denser parts with finer layers creep less.

Starting values are below. Bambu's stock "0.20mm Standard" profile is lighter on walls; **[unsure]** of its exact defaults in the current release, so compare before overriding.

| Setting | (a) Thin levers, arms, links, balls, sockets, carriages | (b) Frames, skeleton, jaw tray, face nodes | (c) Cosmetic shells (eye caps, brow covers, face plates) |
|---|---|---|---|
| Layer height | 0.16 mm (0.12 for ball/socket parts) | 0.20 mm | 0.12–0.16 or adaptive / variable layer height |
| Line width | 0.42 outer / 0.45 inner (defaults) | 0.42 / 0.45–0.5 | defaults |
| Wall loops | **4** (a 2.5 mm arm becomes essentially solid) | **4**; add a height-range or part modifier for **5–6 around insert bosses and servo ears** | 3 |
| Top / bottom shells | ≥0.8 mm each (5 / 5 at 0.16) | 5 top / 4 bottom (≥0.8 mm) | 6 top (no pillowing) / 3 bottom |
| Sparse infill | 50–100% (gyroid or rectilinear); the part is almost all wall anyway | 25–35% gyroid (isotropic) or cubic | 10–15% gyroid |
| Wall generator | Arachne (default); try Classic on the hole coupon if holes come out lobed **[unsure]** | Arachne | Arachne |
| Seam | **Paint the seam** onto a flank that never bears or slides (not inside a running bore, not on a ball) | Aligned / back | Back, or scarf seam on visible shells |
| Outer wall speed | Slow (~60–100 mm/s) for round holes | default | slow, for surface quality |
| Precise wall / arc fitting | On if present **[unsure]**: the name and availability depend on the Studio version | On | On |
| Brim | Auto or outer brim for small footprints (balls, nodes, pins) | Usually none | Brim on dome caps (small contact ring) |
| Hole compensation | 0 (corrections live in CAD) | 0 | 0 |
| Ironing | Off | Off | Optional on flat visible tops |
| Supports | Avoid by design | Tree, buildplate-only | Tree with PETG interface (dual nozzle) |

Bambu Studio lets you **override process settings per object** on the same plate, so one plate can mix profiles (a) and (b).

**Seam detail:** every hole has its own inner-wall seam, a small bump. In a 2.25 mm running bore that bump alone can cause binding. Paint the seam, or rely on the reamer.

---

## 4. Heat-set inserts (M3) in PLA

- **Hole:** for the common "standard" M3 × 5.7 insert (CNC Kitchen / ruthex style, Ø4.6 knurl), the manufacturer table gives a **4.0 mm hole, 5.7 mm length, minimum wall 1.6 mm** ([ruthex RX-M3x5.7 table via 3djake](https://www.3djake.com/ruthex/threaded-insert-m3-100-pieces?sai=15206); the column mapping is inferred **[unsure]**). An RS PRO insert of the same size also specifies a 4 mm hole ([RS](https://uk.rs-online.com/web/p/threaded-inserts/2040620)).
- A printed 4.0 hole comes out smaller, and one published test found **4.2 mm in CAD** gave the easiest install for a 4.0-spec insert ([QIDI guide](https://qidi3d.com/blogs/guides/heat-set-inserts-3d-prints)). CNC Kitchen sells a test part with M3 holes from 4.0 to 4.4 mm for exactly this reason ([CNC Kitchen tips](https://www.cnckitchen.com/blog/tipps-amp-tricks-fr-gewindeeinstze-im-3d-druck-3awey)). Size it on the coupon (3.9–4.3).
- **Depth:** blind holes about **1 mm deeper than the insert**. Use straight holes, not tapered, and usually no chamfer (CNC Kitchen) **[src]**.
- **Wall:** 1.6 mm is the stated minimum. I recommend **≥2.0–2.5 mm** radial with 5–6 wall loops locally, so the insert sits in solid perimeters rather than infill **[practice]**.
- **Iron temperature for PLA:** about **225 °C**, roughly 10–20 °C above print temperature (CNC Kitchen) **[src]**. Push about 90% in with the iron, then seat the last bit flush with a flat tool and hold a few seconds while it cools. Inserts creep back out if released hot. A centering-pin tip keeps them square.
- **Orientation:** insert axis vertical (round hole). Put insert holes on top faces where possible, so the melt flows down into the blind end.

---

## 5. Snap-fit ball joints in PLA (R3 ball / R3.05 socket / 0.8 mm slots)

**Reality check.** The nominal 0.05 mm radial clearance is below what FDM reproduces: stair-steps are ±0.05–0.1 mm, and small spherical cavities shrink like holes. The as-printed fit will be decided by the coupon, not the CAD.

**Strain budget.** Allowable snap strain for PLA is about **4–8%**, **halved for Z-axis cantilevers** ([Fictiv](https://www.fictiv.com/articles/how-to-design-snap-fit-components)). Hackaday notes PLA's elongation at break is typically about 8% ([Hackaday](https://hackaday.com/2022/11/11/oh-snap-3d-printing-snapping-parts-without-breakage)).
- Cantilever check: ε ≈ 1.5·t·y / L².
- Example **[my calc]**: a petal 1.0 mm thick and 3 mm long, deflecting 0.15 mm radially, gives ε ≈ 1.5·1.0·0.15/9 ≈ **2.5%**. That is fine in XY, marginal in Z.
- So the mouth interference (the ball diameter minus the mouth opening) should stay at about **0.2–0.3 mm on diameter** for these petal lengths. Check against the actual CAD mouth diameter.

**Fatigue.** The petals flex only during assembly. In service the ball should rotate without spreading them. Repeated assembly and disassembly fails "well below" rated stress (Fictiv). PLA is brittle and moisture-sensitive (Hackaday comment). Plan for **≤10–20 snap cycles per socket**, and print spares.

**Printing so they don't crack:**
- Socket axis horizontal, slots in XY, as in section 1.
- 0.12 mm layers, 4 walls, 100% infill.
- Put a radius about half the wall thickness at each slot root ([Fictiv](https://www.fictiv.com/articles/how-to-design-snap-fit-components)). A sharp slot end is the crack starter.
- Ball neck printed flat. If the neck still breaks, thicken it to R1.75 before changing material.

**Post-processing:**
- Deburr the mouth with a countersink or knife.
- Run the ball in by hand 20–30 swings.
- If tight, size the socket with a Ø6 ball-end burr, or press in a **warm Ø6 steel ball bearing** to iron the cavity round **[practice, unverified]**.
- Lube with dry PTFE or silicone grease **[practice]**.

**Material:** if PLA sockets crack on the coupon, print **sockets only** in PLA Tough+ or PETG, both more ductile. Keep the balls in PLA.

---

## 6. Gluing Ø2 pins

| | CA (thin / medium) | Epoxy |
|---|---|---|
| Fit needed | Tight, near-zero gap | Gap-filling (~0.05–0.1 mm) |
| Strength on PLA | Ranked above epoxy in a hobby PLA bond test; epoxy sometimes let go at the PLA interface ([Instructables test](https://www.instructables.com/Testing-the-Best-Glue-for-PLA-3D-Printed-Parts)) | Preferred by guides for load-bearing and gap joints ([Snapmaker](https://www.snapmaker.com/blog/best-glue-for-pla-3d-prints/)) |
| Risk | **Wicks by capillarity**: thin CA runs along the pin into the running bore | Slow (up to 24 h), messy, but does not wick |

No controlled pin-in-PLA test was found **[unsure]**. Test both on the lever coupon.

**Recommendation:** **medium (gel-ish) CA** in a glue bore reamed to exactly 2.0 mm, so the pin is a light push. Use epoxy (5-minute) where the glue bore is near the running bore or loosely drilled. Rough the pin end with sandpaper for either.

**Keeping glue out of the running bore [practice]:**
1. Where the design allows, **glue the pin into its fixed part alone first** and let it cure before the moving part goes on.
2. If it must be assembled first (for example a clevis), make the glue bore the **last** bore the pin enters. Apply glue only at the pin's tip as it goes into that bore, or wick it from the outside face after insertion.
3. Before assembly, wipe a **film of petroleum jelly or silicone grease** on the pin section that will run, and in the running bore. CA and epoxy won't bond there.
4. Put a **PTFE or wax-paper shim** in the gap between the parts while it cures, then remove it. This also sets the end-play.
5. Do not use thin CA or accelerator next to the joint. Cycle the joint once 30–60 s after applying CA, before it fully sets.

---

## 7. Batch planning

- **Group plates by module and profile**, not just by nesting density: eyes, brows, jaw, frame, face nodes. Use one 3MF project per module, with a plate per profile. Use per-object process overrides when a few (a) parts ride on a (b) plate.
- **Print small parts in batches.** Many copies per plate also give each layer more cooling time, so tiny parts like ball links and nodes come out rounder than a single part printed alone **[practice]**. Print **+50% spares** of levers, ball links and sockets, and **2×** of anything with a snap.
- **Time estimate:** slice every plate ("Slice all") and sum Bambu Studio's estimates. Calibrate against the coupon plate (estimate versus actual) and apply that ratio to the rest. As a rough guess, 60–80 parts with mostly small levers come to roughly 3–6 plates per module **[unsure, depends on CAD]**.
- **Order:**
  1. printer and flow calibration;
  2. hole coupon + function coupons (section 2), with the result frozen into the hole table;
  3. **pilot module: the jaw** (tray + MG996R + linkages + inserts), assembled and run for hours, because it carries the largest servo load;
  4. eyes (the most precise module);
  5. brows and face nodes;
  6. frame and skeleton last, so earlier fit lessons can still change it.
- **Material hygiene:** keep PLA dry in the AMS 2 Pro. Moisture makes PLA more brittle, which matters for snaps (Hackaday comment).

---

## 8. Supports

- **Default:** tree supports, *buildplate only*, used only where unavoidable.
  - Bambu Studio offers normal (grid/snug) and tree (organic/slim/strong/hybrid) styles, a support-interface pattern, and interface layers ([Bambu wiki: support](https://wiki.bambulab.com/en/software/bambu-studio/support), [PrintPal summary](https://printpal.io/wiki/supports-guide)).
  - One forum user found "hybrid" tree in auto mode left **zero Z-gap and zero interface layers**. Check these manually ([Bambu forum](https://forum.bambulab.com/t/looking-for-some-guidance-on-support-settings/125781/3)).
- **Dual nozzle:** set the support *interface* filament to PETG for PLA parts, with zero top Z-distance. PLA and PETG don't bond, so the interface peels cleanly and leaves a near-cosmetic underside **[practice; Bambu sells "Support for PLA/PETG" for the same purpose]**. Expect slight warping where PETG touches PLA.
- **Design out (the CAD can still change):**
  - Horizontal bores: use teardrops or bridged diamonds (section 2).
  - Downward-facing edges: use **45° chamfers instead of fillets**.
  - Bosses and ledges under frames: put a 45° gusset under them.
  - Insert bosses: put them on faces that print facing up.
  - Brow bars: add a flat datum face so they lie flat.
  - Eye cap: accept or cone the inner pole overhang; never support the outer dome.
  - Snap slots: open toward the side, not the bed.
  - Long thin arms: add mouse-ear pads to the CAD, or use the slicer brim, rather than supports.

---

## 9. Failure modes and mitigations

| Failure | Mechanism | Mitigation |
|---|---|---|
| **Creep under steady servo or spring load** | PLA creeps noticeably even well below Tg under sustained flexural load ([arXiv 2302.11240](https://arxiv.org/abs/2302.11240)). Rate depends on layer height, infill percentage and pattern ([Polymers 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7764475/)). | Don't hold loads with servos at end stops; use software limits and detach idle servos. Use 4+ walls and dense infill on loaded levers. Carry screw clamp loads on brass inserts, not plastic threads. Avoid preloaded springs on PLA cantilevers. If a frame part sags in the pilot, switch that part to PETG or PETG-CF. |
| **Heat near servos** | Bambu PLA Basic HDT is 57 °C at 0.45 MPa, Vicat 57 °C ([Bambu PLA Basic TDS](https://cdn.shopify.com/s/files/1/0380/5149/files/Bambu_PLA_Basic_Technical_Data_Sheet.pdf), values via a reproduced copy). PLA Tough+ is only ~61 °C (retailer figure **[unsure]**). PETG is ~70+ °C. A stalled MG996R gets hot **[unsure how hot; measure on the pilot]**. Never leave the head in a hot car or sunny window. | **MG996R mounts, ear brackets and the jaw-servo cradle are the best candidates for PETG** (or PETG-CF / PA-CF if you have a hardened nozzle). Avoid stalling: the jaw should not hard-stop against its own frame under servo torque. Leave an air gap and vents around servo cases. |
| **Layer delamination on levers** | Bending across layers | Flat orientation (section 1); 4 walls; no vertical thin necks. If a lever must stand, thicken it. |
| **Pivot-bore wear / slop** | Steel pin on PLA, small contact area, layer-edge seams | Ream round, paint seams out of bores, use dry PTFE lube. Make bosses ≥2× the bore Ø. If a high-cycle pivot (for example the eyelids) wears loose in the pilot, re-drill and press in a brass tube bushing; the bore is already sized for it. |
| **Snap socket cracking** | Over-strain, Z-loaded petals, sharp slot roots, dry-brittle PLA | Orientation (section 1); root radii; ≤0.3 mm interference; sockets in Tough+/PETG if needed. |
| **Insert pull-out / spin** | Thin wall, insert sitting in infill, released hot | ≥2 mm wall with local extra walls; hold while it cools. |
| **Undersized or binding holes** | See section 2 | Coupon → hole table → ream. |
| **Servo ear screws stripping PLA** | Self-tapping into plastic | Pilot holes sized on the coupon (for the MG996R's ~M3/#4 self-tappers). If a mount will be screwed more than a few times, use an M3 insert + machine screw instead **[practice]**. |

### Where to use something other than PLA

| Material | Use for | Why |
|---|---|---|
| **PLA** (default) | Everything not listed below | Stiff, accurate, easy |
| **PLA Tough+ / PLA+** | Snap sockets, thin levers that see impact | More ductile, but **no** heat gain over PLA (~60 °C) |
| **PETG** | Servo cradles and ear mounts, jaw tray if it runs warm, snap sockets | ~70+ °C, tougher, lower brittleness. Holes shrink a bit **more** than PLA (forum data), so it needs its own coupon. |
| **PETG-CF** | Frame and skeleton parts that sag or flex in the pilot | Stiff, dimensionally stable, better heat. Needs a hardened nozzle. |
| **PA / PA-CF** | High-cycle pivot links or bushings, gear-like wear parts | Best wear and fatigue resistance. Must be dried. CF needs a hardened nozzle. Probably overkill for a desktop head. |
| **TPU** | Bump stops, the jaw closing pad, vibration grommets under servo ears | Damps servo buzz and shock. **Main nozzle only, fed directly** (Notebookcheck). |

---

## Sources (main)
- X2D specs: [engineering.com](https://www.engineering.com/?p=147752), [Notebookcheck review](https://www.notebookcheck.net/Bambu-Lab-X2D-Combo-review-Dual-nozzle-3D-printer-tested.1311491.0.html), [3D Printing Industry](https://3dprintingindustry.com/news/bambu-lab-launches-x2d-dual-nozzle-3d-printer-targeting-reduced-post-processing-and-material-waste-251005/)
- Bambu wiki: [X-Y hole/contour compensation](https://wiki.bambulab.com/en/software/bambu-studio/xy-hole-contour-compensation), [auto circle compensation](https://wiki.bambulab.com/en/software/bambu-studio/manual/auto-circle-contour-compensation), [supports](https://wiki.bambulab.com/en/software/bambu-studio/support). Content came via search snippets; the wiki blocked direct fetch.
- Bambu forum: [holes smaller than designed](https://forum.bambulab.com/t/did-you-know-printed-holes-can-come-out-smaller-than-designed/261780)
- CNC Kitchen: [heat-set insert tips](https://www.cnckitchen.com/blog/tipps-amp-tricks-fr-gewindeeinstze-im-3d-druck-3awey), [extrusion width vs strength](https://cnckitchen.com/blog/the-effect-of-extrusion-width-on-strength-and-quality-of-3d-prints)
- Inserts: [ruthex M3x5.7 table (3djake)](https://www.3djake.com/ruthex/threaded-insert-m3-100-pieces?sai=15206), [QIDI insert sizing guide](https://qidi3d.com/blogs/guides/heat-set-inserts-3d-prints)
- Snap fits: [Fictiv](https://www.fictiv.com/articles/how-to-design-snap-fit-components), [Hackaday](https://hackaday.com/2022/11/11/oh-snap-3d-printing-snapping-parts-without-breakage)
- Materials: [Bambu PLA Basic TDS](https://cdn.shopify.com/s/files/1/0380/5149/files/Bambu_PLA_Basic_Technical_Data_Sheet.pdf), [Bambu PLA Tough TDS](https://cdn.shopify.com/s/files/1/0380/5149/files/Bambu_PLA_Tough_Technical_Data_Sheet.pdf), [All3DP PLA/PETG Tg](https://all3dp.com/2/pla-petg-glass-transition-temperature-3d-printing/)
- Creep: [Polymers 2020 PLA creep](https://pmc.ncbi.nlm.nih.gov/articles/PMC7764475/), [arXiv 2302.11240](https://arxiv.org/abs/2302.11240)
- Prusa: [modeling for 3D printing](https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135), [horizontal holes thread](https://forum.prusa3d.com/forum/prusaslicer/horizontal-holes-2/)
- Glue: [Instructables PLA glue test](https://www.instructables.com/Testing-the-Best-Glue-for-PLA-3D-Printed-Parts), [Snapmaker glue guide](https://www.snapmaker.com/blog/best-glue-for-pla-3d-prints/)

### Gaps (not found or not verified)
- Bambu's own X2D spec page and wiki pages could not be fetched directly (HTTP 403/402). Figures come from reviews and search snippets.
- Whether the stock X2D nozzle is hardened.
- CNC Kitchen's own Z-strength and PLA creep numbers. CNC Kitchen's M3 insert poster values (only the ruthex/RS tables were readable).
- Will Cogley's own print settings: none published that I could find. Builders of his eye mechanisms report 0.2 mm layers, mostly support-free parts, and a brim plus slow speed for the eyeball ([Instructables](https://www.instructables.com/DIY-Compact-3D-Printed-Animatronic-Eye-Mechanism), [MakerWorld listing](https://makerworld.com/models/1217039)).
- MG996R case temperature under stall.
- Any controlled CA-versus-epoxy pin pull-out data in PLA.
