# FeatureScript by copy-paste (0 API calls)

Workflow: I write a script here, you paste it, and you paste back anything Onshape complains about. I fix it and give you the next version. Pasting, regenerating and editing in the Onshape page cost no API calls.

**Caveat:** I can't run FeatureScript locally, so every script is untested until you paste it. Expect an error or two on the first try. The error text from Onshape is enough for me to fix it.

## One-time: make a Feature Studio
1. In your Head_v2 document, click **+** (bottom left) → **Feature Studio**. Name it `HeadTools`.
2. Onshape pre-fills the top line `FeatureScript NNNN;` and an `import(... common.fs ...)` line. **Keep those two lines.** Paste each script **below** them.
3. If a script starts with an extra `import(...)` line, set its `version` to match the one in the template's `common.fs` line.
4. Press **Ctrl+Enter** (Cmd+Enter on Mac) or the Save/Build button. Errors appear at the bottom of the Feature Studio.
5. Go to a Part Studio → feature toolbar → the new feature is in the **custom features** list (the icon at the far right of the toolbar, or search by name).

## Getting information back to me without API calls
- BOM: assembly → **Table** → export as CSV.
- Parts: right-click a part or Part Studio tab → **Export** (STL or STEP), then drop the file into `Head_v2/export/`.
- Screenshots or text copied from Onshape work too.

---

## Script 1: micro servo envelope (a sizing check for modifications)

Creates the servo's body and mounting-tab block, so we can test clearance around servo pockets before changing anything.
The dimensions are typical MG90S/SG90 values. **Measure your actual servo with calipers and edit the numbers.**
The origin is the centre of the body's footprint, with the body extending up in +Z.

```featurescript
import(path : "onshape/std/primitives.fs", version : "SAME_VERSION_AS_COMMON_FS_LINE");

annotation { "Feature Type Name" : "Micro servo envelope" }
export const microServoEnvelope = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
        annotation { "Name" : "Clearance per side" }
        isLength(definition.clearance, { (millimeter) : [0, 0.3, 2] } as LengthBoundSpec);

        annotation { "Name" : "Include mounting tabs", "Default" : true }
        definition.tabs is boolean;
    }
    {
        const c = definition.clearance;

        // body ~22.8 x 12.4 x 22.5 mm
        fCuboid(context, id + "body", {
                    "corner1" : vector(-11.4 * millimeter - c, -6.2 * millimeter - c, 0 * millimeter - c),
                    "corner2" : vector(11.4 * millimeter + c, 6.2 * millimeter + c, 22.5 * millimeter + c)
                });

        if (definition.tabs)
        {
            // tabs ~32.5 mm overall, 2.5 mm thick, sitting 15.9 mm above the base
            fCuboid(context, id + "tabs", {
                        "corner1" : vector(-16.25 * millimeter - c, -6.2 * millimeter - c, 15.9 * millimeter - c),
                        "corner2" : vector(16.25 * millimeter + c, 6.2 * millimeter + c, 18.4 * millimeter + c)
                    });
        }
    });
```

The body and tabs come out as two overlapping parts. Run **Boolean → Union** on them if you want one block.

---

More scripts get added here once the editable CAD is in your account and we know which modules we're changing.

---

## Script 2: HeadParts.fs — 44 rebuilt parts (bulk)

`HeadParts.fs` holds one custom feature per part ("Head part: JawLink", "Head part: VerticalLever", …). Each rebuilds the part as stacked flat extrusions fitted from the reference mesh, **in its original assembly position**. Circular holes are real circles with a **hole clearance parameter** (default +0.2 mm on the diameter), so we can tune print fits. Outlines are polylines (0.05 mm tolerance), so they're accurate but not "design-intent" curves.

Fit vs the original (volume difference): 38 of 44 under 2%, the worst 3.1% (JawBase). The generator is `headv2/gen_parts.py`, which can be re-run for other parts.

**Not rebuilt (poor fit, or too complex):** the skull frame, rear plate, front and rear vents, front plate, cheekbone, fan bracket, TopBase (hundreds of vent holes), Part_4, Part_11 and Part_14 (the TPU parts), Part_12, Part_13, Part_21, Part_40. Those stay as imported meshes.

**To use:**
1. In your document: **+ → Create Feature Studio**, name it `HeadParts`.
2. Keep Onshape's first two lines (`FeatureScript NNNN;` and the `import ... common.fs ...` line).
3. In Terminal run `pbcopy < /Users/ajeet/Desktop/humanoid/humanoid-head/headv2/featurescript/HeadParts.fs`, then paste under those two lines. It's about 122 KB, so the editor may take a few seconds.
4. Save. Errors show at the bottom. Paste any error text back to me.
5. In a **new Part Studio**, open the custom-features toolbar icon and add parts like "Head part: JawLink".

### Status (tested in Onshape, 2026-12-10)
- Works: **"Head parts (all)"** builds all 44 parts into one Part Studio in about 20 s (65 solids; parts with disconnected islands become several solids). Checkboxes pick the lower face (jaw, mouth) or upper face (eyes, lids, brows).
- Bugs found on first run and fixed: (1) rounded plane vectors broke the sketch plane for angled parts, so vectors are now 8 decimals and re-orthogonalised in the script; (2) the union step grabbed sketch bodies ("Not all inputs are solids"), so it now selects solids only. I changed both at once, so I don't know which one fixed JawLink.
- Onshape detail: custom features from a Feature Studio only show in the Part Studio's custom-feature menu after a **Commit** in the Feature Studio. The toolbar dropdown then lists them.
- Known clutter: the grey dots are leftover sketch geometry from each layer. Hide sketches, or I can add a step that deletes them.
- Regenerate after changing the generator: `python gen_parts.py <parts_dir> featurescript/_gen && python build_fs.py && pbcopy < featurescript/HeadParts.fs`, then in the Feature Studio select all, paste, Commit.
