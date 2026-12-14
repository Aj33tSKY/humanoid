"""Export mouth-rig parts: STEP + STL per part, one assembly STEP, and a BOM CSV.
Run: PYTHONPATH=. python -m cad.mouth_rig.export
STLs are in RIG coordinates (closed pose). Reorient in the slicer per the print_hint column.
"""
from __future__ import annotations
import csv
from pathlib import Path
from build123d import Compound, export_step, export_stl
from cad.mouth_rig import model, design

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "manufacturing" / "mouth_rig"

# name -> (material, qty, printed?, print_hint)
META = {
    "base": ("PETG", 1, True, "flat on bed"),
    "cradle": ("PETG", 1, True, "flat on bed; servo screws into inserts"),
    "cheek_L": ("PETG", 1, True, "lie on its side (X face down); layer lines must NOT run across the hinge slot ears"),
    "cheek_R": ("PETG", 1, True, "lie on its side (X face down)"),
    "crossbar": ("PETG", 1, True, "flat on bed"),
    "arm_L": ("PETG", 1, True, "lie flat (X face down): load is in-plane so layers stay parallel to load; 4+ walls"),
    "arm_R": ("PETG", 1, True, "lie flat (X face down); 4+ walls"),
    "lug_beam": ("PETG", 1, True, "lie on its side so the pin hole axis is vertical-to-bed; 100% infill"),
    "bridge": ("PETG", 1, True, "flat on bed"),
    "chin_cup": ("PETG (stand-in)", 1, True, "stand-in block: replace with final cup shell"),
    "lower_plates": ("PLA (stand-in)", 1, True, "3 plate stand-ins, print flat"),
    "horn": ("PETG", 1, True, "flat; 100% infill; check hub hole vs servo spline"),
    "coupler": ("PETG", 1, True, "flat; 100% infill (or use M3 rod + ball links)"),
    "upper_arm_L": ("PETG", 1, True, "flat (X face down)"),
    "upper_arm_R": ("PETG", 1, True, "flat (X face down)"),
    "upper_pad": ("PETG", 1, True, "flat"),
    "palate": ("PETG", 1, True, "flat"),
    "upper_plates": ("PLA (stand-in)", 1, True, "3 plate stand-ins, print flat"),
    "upper_plate_L": ("PETG", 1, True, "flat (X face down)"),
    "upper_plate_R": ("PETG", 1, True, "flat (X face down)"),
    "lip_bracket": ("PETG", 1, True, "flat"),
    "lip_horn": ("PETG", 1, True, "flat; 100% infill"),
    "lip_coupler": ("PETG", 1, True, "flat; 100% infill"),
    # purchased / envelope-only
    "servo_main": ("Feetech STS3215 12 V (envelope)", 1, False, "purchased - envelope model, verify vs real part"),
    "lip_servo": ("EMAX ES08MA II class (envelope)", 1, False, "purchased - ASSUMED envelope"),
    "shaft": ("M5 steel bolt/rod, cut to length", 1, False, "purchased - length 144 mm incl. nuts"),
}
HARDWARE = [
    ("MR105ZZ bearing 5x10x4", 2, "hinge, pressed into arm seats"),
    ("M5 nuts + washers + 2 mm spacers (steel)", 6, "shaft retention / spacing between arm and cheek"),
    ("M3x10 socket screws + M3 heat-set inserts", 8, "lug beam flange, ball-link/pivot studs, servo mounts"),
    ("M3 shoulder bolts or Ø3 pins (pivots)", 6, "horn-coupler-lug / lip linkage pivots"),
    ("M4 bolts + T-nuts/nuts", 10, "cheek/cradle to base slots"),
    ("M2 screws + inserts", 8, "plate stand-ins to pads"),
    ("Washers 0.8 mm (PTFE or steel shim)", 12, "set the 0.8 mm gaps between horn / coupler / lug"),
    ("Ballast: M4 bolts + steel washers", 1, "tune jaw mass 0.12 -> 0.30 kg on the chin cup for load tests"),
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = design.load()
    parts = model.build(cfg)
    for n, p in parts.items():
        export_step(p, str(OUT / f"{n}.step"))
        if META.get(n, ("", 0, True, ""))[2]:
            export_stl(p, str(OUT / f"{n}.stl"))
    asm = Compound(label="mouth_rig_closed", children=list(parts.values()))
    export_step(asm, str(OUT / "mouth_rig_assembly_closed.step"))
    with open(ROOT / "bom" / "mouth_rig_bom.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["item", "material_or_spec", "qty", "printed", "bbox_mm_XYZ", "volume_cm3", "print_hint_or_use"])
        for n, p in parts.items():
            m = META[n]
            bb = p.bounding_box()
            w.writerow([n, m[0], m[1], m[2], f"{bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f}", f"{p.volume/1000:.2f}", m[3]])
        for item, q, use in HARDWARE:
            w.writerow([item, "purchased", q, False, "", "", use])
    print(f"exported {len(parts)} parts to {OUT}")


if __name__ == "__main__":
    main()
