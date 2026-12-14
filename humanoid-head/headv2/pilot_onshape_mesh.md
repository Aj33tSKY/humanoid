# Pilot: modify Head_v2 in Onshape from meshes only

Goal: find out how good this route is and how much effort it takes, before committing to it.
All part files are in `Head_v2/export/parts/` (mm, assembly coordinates, all clean and watertight). I cut them from the reference OBJ with `headv2/split_obj.py`.

## Step 1: import (about 10 min)
1. New document → **Part Studio 1**. Name the document neutrally (free tier = public).
2. **+ (bottom left) → Import**, then drag in the files below. Choose **units: millimeter** and, if Onshape asks, import as **parts/solids** (not "mesh" if both are offered).
   - `JawBase__01.stl`, `JawLink__01.stl`, `Part_21__01.stl`, `MG996R_v6__01.stl`, `LowerLeftLip__01.stl`
3. Insert them into Part Studio 1. Since all share assembly coordinates, they should land assembled.
4. **Log what you see:** do they arrive as solid parts you can select faces on, or as a mesh you can't edit? (Faces selectable, can run Hole/Extrude cut on them = good. Mesh only = fallback below.)

## Step 2: the test modification (jaw pivot, creator's hinge standard)
Make the jaw pivot use a **3 mm OD brass tube bushing in a printed seat**, with an M2 screw through it:
- Find the jaw pivot hole in `JawBase`. Measure its diameter (Tools → Measure).
- Cut a bushing seat: Ø3.15 mm through-hole, then a clearance for M2 (Ø2.1 mm) in the mating link.
- Add a printed-hole tolerance parameter, so we can tune by test print.

Record for each step: **worked / worked with workaround / impossible**, plus minutes spent.

## If the imports are mesh-only (likely fallback)
- You can't cut or fillet faces directly. Use **reference geometry instead:** build the new part as a normal solid on top of the imported mesh (sketch on a plane, offset to the mesh's pivot), then use the mesh only as a visual and measurement guide.
- I write the parametric part as FeatureScript (a jaw-link generator with the pivot spacing, bushing diameter and tolerance as parameters). You paste it, and compare its overlay against the mesh.
- This is the "rebuild only what we change" route in the plan. The unchanged parts stay as the printed Cogley files.

## What to report back
1. Import result (editable solids, or mesh-only).
2. Any error text, verbatim.
3. Total minutes for steps 1–2.
Then I'll estimate the cost of a full mouth/jaw mod, and decide whether to wait for the CAD or go ahead.

---
## Result of step 1 (done via Chrome, 2026-12-10)
- Document "Animatronic head pilot" (public, free tier): https://cad.onshape.com/documents/75b2963749cdbc60cb563b66
- All 5 STLs imported (900 KB), **each into its own Part Studio** (JawBase__01, JawLink__01, Part_21__01, MG996R_v6__01, LowerLeftLip__01), each with one part and an "Import 1" feature. The Part Studio 1 and Assembly 1 tabs are still empty.
- Units: imported as mm (checked from the point readout). The document *displays* inches by default: change in Document settings → Units.
- Geometry arrives as a **faceted solid**: every triangle is a face, so vertices and tiny planar faces are selectable. Booleans (cut or add with new solids) should work. Hole, fillet and parameter edits on the original shapes will not (no real cylinders or planes).
- Not yet tested: an actual boolean cut, and assembling the parts with mates.
