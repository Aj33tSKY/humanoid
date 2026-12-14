"""Packing/collision check of the full-head layout mockup. PYTHONPATH=. python sim/head_layout_check.py [n_random]
Mouth rig (jaw/lip) + eyes (pan/tilt/lids) are swept together against the head envelopes. Bench base is excluded."""
import sys, json
from pathlib import Path
import numpy as np, trimesh
from cad.mouth_rig import design, model
from cad.head import layout as H
from sim import mouth_rig_check as chk
from hh.collide import World

ROOT = Path(__file__).resolve().parent.parent
EXEMPT = {("lid_up", "ball"), ("lid_lo", "ball"), ("lid_up", "lid_lo")}


def setup():
    cfg = design.load(); jl, ll = design.jaw(cfg), design.lip(cfg)
    rig = {n: chk.to_mesh(p) for n, p in model.build(cfg).items() if n != "base"}
    S = H.rig_shift(rig)
    pf = chk.make_pose_fn(jl, ll)
    groups = {"rig_jaw": [n for n in rig if chk.CLASS[n] == "jaw"], "rig_upper": [n for n in rig if chk.CLASS[n] == "upper"],
              "rig_fixed": [n for n in rig if chk.CLASS[n] == "fixed"]}
    for n in ("horn", "coupler", "lip_horn", "lip_coupler"):
        groups["rig_" + n] = [n]
    gm = {g: trimesh.util.concatenate([rig[n] for n in ns]) for g, ns in groups.items()}
    return rig, S, pf, groups, gm


def main(n_random=200, seed=1):
    rig, S, pf, groups, gm = setup()
    static = H.build_static(); eye = H.build_eye()
    w = World()
    for g, m in gm.items(): w.add(g, m)
    for n, (m, k) in static.items(): w.add("s:" + n, m)
    for sd in "LR":
        for n, m in eye.items(): w.add(f"e{sd}:{n}", m)
    for n in static: w.set_pose("s:" + n, np.eye(4))
    w.set_pose("rig_fixed", S)
    pairs = [(g, "s:" + n) for g in gm for n in static]
    pairs += [(f"e{sd}:{e}", "s:" + n) for sd in "LR" for e in eye for n in static]
    pairs += [(f"e{sd}:{e}", g) for sd in "LR" for e in eye for g in gm]
    pairs += [("eL:" + a, "eR:" + b) for a in eye for b in eye]
    pairs = [p for p in pairs if (p[0].split(":")[-1], p[1].split(":")[-1]) not in EXEMPT]
    pairs = [p for p in pairs if p[0] != "rig_fixed" or True]
    rng = np.random.default_rng(seed)
    lim = dict(jaw=(0, 28), lip=(0, 12), pan=(-30, 30), tilt=(-25, 20), lu=(0, 85), ll=(0, 35))
    poses = [dict(jaw=0, lip=0, pan=0, tilt=0, lu=0, ll=0), dict(jaw=28, lip=12, pan=0, tilt=0, lu=85, ll=35)]
    for sgn in (-1, 1):
        poses += [dict(jaw=14, lip=6, pan=30 * sgn, tilt=t, lu=u, ll=0) for t in (-25, 20) for u in (0, 85)]
    for _ in range(n_random):
        poses.append({k: rng.uniform(*v) for k, v in lim.items()})
    mind = {p: (1e9, None) for p in pairs}
    for i, ps in enumerate(poses):
        T = pf({"jaw": ps["jaw"], "lip": ps["lip"]})
        for g, ns in chk.CLASS.items(): pass
        # group poses: all parts in a group share the pose except links (single part each)
        for g, ns in (("rig_jaw", groups["rig_jaw"]), ("rig_upper", groups["rig_upper"])):
            w.set_pose(g, S @ T[ns[0]])
        for n in ("horn", "coupler", "lip_horn", "lip_coupler"):
            w.set_pose("rig_" + n, S @ T[n])
        for sd in "LR":
            for e, M in H.eye_pose(sd, ps["pan"], ps["tilt"], ps["lu"], ps["ll"]).items():
                w.set_pose(f"e{sd}:{e}", M)
        for p in pairs:
            d = w.distance(*p)
            if d < mind[p][0]: mind[p] = (d, i)
    bad = sorted([(d, p, i) for p, (d, i) in mind.items() if d < 1.5], key=lambda x: x[0])
    ext = {k: [round(float(x), 1) for x in S @ np.append(v, 1)][:3] for k, v in
           {"rig_min": np.min([m.bounds[0] for m in rig.values()], 0), "rig_max": np.max([m.bounds[1] for m in rig.values()], 0)}.items()}
    rep = {"poses": len(poses), "violations_lt_1p5mm": [{"d": round(d, 2), "pair": list(p), "pose": poses[i]} for d, p, i in bad],
           "rig_extent_head_coords": ext, "frame": [H.FRAME_W, H.FRAME_D, H.FRAME_H]}
    (ROOT / "logs").mkdir(exist_ok=True); (ROOT / "logs/head_layout_report.json").write_text(json.dumps(rep, indent=1))
    print("poses", len(poses), "pairs", len(pairs)); print("rig extent (head coords)", ext, "frame W,D,H", rep["frame"])
    seen = set()
    for d, p, i in bad:
        key = (p[0].split(":")[-1] if p[0].startswith("e") else p[0], p[1])
        if (p[0], p[1]) in seen: continue
        seen.add((p[0], p[1])); print(f"  {d:6.2f} mm  {p[0]:14s} vs {p[1]}")
    print(len(bad), "pair violations")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 200)
