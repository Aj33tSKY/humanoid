"""Tolerance coupon set (print each in PLA AND PETG, same profile as the real parts). mm.
Run: PYTHONPATH=. python -m cad.coupon.tolerance_coupon   -> manufacturing/coupon/*.stl|step
Record results in config/params.yaml (print.m2_clear, print.m3_clear, hinge.seat_clear, eye.lid_gap_fdm ...).
"""
from __future__ import annotations
from pathlib import Path
from build123d import Box, Cylinder, Sphere, Pos, Rot, Compound, Text, export_step, export_stl, Align
from cad.common.hardware import BEARINGS

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "manufacturing" / "coupon"


def _label(txt: str, x: float, y: float, z_top: float, size=2.6):
    """Engrave-able label solid (may be unavailable if no font); returns None on failure."""
    try:
        t = Text(txt, font_size=size, align=(Align.CENTER, Align.CENTER))
        from build123d import extrude
        return Pos(x, y, z_top - 0.4) * extrude(t, amount=0.8)
    except Exception:
        return None


def _engrave(plate, labels):
    for lab in labels:
        if lab is not None:
            plate = plate - lab
    return plate


def hole_plate() -> Compound:
    """Through-holes by diameter: pins/screws (M2, M3) and the Ø5 hinge shaft. Pick the smallest that slides without force."""
    series = [[2.0 + 0.1 * i for i in range(7)], [3.0 + 0.1 * i for i in range(7)], [5.0 + 0.1 * i for i in range(7)]]
    t = 4.0
    plate = Pos(0, 0, t / 2) * Box(80, 48, t)
    labels = []
    for r, row in enumerate(series):
        y = 14 - r * 14
        for c, d in enumerate(row):
            x = -30 + c * 10
            plate = plate - Pos(x, y, t / 2) * Cylinder(d / 2, t + 1)
            labels.append(_label(f"{d:.1f}", x, y - 5.2, t))
    return _engrave(plate, labels)


def bearing_seat_plate() -> Compound:
    """Blind seats for MR105ZZ (OD 10) and MR63ZZ (OD 6) at OD+0.00..+0.30 mm; bearing should press in by hand/thumb, not fall out."""
    t = 8.0
    plate = Pos(0, 0, t / 2) * Box(70, 40, t)
    labels = []
    for r, (name, steps) in enumerate((("MR105ZZ", [0.0, 0.1, 0.2, 0.3]), ("MR63ZZ", [0.0, 0.1, 0.2, 0.3]))):
        od, _id, w = BEARINGS[name]
        y = 9 - r * 18
        for c, s in enumerate(steps):
            x = -23 + c * 15
            plate = plate - Pos(x, y, t - w / 2 + 0.01) * Cylinder((od + s) / 2, w + 0.02)
            plate = plate - Pos(x, y, t / 2) * Cylinder(max(_id + 0.5, 2.0) / 2, t + 1)
            labels.append(_label(f"+{s:.1f}", x, y - od / 2 - 3.2, t))
    return _engrave(plate, labels)


def insert_plate() -> Compound:
    """Heat-set insert pilots. Sizes are SUPPLIER-SPECIFIC; this brackets the usual range. Pick the one giving firm install + pull-out."""
    t = 10.0
    plate = Pos(0, 0, t / 2) * Box(78, 34, t)
    labels = []
    for r, (nm, ds) in enumerate((("M2", [3.0, 3.2, 3.4, 3.6]), ("M3", [4.0, 4.2, 4.4, 4.6]))):
        y = 8 - r * 16
        for c, d in enumerate(ds):
            x = -27 + c * 18
            plate = plate - Pos(x, y, t - 3.5) * Cylinder(d / 2, 7.01)
            labels.append(_label(f"{nm} {d:.1f}", x, y - 6.8, t, size=2.2))
    return _engrave(plate, labels)


def lid_gap_set(gaps=(0.3, 0.4, 0.5, 0.6, 0.7), wall=1.2) -> Compound:
    """Ø30 ball + hemispherical shell caps with inner radius 15+gap. Print caps rim-down (dome up). Pick the smallest gap
    where the ball rotates freely inside the cap with no scraping after support removal."""
    parts = [Pos(0, 0, 15.0) * Sphere(15.0)]
    for i, g in enumerate(gaps):
        ri, ro = 15.0 + g, 15.0 + g + wall
        shell = Sphere(ro) - Sphere(ri)
        shell = shell & Box(2 * ro + 2, 2 * ro + 2, ro + 1, align=(Align.CENTER, Align.CENTER, Align.MIN))   # keep z>=0 half
        parts.append(Pos(0, 38 + i * (2 * ro + 6), 0) * shell)
    return Compound(label="lid_gap_set", children=parts)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    items = {"coupon_holes": hole_plate(), "coupon_bearing_seats": bearing_seat_plate(),
             "coupon_insert_pilots": insert_plate(), "coupon_lid_gap": lid_gap_set()}
    for n, p in items.items():
        export_step(p, str(OUT / f"{n}.step"))
        export_stl(p, str(OUT / f"{n}.stl"))
    print("wrote", ", ".join(items), "->", OUT)


if __name__ == "__main__":
    main()
