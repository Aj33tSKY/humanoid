"""Animated viewer of the reverse-engineered Husk skeleton -> docs/husk_skeleton_viewer.html
PYTHONPATH=. python tools/make_husk_viewer.py"""
import json, numpy as np
from pathlib import Path
from cad.husk.pose import parts, pose
from cad.husk import skeleton as K
ROOT = Path(__file__).resolve().parent.parent
FPS, SEC = 30, 3.0
t = np.linspace(0, 1, int(FPS * SEC))
sm = lambda x: 0.5 - 0.5 * np.cos(np.pi * np.clip(x, 0, 1))
env = lambda x: sm(np.minimum(x / 0.3, (1 - x) / 0.3))        # ease in, hold, ease out


def clip(fn):
    return [fn(x) for x in t]


CLIPS = {
    "Talk (jaw drives corners)": clip(lambda x: dict(jaw=10 + 9 * np.sin(2 * np.pi * 4 * x) * np.sin(np.pi * x),
                                                 mc_lo_L=-4 * np.sin(2 * np.pi * 4 * x), mc_lo_R=-4 * np.sin(2 * np.pi * 4 * x),
                                                 eye_pan=6 * np.sin(2 * np.pi * x))),
    "Smile": clip(lambda x: {**{k: v * env(x) for k, v in dict(cheek_L=12, cheek_R=12, mc_up_L=-20, mc_up_R=-20, mc_lo_L=-15,
                                                                 mc_lo_R=-15, brow_L=3, brow_R=3, lid_lo_L=15, lid_lo_R=15, jaw=4).items()}}),
    "Frown / anger": clip(lambda x: {k: v * env(x) for k, v in dict(brow_L=-9, brow_R=-9, forehead=-7, mc_up_L=20, mc_up_R=20, mc_lo_L=18,
                                                                    mc_lo_R=18, lid_up_L=25, lid_up_R=25, cheek_L=-4, cheek_R=-4).items()}),
    "Surprise": clip(lambda x: {k: v * env(x) for k, v in dict(brow_L=10, brow_R=10, forehead=7, jaw=22, lid_lo_L=-0, eye_tilt=5,
                                                               mc_lo_L=10, mc_lo_R=10).items()}),
    "Blink + glance": clip(lambda x: dict(eye_pan=25 * np.sin(2 * np.pi * x), eye_tilt=8 * np.sin(4 * np.pi * x),
                                          lid_up_L=70 * max(0, 1 - abs(x - 0.5) / 0.06), lid_up_R=70 * max(0, 1 - abs(x - 0.5) / 0.06),
                                          lid_lo_L=25 * max(0, 1 - abs(x - 0.5) / 0.06), lid_lo_R=25 * max(0, 1 - abs(x - 0.5) / 0.06))),
    "Asymmetric (smirk + brow)": clip(lambda x: {k: v * env(x) for k, v in dict(cheek_R=13, mc_up_R=-22, mc_lo_R=-10, brow_L=9, brow_R=-4,
                                                                                lid_up_R=12, eye_pan=-10).items()}),
}
P = parts()
pdata, moving = {}, []
GROUP = {"servo": "servos", "std": "servos", "brass": "links", "link": "links", "strip": "links", "spring": "links",
         "frame": "frame", "node": "frame", "eye": "eyes", "iris": "eyes", "lid": "eyes"}
inv = {v: k for k, v in K.COL.items()}
for p in P:
    g = GROUP.get(inv.get(p.color, "frame"), "frame")
    pdata[p.name] = {"v": np.round(p.mesh.vertices, 2).ravel().tolist(), "f": p.mesh.faces.ravel().tolist(), "c": p.color, "g": g}
    if p.body != "fixed":
        moving.append(p.name)
frames = {}
bad = 0
for name, seq in CLIPS.items():
    fr = []
    for dof in seq:
        tf, n = pose(dof)
        row = {}
        for m in moving:
            M = tf[m]
            if M is None:
                bad += 1; continue
            row[m] = np.round(M[:3, :].T.ravel(), 3).tolist()      # column-major 3x4
        fr.append(row)
    frames[name] = {"frames": fr, "dof": [{k: round(float(v), 1) for k, v in d.items() if abs(v) > 0.05} for d in seq]}
print("unsolved link poses:", bad)
tpl = (ROOT / "tools/husk_viewer_template.html").read_text()
html = (tpl.replace("__THREE__", (ROOT / "tools/vendor/three.min.js").read_text())
        .replace("__ORBIT__", (ROOT / "tools/vendor/OrbitControls.js").read_text())
        .replace("__PARTS__", json.dumps(pdata, separators=(",", ":")))
        .replace("__CLIPS__", json.dumps(frames, separators=(",", ":"))).replace("__FPS__", str(FPS)))
out = ROOT / "docs/husk_skeleton_viewer.html"; out.write_text(html)
print("wrote", out, round(out.stat().st_size / 1e6, 1), "MB,", len(P), "parts,", len(moving), "moving")
