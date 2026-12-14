"""One-stop check of a designed part against the original (both in assembly coordinates):
hole/boss table diff, volume IoU (0.5 mm voxels), and overlap with every neighbouring part vs the original's.

usage: python check_part.py <OriginalInstanceName> [<designed name>]      e.g. check_part.py JawLink__01
"""
import sys, os
import numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'motion'))
import features as F
from voxcache import to_lin, vox_points, P

SRC = "/Users/ajeet/Desktop/humanoid/Head_v2/export/parts/"


def main(inst, dname=None):
    dname = dname or inst.split('__')[0]
    mo = trimesh.load(SRC + inst + ".stl"); md = trimesh.load(os.path.join(HERE, 'fusion_out', 'designed', dname + '.stl'))
    rows = F.diff(F.extract(mo), F.extract(md))
    bad = [(s, f) for s, f in rows if s != 'ok']
    print(f"holes/bosses: {len(rows) - len(bad)}/{len(rows)} match")
    for s, f in bad: print(f"  FAIL {F.fmt(f)}\n       -> {s}")
    V = dict(np.load(os.path.join(HERE, 'motion', 'vox_0p5.npz')))
    o = V.get(inst)
    if o is None:                                   # outside the cached region: local voxels + bbox neighbours
        vo, vd = local_vox(mo), local_vox(md)
        iou = len(vo & vd) / max(len(vo | vd), 1)
        print(f"volume {abs(md.volume) / 1000:.2f} cm3 (orig {abs(mo.volume) / 1000:.2f}), IoU {iou:.3f}")
        real = []; lo, hi = md.bounds[0] - 0.5, md.bounds[1] + 0.5
        import json
        BB = json.load(open(os.path.join(HERE, 'part_bounds.json')))
        for k, (bl, bh) in BB.items():
            if k == inst or np.any(np.array(bh) < lo) or np.any(np.array(bl) > hi): continue
            nb = trimesh.load(SRC + k + '.stl')
            po, pd = penetration(mo, nb), penetration(md, nb)
            if pd > max(0.1, po + 0.05): real.append((k, po, pd))
        for k, po, pd in real: print(f"  CLASH with {k}: penetrates {pd:.2f} mm (original {po:.2f} mm)")
        if not real: print("neighbours: no new clashes (bbox candidates checked exactly)")
        return
    c = to_lin(vox_points(md))
    iou = np.intersect1d(o, c).size / np.union1d(o, c).size
    print(f"volume {abs(md.volume) / 1000:.2f} cm3 (orig {abs(mo.volume) / 1000:.2f}), IoU {iou:.3f}")
    worse = []
    for k, s in V.items():
        if k == inst: continue
        a = np.intersect1d(o, s).size * P ** 3; b = np.intersect1d(c, s).size * P ** 3
        if b - a > 10: worse.append((k, a, b))
    # voxel overlap only flags candidates; confirm with an exact surface test (max penetration depth)
    real = []
    for k, a, b in worse:
        nb = trimesh.load(SRC + k + ".stl")
        po, pd = penetration(mo, nb), penetration(md, nb)
        if pd > max(0.1, po + 0.05): real.append((k, po, pd))
    if real:
        for k, po, pd in real: print(f"  CLASH with {k}: penetrates {pd:.2f} mm (original {po:.2f} mm)")
    else:
        print(f"neighbours: no new clashes (checked {len(worse)} candidate(s) exactly)")


def local_vox(m, p=0.5):
    v = m.voxelized(p).fill()
    return set(map(tuple, np.round(v.points / p).astype(int)))


def penetration(a, b, n=6000):
    S, _ = trimesh.sample.sample_surface_even(a, n, seed=0)
    S = S[np.all((S > b.bounds[0] - 1) & (S < b.bounds[1] + 1), 1)]
    if len(S) == 0: return 0.0
    return float(max(0.0, trimesh.proximity.signed_distance(b, S).max()))


if __name__ == '__main__':
    main(*sys.argv[1:])
