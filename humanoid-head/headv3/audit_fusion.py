"""Fusion half of the audit: exec inside fusion_mcp_execute after fusion_head.py is loaded into the same globals (g).
Writes out/audit_fusion.json: body counts, bbox sizes, contacts (min distance < 0.3 mm), wire-exit blockers."""
import adsk.core, adsk.fusion, json, os

def audit_fusion(g, near=0.3):
    RIG = g['RIG']; des = g['_design'](); root = des.rootComponent
    g['set_pose']({})
    AU = g['_load']('audit')
    occs = [root.occurrences.item(i) for i in range(root.occurrences.count)]
    out = dict(bodies={}, bbox={}, contacts=[], wire={})
    bb = {}
    for o in occs:
        bs = [o.bRepBodies.item(i) for i in range(o.bRepBodies.count)]
        out['bodies'][o.component.name] = len(bs)
        b = o.boundingBox; mn, mx = b.minPoint, b.maxPoint
        bb[o.component.name] = (o, bs, (mn.x * 10, mn.y * 10, mn.z * 10), (mx.x * 10, mx.y * 10, mx.z * 10))
        out['bbox'][o.component.name] = [round((mx.x - mn.x) * 10, 1), round((mx.y - mn.y) * 10, 1), round((mx.z - mn.z) * 10, 1)]
    mm = adsk.core.Application.get().measureManager
    names = list(bb)
    def close(a, b, m):
        return all(a[2][k] - m <= b[3][k] and b[2][k] - m <= a[3][k] for k in range(3))
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            A, B = bb[a], bb[b]
            if not close(A, B, near): continue
            ds = [mm.measureMinimumDistance(x, y).value * 10 for x in A[1] for y in B[1]]
            d = min((0.0 if v != v else v) for v in ds)           # NaN = perfectly coincident faces (Fusion quirk): touching
            if d < near: out['contacts'].append([a, b, round(d, 3)])
    # wire-exit boxes
    tb = adsk.fusion.TemporaryBRepManager.get()
    for s in AU.servo_pass():
        x = s['box']; c = RIG.add(x['o'], RIG.add(RIG.mul(x['u'], x['du'] / 2), RIG.mul(x['w'], x['dw'] / 2)))
        P = lambda p: adsk.core.Point3D.create(p[0] / 10, p[1] / 10, p[2] / 10)
        ob = adsk.core.OrientedBoundingBox3D.create(P(c), adsk.core.Vector3D.create(*x['u']), adsk.core.Vector3D.create(*x['w']),
                                                    x['du'] / 10, x['dw'] / 10, x['dv'] / 10)
        box = tb.createBox(ob); hits = []
        for n, (o, bs, mn, mx) in bb.items():
            if n == s['name']: continue
            for body in bs:
                t = tb.copy(body)
                try:
                    tb.booleanOperation(t, box, adsk.fusion.BooleanTypes.IntersectionBooleanType)
                    if t.volume * 1000 > 0.5: hits.append(n); break
                except Exception:
                    pass
        out['wire'][s['name']] = hits
    p = os.path.join(os.path.dirname(g['RIG'].__file__), 'out', 'audit_fusion.json')
    json.dump(out, open(p, 'w'), indent=1)
    return {k: len(v) for k, v in out.items()}
