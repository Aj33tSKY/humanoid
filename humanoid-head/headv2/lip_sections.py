"""Section extractor for 'blade + bolted flange' parts (the lips): slices along world X (the pin axis).
Finds the flange start (area jump), nut-trap depth (hex hole loops), bore diameter; writes probe/<part>_xsections.json.
Usage: python lip_sections.py <Part> <bore_y> <bore_z1> <bore_z2>"""
import sys, json
import numpy as np, trimesh
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
from pathlib import Path

SRC = Path("/Users/ajeet/Desktop/humanoid/Head_v2/export/parts")
OUT = Path(__file__).parent / "probe"

def main(part, by, bz1, bz2):
    m = trimesh.load(SRC / f"{part}__01.stl")
    x_lo, x_hi = m.bounds[0, 0], m.bounds[1, 0]

    def raw(x):
        s = m.section(plane_origin=[x, 0, 0], plane_normal=[1, 0, 0])
        return [] if s is None else [Polygon(p[:, 1:]) for p in s.discrete if len(p) > 3]

    def outline(x):
        P = unary_union([p.buffer(0) for p in raw(x)])
        if P.geom_type != "Polygon": P = max(P.geoms, key=lambda g: g.area)
        sm = Polygon(P.exterior).buffer(0.6).buffer(-0.6).simplify(0.15)
        pts = np.array(sm.exterior.coords)[:-1]
        if not Polygon(pts).exterior.is_ccw: pts = pts[::-1]
        return np.round(pts, 3).tolist(), P.area

    xs = np.arange(x_lo + 0.1, x_hi - 0.05, 0.1)
    areas = np.array([outline(x)[1] for x in xs])
    jump = int(np.argmax(np.diff(areas)))                 # biggest area step = blade -> flange
    flange_x0 = float(xs[jump] + 0.05)
    # nut traps: x range where a ~6-gon hole loop surrounds the bore
    hex_x = []
    bore_d = None
    for x in xs[xs > flange_x0]:
        for p in raw(x):
            if p.is_valid and p.area < 40 and p.distance(Point(by, bz1)) < 0.2:
                n = len(p.simplify(0.05).exterior.coords) - 1
                if n == 6: hex_x.append(x)
                elif n > 10: bore_d = 2 * np.sqrt(p.area / np.pi)
    nut_x1 = max(hex_x) + 0.05 if hex_x else flange_x0
    blade_x = np.unique(np.round(np.concatenate([np.linspace(x_lo + 0.7, flange_x0 - 1.5, 8),
                                                 flange_x0 - np.array([1.0, 0.6, 0.3, 0.1])]), 3))   # dense near the flange ramp
    blade = [{"x": round(float(x), 3), "pts": outline(x)[0]} for x in blade_x]
    fl_x = [flange_x0 - 0.1, flange_x0 + (x_hi - flange_x0) * 0.33, flange_x0 + (x_hi - flange_x0) * 0.66, x_hi]
    sample = [flange_x0 + 0.15, fl_x[1], fl_x[2], x_hi - 0.1]
    flange = [{"x": round(float(x), 3), "pts": outline(s)[0]} for x, s in zip(fl_x, sample)]
    D = {"part": part, "blade": blade, "flange_sections": flange, "flange_x0": round(flange_x0, 3), "x_hi": round(float(x_hi), 3),
         "bore": {"y": by, "z": [bz1, bz2], "d": round(float(bore_d), 2) if bore_d else 3.6},
         "nut": {"x0": round(flange_x0 - 0.1, 3), "depth": round(float(nut_x1 - flange_x0 + 0.1), 2), "af": 5.7},
         "vol_cm3": round(m.volume / 1000, 4)}
    (OUT / f"{part}_xsections.json").write_text(json.dumps(D))
    print({k: D[k] for k in ("flange_x0", "x_hi", "bore", "nut", "vol_cm3")}, "blade pts", [len(b["pts"]) for b in blade])

if __name__ == "__main__":
    main(sys.argv[1], *map(float, sys.argv[2:5]))
