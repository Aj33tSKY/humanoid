"""Overlay the Husk skeleton model (rest pose) on the original drawing views -> docs/husk_overlay_{front,side}.png
PYTHONPATH=. python tools/husk_overlay.py"""
import cv2, numpy as np
from pathlib import Path
from cad.husk.pose import parts
ROOT = Path(__file__).resolve().parent.parent
img = cv2.imread(str(ROOT.parent / "reference_material/Sketches.png"))
views = {"front": (lambda v: np.stack([602 + v[:, 0] * 3.93, 1129 - v[:, 2] * 3.944], 1), (250, 230, 960, 1160)),
         "side": (lambda v: np.stack([2083 - v[:, 1] * 3.95, 1129 - v[:, 2] * 3.944], 1), (1290, 220, 2100, 1200))}
for name, (proj, (x0, y0, x1, y1)) in views.items():
    canvas = img.copy()
    over = np.zeros_like(canvas)
    for p in parts():
        m = p.mesh; uv = proj(m.vertices).astype(np.int32)
        mask = np.zeros(canvas.shape[:2], np.uint8)
        cv2.fillPoly(mask, [uv[f] for f in m.faces], 255)
        cs, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        h = p.color.lstrip("#"); col = tuple(int(h[i:i + 2], 16) for i in (4, 2, 0))
        col = (0, 0, 230) if sum(col) < 200 else col
        cv2.drawContours(over, cs, -1, col, 2)
    m = over.any(2)
    canvas[m] = (0.25 * canvas[m] + 0.75 * over[m]).astype(np.uint8)
    out = ROOT / f"docs/husk_overlay_{name}.png"
    cv2.imwrite(str(out), canvas[y0:y1, x0:x1]); print("wrote", out)
