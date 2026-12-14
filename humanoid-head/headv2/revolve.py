"""Turned-part analyser: half-section through the axis, fitted with lines and arcs, for designed_parts.revolved.

usage: python revolve.py <Instance__01>[:Name] [--axis ax,ay,az]
Spec: {o, a (axis), w (radial), loops: [loop in (t along a, r along w)], holes: drills off the axis}
"""
import sys, os, json
import numpy as np, trimesh
from shapely.geometry import Polygon, MultiPolygon, box
from shapely.ops import unary_union
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layers as Ly, features as F

R = Ly.R; OUT = Ly.OUT


def analyse(inst, axis=None):
    m = trimesh.load(R + inst + '.stl')
    fs = F.extract(m)
    if axis is None:                         # the biggest round feature's axis
        big = max([f for f in fs if f['kind'] in ('boss', 'hole')], key=lambda f: f['r'] * f['L'])
        a = big['axis'] / np.linalg.norm(big['axis']); c = big['c']
    else:
        a = np.array(axis, float); a /= np.linalg.norm(a); c = m.centroid
    # refine: the axis through the centroid of the mesh's circular sections
    c = c - (c @ a) * a + (m.centroid @ a) * a
    k = int(np.argmin(np.abs(a))); w = np.eye(3)[k] - a[k] * a; w /= np.linalg.norm(w)
    nrm = np.cross(a, w)
    s = m.section(plane_origin=c, plane_normal=nrm)
    polys = []
    for p in s.discrete:
        q = np.c_[(p - c) @ a, (p - c) @ w]
        P = Polygon(q).buffer(0)
        if P.area > 0.05: polys.append(P)
    S = None
    for P in sorted(polys, key=lambda P: -P.area):
        S = P if S is None else S.symmetric_difference(P)
    # average the two halves (r >= 0 and mirrored r <= 0) -> one clean half-section
    up = S.intersection(box(-1e3, 0, 1e3, 1e3))
    dn = S.intersection(box(-1e3, -1e3, 1e3, 0))
    dn = Polygon() if dn.is_empty else trimesh.transformations and __import__('shapely.affinity', fromlist=['scale']).scale(dn, 1, -1, origin=(0, 0))
    H = up.intersection(dn) if not dn.is_empty and up.intersection(dn).area > 0.8 * up.area else up
    H = H.buffer(0)
    polys = list(H.geoms) if isinstance(H, MultiPolygon) else [H]
    polys = [p for p in polys if p.area > 0.2]
    loops = [Ly.fit_loop(p.exterior) for p in polys] + [Ly.fit_loop(r) for p in polys for r in p.interiors]
    # snap points on the axis to r = 0 exactly (so the revolve closes)
    for lp in loops:
        for sg in lp:
            if sg[0] == 'C': continue
            for pt in sg[1:]:
                if abs(pt[1]) < 0.05: pt[1] = 0.0
    holes = [h for h in Ly.drills(fs, m) if abs(abs(np.array(h['d']) @ a) - 1) > 1e-3]   # off-axis holes
    vol = sum(p.area * 2 * np.pi * p.centroid.y for p in polys)
    return dict(instance=inst, o=c.round(4).tolist(), a=a.round(6).tolist(), w=w.round(6).tolist(),
                loops=loops, holes=holes, fidelity=round(vol / m.volume, 3))


if __name__ == '__main__':
    args = sys.argv[1:]; axis = None
    if '--axis' in args:
        i = args.index('--axis'); axis = [float(x) for x in args[i + 1].split(',')]; args = args[:i] + args[i + 2:]
    for arg in args:
        inst, _, name = arg.partition(':')
        s = analyse(inst, axis)
        name = name or inst.split('__')[0]
        json.dump(s, open(os.path.join(OUT, name + '.rev.json'), 'w'))
        print(f"{inst:24s} axis={np.round(s['a'], 3).tolist()} loops={len(s['loops'])} segs={sum(len(l) for l in s['loops'])} "
              f"holes={len(s['holes'])} vol ratio={s['fidelity']}")
