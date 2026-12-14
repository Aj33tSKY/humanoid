"""Jaw motion check.
1. Flood-fill the contact graph from the jaw parts to find everything that rides with the jaw
   (pivot hardware and the static frame stop propagation).
2. Sweep the jaw angle about world X through (y,z)=AXIS and report part pairs (moving vs static) whose voxel
   overlap grows beyond the closed-pose baseline.
3. Repeat with the clean parts swapped in.
Usage: python jaw_motion.py [--angles -5,0,5,...]"""
import sys, json, numpy as np, trimesh
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from voxcache import REGION, P, DIMS, to_lin, vox_points

HERE = Path(__file__).parent
CLEAN = HERE.parent / "fusion_out" / "clean"
AXIS = np.array([0.0, -2.36, -40.66])
SEEDS = ["JawBase__01", "JawLink__01", "Part_33__01", "Component1__01", "MG996R_v6__01", "Part_37__01", "Part_39__01"]   # 37/39 = left mirrors of LowerLeftLip/Part_28
STATIC = {"TopBase__01", "CheekBone__01", "Component2__01", "Component2__02", "RearPlate__01"}
PIVOT = ("M3_Shoulder", "M4_Shoulder", "Chamfered_plain_washer")
SWAP = ["JawBase", "JawLink", "LowerLeftLip", "UpperLeftLip", "ULLLinkA", "ULLLinkB"]

def dilate(s):
    out = [s]
    strides = np.array([DIMS[1] * DIMS[2], DIMS[2], 1])
    for st in strides: out += [s + st, s - st]
    return np.unique(np.concatenate(out))

def touching(a, da, b): return np.intersect1d(da, b, assume_unique=True).size > 0

def moving_set(V):
    names = list(V)
    D = {n: dilate(V[n]) for n in names}
    moving, frontier = set(SEEDS), list(SEEDS)
    while frontier:
        n = frontier.pop()
        for k in names:
            if k in moving or k in STATIC or k.startswith(PIVOT): continue
            if touching(V[n], D[n], V[k]): moving.add(k); frontier.append(k)
    return moving

SUB = np.array([[dx, dy, dz] for dx in (-.25, .25) for dy in (-.25, .25) for dz in (-.25, .25)]) * P
def rotate(s, deg):
    if deg == 0: return s
    pts = np.array(np.unravel_index(s, DIMS)).T * P + REGION[0]
    pts = (pts[:, None, :] + SUB[None]).reshape(-1, 3) - AXIS
    t = np.radians(deg); c, si = np.cos(t), np.sin(t)
    y, z = pts[:, 1] * c - pts[:, 2] * si, pts[:, 1] * si + pts[:, 2] * c
    pts = np.c_[pts[:, 0], y, z] + AXIS
    return to_lin(pts)

def sweep(V, moving, angles, tag):
    static = [k for k in V if k not in moving and not k.startswith(PIVOT)]
    S_all = {k: V[k] for k in static}
    base, rows = {}, {}
    for a in angles:
        for m in sorted(moving):
            if m.startswith(PIVOT): continue
            R = rotate(V[m], a)
            for k, s in S_all.items():
                ov = np.intersect1d(R, s, assume_unique=True).size * P ** 3
                if ov > 0: rows.setdefault((m, k), {})[a] = ov
    print(f"\n== {tag}: pairs whose overlap grows > 5 mm3 above the closed pose (0 deg) ==")
    bad = []
    for (m, k), d in sorted(rows.items()):
        b0 = d.get(0, 0.0); worst = max(d.items(), key=lambda kv: kv[1] - b0)
        if worst[1] - b0 > 5: bad.append((m, k, b0, worst)); print(f"  {m:32s} vs {k:32s} base {b0:6.1f}  worst {worst[1]:7.1f} at {worst[0]:+5.1f} deg")
    return rows, bad

def main(angles):
    V = dict(np.load(HERE / "vox_0p5.npz"))
    mv = moving_set(V)
    print("moving with jaw:", sorted(mv))
    rows_o, bad_o = sweep(V, mv, angles, "ORIGINAL")
    Vc = dict(V)
    for n in SWAP:
        m = trimesh.load(CLEAN / f"{n}.stl")
        if np.abs(m.bounds).max() < 20: m.apply_scale(10)
        Vc[n + "__01"] = to_lin(vox_points(m))
    rows_c, bad_c = sweep(Vc, mv, angles, "CLEAN PARTS SWAPPED IN")
    # direct comparison for pairs involving a swapped part
    print("\n== clean vs original, pairs involving a rebuilt part (max overlap over the sweep, mm3) ==")
    keys = {k for k in set(rows_o) | set(rows_c) if any(k[0].startswith(n + "__") or k[1].startswith(n + "__") for n in SWAP)}
    for k in sorted(keys):
        o = max(rows_o.get(k, {0: 0}).values()); c = max(rows_c.get(k, {0: 0}).values())
        flag = "  <-- worse" if c - o > 5 else ""
        print(f"  {k[0]:28s} vs {k[1]:28s} orig {o:7.1f}  clean {c:7.1f}{flag}")
    json.dump({"moving": sorted(mv), "angles": angles,
               "bad_orig": [list(map(str, b)) for b in bad_o], "bad_clean": [list(map(str, b)) for b in bad_c]},
              open(HERE / "jaw_motion_result.json", "w"), indent=1)

if __name__ == "__main__":
    ang = [float(a) for a in sys.argv[2].split(",")] if len(sys.argv) > 2 and sys.argv[1] == "--angles" else [-5, 0, 5, 10, 15, 20, 25, 30]
    main(ang)
