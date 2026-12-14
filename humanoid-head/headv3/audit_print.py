# Print-orientation audit (run inside Fusion after fusion_head.py is exec'd into g):
#   for every printed body try the 6 axis-aligned "down" directions; score = support-needing overhang area
#   (downward faces steeper than 45 deg from vertical that are not on the bed); require a flat bed face.
#   Writes out/print_orient.json: {part: {down, bed_mm2, overhang_mm2, size, others: {...}}}
import json, math, os
import adsk.core, adsk.fusion

DIRS = {'-z': (0, 0, -1), '+z': (0, 0, 1), '-y': (0, -1, 0), '+y': (0, 1, 0), '-x': (-1, 0, 0), '+x': (1, 0, 0)}
SKIP = ('Servo_', 'GuideRods', 'MG996R', 'HW_')


def _faces(body):
    out = []
    ev = adsk.core.SurfaceTypes
    for f in body.faces:
        A = f.area * 100.0                                         # cm2 -> mm2
        ok, n = f.evaluator.getNormalAtPoint(f.pointOnFace)
        if not ok: continue
        bb = f.boundingBox
        out.append(dict(A=A, n=(n.x, n.y, n.z), planar=f.geometry.surfaceType == ev.PlaneSurfaceType,
                        lo=(bb.minPoint.x * 10, bb.minPoint.y * 10, bb.minPoint.z * 10),
                        hi=(bb.maxPoint.x * 10, bb.maxPoint.y * 10, bb.maxPoint.z * 10)))
    return out


def _score(faces, bb, d):
    k = [i for i in range(3) if d[i]][0]; s = d[k]
    floor = bb[0][k] if s < 0 else bb[1][k]                       # extreme coordinate along `down`
    bed = over = 0.0
    for f in faces:
        dn = sum(f['n'][i] * d[i] for i in range(3))              # 1 = face points straight down
        on_bed = f['planar'] and dn > 0.999 and abs((f['lo'][k] if s < 0 else f['hi'][k]) - floor) < 0.05
        if on_bed: bed += f['A']; continue
        if dn > math.cos(math.radians(45.0)) + 1e-6:              # downward and flatter than 45 deg -> needs support
            over += f['A'] * (1.0 if not f['planar'] else 1.0)
    return bed, over


def audit_print(g, out_path=None):
    root = g['_design']().rootComponent
    res = {}
    for i in range(root.occurrences.count):
        occ = root.occurrences.item(i); name = occ.component.name
        if name.startswith(SKIP) or not occ.component.bRepBodies.count: continue
        body = occ.component.bRepBodies.item(0)
        b = body.boundingBox
        bb = ((b.minPoint.x * 10, b.minPoint.y * 10, b.minPoint.z * 10), (b.maxPoint.x * 10, b.maxPoint.y * 10, b.maxPoint.z * 10))
        faces = _faces(body)
        sc = {k: _score(faces, bb, d) for k, d in DIRS.items()}
        cand = [k for k in sc if sc[k][0] > 20.0] or list(sc)
        best = min(cand, key=lambda k: (sc[k][1], -sc[k][0]))
        res[name] = dict(down=best, bed_mm2=round(sc[best][0]), overhang_mm2=round(sc[best][1]),
                         size=[round(bb[1][j] - bb[0][j]) for j in range(3)],
                         others={k: [round(v[0]), round(v[1])] for k, v in sc.items()})
    p = out_path or os.path.join(g['HERE'], 'out', 'print_orient.json')
    json.dump(res, open(p, 'w'), indent=1)
    return len(res)
