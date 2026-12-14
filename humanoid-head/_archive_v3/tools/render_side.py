"""Side-view (YZ) preview of the mouth rig in closed and open poses -> docs/mouth_rig_side_view.png"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from cad.mouth_rig import design, model
from sim import mouth_rig_check as chk

cfg = design.load(); jl, ll = design.jaw(cfg), design.lip(cfg)
parts = model.build(cfg); meshes = {n: chk.to_mesh(p) for n, p in parts.items()}
pose_fn = chk.make_pose_fn(jl, ll)
COL = {"jaw": "#d95f02", "upper": "#7570b3", "horn": "#1b9e77", "coupler": "#1b9e77", "lip_horn": "#1b9e77",
       "lip_coupler": "#1b9e77", "fixed": "#999999"}
fig, axs = plt.subplots(1, 3, figsize=(17, 8))
for ax, (title, pose) in zip(axs, [("closed (jaw 0, lip 0)", {"jaw": 0, "lip": 0}),
                                   ("speech (jaw 14, lip 6)", {"jaw": 14, "lip": 6}),
                                   ("wide open (jaw 28, lip 12)", {"jaw": 28, "lip": 12})]):
    T = pose_fn(pose)
    for n, m in meshes.items():
        if n in ("cheek_L", "upper_plate_L", "arm_L", "upper_arm_L"): continue   # hide near-side parts for clarity
        mm = m.copy()
        mm.apply_transform(T.get(n, np.eye(4)))
        tri = mm.vertices[mm.faces][:, :, 1:3]            # (Y, Z)
        ax.add_collection(PolyCollection(tri, facecolor=COL[chk.CLASS[n]], edgecolor="none", alpha=0.35))
    ax.set_xlim(-60, 140); ax.set_ylim(-155, 95); ax.set_aspect("equal"); ax.set_title(title)
    ax.set_xlabel("Y (front ->)"); ax.set_ylabel("Z"); ax.plot(0, 0, "k+", ms=14)
plt.tight_layout(); plt.savefig(Path(__file__).resolve().parent.parent / "docs" / "mouth_rig_side_view.png", dpi=80)
print("ok")
