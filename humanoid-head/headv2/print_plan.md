# Head_v2 print plan (from BambuPrintfile.3mf; no editable CAD needed)

## What the file contains
- Sliced for a **Bambu P1S, 0.4 mm nozzle, 256 × 256 × 250 mm bed**, textured PEI. It was **not** made for the X2D.
- Profile: 0.20 mm Strength, **6 wall loops, 25% infill**, tree supports on, brim auto 5 mm.
- Filaments set: eSUN PLA+ (slot 1), Bambu PLA Matte, TPU (slots 3 and 6), PLA Silk. The 3MF has no print times (not sliced in the file).
- 8 plates. The extruder-to-object mapping below is inferred from the settings, so check it in Bambu Studio.

| Plate | Contents | Material (inferred) | Notes |
|---|---|---|---|
| 1 | Sub-assembly (mixed filaments) | PLA+ and Matte | one grouped object; open it to see what's in it |
| 2 | Sub-assembly | PLA+ | grouped |
| 3 | SkullFrame (203 mm tall) | PLA+ | the largest part; check it fits the X2D bed and needs supports |
| 4 | Parts 2×4, 3×4, 4, 8, 9, 12, 13 | PLA+ | frame plates |
| 5 | Part 11, Part 14 | **TPU** | see flag below |
| 6 | Sub-assembly | PLA+ | grouped |
| 7 | Eye mechanism: 4× SnapEyemech, 4× Base, lids (LidBR/LidTR ×2), levers, horns, eye adaptors, pivot holders, lateral frame | PLA+ | the 4 eye bases suggest the print covers two eye mechanisms with spares, or uses a four-part layout |
| 8 | Mouth: 2× mouth assembly, tongue | PLA Matte / PLA+ | mixed colour printing |

## Flags
1. **TPU on plate 5** (Parts 11 and 14, mirrored at x ≈ ±44, y ≈ −73, z ≈ 30 in the assembly). Your constraint is PLA and PETG only. Options: (a) print them in TPU anyway (about 2 small parts, cheapest), (b) print them in PETG if they're only cosmetic, (c) find out what they do (the editable CAD would tell us). I'd identify them first.
2. **Printer change:** open the 3MF in Bambu Studio, switch to the X2D, and let it re-validate. Slicer settings for the P1S won't carry over. I haven't verified the X2D's bed size, so check that SkullFrame still fits.
3. **Material:** the file uses PLA+ on nearly everything. Load-bearing parts (jaw, levers, horns) are better in PETG for fatigue and creep, but print a stock PLA+ copy first so we match Cogley's tolerances. Hole fits will differ in PETG.
4. **Heavy settings:** 6 walls at 25% infill on a 203 mm skull is a lot of plastic and many hours. Consider 3–4 walls for plates 3 and 4 once the fit is proven.
5. **Fit check:** print the eye mechanism (plate 7) first. It's small, tests your calibration and gives the first moving module.

## Suggested print order
1. Plate 7 (eyes), assemble and test with an SG90 or MG90S before anything else.
2. Plate 4 (frame plates), then plate 3 (skull).
3. Plate 8 (mouth), then plates 1, 2 and 6, once we know what's in them.
4. Plate 5 (TPU) after the decision above.
