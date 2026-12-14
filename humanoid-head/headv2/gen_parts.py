"""Rebuild Head_v2 parts as stacked-extrusion FeatureScript (parametric hole clearance) and report fit vs the mesh.
Usage: gen_parts.py <parts_dir> <out_dir>"""
import sys, re, json, warnings, numpy as np, trimesh
from pathlib import Path
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely import contains_xy
_CACHE = {}
def samples(m):
    k = id(m)
    if k not in _CACHE:
        rng = np.random.default_rng(0); lo, hi = m.bounds
        pts = rng.uniform(lo, hi, (30000, 3)); _CACHE[k] = (pts, m.contains(pts))
    return _CACHE[k]
def iou_of(m, O, en, eu, ev, layers):
    pts, inm = samples(m); P = pts - O; u, v, w = P@eu, P@ev, P@en
    inr = np.zeros(len(pts), bool)
    for z0, th, poly in layers:
        sel = (w >= z0) & (w <= z0+th)
        if sel.any() and not poly.is_empty: inr[sel] |= contains_xy(poly, u[sel], v[sel])
    return (inm & inr).sum()/max((inm | inr).sum(), 1)
warnings.filterwarnings("ignore")
SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
SKIP = re.compile(r"Hex|Shoulder|MG90|MG996|SG90|washer|Chamfered|M4Insert|SkullFrame|RearPlate|FrontVent|RearVent|FrontPlate|CheekBone|FanBracket", re.I)
SIMP = 0.05

def section_poly(m, O, en, eu, ev, off):
    s = m.section(plane_origin=O + en*off, plane_normal=en)
    if s is None: return Polygon()
    poly = Polygon()
    loops = []
    for pts in s.discrete:
        P = np.asarray(pts) - O
        uv = np.c_[P@eu, P@ev]
        if len(uv) >= 4:
            pg = Polygon(uv)
            if pg.is_valid and pg.area > 1e-4: loops.append(pg)
    loops.sort(key=lambda g: -g.area)
    for g in loops: poly = poly.symmetric_difference(g)
    return poly

def rings(poly):
    out = []
    geoms = list(poly.geoms) if poly.geom_type == "MultiPolygon" else [poly]
    for g in geoms:
        if g.is_empty: continue
        out.append(("ext", g.exterior))
        for h in g.interiors: out.append(("hole", h))
    return out

def layers_from(polys, step, thr):
    n = len(polys)
    groups = [[0]]
    for i in range(1, n):
        a, b_ = polys[groups[-1][-1]], polys[i]
        d = a.symmetric_difference(b_).area/max(a.area, b_.area, 1e-9)
        if d < thr: groups[-1].append(i)
        else: groups.append([i])
    merged = []
    for g in groups:
        if merged and (len(g)*step < 0.4 or len(merged[-1])*step < 0.4): merged[-1] += g
        else: merged.append(list(g))
    return [(g[0]*step, len(g)*step, polys[g[len(g)//2]]) for g in merged]

def fit(name, m):
    T, ext = trimesh.bounds.oriented_bounds(m)
    R = np.linalg.inv(T)[:3, :3]
    cands = []
    for ax in range(3):
        others = [i for i in range(3) if i != ax]
        cands.append((R[:, ax], R[:, others[0]]))
    N = np.round(m.face_normals, 2); A = m.area_faces
    keys = {}
    for n_, a_ in zip(map(tuple, N), A): keys[n_] = keys.get(n_, 0) + a_
    for n_, a_ in sorted(keys.items(), key=lambda kv: -kv[1])[:6]:
        en = np.array(n_); en /= np.linalg.norm(en)
        tmp = np.array([1, 0, 0]) if abs(en[0]) < 0.9 else np.array([0, 1, 0])
        eu = np.cross(en, tmp); eu /= np.linalg.norm(eu)
        cands.append((en, eu))
    def setup(en, eu, nslices):
        ev = np.cross(en, eu)
        proj = m.vertices @ en; lo, hi = proj.min(), proj.max(); t = hi - lo
        O = m.centroid + en*(lo - m.centroid @ en)
        n = int(min(nslices, max(40, t/0.15))); step = t/n
        return ev, O, t, n, step
    best = None
    for en, eu in cands:                       # pass 1: pick direction (coarse)
        ev, O, t, n, step = setup(en, eu, 100)
        polys = [section_poly(m, O, en, eu, ev, (i+0.5)*step) for i in range(n)]
        layers = layers_from(polys, step, 0.02)
        iou = iou_of(m, O, en, eu, ev, layers)
        sc = iou - 0.002*len(layers)
        if best is None or sc > best[0]: best = (sc, en, eu, iou)
    _, en, eu, iou0 = best
    out = None
    if iou0 >= 0.96:
        ev, O, t, n, step = setup(en, eu, 100)
        polys = [section_poly(m, O, en, eu, ev, (i+0.5)*step) for i in range(n)]
        layers = layers_from(polys, step, 0.02); iou = iou0
        out = (layers, iou, O, t)
    else:                                       # pass 2: refine best direction only
        ev, O, t, n, step = setup(en, eu, 240)
        polys = [section_poly(m, O, en, eu, ev, (i+0.5)*step) for i in range(n)]
        for thr in (0.02, 0.01, 0.005, 0.0025):
            layers = layers_from(polys, step, thr)
            iou = iou_of(m, O, en, eu, ev, layers)
            if out is None or iou > out[1]: out = (layers, iou, O, t)
            if iou >= 0.96: break
    layers, iou, O, t = out
    vol = sum(P.area*th for _, th, P in layers)
    err = abs(vol-m.volume)/m.volume
    return (err, len(layers), 0, O, en, eu, layers, t, iou)

def fmt(v): return f"{v:.3f}".rstrip("0").rstrip(".") if abs(v) > 1e-9 else "0"

def spec_fs(name, b):
    err, nl, ax, O, en, eu, layers, t, iou = b
    L = []
    nholes = 0
    for z0, th, P in layers:
        loops = []; circles = []
        P2 = P.simplify(SIMP, preserve_topology=True)
        if not P2.is_valid: P2 = P2.buffer(0)
        if P2.geom_type == 'MultiPolygon': P2 = type(P2)([g for g in P2.geoms if g.area > 1.0])
        for kind, r in rings(P2):
            if kind == "hole":
                pg = Polygon(r); A = pg.area; per = r.length
                circ = 4*np.pi*A/per**2
                if circ > 0.96 and 0.8 < 2*np.sqrt(A/np.pi) < 40:
                    c = pg.centroid; circles.append((c.x, c.y, np.sqrt(A/np.pi))); nholes += 1; continue
            pts = list(r.coords)[:-1]
            if len(pts) >= 3: loops.append(pts)
        L.append("{ \"z0\" : %s, \"t\" : %s, \"loops\" : [%s], \"circles\" : [%s] }" % (
            fmt(z0), fmt(th),
            ", ".join("[" + ", ".join(f"[{fmt(x)}, {fmt(y)}]" for x, y in lp) + "]" for lp in loops),
            ", ".join(f"[{fmt(x)}, {fmt(y)}, {fmt(r)}]" for x, y, r in circles)))
    vec = lambda v: "[" + ", ".join(f"{x:.8f}" for x in v) + "]"
    code = "const SPEC_%s = { \"o\" : %s, \"n\" : %s, \"x\" : %s, \"layers\" : [\n    %s\n];\n" % (
        name, vec(O), vec(en), vec(eu), ",\n    ".join(L))
    code = code.replace("[\n    {", "[\n    {", 1).rstrip("\n;") + " };\n"
    code = code.replace("\n];\n };", "\n] };")
    return code, nholes

import os, pickle
from multiprocessing import Pool
CACHE = OUT/"parts"; CACHE.mkdir(exist_ok=True)

def work(f):
    base, idx = f.name[:-4].split("__")
    name = base if idx == "01" else f"{base}_{idx}"
    if SKIP.search(base): return None
    key = re.sub(r"\W", "_", name)
    cf = CACHE/f"{key}.pkl"
    if cf.exists(): return pickle.load(open(cf, "rb"))
    m = trimesh.load(f)
    if len(m.faces) == 0 or not np.all(np.isfinite(m.bounds)) or np.abs(m.bounds).max() > 1e5:
        return (key, name, None, "corrupt/empty mesh")
    try: b = fit(name, m)
    except Exception as e: return (key, name, None, f"FAILED {e}")
    err, nl, *_ = b; iou = b[8]
    code, nh = spec_fs(key, b)
    grp = 'lower' if m.centroid[2] < -20 else 'upper'
    ok = iou >= 0.93 and nl <= 150
    res = (key, name, (code, nh, err, nl, round(float(iou), 3), grp, ok), "")
    pickle.dump(res, open(cf, "wb"))
    print(f"{name:24s} IoU={iou:5.3f} vol_err={err*100:5.1f}%  layers={nl:3d}  circ_holes={nh:3d}  fs_bytes={len(code):7d}  {'OK' if ok else 'SKIP (poor fit)'}", flush=True)
    return res

if __name__ == "__main__":
    files = sorted(SRC.glob("*__*.stl"), key=lambda f: f.stat().st_size)
    ONLY_ = set(filter(None, os.environ.get("ONLY", "").split(",")))
    EXC_ = set(filter(None, os.environ.get("EXCLUDE", "").split(",")))
    files = [f for f in files if f.stem not in EXC_]
    if ONLY_: files = [f for f in files if f.name.split("__")[0] in ONLY_]
    with Pool(int(os.environ.get("WORKERS", "2"))) as pool:
        results = [r for r in pool.imap_unordered(work, files) if r]
    specs = {}
    for key, name, data, msg in sorted(results):
        if data is None: print(f"{name:24s} {msg}"); continue
        code, nh, err, nl, iou, grp, ok = data
        if ok: specs[key] = (code, name, nh, err, nl, iou, grp)
    json.dump({k: v[1:] for k, v in specs.items()}, open(OUT/"fit_report.json", "w"), indent=1)
    (OUT/"specs.fs.txt").write_text("\n".join(v[0] for v in specs.values()))
    print(len(specs), "parts fit")
