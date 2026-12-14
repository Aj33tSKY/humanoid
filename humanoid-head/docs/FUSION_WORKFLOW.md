# Fusion workflow (via Fusion's built-in MCP server) — working notes

Updated 2026-12-10. Status: batch 1 (eye/lid linkage, 13 parts) BUILT and verified (vol ≤0.5%, size/position ≤0.1 mm). Saved: headv2/fusion_out/head_v2_batch1.f3d.

## Setup that worked
- Install Fusion, sign in (Personal licence), Preferences → General → API → enable **Fusion MCP Server**.
- `claude mcp add --transport http autodesk-fusion http://127.0.0.1:27182/mcp`. The `/mcp` screen shows "SDK auth failed … 404". **Ignore it**: the tools still load (`fusion_mcp_read / execute / update`).
- Fusion 2707.1.23, Personal (Hobbyist). Design type is parametric by default.

## What we learned
- **Mesh → solid conversion:** faceted works (every triangle a face, same as Onshape). **Prismatic fails: "No rights for mesh conversion"** on the Personal licence. So parts are rebuilt from fitted specs (`headv2/gen_parts.py`), not converted.
- `MeshUnits.MillimeterMeshUnit` (not `…MeshUnits`). A failed script **rolls back everything it did** (including imports).
- `constructionPlanes.add` → "Environment is not supported". So **build each part flat on the XY plane**, offset layers with `OffsetStartDefinition`, then set `occurrence.transform2` with `Matrix3D.setWithCoordinateSystem(origin, X, Y, N)` to place it in assembly position. Lengths are cm in the API.
- **Placement:** `occ.transform2 = m` after creation is NOT kept in a parametric design (reset on next recompute). Create the component with `addNewComponent(m)` instead.
- **Measuring:** `body.boundingBox` is loose for rotated parts; use `meshManager.createMeshCalculator()` node coordinates (already world coords for occurrence bodies). A part can legitimately be several bodies (CentralServoHorn = 3): sum volumes.
- Hole disks: a sketch with circles inside an outline makes extra profiles for the hole disks; skip those profiles (match by centroid and area) before extruding.
- Verification test: VerticalLever → 91 faces, volume 1.57 cm³ vs mesh 1.60, extents and position match.
- **Heat:** never run parallel jobs (a 15-process run overheated the laptop and left orphans). Use `WORKERS=1` + `nice -n 19`.
- **Fit quality is measured by IoU** (overlap with the original), not volume. Volume hides wrong shapes. `headv2/audit_detail.py` finds missing details (blobs).
- Weak or curved parts so far: LidBR(+02) 0.45, Part_11 0.74, Part_14 0.04, Component74(+02) 0.85, Part_1 0.80; borderline: JawLink 0.93. Good but many layers: JawBase, LidTR, LowerLeftLip, Part_12, Part_13 (raise layer cap, now 150).

## Files
- `headv2/gen_parts.py` (fitter; env `ONLY=a,b` picks parts, `WORKERS`), `headv2/_gen_b1/` (batch 1 specs + reference numbers), `headv2/fusion_build.py` (builder run inside Fusion).

## Save routine
Export after each batch: `exportManager.createFusionArchiveExportOptions(path)` → `headv2/fusion_out/*.f3d` (local, no cloud save needed).

## Hangs (learned 2026-12-10)
- A Fusion script cannot be interrupted. A part that hangs the profile/extrude step (EyeCorePivotHolder: 23 layers, 1284 pts, valid outlines — cause unknown) pins Fusion at 100% CPU with growing RAM and the MCP stops answering. Only fix: force-quit Fusion (unsaved work lost).
- Therefore the builder (a) has a time budget per call, (b) skips a known-bad list, (c) **exports a checkpoint .f3d after every part** and appends to `headv2/fusion_out/progress.jsonl`, so a crash loses at most one part. After a restart: `importManager.createFusionArchiveImportOptions(<checkpoint>)` + `importToNewDocument`, then rerun `build_batch` (it skips parts already present).

## Status 2026-12-10 night
Batch 1 (13) + batch 2 (≈29) built = ~42 parts in `headv2/fusion_out/head_v2_batch2.f3d`. Heavy/curved parts (>19 layers or >1000 pts: JawBase, LidTR(+02), LowerLeftLip, Part_4/8/9/12/13/29/34/37/40, TopBase, UpperLeftLip, EyeCorePivotHolder) NOT built — they hang Fusion's joins; need loft/revolve or a few-slab approximation. Volume off >3%: Part_19 (+13%), SnapEyemech_v20_02 (+8.6%), Part_20 (+4.6%) — to inspect. Lids (LidBR, Part_11/14, Component74, Part_1) are poor fits, also unbuilt.

## Status 2026-12-11 (after the crash investigation)
Root causes found:
1. **Slots built as solid** — nested (odd-depth) loops make inner profiles; builder only skipped circles. Fixed with `hole_loops()` (15 parts affected). Also drop sliver loops <0.05 mm² and skip empty layers (else "invalid profile(s) for Extrude").
2. **Freezes** — joining 20–100 near-coincident layer bodies. Fixed by `mode='stack'` (NewBody per layer, no joins; parts are multi-body components).
3. **Slow builds** — `sketch.isComputeDeferred = True` while adding curves; and build in a FRESH small design (`build_group`), ~10× faster than in the big 50-part design (Part_34: 22 s vs >246 s).
4. A script that errors rolls back ALL its work → catch per part, checkpoint after every part.

Files: `fusion_out/head_v2_checkpoint.f3d` (48 parts: batches 1+2 + Part_4, JawBase, EyeCorePivotHolder, LidTR(+02), Part_12/13/29), `fusion_out/parts/heavy_stack.f3d` (Part_34, LowerLeftLip, Part_37, Part_40, Part_8, Part_9, TopBase), `parts/heavy_stack_b.f3d` (UpperLeftLip).
Known gaps: Part_20 fit +4.6% (needs finer refit); curved/poor-fit parts unbuilt (LidBR+02, Part_11, Part_14, Component74+02, Part_1 copies, JawLink, others); no assembly/overlap check; no detail audit (side holes/chamfers).
Smoothing: parts are stair-stepped on sloped faces. Plan: print original STLs for unmodified parts; rebuild properly (sketch→loft/fillet) only parts we redesign. Visual-hull test: only Part_29/Part_40 are clean 2-view extrusions (IoU 0.95); the other heavy parts are real 3D shapes.

## Clean parametric redesign (started 2026-12-11) — user direction
Goal changed: NOT mesh copies. Functionally equivalent, resembling the shape, clean features, no overlaps/bumping; mechanisms (jaw, eyes, lids) must match the originals' interfaces (pivot positions, hole sizes, servo mounts, motion range).
Tools:
- `headv2/feature_probe.py <Part>` → `probe/<Part>.json` (local OBB frame, local→world matrix, round holes per axis) + `.png` (silhouettes, sections).
- `headv2/clean_parts.py` (runs in Fusion): one function per part; fresh design; user parameters; sketches with dimensions tied to parameters; placed via the probe frame (component X=l1, Y=l2, Z=l0); saves `fusion_out/clean/<Part>.f3d` + `.stl`.
- `headv2/compare_clean.py <Part>` → IoU vs original, missing/extra blobs, `probe/<Part>_diff.png` overlay (black original, red clean). NB the Fusion STL export is in component coords; the script maps it.
- Look at originals in 3D: insert the STL meshes into a scratch design, `meshBody.isLightBulbOn` to isolate, `fusion_mcp_read screenshot` with a direction.
Learned: re-orthonormalise frames (rounded JSON → "invalid argument transform"); arc sweep sign matters (`addByCenterStartSweep` +π is CCW); chamfer before fillet when the edges meet.
Done: **ULLLinkA** (IoU 0.91, exact bbox, no extra material; 10 parameters, 13 faces).
Jaw/lip interfaces (world mm, hinge axis = world X): LowerLeftLip bores d3.6 at (y -56.55, z -81.69) and (z -93.69); UpperLeftLip bores d3.6 at (y -66.0, z -37.74 / -49.74) = ULLLinkA/B pivot holes d4.3 (12 mm pitch). ULLLinkB lower hole d5.29 at (y -52.74, z -46.45).
**LowerLeftLip done** (IoU 0.962, bbox ±0.07 mm, 1 body, 72 faces, smooth): blade = loft through 8 simplified X-sections (x 9.8→27.2, `probe/LowerLeftLip_xsections.json`), flange = 4-section loft (x 27.2→31.35), 2× Ø3.6 bores along X at 12 mm pitch, 2× M3 nut traps (5.7 AF, 2.65 deep) on the flange inner face.
Recipe that works for sculpted parts: (1) look at the original in Fusion screenshots; (2) find the functional axis from the mating parts (here: link pins → world X); (3) slice along that axis — if sections are simple polygons, loft them (smoothed: buffer ±0.6, simplify 0.15); split the loft where the area jumps (separate feature, e.g. a flange); (4) bores/nut traps as parametric cuts measured from interior hole loops; (5) compare overlay, iterate. ~6 iterations per part.

### Clean jaw group: status (2026-12-11)
| Part | IoU | Method |
|---|---|---|
| ULLLinkA | 0.91 | plate + boss, parametric holes |
| ULLLinkB | 0.99 | S-silhouette prism INTERSECT X-axis slot (filter: drop only the full/half hole discs) |
| LowerLeftLip | 0.97 | X-sections loft + flange + hex nut traps |
| UpperLeftLip | 0.94 | same; loft_chain fallback |
| JawLink | 0.95 | `two_view()`: side silhouette INTERSECT plan-along-X, plus `clip_loft` (twisted foot chamfer, sections l2 -27..-16 with boxes above and below) and a bounded `plane_cuts` underside; stepped holes along X from `two_view_spec.py` |

Lessons:
- Use the silhouette (projection union), not a single mid-section, for the base profile of a two-view part.
- A clip loft through noisy sections (counterbores) splits the body. Loft only the clean zone and box the rest.
- Hole cuts target the largest body (`max(occ.bRepBodies, key=volume)`).
- Keep clean_parts.py ASCII (Fusion's exec reads it as ascii); open with encoding='utf-8' anyway.
- Collision check vs neighbours: JawLink clean overlaps JawBase 73 mm3 (orig 166), TopBase 1 (orig 0).
| JawBase | 0.935 | `two_view()` 3-view hull INTERSECT `x_slabs` (x_slabs.py: sections along X, break where change > 14 mm2, slab = union of its sections, exact abutment; a 0.03 mm overlap gave ASM_INCONS_REL). Drill-point cones are collapsed into blind bores (`fix_cones`). 4,300 faces (dense polylines), to simplify later. |

JawBase collision check against neighbours (clean vs original, mm3): every overlap is unchanged within ~15 mm3 (JawLink 214/215, M4Insert 124/124, MG90s__08 144/131, MG90s__11 90/149, Part_1 1954/1857). These baseline overlaps are inserts, mating faces and servos seated in pockets, so the filled slanted pocket (~0.7 cm3) hits nothing new.

## Approach change (2026-12-11): design like a human, don't trace
The user rejected the traced/slab/silhouette rebuilds: too many faces, asymmetric, awkward. New rule: screenshot the
original, write its feature list, measure only the dimensions those features need, and build it with simple
dimensioned sketches, extrudes, fillets, hole cuts and mirror. Code: `headv2/designed_parts.py` (class `Part`).
Output: `fusion_out/designed/`. The traced versions are archived in `fusion_out/clean/archive_traced/`.

JawBase (designed v1): 69 timeline features, 172 faces (traced version: 935), 1 body, 23.6 cm3 (orig 24.1), IoU 0.867.
Feature tree: cheek block (rect + r5/r2.5 fillets) -> pivot arm (bar + r3.5 boss) -> side wall (profile with window,
front runs long to y -78) -> slanted rear cut -> holes (hinge bores + cbores, pivot, screws, bowl axis) -> mirror ->
bowl trough (r6 floor around the bowl axis) + side bosses -> U trim from above (tapered sides, r49 blends, r22.32 front,
r4.78 rear corners) -> bowl clearance Ø8 -> rear cross bar -> servo bracket C (MG90 mount) + 2 screw holes.
Neighbour overlap vs the original: same within a few mm3, except the MG90 lip servos __03/__08 (+21 mm3 each). Fusion
quirks: an intersect extrude with "through all" fails ("no target body"), so use a distance plus explicit bodies; a
join into a body that doesn't touch makes a new body, so join_all() after additive steps.
