# Onshape workflow for the Head_v2 build (no browser automation needed)

Last updated: 2026-12-10. Everything here was tested live in Onshape Free except where marked **[untested]**.

## 1. What exists
- **Onshape document:** "Animatronic head pilot" — https://cad.onshape.com/documents/75b2963749cdbc60cb563b66 (public, free tier).
  - `Part Studio 1`: the feature **Head parts (all)** (44 rebuilt parts, about 65 solids).
  - `Feature Studio 1`: the FeatureScript (`HeadParts.fs`).
  - 5 imported mesh Part Studios (JawBase, JawLink, Part_21, MG996R_v6, LowerLeftLip) + `CAD Imports` (the raw uploaded STLs; ignore it) + an empty `Assembly 1`.
- **Local files** (all in `humanoid-head/headv2/`):
  - `split_obj.py`: cuts the 171 MB reference OBJ into per-part STLs → `Head_v2/export/parts/`.
  - `gen_parts.py`: fits each part as stacked extrusions + parametric holes, and writes `featurescript/_gen/`.
  - `build_fs.py`: assembles `featurescript/HeadParts.fs`.
  - `featurescript/README.md`, `servo_map.md`, `bom_draft.csv`, `print_plan.md`, `pilot_onshape_mesh.md`, `api_ledger.csv`.

## 2. Learnings (read before changing anything)
**Onshape account / limits**
- Free plan = **public documents only**, non-commercial, 2,500 API calls/year. The Onshape Labs MCP counts against that allocation. A browser session and the Feature Studio editor cost **0 calls**. So all scripts are copy-pasted by hand.
- Claude in Chrome works but is expensive and slow. Don't use it except for one-off setup.

**Importing meshes**
- Create → Import takes STL/OBJ. **Each STL becomes its own Part Studio** with one part. Set units to **millimeter**. The dialog defaults to Inch, and the document keeps displaying inches (change under Document settings → Units).
- Imported STL = **faceted solid** (every triangle is a face). Boolean cuts/adds work. You can't edit holes, fillets or dimensions on it. So rebuild any part we want to change.
- The imports land in assembled positions, because I split the OBJ without moving anything.

**FeatureScript**
- The template header is `FeatureScript 3132;` + `import(path : "onshape/std/common.fs", version : "3132.0");`. `common.fs` alone is enough (sketch, extrude and boolean functions all work).
- **Press Commit** in the Feature Studio, or custom features don't show in the Part Studio. The toolbar icon at the far right (cube with braces) then lists them; click one to add it. The Part Studio tracks the live version.
- A first-time setup also asks for a **version** (Create a version link in the "Add custom features → Current document" panel). Leave "Publish custom features" **unchecked** (it would expose them in public search).
- **Read an error:** hover the red feature name in the feature list. The tooltip gives the exact message.
- Bugs we hit: rounded plane vectors (use ≥8 decimals, and re-orthogonalise in script), and boolean-union on `qCreatedBy(id, BODY)` grabs sketch bodies (use `qBodyType(..., BodyType.SOLID)`).
- Sketches inside custom features leave grey point/line clutter. Hide them or add `opDeleteBodies` for the sketch bodies **[untested]**.

**Why rebuild parts at all?** The Patreon editable CAD (support ticket open) would replace all this. If it arrives, use it instead of the rebuilt parts, and keep this pipeline for parts it lacks.

## 3. The routine: how YOU do it (zero browser automation)
Do these in a normal Chrome tab, signed in to Onshape.

**A. Update the FeatureScript**
1. Terminal: `cd /Users/ajeet/Desktop/humanoid/humanoid-head` then `pbcopy < headv2/featurescript/HeadParts.fs`
2. Onshape → `Feature Studio 1` tab → click in the editor → **Cmd+A → Cmd+V**.
3. Click **Commit** (top). Wait about 5 s.
4. Go to `Part Studio 1`. If "Head parts (all)" is already in the feature list, it regenerates by itself. Otherwise use the toolbar cube icon → **Head parts (all)**.
5. Wait about 20 s. If the feature is red, hover it and copy the message.

**B. Import a new mesh part**
1. Terminal: `open /Users/ajeet/Desktop/humanoid/Head_v2/export/parts` (Finder opens it).
2. Onshape → the **+** (bottom left) → **Import…** → choose the STL file(s). Units → **Millimeter** → Import.
3. A new tab appears for each file, named after it.

**C. Regenerate everything after a code change**
```
cd /Users/ajeet/Desktop/humanoid/humanoid-head
source .venv/bin/activate
python headv2/gen_parts.py /Users/ajeet/Desktop/humanoid/Head_v2/export/parts headv2/featurescript/_gen
python headv2/build_fs.py
pbcopy < headv2/featurescript/HeadParts.fs
```
Then step A.

**D. Get things back to me**
- Errors: paste the exact tooltip text.
- Pictures: Cmd+Shift+4, drag over the part, drop the PNG in the chat.
- Geometry: right-click a part in the Parts list → Export → STL/STEP → save into `Head_v2/export/`, then tell me the filename.
- BOM: Assembly → Table → export CSV.

## 4. How to instruct me (copy and fill in)
- **New or changed part:** "Rebuild `<PartName>` with <change>, then give me the paste steps." I edit `gen_parts.py` or write a dedicated FeatureScript, regenerate `HeadParts.fs`, and say "run routine A".
- **It failed:** "`<Feature name>` is red: `<tooltip text>`". Add a screenshot of the parts if it built but looks wrong.
- **Check fit:** "Here is `<export.stl>` of `<part>`; compare it to the original." I run clearance and volume checks locally.
- **Design a mechanism change:** describe the motion wanted, and I write FeatureScript for new parts plus a local check (`hh/` kinematics, torque, collision) before you paste anything.
- **Cost rule:** I won't use Chrome or the Onshape MCP unless you say so.

## 5. Completeness (updated)
Rebuilt as parametric parts (68, each instance fitted separately, so duplicates are placed): everything in `HeadParts.fs`.
Brought in as **plain meshes for context** (`Head_v2/export/context/`, merged by category so you import 4 files, not 120):
- `shells.stl` (9.6 MB): SkullFrame, RearPlate, FrontVent, RearVent, FrontPlate, CheekBone, FanBracket.
- `servos.stl` (30 MB): 11 MG90S, 6 SG90, MG996R.
- `hardware.stl` (15.5 MB): 88 screws, shoulder screws, washers, inserts.
- `unfit_parts.stl` (10.5 MB): TopBase, Part_4, Part_11, Part_12, Part_13, Part_14, Part_21, Part_40 and two bad copies of Part_1. Printed parts the fitter couldn't match; kept as meshes until rebuilt.

**Import and show them in Part Studio 1 (routine E):**
1. Onshape → **+** → **Import…** → select the 4 files → Units **Millimeter** → tick **"Create a composite part when importing multiple or non-solid bodies"** (one toggle per category) → Import. Each becomes a tab.
2. In `Part Studio 1`: Search tools (Alt+C) → type **Derived** → choose each imported tab → select its part(s) → ✔. Repeat per file.
3. Toggle visibility with the eye icon on each derived part, to isolate a category.
Parts keep their original positions, so rebuilt parts and meshes overlay exactly. Overlap or gaps between a rebuilt part and its original mesh show errors in the rebuild.

Remaining ideas: fix the 8 unfit parts (fitter improvement), delete-sketch option (checkbox in the feature, default off, **[untested]**).
