# Designed-part status (human-style rebuilds)

Built with `headv2/designed_parts.py` (`build(name)`, twins via `build_twin(name)` / mirror_twins.json),
checked with `headv2/check_part.py <Instance__01>` (hole table diff, voxel IoU, exact clash test).
Outputs: `headv2/fusion_out/designed/<name>.f3d/.stl` (local only).

| part | how | holes | IoU | clashes | notes |
|---|---|---|---|---|---|
| JawBase | modelled | 14/19 (5 graze-only) | 0.93 | none | hole table from features.py |
| JawLink | modelled | 13/13 | 0.94 | none | tilted bent strap, flush foot |
| Part_33 | mirror of JawLink @ x=-0.12 | 13/13 | 0.94 | none | |
| ULLLinkA | modelled (_arm) | 3/3 | 0.96 | none | |
| Part_35 | mirror of ULLLinkA @ -0.5 | 3/3 | 0.96 | none | |
| ULLLinkB | modelled (bent Z strap) | 2/2 | 0.95 | none | |
| Part_36 | mirror of ULLLinkB @ -0.5 | 2/2 | 0.95 | none | |
| UpperLeftLip | modelled (flange + tilted blade) | 2/2 + 2 nut traps | 0.84 | none | blade outline approximate |
| Part_34 | mirror of UpperLeftLip @ 0 | 2/2 | 0.84 | none | |
| LowerLeftLip | modelled | 2/2 + 2 nut traps | 0.81 | none | blade outline approximate |
| Part_37 | mirror + 0.49 deg pose | 2/2 | 0.81 | none | |
| Part_27 | _arm | 3/3 | 0.93 | none | |
| Part_38 | rotated copy of Part_27 | 3/3 | 0.95 | none | |
| Part_28 | _zstrap (slanted web) | 2/2 | 0.94 | none | |
| Part_39 | mirror of Part_28 + pose | 2/2 | 0.93 | none | |
| Part_29 | modelled lever + arm | 2/2 + nut trap | 0.92 | none | |
| Part_40 | mirror of Part_29 + pose | 2/2 | 0.92 | none | |
| Part_30 | one Z-bent band (plates trimmed by 44° strap) | 2/2 + 2 nut traps | 0.91 | none | |
| Part_41 | mirror of Part_30 + pose | 2/2 | 0.91 | none | |
| Part_31 | _arm | 3/3 | 0.94 | none | |
| Part_42 | rotated copy of Part_31 | 3/3 | 0.94 | none | |
| Part_32 | _arm | 3/4 (boss split) | 0.95 | none | |
| Part_43 | rotated copy of Part_32 | 3/3 | 0.95 | none | |

Learned: M3 shoulder pivots thread into captive M3 nuts (hex traps 5.7 AF, 2.6-2.65 deep), not inserts.
"Mirror" twins can be rotated copies (det of mirror+move = +1) - see mirror_twins.json modes.
Remaining: eye mechanism, lids, levers/horns, bases, cheek/skull/vents/plates (large), Part_1 lip skins (organic).

## Session 2026-12-11 (later): generic builders

New tools: `headv2/layers.py` (plate parts -> layers of line/arc sketches, tapers as lofts, end rounds as fillets,
stepped holes on any axis from features.py; specs in `headv2/layers/*.json`, args in `layers/manifest.txt`),
`headv2/revolve.py` (turned parts -> half-section revolve; `layers/*.rev.json`). `build(name)` falls back to
these specs automatically. `check_part.py` handles parts outside the voxel cache (uses `part_bounds.json`).

| part | how | holes | IoU | clashes |
|---|---|---|---|---|
| Part_30 / Part_41 | rebuilt: one Z-bent band, plates trimmed by 44 deg strap | 2/2 | 0.91 | none |
| Part_19 | layered | 2/2 | 0.99 | none |
| Part_20 | layered + wedge loft | 3/4 (cbore end chamfer) | 0.98 | none |
| Part_2 | layered | 2/2 | 0.99 | none |
| Part_3 | layered | 3/3 | 0.98 | none |
| Base (Base__01/04) | layered | 1/1 | 0.99 | none |
| BaseOuter (Base__02/03 design) | layered | 1/1 | 0.98 | none |
| EyeAdaptor | layered | 1/1 | 0.99 | none |
| 2xBottomLidLever | layered | 3/3 | 0.99 | none |
| 2xTopLidLever | layered | 3/3 | 0.99 | none |
| 4xTopLidHorn | layered | 5/5 | 0.98 | none |
| VerticalHorn | layered | 5/6 | 1.00 | none |
| VerticalLever | layered | 4/4 | 0.99 | none |
| SnapEyemech_v20 (01/02) | layered | - | 1.00 | none |
| SnapEyemechB (SnapEyemech_v20__03/04 design) | layered | - | 0.99 | none |

**Built but NOT acceptable yet (need hand modelling):**
- Part_8, Part_9, Part_12, Part_13 (eye frame brackets, holes on several axes): holes 0-1/3, Part_8 IoU 0.66
- Part_11 (curved serrated part): holes 0/4
- EyeCorePivotHolder (gimbal U-frame with shafts): 4/24
- Component74 (eyeball): revolve, IoU 0.85, vol 10.0 vs 8.44 - original has non-round cut-outs; was locating them when stopped

**Not started:** LidBR, LidTR (3D shells), Part_21 (bent, model like Part_30), Part_29/40 rebuild as one shape,
CheekBone, FanBracket, FrontPlate, FrontVent, Part_4, RearPlate, RearVent, SkullFrame, TopBase,
instance placement for multi-instance designs, full assembly + motion check. Part_1 skins -> Blender (user).
