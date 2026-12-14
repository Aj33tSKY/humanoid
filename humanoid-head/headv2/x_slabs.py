"""Slab decomposition along world X: hard breaks where the YZ section changes abruptly; each slab = union of its
sections (polygons with holes). Adds 'x_slabs' to probe/<Part>_twoview.json.  Usage: python x_slabs.py <Part>"""
import sys, json
from pathlib import Path
import numpy as np, trimesh
from shapely.geometry import Polygon
from shapely.ops import unary_union
SRC = Path("/Users/ajeet/Desktop/humanoid/Head_v2/export/parts"); OUT = Path(__file__).parent / "probe"

def sec(m, x):
    s = m.section(plane_origin=[x, 0, 0], plane_normal=[1, 0, 0])
    P = Polygon()
    if s is None: return P
    for p in s.discrete:
        if len(p) > 3: P = P.symmetric_difference(Polygon(p[:, 1:]).buffer(0))
    return P

def main(part, jump=25.0, step=0.25):
    m = trimesh.load(SRC / f"{part}__01.stl")
    x0, x1 = m.bounds[:, 0]
    xs = np.arange(x0 + 0.05, x1 - 0.02, step); S = [sec(m, x) for x in xs]
    breaks = [x0]
    for i in range(1, len(xs)):
        if S[i - 1].symmetric_difference(S[i]).area > jump: breaks.append((xs[i - 1] + xs[i]) / 2)
    breaks.append(x1)
    slabs = []
    for a, b in zip(breaks[:-1], breaks[1:]):
        if b - a < 0.2: continue
        U = unary_union([S[i] for i in range(len(xs)) if a < xs[i] < b] or [sec(m, (a + b) / 2)]).buffer(0.05).buffer(-0.05)
        pieces = [U] if U.geom_type == "Polygon" else list(U.geoms)
        out = []
        for P in pieces:
            if P.area < 0.5: continue
            P = P.simplify(0.08)
            out.append({"ext": np.round(np.array(P.exterior.coords)[:-1], 3).tolist(),
                        "holes": [np.round(np.array(h.coords)[:-1], 3).tolist() for h in P.interiors if Polygon(h).area > 0.3]})
        slabs.append({"x0": round(float(a), 3), "x1": round(float(b), 3), "pieces": out})
        print(f"slab {a:7.2f}..{b:7.2f}  pieces {len(out)}  area {U.area:6.1f}")
    p = OUT / f"{part}_twoview.json"; D = json.load(open(p)); D["x_slabs"] = slabs; json.dump(D, open(p, "w"))

if __name__ == "__main__": main(sys.argv[1])
