"""Viewing helpers (exec inside Fusion): show(names_or_prefixes, eye, target, up) isolates occurrences and aims the camera.
Coordinates in mm (rig frame). Then take a screenshot with direction 'current'."""
import adsk.core, adsk.fusion

def _occs():
    des = adsk.fusion.Design.cast(adsk.core.Application.get().activeProduct); r = des.rootComponent
    return [r.occurrences.item(i) for i in range(r.occurrences.count)]

def show(names=None, eye=(300, 300, 200), target=(0, -40, 0), up=(0, 0, 1), ext=None):
    for o in _occs():
        n = o.component.name
        o.isLightBulbOn = names is None or any(n == k or n.startswith(k) for k in names)
    app = adsk.core.Application.get(); v = app.activeViewport; c = v.camera
    c.isFitView = False; c.isSmoothTransition = False
    c.eye = adsk.core.Point3D.create(*[x / 10 for x in eye]); c.target = adsk.core.Point3D.create(*[x / 10 for x in target])
    c.upVector = adsk.core.Vector3D.create(*up)
    if ext: c.viewExtents = ext / 10
    v.camera = c; v.refresh()
    if ext is None: v.fit()

def show_all(): show(None)

def focus(names, d=(1, 0.3, 0.2), pad=1.4, others=()):
    """isolate names (+ others), look at the union bbox of names from direction d"""
    occ = [o for o in _occs() if any(o.component.name == k or o.component.name.startswith(k) for k in names)]
    lo = [min(o.boundingBox.minPoint.asArray()[i] for o in occ) * 10 for i in range(3)]
    hi = [max(o.boundingBox.maxPoint.asArray()[i] for o in occ) * 10 for i in range(3)]
    c = [(a + b) / 2 for a, b in zip(lo, hi)]; r = max(b - a for a, b in zip(lo, hi))
    n = sum(x * x for x in d) ** 0.5; eye = [c[i] + d[i] / n * 400 for i in range(3)]
    show(list(names) + list(others), eye=eye, target=c, ext=r * pad)
