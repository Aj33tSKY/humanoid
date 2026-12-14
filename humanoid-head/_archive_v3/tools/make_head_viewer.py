"""Interactive full-head LAYOUT viewer -> docs/head_layout_viewer.html. PYTHONPATH=. python tools/make_head_viewer.py"""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
from cad.head import layout as H
from sim.head_layout_check import setup
from sim import mouth_rig_check as chk

rig, S, pf, groups, gm = setup()
static = H.build_static(); eye = H.build_eye()
COL = {"jaw": "#ff8c1a", "upper": "#8a7cff", "horn": "#19c39a", "coupler": "#19c39a", "lip_horn": "#19c39a",
       "lip_coupler": "#19c39a", "fixed": "#c9a227"}
KC = {"frame": "#9aa0a6", "servo": "#3b82f6", "face": "#e5e7eb"}
def pack(m, color, extra=None):
    d = {"v": np.round(m.vertices, 2).ravel().tolist(), "f": m.faces.ravel().tolist(), "color": color}
    d.update(extra or {}); return d
parts = {}
for n, m in rig.items(): parts["rig:" + n] = pack(m, COL[chk.CLASS[n]], {"grp": "rig", "cls": chk.CLASS[n], "S": np.round(S, 4).ravel().tolist()})
for n, (m, k) in static.items(): parts["s:" + n] = pack(m, KC[k], {"grp": k})
for sd in "LR":
    c = H.eye_centres()[sd]
    for n, m in eye.items():
        parts[f"e{sd}:{n}"] = pack(m, {"ball": "#38bdf8", "lid_up": "#f97316", "lid_lo": "#f97316"}[n], {"grp": "eye", "side": sd, "c": list(c), "part": n})
poses = {}
for j in range(29):
    for l in range(13):
        T = pf({"jaw": float(j), "lip": float(l)})
        poses[f"{j},{l}"] = {n: np.round(T[n], 4).ravel().tolist() for n in T}
html = (ROOT / "tools/head_viewer_template.html").read_text()
html = (html.replace("__THREE__", (ROOT / "tools/vendor/three.min.js").read_text())
        .replace("__ORBIT__", (ROOT / "tools/vendor/OrbitControls.js").read_text())
        .replace("__PARTS__", json.dumps(parts, separators=(",", ":"))).replace("__POSES__", json.dumps(poses, separators=(",", ":")))
        .replace("__FRAME__", json.dumps([H.FRAME_W, H.FRAME_D, H.FRAME_H])))
out = ROOT / "docs/head_layout_viewer.html"; out.write_text(html); print("wrote", out, round(out.stat().st_size / 1e6, 1), "MB")
