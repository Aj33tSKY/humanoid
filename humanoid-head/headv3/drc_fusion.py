"""Fusion half of the design-rule check (exec after fusion_head.py into the same globals g; run python3 drc.py first).
R5 wall: a ring of material (w mm) must surround every hole wherever the hole runs through material.
R6 access: every screw / pin / horn screw has a straight tool corridor that is clear of every part already fitted
   (bench fasteners: only that module's parts; module-to-module fasteners: every module fitted so far)."""
import adsk.core, adsk.fusion, json, os, math, time

TB = adsk.fusion.TemporaryBRepManager.get()
def _P(p): return adsk.core.Point3D.create(p[0] / 10, p[1] / 10, p[2] / 10)
def _cyl(a, b, r): return TB.createCylinderOrCone(_P(a), r / 10, _P(b), r / 10)
def _vol(x): return x.volume * 1000
def _isect(a, b):
    t = TB.copy(a)
    try:
        TB.booleanOperation(t, b, adsk.fusion.BooleanTypes.IntersectionBooleanType); return _vol(t)
    except Exception:
        return 0.0
def _bb(b): m, M = b.boundingBox.minPoint, b.boundingBox.maxPoint; return (m.x * 10, m.y * 10, m.z * 10), (M.x * 10, M.y * 10, M.z * 10)
def _ov(A, B, pad=0.0): return all(A[0][k] - pad <= B[1][k] and B[0][k] - pad <= A[1][k] for k in range(3))

def _occ_bodies(root):
    out = {}
    for i in range(root.occurrences.count):
        o = root.occurrences.item(i); bs = [TB.copy(o.bRepBodies.item(k)) for k in range(o.bRepBodies.count)]
        out[o.component.name] = [(b, _bb(b)) for b in bs]
    return out

def drc_fusion(g, walls=True, access=True):
    import sys
    for m in ('rig', 'hw', 'drc'): sys.modules.pop(m, None)          # Fusion keeps modules between runs: always the current rig
    R = g['RIG']; D = g['_load']('drc'); g['set_pose']({}); root = g['_design']().rootComponent
    add, sub, mul, dot, unit, norm = R.add, R.sub, R.mul, R.dot, R.unit, R.norm
    B = _occ_bodies(root); res = dict(wall=[], access=[]); t0 = time.time()
    if walls:
        for n, p, ops in D.variants():
            if n not in B or n.startswith(('Servo_', 'GuideRods', 'HW_')): continue
            for h in D.hole_list(ops):
                if h['k'] in ('node',): continue
                r = h['d'] / 2; w = 1.5 if h['k'] in D.PIVOT_K else 1.2
                a, b = add(h['p0'], mul(h['w'], 0.3)), sub(h['p1'], mul(h['w'], 0.3))
                if norm(sub(b, a)) < 0.5: continue
                ring = _cyl(a, b, r + w); TB.booleanOperation(ring, _cyl(a, b, r), adsk.fusion.BooleanTypes.DifferenceBooleanType)
                shell = _cyl(a, b, r + 0.3); TB.booleanOperation(shell, _cyl(a, b, r + 0.05), adsk.fusion.BooleanTypes.DifferenceBooleanType)
                rb = _bb(ring); vr = vs = 0.0
                for body, bb in B[n]:
                    if not _ov(rb, bb): continue
                    vr += _isect(ring, body); vs += _isect(shell, body)
                Lin = vs / (math.pi * ((r + 0.3) ** 2 - (r + 0.05) ** 2))          # hole length that runs in material
                if Lin < 0.4: continue
                cov = vr / (Lin * math.pi * ((r + w) ** 2 - r ** 2))
                if cov < 0.93:
                    res['wall'].append([n, h['k'], round(cov, 2), round(Lin, 1), [round(x, 1) for x in h['p0']]])
    if access:
        FS = json.load(open(os.path.join(g['HERE'], 'out', 'fasteners.json')))
        GRP = {n: p['group'] for n, p, _ in D.variants()}
        names = list(B); STEPS = (10, 15, 20, 25, 30, 35, 40, 50, 60)
        for f in FS:
            mods = {D.module(x) for x in f['parts']}
            def ok_side(n): return f['side'] is None or n[-2:] not in ('_L', '_R') or n[-2:] == f['side']
            obst = [n for n in names if n not in f['parts'] and not any(n == 'HW_Pins_' + x for x in f['parts'])
                    and ((D.module(n) in mods and ok_side(n)) if f['bench'] else D.module(n) <= f['module'])
                    and not (f['kind'] in ('servo ear screw', 'M3 screw') and D.module(n) in mods and GRP.get(n) == 'moving')   # linkage goes on after
                    and not (f['bench'] and D.bench_rank(n) < 99 and D.bench_rank(n) > max(D.bench_rank(x) for x in f['parts']))]   # fitted later on the bench
            d = unit(f['d']); tries = [(f['p'], d)]
            if f.get('both'): tries.append((f['a'], mul(d, -1.0)))
            best = (-1, [])
            for p0, dd in tries:
                free, hits = 0.0, []
                for L in [x for x in STEPS if x <= f['L']] + [f['L']]:
                    c = _cyl(add(p0, mul(dd, 0.3)), add(p0, mul(dd, L)), f['r']); cb = _bb(c); hits = []
                    for n in obst:
                        for body, bb in B[n]:
                            if _ov(cb, bb) and _isect(c, body) > 0.05: hits.append(n); break
                    if hits: break
                    free = L
                if free > best[0]: best = (free, hits)
            if best[0] < f['need']:
                res['access'].append([f['kind'], f['parts'], 'clear %g of %g mm' % (max(best[0], 0), f['need']), best[1], [round(x, 1) for x in f['p']]])
    res['secs'] = round(time.time() - t0, 1)
    json.dump(res, open(os.path.join(g['HERE'], 'out', 'drc_fusion.json'), 'w'), indent=1)
    return {k: (len(v) if isinstance(v, list) else v) for k, v in res.items()}

def drc_square(g, tol_deg=2.0, near=1.6):
    """R7 bearing faces: where two parts meet on one pin, each part's face round the bore is a flat plane square to the pin
    (a slanted / curved end = line contact: wobble, wear, the parts walk along the pin)."""
    R = g['RIG']; g['set_pose']({}); root = g['_design']().rootComponent
    add, sub, mul, dot, unit, cross, norm = R.add, R.sub, R.mul, R.dot, R.unit, R.cross, R.norm
    pins = json.load(open(os.path.join(g['HERE'], 'out', 'drc.json')))['pins']
    FT = adsk.core.ObjectCollection; out = []; t0 = time.time()
    def V(a): return (a.x, a.y, a.z)
    for pin in pins:
        o, w, iv = pin['o'], unit(pin['w']), pin['iv']
        pp = unit(cross(w, (1.0, 0.0, 0.0)) if abs(w[0]) < 0.9 else cross(w, (0.0, 1.0, 0.0)))
        for i, (a0, a1, n, d) in enumerate(iv):
            ends = []
            if any(j != i and abs(iv[j][1] - a0) < near and iv[j][0] < a0 for j in range(len(iv))): ends.append(a0)
            if any(j != i and abs(iv[j][0] - a1) < near and iv[j][1] > a1 for j in range(len(iv))): ends.append(a1)
            if not ends: continue
            faces = []
            for f in (0.2, 0.5, 0.8):                                        # bore wall probes along the hole
                c = add(o, add(mul(w, a0 + f * (a1 - a0)), mul(pp, d / 2)))
                hits = root.findBRepUsingPoint(_P(c), adsk.fusion.BRepEntityTypes.BRepFaceEntityType, 0.003, True)
                for k in range(hits.count):
                    fc = hits.item(k)
                    if fc.assemblyContext and fc.assemblyContext.component.name == n and isinstance(fc.geometry, adsk.core.Cylinder) \
                            and abs(fc.geometry.radius * 10 - d / 2) < 0.05 and all(fc != x for x in faces): faces.append(fc)
            if not faces:
                out.append([n, pin['parts'], 'bore not found', [round(x, 1) for x in pin['at']]]); continue
            for e_ax in ends:                       # the bore's end edge must be a circle square to the pin (flat seat, or a
                ax = []                             # surface of revolution about the pin, e.g. the lid shells on their pole)
                for fc in faces:
                    for k in range(fc.edges.count):
                        ed = fc.edges.item(k); ev = ed.evaluator; ok, t0e, t1e = ev.getParameterExtents()
                        ok, pts = ev.getStrokes(t0e, t1e, 0.001)
                        a = [dot(sub((q.x * 10, q.y * 10, q.z * 10), o), w) for q in pts]
                        if a and abs(sum(a) / len(a) - e_ax) < 1.5: ax += a
                if ax and max(ax) - min(ax) > 0.1:
                    out.append([n, pin['parts'], 'seat out of square %.2f mm' % (max(ax) - min(ax)), [round(x, 1) for x in add(o, mul(w, e_ax))]])
    json.dump(out, open(os.path.join(g['HERE'], 'out', 'drc_square.json'), 'w'), indent=1)
    return dict(n=len(out), secs=round(time.time() - t0, 1))
