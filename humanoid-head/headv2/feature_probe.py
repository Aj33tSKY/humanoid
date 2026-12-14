"""Probe an original part mesh for functional features, to design a clean parametric replacement.
Usage: python feature_probe.py <PartName> [instance]   -> headv2/probe/<Part>.json + .png
Frame: part's oriented bounding box (OBB). Axis 0 = thinnest, axis 2 = longest.
Reports: OBB extents, transform (local->world), round holes per axis (centre in local mm, diameter, depth range),
and silhouettes + mid sections as an image."""
import sys, json
from pathlib import Path
import numpy as np, trimesh
from shapely.geometry import Polygon
from shapely.ops import unary_union
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

SRC = Path("/Users/ajeet/Desktop/humanoid/Head_v2/export/parts")
OUT = Path(__file__).parent / "probe"; OUT.mkdir(exist_ok=True)

def local_mesh(m):
    T = m.bounding_box_oriented.primitive.transform          # local -> world
    ext = m.bounding_box_oriented.primitive.extents
    order = np.argsort(ext)                                   # thin, mid, long
    R = T[:3, :3][:, order]
    if np.linalg.det(R) < 0: R[:, 0] *= -1
    T2 = np.eye(4); T2[:3, :3] = R; T2[:3, 3] = T[:3, 3]
    ml = m.copy(); ml.apply_transform(np.linalg.inv(T2))
    return ml, T2

def sections(ml, ax, n=24):
    lo, hi = ml.bounds[:, ax]; N = np.zeros(3); N[ax] = 1
    o = [a for a in range(3) if a != ax]
    res = []
    for z in np.linspace(lo + 0.15, hi - 0.15, n):
        s = ml.section(plane_origin=N * z, plane_normal=N)
        if s is None: res.append((z, [])); continue
        polys = [Polygon(p[:, o]) for p in s.discrete if len(p) > 3]
        res.append((z, [p for p in polys if p.is_valid and p.area > 0.02]))
    return res

def holes(ml):
    found = []
    for ax in range(3):
        secs = sections(ml, ax)
        cand = []
        for z, polys in secs:
            for p in polys:
                circ = 4 * np.pi * p.area / p.length ** 2
                inner = any(q is not p and q.area > p.area and q.contains(p.representative_point()) for q in polys)
                if circ > 0.93 and inner and p.area < 400:
                    c = p.centroid; cand.append((z, c.x, c.y, 2 * np.sqrt(p.area / np.pi)))
        # cluster by centre+diameter
        for z, x, y, d in cand:
            for h in found:
                if h['axis'] == ax and abs(h['c'][0] - x) < 0.3 and abs(h['c'][1] - y) < 0.3 and abs(h['d'] - d) < 0.4:
                    h['z'][0] = min(h['z'][0], z); h['z'][1] = max(h['z'][1], z); h['n'] += 1; break
            else:
                found.append({'axis': ax, 'c': [x, y], 'd': d, 'z': [z, z], 'n': 1})
    return [dict(h, c=[round(v, 2) for v in h['c']], d=round(h['d'], 2), z=[round(v, 2) for v in h['z']]) for h in found if h['n'] >= 2]

def main(name, inst="01"):
    m = trimesh.load(SRC / f"{name}__{inst}.stl")
    ml, T = local_mesh(m)
    info = {'part': name, 'vol_cm3': round(m.volume / 1000, 3), 'ext_local': [round(float(v), 2) for v in ml.extents],
            'bounds_local': np.round(ml.bounds, 2).tolist(), 'local_to_world': np.round(T, 6).tolist(), 'holes': holes(ml)}
    (OUT / f"{name}.json").write_text(json.dumps(info, indent=1))
    fig, axs = plt.subplots(2, 3, figsize=(15, 9))
    for ax in range(3):
        o = [a for a in range(3) if a != ax]
        P = unary_union([Polygon(t).buffer(0) for t in ml.vertices[ml.faces][:, :, o]])
        a = axs[0, ax]; a.set_title(f"silhouette along local axis {ax} (x={o[0]}, y={o[1]})"); a.set_aspect('equal')
        for g in (P.geoms if hasattr(P, 'geoms') else [P]):
            a.fill(*g.exterior.xy, alpha=.3, color='C0')
            for i in g.interiors: a.fill(*i.xy, color='white')
        secs = sections(ml, ax, 5)[1:4]
        b = axs[1, ax]; b.set_title(f"sections along axis {ax} at " + ", ".join(f"{z:.1f}" for z, _ in secs)); b.set_aspect('equal')
        for k, (z, polys) in enumerate(secs):
            for p in polys: b.plot(*p.exterior.xy, color=f"C{k}")
        for h in info['holes']:
            if h['axis'] == ax:
                a.add_patch(plt.Circle(h['c'], h['d'] / 2, fill=False, color='red'))
        a.grid(alpha=.3); b.grid(alpha=.3)
    fig.suptitle(f"{name}: local extents {info['ext_local']} mm, vol {info['vol_cm3']} cm3")
    fig.tight_layout(); fig.savefig(OUT / f"{name}.png", dpi=70)
    print(json.dumps({k: info[k] for k in ('part', 'vol_cm3', 'ext_local', 'holes')}))

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "01")
