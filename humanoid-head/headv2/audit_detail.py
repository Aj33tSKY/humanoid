"""Detail audit: rebuild each fitted part from specs.fs.txt, voxel-compare with the original mesh, and list leftover blobs
(missing/extra material) with a cylinder-likeness test (candidate holes). Usage: audit_detail.py <parts_dir> <gen_dir> [name ...]"""
import sys, re, json, warnings, numpy as np, trimesh
from pathlib import Path
from shapely.geometry import Polygon, Point
from shapely import contains_xy
from scipy import ndimage
warnings.filterwarnings("ignore")
SRC, GEN = Path(sys.argv[1]), Path(sys.argv[2]); ONLY = set(sys.argv[3:])
text = (GEN/"specs.fs.txt").read_text()
specs = {}
for m in re.finditer(r"const SPEC_(\w+) = (\{.*?\n\] \});", text, re.S):
    specs[m.group(1)] = json.loads(m.group(2))
def layer_poly(L):
    poly = Polygon()
    for lp in L["loops"]:
        g = Polygon(lp).buffer(0); poly = poly.symmetric_difference(g)
    for cx, cy, r in L["circles"]:
        poly = poly.symmetric_difference(Point(cx, cy).buffer(r, 32))
    return poly
def occupancy(spec, pts):
    O = np.array(spec["o"]); en = np.array(spec["n"]); en /= np.linalg.norm(en)
    eu = np.array(spec["x"]); eu = eu - eu@en*en; eu /= np.linalg.norm(eu); ev = np.cross(en, eu)
    P = pts - O; u, v, w = P@eu, P@ev, P@en; inr = np.zeros(len(pts), bool)
    for L in spec["layers"]:
        sel = (w >= L["z0"]) & (w <= L["z0"]+L["t"])
        if sel.any(): inr[sel] |= contains_xy(layer_poly(L), u[sel], v[sel])
    return inr
rows = []
for key, spec in specs.items():
    base = key.rsplit("_", 1)[0] if re.search(r"_\d\d$", key) else key
    idx = key[-2:] if re.search(r"_\d\d$", key) else "01"
    if ONLY and key not in ONLY: continue
    f = SRC/f"{base}__{idx}.stl"
    if not f.exists(): continue
    m = trimesh.load(f); lo, hi = m.bounds
    pitch = 0.4 if np.prod(hi-lo) < 3e5 else 0.8
    vg = m.voxelized(pitch).fill()
    mat = vg.matrix; idx3 = np.argwhere(np.ones_like(mat, dtype=bool))
    pts = vg.indices_to_points(idx3); inm = mat.ravel()
    inr = occupancy(spec, pts)
    g = [np.sort(np.unique(pts[:, i])) for i in range(3)]
    class _X: shape = mat.shape
    X = _X()
    miss = ndimage.binary_opening((inm & ~inr).reshape(X.shape), iterations=1)
    extra = ndimage.binary_opening((~inm & inr).reshape(X.shape), iterations=1)
    vox = pitch**3; tot = inm.sum()*vox
    blobs = []
    for kind, mask in (("MISSING", miss), ("EXTRA", extra)):
        lab, n = ndimage.label(mask)
        for i in range(1, n+1):
            idxs = np.argwhere(lab == i)
            vol = len(idxs)*vox
            if vol < 2.0: continue
            P = vg.indices_to_points(idxs)
            c = P.mean(0); ev_, evec = np.linalg.eigh(np.cov((P-c).T)) if len(P) > 3 else (np.ones(3), np.eye(3))
            ext = np.sqrt(np.maximum(ev_, 1e-9))*np.sqrt(12)
            cyl = bool(ext[2] > 1.5*ext[1] and ext[1] < 1.4*ext[0] and ext[0] > 0.9 and ext[1] > 0.9)
            blobs.append((vol, kind, c.round(1).tolist(), ext.round(1).tolist(), "cylinder?" if cyl else ""))
    blobs.sort(reverse=True)
    badvol = (miss.sum()+extra.sum())*vox
    rows.append((key, badvol/tot*100, len(blobs), blobs[:4]))
    print(f"{key:22s} mismatch {badvol/tot*100:5.1f}% of volume  blobs>1mm3: {len(blobs):3d}", flush=True)
    for b in blobs[:3]: print(f"      {b[1]:7s} {b[0]:6.1f} mm3 at {b[2]} size {b[3]} {b[4]}", flush=True)
json.dump({r[0]: {"mismatch_pct": r[1], "blobs": r[2], "top": r[3]} for r in rows}, open(GEN/"audit.json", "w"), indent=1)
