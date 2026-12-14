"""Spec for 'two-view' parts: part = extrude(side silhouette, across width) ∩ extrude(plan silhouette, along world X),
then stepped holes along X (through hole + counterbores) measured by ray casting.
Usage: python two_view_spec.py <Part> [width_axis l0|l1|l2]  -> probe/<Part>_twoview.json"""
import sys, json
from pathlib import Path
import numpy as np, trimesh
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union

SRC = Path("/Users/ajeet/Desktop/humanoid/Head_v2/export/parts")
OUT = Path(__file__).parent / "probe"
EX = np.array([1.0, 0, 0])

def silhouette(V, F, A, B):
    P = unary_union([Polygon(np.c_[t @ A, t @ B]).buffer(0.002) for t in V[F] if Polygon(np.c_[t @ A, t @ B]).area > 1e-9]).buffer(-0.002)
    if P.geom_type != "Polygon": P = max(P.geoms, key=lambda g: g.area)
    return P

def holes_along_x(m):
    found = []
    xs = np.arange(m.bounds[0, 0] + 0.1, m.bounds[1, 0] - 0.05, 0.25)
    for t in xs:
        s = m.section(plane_origin=[t, 0, 0], plane_normal=EX)
        if s is None: continue
        polys = [Polygon(p[:, 1:]) for p in s.discrete if len(p) > 3]
        for p in polys:
            if not p.is_valid or p.area < 0.3: continue
            if 4 * np.pi * p.area / p.length ** 2 < 0.95: continue
            if not any(q is not p and q.area > p.area and q.contains(p.representative_point()) for q in polys): continue
            c = p.centroid; d = 2 * np.sqrt(p.area / np.pi)
            for f in found:
                if abs(f['y'] - c.x) < 0.3 and abs(f['z'] - c.y) < 0.3 and abs(f['d'] - d) < 0.3:
                    f['x0'] = min(f['x0'], t); f['x1'] = max(f['x1'], t); break
            else: found.append({'y': c.x, 'z': c.y, 'd': d, 'x0': t, 'x1': t})
    # group by centre; extend each step to the true faces by ray casting just outside its radius
    groups = []
    for f in sorted(found, key=lambda f: f['d']):
        for g in groups:
            if abs(g[0]['y'] - f['y']) < 0.3 and abs(g[0]['z'] - f['z']) < 0.3: g.append(f); break
        else: groups.append([f])
    out = []
    for g in groups:
        steps = []
        for k, f in enumerate(g):
            # x-range where the cylinder of this diameter is empty: material check on a ring just inside the radius
            r_in = f['d'] / 2 - 0.15
            prev = g[k - 1]['d'] / 2 if k else 0
            r = max(prev + 0.1, r_in)
            lo, hi = f['x0'] - 0.3, f['x1'] + 0.3
            ang = np.linspace(0, 2 * np.pi, 8, endpoint=False)
            origins = np.array([[m.bounds[0, 0] - 5, f['y'] + r * np.cos(a), f['z'] + r * np.sin(a)] for a in ang])
            locs, ridx, _ = m.ray.intersects_location(origins, np.tile(EX, (len(ang), 1)))
            if len(locs):
                xs_hit = np.sort(locs[:, 0])
                # extend lo/hi to nearest surface hits around the detected span
                below = xs_hit[xs_hit <= f['x0'] + 0.01]; above = xs_hit[xs_hit >= f['x1'] - 0.01]
                if len(below): lo = below.max()
                if len(above): hi = above.min()
            steps.append({'d': round(f['d'], 2), 'x0': round(float(lo), 3), 'x1': round(float(hi), 3)})
        out.append({'y': round(g[0]['y'], 3), 'z': round(g[0]['z'], 3), 'steps': fix_cones(steps)})
    return out

def fix_cones(steps):
    """Drill-point cones show up as a run of small nested 'holes'. Replace them: the bore that contains the cone
    becomes two blind bores, from each outer end to the cone base."""
    small = [st for st in steps if st['d'] < 3.0]
    if len(small) < 2: return steps
    cone = [st for st in steps if st['x1'] - st['x0'] < 45 and any(abs(st['x0'] - c['x0']) < 2.0 for c in small)]
    cone_lo = min(c['x0'] for c in cone); cone_hi = max(c['x1'] for c in cone)
    out = []
    for st in steps:
        if st in cone: continue
        if st['x0'] < cone_lo and st['x1'] > cone_hi:        # bore spanning across the solid middle -> split
            out.append({'d': st['d'], 'x0': st['x0'], 'x1': cone_lo})
            out.append({'d': st['d'], 'x0': cone_hi, 'x1': st['x1']})
        else: out.append(st)
    return out

def extra_view(m, d, ctr):
    d = d / np.linalg.norm(d)
    a = np.cross(d, [0, 0, 1.0]);
    if np.linalg.norm(a) < 1e-3: a = np.cross(d, [1.0, 0, 0])
    a /= np.linalg.norm(a); b = np.cross(d, a)
    S = silhouette(m.vertices - ctr, m.faces, a, b).simplify(0.1)
    return {"dir": d.round(6).tolist(), "a": a.round(6).tolist(), "b": b.round(6).tolist(),
            "pts": np.round(np.array(S.exterior.coords)[:-1], 3).tolist()}

def side_sections(m, ctr, ea, eb, ew, w0, w1, n=6):
    """Cross-sections normal to the width direction (exterior of the largest piece, smoothed) for a loft."""
    out = []
    for w in np.linspace(w0 + 0.25, w1 - 0.25, n):
        s = m.section(plane_origin=ctr + w * ew, plane_normal=ew)
        if s is None: continue
        P = unary_union([Polygon(np.c_[(p - ctr) @ ea, (p - ctr) @ eb]).buffer(0) for p in s.discrete if len(p) > 3])
        P = P.buffer(1.5).buffer(-1.5)            # close the hole gaps so the section is one piece
        if P.geom_type != "Polygon": P = max(P.geoms, key=lambda g: g.area)
        Q = Polygon(P.exterior).simplify(0.12)
        pts = np.array(Q.exterior.coords)[:-1]
        if not Polygon(pts).exterior.is_ccw: pts = pts[::-1]
        out.append({"w": round(float(w), 3), "pts": np.round(pts, 3).tolist()})
    return out

def main(part, width_axis='l0', extra=()):
    m = trimesh.load(SRC / f"{part}__01.stl")
    T = np.array(json.load(open(OUT / f"{part}.json"))["local_to_world"])
    ew = T[:3, int(width_axis[1])].copy(); ew /= np.linalg.norm(ew)
    ea = EX - (EX @ ew) * ew; ea /= np.linalg.norm(ea)            # X projected into the side plane
    eb = np.cross(ew, ea)
    ctr = m.bounds.mean(0)
    V = m.vertices - ctr
    side = silhouette(V, m.faces, ea, eb).simplify(0.1)
    plan = silhouette(m.vertices, m.faces, np.array([0, 1.0, 0]), np.array([0, 0, 1.0])).simplify(0.1)
    wv = V @ ew
    spec = {"part": part, "centre": ctr.round(4).tolist(), "e_side_a": ea.round(6).tolist(), "e_side_b": eb.round(6).tolist(),
            "e_width": ew.round(6).tolist(), "width_range": [round(float(wv.min()), 3), round(float(wv.max()), 3)],
            "side": np.round(np.array(side.exterior.coords)[:-1], 3).tolist(),
            "plan_yz": np.round(np.array(plan.exterior.coords)[:-1], 3).tolist(),
            "x_range": [round(float(m.bounds[0, 0]), 3), round(float(m.bounds[1, 0]), 3)],
            "holes_x": holes_along_x(m), "vol_cm3": round(m.volume / 1000, 4),
            "ex_dot_ew": round(float(EX @ ew), 4),
            "extra_views": [extra_view(m, T[:3, int(e[1])].copy(), ctr) for e in extra],
            "side_sections": side_sections(m, ctr, ea, eb, ew, wv.min(), wv.max())}
    (OUT / f"{part}_twoview.json").write_text(json.dumps(spec))
    print(json.dumps({k: spec[k] for k in ("ex_dot_ew", "width_range", "x_range", "vol_cm3")}), "side pts", len(spec["side"]), "plan pts", len(spec["plan_yz"]))
    for h in spec["holes_x"]: print("  hole", h)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "l0", tuple(sys.argv[3].split(",")) if len(sys.argv) > 3 else ())
