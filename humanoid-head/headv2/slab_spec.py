"""Design-intent spec for a part built as slabs along world X (e.g. JawBase), symmetric about x = c.
- slab breaks from section changes; mirrored slab pairs are merged (union of both sides' sections) and built once
  on the +x side, then mirrored; slabs that straddle the centre are built whole
- every outline is fitted with lines + true arcs (fit_curves); circular interiors are dropped from the outlines and
  emitted as real hole features instead
- hull silhouettes (side across width, extra view along X) fitted the same way, side view symmetrised
Usage: python slab_spec.py <Part> <c> [jump]  ->  probe/<Part>_slabs.json"""
import sys, json
from pathlib import Path
import numpy as np, trimesh
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely.affinity import scale
sys.path.insert(0, str(Path(__file__).parent))
from fit_curves import fit_outline, deviation, to_json
from x_slabs import sec

GROW = 0.0    # 0.25 hid seams but pushed mating faces into JawLink/servos (+23..90 mm3); exact is better
SRC = Path("/Users/ajeet/Desktop/humanoid/Head_v2/export/parts"); OUT = Path(__file__).parent / "probe"

def circleish(ring):
    P = Polygon(ring); return P.area > 0.3 and 4 * np.pi * P.area / P.length ** 2 > 0.97

def mirror_closed(segs, a_c):
    """segs: closed outline of a half polygon whose straight edge lies on u=a_c. Drop the segment(s) on that edge,
    mirror the rest, and join the two open chains into one closed symmetric outline."""
    on = lambda p: abs(p[0] - a_c) < 1e-3
    keep = [g for g in segs if not (g[0] == 'line' and on(g[1]) and on(g[2]))]
    # rotate so the chain starts at a point on the mirror line
    k = next(i for i, g in enumerate(keep) if on(g[1]))
    chain = keep[k:] + keep[:k]
    M = lambda p: np.array([2 * a_c - p[0], p[1]])
    back = []
    for g in reversed(chain):
        if g[0] == 'line': back.append(('line', M(g[2]), M(g[1])))
        else: back.append(('arc', M(g[3]), M(g[2]), M(g[1]), M(g[4]), g[5]))
    return chain + back

def fit_poly(P, grow=0.0):
    """Polygon (with holes) -> {'ext': segs, 'holes': [segs], 'circles': [(c, r)]}"""
    ext = np.array((Polygon(P.exterior).buffer(grow, join_style=2) if grow else P).exterior.coords)[:-1]
    d = {"ext": to_json(fit_outline(ext)), "holes": [], "circles": []}
    for h in P.interiors:
        H = np.array(h.coords)[:-1]
        if circleish(H):
            c = Polygon(H).centroid; d["circles"].append([round(c.x, 3), round(c.y, 3), round(float(np.sqrt(Polygon(H).area / np.pi)), 3)])
        elif Polygon(H).area > 0.3: d["holes"].append(to_json(fit_outline(H)))
    return d

def main(part, c, jump=14.0, step=0.25):
    m = trimesh.load(SRC / f"{part}__01.stl")
    x0, x1 = m.bounds[:, 0]
    xs = np.arange(x0 + 0.05, x1 - 0.02, step); S = [sec(m, x) for x in xs]
    br = [x0]
    for i in range(1, len(xs)):
        if S[i - 1].symmetric_difference(S[i]).area > jump: br.append((xs[i - 1] + xs[i]) / 2)
    br.append(x1)
    kept = [br[0]]                      # no slabs thinner than 0.6 mm (drill-point cones, taper slivers)
    for b in br[1:-1]:
        if b - kept[-1] >= 0.6: kept.append(b)
    if br[-1] - kept[-1] < 0.6 and len(kept) > 1: kept.pop()
    br = kept + [br[-1]]
    # symmetrise the breaks: pair each break b on +side with its mirror on -side, average
    rel = sorted(set(round(b - c, 1) for b in br))
    pos = sorted({abs(r) for r in rel if abs(r) > 0.3})
    merged = []
    for p in pos:
        if merged and p - merged[-1] < 0.6: merged[-1] = (merged[-1] + p) / 2
        else: merged.append(p)
    # which breaks exist on both sides?  (others belong to the asymmetric centre)
    both = [p for p in merged if any(abs(r + p) < 0.6 for r in rel) and any(abs(r - p) < 0.6 for r in rel)]
    # only mirror where the geometry really is symmetric: every section in the zone matches its mirror image
    def sym_ok(p_lo, p_hi):
        for d in np.arange(p_lo + 0.2, p_hi - 0.1, 0.5):
            A, B = sec(m, c + d), sec(m, c - d)
            if A.symmetric_difference(B).area > 0.02 * max(A.area, B.area, 1): return False
        return True
    while len(both) > 1 and not sym_ok(both[0], both[1]): both = both[1:]
    if len(both) < 2: both = []
    inner = min(both) if both else max(abs(x0 - c), abs(x1 - c)) + 1
    print("symmetric breaks |x-c|:", [round(p, 2) for p in both], " centre zone |x-c| <", round(inner, 2))
    slabs = []
    for a, b in zip(both[:-1], both[1:]):         # mirrored pairs, built on +side
        Ssel = [S[i] for i in range(len(xs)) if a < abs(xs[i] - c) < b]
        U = unary_union(Ssel).buffer(0.05).buffer(-0.05)
        pieces = [U] if U.geom_type == "Polygon" else list(U.geoms)
        slabs.append({"x0": round(c + a, 3), "x1": round(c + b, 3), "mirror": True,
                      "pieces": [fit_poly(P, GROW) for P in pieces if P.area > 0.5]})
    centre_br = [c - inner] + [x for x in br if abs(x - c) < inner - 0.6] + [c + inner]
    for a, b in zip(centre_br[:-1], centre_br[1:]):
        Ssel = [S[i] for i in range(len(xs)) if a < xs[i] < b]
        if not Ssel: continue
        U = unary_union(Ssel).buffer(0.05).buffer(-0.05)
        pieces = [U] if U.geom_type == "Polygon" else list(U.geoms)
        slabs.append({"x0": round(a, 3), "x1": round(b, 3), "mirror": False,
                      "pieces": [fit_poly(P, GROW) for P in pieces if P.area > 0.5]})
    for s in slabs:
        n = sum(len(p["ext"]) + sum(len(h) for h in p["holes"]) for p in s["pieces"])
        print(f"slab {s['x0']:7.2f}..{s['x1']:7.2f} mirror={s['mirror']!s:5s} pieces {len(s['pieces'])} segs {n} circles {sum(len(p['circles']) for p in s['pieces'])}")
    # hull: reuse the two-view spec silhouettes, refitted
    TV = json.load(open(OUT / f"{part}_twoview.json"))
    side = Polygon(TV["side"]); ctr = np.array(TV["centre"]); ea = np.array(TV["e_side_a"])
    # side 'a' coordinate is along X (ex_dot_ew == 0): symmetrise about a_c
    a_c = (c - ctr[0]) * ea[0]; sgn = 1.0 if ea[0] > 0 else -1.0
    # fit the +X half only, then mirror the fitted segments: exact symmetry, no kinks
    from shapely.geometry import box
    half = side.intersection(box(a_c, -1e3, 1e3, 1e3) if sgn > 0 else box(-1e3, -1e3, a_c, 1e3))
    if half.geom_type != "Polygon": half = max(half.geoms, key=lambda g: g.area)
    half = half.buffer(0.02, join_style=2).buffer(-0.04, join_style=2).buffer(0.02, join_style=2)   # remove zero-width spikes
    if half.geom_type != "Polygon": half = max(half.geoms, key=lambda g: g.area)
    H = np.array(half.exterior.coords)[:-1]
    side_segs = mirror_closed(fit_outline(H, tol=0.08), a_c)
    hull = {"side": to_json(side_segs),
            "views": [{"dir": v["dir"], "a": v["a"], "b": v["b"], "segs": to_json(fit_outline(np.array(v["pts"])))} for v in TV.get("extra_views", [])],
            "plan": to_json(fit_outline(np.array(TV["plan_yz"])))}
    spec = {"part": part, "c": c, "slabs": slabs, "hull": hull, "frame": {k: TV[k] for k in ("centre", "e_side_a", "e_side_b", "e_width", "width_range", "x_range")},
            "holes_x": TV["holes_x"]}
    (OUT / f"{part}_slabs.json").write_text(json.dumps(spec))
    print("hull segs: side", len(hull["side"]), "plan", len(hull["plan"]), "views", [len(v["segs"]) for v in hull["views"]])

if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]), float(sys.argv[3]) if len(sys.argv) > 3 else 14.0)
