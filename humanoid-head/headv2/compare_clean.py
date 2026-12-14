"""Compare a clean rebuilt part (fusion_out/clean/<part>.stl, world coords) with the original mesh.
Prints volume, voxel IoU, and the largest missing/extra blobs; writes probe/<part>_diff.png
(sections in the part's local frame: black = original outline, red = clean outline)."""
import sys, json
from pathlib import Path
import numpy as np, trimesh
from scipy import ndimage
from shapely.geometry import Polygon
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

BASE = Path(__file__).parent
SRC = Path("/Users/ajeet/Desktop/humanoid/Head_v2/export/parts")

def main(part, inst="01", pitch=0.25):
    orig = trimesh.load(SRC / f"{part}__{inst}.stl")
    import os; clean = trimesh.load(BASE / "fusion_out" / os.environ.get("CLEAN_DIR", "clean") / f"{part}.stl")
    if np.abs(clean.bounds).max() < np.abs(orig.bounds).max() / 20:     # exported in cm?
        clean.apply_scale(10)
    T = np.array(json.load(open(BASE / "probe" / f"{part}.json"))["local_to_world"])
    Ti = np.linalg.inv(T)
    o, c = orig.copy(), clean.copy(); o.apply_transform(Ti)
    if np.linalg.norm(clean.bounds.mean(0) - orig.bounds.mean(0)) > 5:
        # Fusion exported in component coords (X=l1, Y=l2, Z=l0): map to probe local (l0, l1, l2)
        P = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)
        c.apply_transform(P)
    else:
        c.apply_transform(Ti)
    lo = np.minimum(o.bounds[0], c.bounds[0]) - 1; hi = np.maximum(o.bounds[1], c.bounds[1]) + 1
    g = [np.arange(lo[i], hi[i], pitch) for i in range(3)]
    shape = [len(x) for x in g]
    def vox(m):
        V = np.zeros(shape, bool)
        P = m.voxelized(pitch).fill().points
        idx = np.round((P - lo) / pitch).astype(int)
        ok = np.all((idx >= 0) & (idx < np.array(shape)), 1); idx = idx[ok]
        V[idx[:, 0], idx[:, 1], idx[:, 2]] = True
        return V
    vo, vc = vox(o), vox(c)
    iou = (vo & vc).sum() / max((vo | vc).sum(), 1)
    res = {"part": part, "vol_orig": round(orig.volume / 1000, 4), "vol_clean": round(clean.volume / 1000, 4),
           "iou": round(float(iou), 3), "bbox_orig": np.round(o.extents, 2).tolist(), "bbox_clean": np.round(c.extents, 2).tolist()}
    for name, m in (("missing", vo & ~vc), ("extra", vc & ~vo)):
        m = ndimage.binary_opening(m, iterations=1)
        lab, n = ndimage.label(m); blobs = []
        for i in range(1, n + 1):
            idx = np.argwhere(lab == i); v = len(idx) * pitch ** 3
            if v < 0.5: continue
            ctr = lo + idx.mean(0) * pitch; ext = (idx.max(0) - idx.min(0) + 1) * pitch
            blobs.append({"mm3": round(v, 1), "centre_local": np.round(ctr, 1).tolist(), "size": np.round(ext, 1).tolist()})
        res[name] = sorted(blobs, key=lambda b: -b["mm3"])[:6]
    fig, axs = plt.subplots(3, 3, figsize=(14, 13))
    for ax in range(3):
        N = np.zeros(3); N[ax] = 1; oth = [a for a in range(3) if a != ax]
        for k, z in enumerate(np.linspace(o.bounds[0, ax], o.bounds[1, ax], 5)[1:4]):
            a = axs[ax, k]; a.set_aspect("equal"); a.set_title(f"axis {ax} @ {z:.1f} (x=l{oth[0]}, y=l{oth[1]})"); a.grid(alpha=.3)
            for m, col in ((o, "k"), (c, "r")):
                s = m.section(plane_origin=N * z, plane_normal=N)
                if s is None: continue
                for p in s.discrete: a.plot(p[:, oth[0]], p[:, oth[1]], col, lw=1.2)
    fig.suptitle(f"{part}: black=original, red=clean   IoU {res['iou']}  vol {res['vol_orig']} -> {res['vol_clean']} cm3")
    fig.tight_layout(); fig.savefig(BASE / "probe" / f"{part}_diff.png", dpi=65)
    print(json.dumps(res))

if __name__ == "__main__":
    main(sys.argv[1])
