"""Head v3 full skeleton in Fusion. Run via fusion_mcp_execute:
    exec(open(.../fusion_head.py).read()); stage(0) .. stage(N); finish(); sweep([...states])
Geometry + kinematics live in rig.py (pure python); the jaw module comes from fusion_jaw.py. Local export only.
"""
import adsk.core, adsk.fusion, math, os, importlib.util

HERE = '/Users/ajeet/Desktop/humanoid/humanoid-head/headv3'
def _load(name):
    sp = importlib.util.spec_from_file_location(name, f'{HERE}/{name}.py'); m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m); return m
RIG = _load('rig'); FJ = _load('fusion_jaw')

P3 = lambda p: adsk.core.Point3D.create(p[0] / 10, p[1] / 10, p[2] / 10)
VI = lambda mm: adsk.core.ValueInput.createByReal(mm / 10)
FO = adsk.fusion.FeatureOperations
TBM = adsk.fusion.TemporaryBRepManager.get()
DOC = 'HeadV3'


# ---------------------------------------------------------------- op executor
def _plane(comp, k, coord):
    base = (comp.yZConstructionPlane, comp.xZConstructionPlane, comp.xYConstructionPlane)[k]
    for sgn in (1, -1):
        ci = comp.constructionPlanes.createInput(); ci.setByOffset(base, VI(sgn * coord))
        cp = comp.constructionPlanes.add(ci); o = cp.geometry.origin
        if abs((o.x, o.y, o.z)[k] * 10 - coord) < 1e-4 or abs(coord) < 1e-9:
            cp.isLightBulbOn = False; return cp
        cp.deleteMe()
    raise RuntimeError('plane')

def _gplane(comp, P0, w):
    ci = comp.constructionPlanes.createInput()
    ci.setByPlane(adsk.core.Plane.create(P3(P0), adsk.core.Vector3D.create(*w)))
    cp = comp.constructionPlanes.add(ci); cp.isLightBulbOn = False; return cp

def _frame_sketch(comp, op):
    u, v = op['u'], op['v']; w = RIG.unit(RIG.cross(u, v)); k = max(range(3), key=lambda i: abs(w[i]))
    P0 = RIG.add(op['o'], RIG.mul(w, op['t'][0]))
    sk = comp.sketches.add(_plane(comp, k, P0[k]) if abs(w[k]) > 0.9999 else _gplane(comp, P0, w))
    W = lambda a, b: sk.modelToSketchSpace(P3(RIG.add(P0, RIG.add(RIG.mul(u, a), RIG.mul(v, b)))))
    n = sk.xDirection.crossProduct(sk.yDirection)
    direction = adsk.fusion.ExtentDirections.PositiveExtentDirection if (n.x * w[0] + n.y * w[1] + n.z * w[2]) > 0 \
        else adsk.fusion.ExtentDirections.NegativeExtentDirection
    return sk, W, direction

def _draw(sk, W, outline):
    Ls, As, Cs = sk.sketchCurves.sketchLines, sk.sketchCurves.sketchArcs, sk.sketchCurves.sketchCircles
    for s in outline:
        if s[0] == 'L': Ls.addByTwoPoints(W(*s[1]), W(*s[2]))
        elif s[0] == 'A': As.addByThreePoints(W(*s[1]), W(*s[2]), W(*s[3]))
        else: Cs.addByCenterRadius(W(*s[1]), s[2] / 10)

def _extrude(comp, profs, dist, direction, op, bodies=None):
    coll = adsk.core.ObjectCollection.create()
    for p in profs: coll.add(p)
    ei = comp.features.extrudeFeatures.createInput(coll, op)
    ei.setOneSideExtent(adsk.fusion.DistanceExtentDefinition.create(VI(dist)), direction)
    if bodies: ei.participantBodies = bodies
    return comp.features.extrudeFeatures.add(ei)

def _bodies(comp): return [comp.bRepBodies.item(i) for i in range(comp.bRepBodies.count)]

def _join_all(comp, exclude=None):
    bs = [b for b in _bodies(comp) if b != exclude]
    if len(bs) < 2: return
    coll = adsk.core.ObjectCollection.create()
    for b in bs[1:]: coll.add(b)
    comp.features.combineFeatures.add(comp.features.combineFeatures.createInput(bs[0], coll))

def _temp(comp, tb):
    if _design().designType == adsk.fusion.DesignTypes.DirectDesignType:
        return comp.bRepBodies.add(tb)
    bf = comp.features.baseFeatures.add(); bf.startEdit(); comp.bRepBodies.add(tb, bf); bf.finishEdit()
    return bf.bodies.item(0)

def _cut_tool(comp, tool):
    _join_all(comp, tool); tgt = [b for b in _bodies(comp) if b != tool][0]
    coll = adsk.core.ObjectCollection.create(); coll.add(tool)
    ci = comp.features.combineFeatures.createInput(tgt, coll); ci.operation = FO.CutFeatureOperation
    comp.features.combineFeatures.add(ci)

def _move(comp, body, M):
    coll = adsk.core.ObjectCollection.create(); coll.add(body)
    mf = comp.features.moveFeatures
    try:
        mi = mf.createInput2(coll); mi.defineAsFreeMove(M)
    except Exception:
        mi = mf.createInput(coll, M)
    mf.add(mi)

def _sweep(comp, op):
    """one smooth bar: w x th rectangle swept along a fitted 3D spline through op['pts']; broad face normal ~ op['n']"""
    sk = comp.sketches.add(comp.xYConstructionPlane)
    col = adsk.core.ObjectCollection.create()
    for p in op['pts']: col.add(P3(p))
    spl = sk.sketchCurves.sketchFittedSplines.add(col)
    path = comp.features.createPath(spl, False)
    pin = comp.constructionPlanes.createInput()
    pin.setByDistanceOnPath(spl, adsk.core.ValueInput.createByReal(0.0))
    pl = comp.constructionPlanes.add(pin)
    g = pl.geometry; t = (g.normal.x, g.normal.y, g.normal.z)
    n = op['n']; d = sum(n[i] * t[i] for i in range(3)); nn = RIG.unit(tuple(n[i] - d * t[i] for i in range(3)))
    u = RIG.cross(nn, t); p0 = op['pts'][0]; w, th = op['w'] / 2, op['th'] / 2
    sk2 = comp.sketches.add(pl)
    C = [RIG.add(p0, RIG.add(RIG.mul(u, a * w), RIG.mul(nn, b * th))) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    S = [sk2.modelToSketchSpace(P3(c)) for c in C]
    for i in range(4): sk2.sketchCurves.sketchLines.addByTwoPoints(S[i], S[(i + 1) % 4])
    prof = sk2.profiles.item(0)
    si = comp.features.sweepFeatures.createInput(prof, path, FO.NewBodyFeatureOperation)
    si.orientation = adsk.fusion.SweepOrientationTypes.PerpendicularOrientationType
    comp.features.sweepFeatures.add(si)

def run_op(comp, op):
    kind = op['op']
    if kind == 'plate':
        sk, W, d = _frame_sketch(comp, op); _draw(sk, W, op['outline'])
        prof = max([sk.profiles.item(i) for i in range(sk.profiles.count)], key=lambda p: p.areaProperties().area)
        if op['cut']: _extrude(comp, [prof], op['t'][1] - op['t'][0], d, FO.CutFeatureOperation, _bodies(comp))
        else: _extrude(comp, [prof], op['t'][1] - op['t'][0], d, FO.NewBodyFeatureOperation)
    elif kind == 'holes':
        sk, W, d = _frame_sketch(comp, op)
        for a, b, dia in op['pts']: sk.sketchCurves.sketchCircles.addByCenterRadius(W(a, b), dia / 20)
        _extrude(comp, [sk.profiles.item(i) for i in range(sk.profiles.count)], op['t'][1] - op['t'][0], d,
                 FO.CutFeatureOperation, _bodies(comp))
    elif kind == 'cyl':
        _temp(comp, TBM.createCylinderOrCone(P3(op['p']), op['r'] / 10, P3(op['q']), op['r'] / 10))
    elif kind == 'sweep':
        _sweep(comp, op)
    elif kind == 'sphere':
        _temp(comp, TBM.createSphere(P3(op['c']), op['r'] / 10))
    elif kind == 'cavity':
        _cut_tool(comp, _temp(comp, TBM.createSphere(P3(op['c']), op['r'] / 10)))
    elif kind == 'cone':
        base = RIG.add(op['c'], RIG.mul(op['d'], op['h'])); R = op['h'] * math.tan(math.radians(op['half']))
        _cut_tool(comp, _temp(comp, TBM.createCylinderOrCone(P3(op['c']), 0.001, P3(base), R / 10)))
    elif kind == 'band':
        c, r0, r1 = op['c'], op['r0'], op['r1']; span = op['th1'] - op['th0']
        sk = comp.sketches.add(_plane(comp, 2, c[2]))
        W = lambda x, y: sk.modelToSketchSpace(P3((x, y, c[2])))
        As, Ls = sk.sketchCurves.sketchArcs, sk.sketchCurves.sketchLines
        for r in (r0, r1): As.addByThreePoints(W(c[0] - r, c[1]), W(c[0], c[1] + r), W(c[0] + r, c[1]))
        Ls.addByTwoPoints(W(c[0] - r1, c[1]), W(c[0] - r0, c[1])); Ls.addByTwoPoints(W(c[0] + r0, c[1]), W(c[0] + r1, c[1]))
        prof = min([sk.profiles.item(i) for i in range(sk.profiles.count)], key=lambda p: p.areaProperties().area)
        axis = comp.constructionAxes.add((lambda ai: (ai.setByLine(adsk.core.InfiniteLine3D.create(P3(c), adsk.core.Vector3D.create(1, 0, 0))), ai)[1])(comp.constructionAxes.createInput())) \
            if (abs(c[1]) > 1e-9 or abs(c[2]) > 1e-9) else comp.xConstructionAxis
        ri = comp.features.revolveFeatures.createInput(prof, axis, FO.NewBodyFeatureOperation)
        ri.setAngleExtent(False, adsk.core.ValueInput.createByReal(math.radians(span)))
        body = comp.features.revolveFeatures.add(ri).bodies.item(0)
        up = body.boundingBox.maxPoint.z * 10 > c[2] + 0.5
        M = adsk.core.Matrix3D.create()
        M.setToRotation(math.radians(op['th0'] if up else op['th1']), adsk.core.Vector3D.create(1, 0, 0), P3(c))
        _move(comp, body, M)
    else:
        raise ValueError(kind)

def build_part(root, name, ops):
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); comp = occ.component; comp.name = name
    for op in ops: run_op(comp, op)
    _join_all(comp)
    if comp.bRepBodies.count: comp.bRepBodies.item(0).name = name
    return comp


# ---------------------------------------------------------------- appearance
_APP = {}
def _appearance(des, rgb):
    if rgb in _APP: return _APP[rgb]
    app = adsk.core.Application.get()
    try:
        lib = app.materialLibraries.itemByName('Fusion Appearance Library')
        src = lib.appearances.itemByName('Plastic - Matte (Yellow)') or lib.appearances.item(0)
        a = des.appearances.itemByName(f'hv3_{rgb}') or des.appearances.addByCopy(src, f'hv3_{rgb}')
        for i in range(a.appearanceProperties.count):
            p = a.appearanceProperties.item(i)
            if isinstance(p, adsk.core.ColorProperty) and p.value is not None:
                p.value = adsk.core.Color.create(rgb[0], rgb[1], rgb[2], 255); break
        _APP[rgb] = a
    except Exception:
        _APP[rgb] = None
    return _APP[rgb]

def _paint(des, comp, rgb):
    a = _appearance(des, rgb) if rgb else None
    if a:
        for b in _bodies(comp): b.appearance = a


# ---------------------------------------------------------------- stages
def _design():
    return adsk.fusion.Design.cast(adsk.core.Application.get().activeProduct)

def _report(des, names):
    root = des.rootComponent; out = {}
    for i in range(root.occurrences.count):
        c = root.occurrences.item(i).component
        if c.name in names: out[c.name] = (c.bRepBodies.count, round(sum(b.volume for b in _bodies(c)), 2))
    bad = []
    for i in range(des.timeline.count if des.designType == adsk.fusion.DesignTypes.ParametricDesignType else 0):
        it = des.timeline.item(i)
        if it.healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState:
            bad.append(f'{i} {it.name}: {it.errorOrWarningMessage[:80]}')
    if bad: out['UNHEALTHY'] = bad
    return out

def _part_variants(p):
    if p['side'] == 'C': return [(p['name'], p['ops'])]
    return [(p['name'] + '_L', p['ops']), (p['name'] + '_R', [RIG.mirror_op(o) for o in p['ops']])]

def stage_lists():
    ps = RIG.parts()
    core = [p for p in ps if p['name'] in ('Core', 'EyeFrame', 'Base', 'NeckBlock', 'Forehead', 'GuideRods', 'CheekFrame')]
    servos = [p for p in ps if p['name'].startswith('Servo_')]
    eyes = [p for p in ps if p['name'] in ('Yoke', 'Eye', 'PanArm', 'TieBar', 'TiltCrank', 'TiltRod')]
    lids = [p for p in ps if p['name'].startswith('Lid')]
    face = [p for p in ps if p['name'] == 'Cheek' or p['name'].startswith(('Mouth', 'Brow', 'Eyebrow', 'Nose', 'Smile', 'Lip', 'Gum'))]
    cortex = [p for p in ps if p['name'] == 'Cortex']
    jaw = [p for p in ps if p['name'].startswith('Jaw')]
    return [jaw, core, servos, eyes, lids, face, cortex]

def stage(n):
    """0: new doc + jaw module; 1: core; 2: servos; 3: eyes; 4: lids; 5: brows/cheeks/lips/mouth corners"""
    app = adsk.core.Application.get()
    if n == 0:
        for d in list(app.documents):
            if not d.isSaved: d.close(False)
        doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType); doc.name = DOC
        des = _design(); des.designType = adsk.fusion.DesignTypes.DirectDesignType   # no history: python is the source
        root = des.rootComponent; names = []
        for p in stage_lists()[0]:                                    # jaw tray + bridge (rig.py ops)
            for name, ops in _part_variants(p):
                comp = build_part(root, name, ops); names.append(name); _paint(des, comp, p['color'])
        return _report(des, names)
    des = _design(); root = des.rootComponent; names = []
    todo = {nm for p in stage_lists()[n] for nm, _ in _part_variants(p)}
    for o in [root.occurrences.item(i) for i in range(root.occurrences.count)]:
        if o.component.name in todo: o.deleteMe()                     # leftovers of a failed run
    for p in stage_lists()[n]:
        for name, ops in _part_variants(p):
            comp = build_part(root, name, ops); names.append(name); _paint(des, comp, p['color'])
    return _report(des, names)


def rebuild(parts, drop=()):
    """rebuild these rig parts (both sides) in place; `drop` = extra stale occurrence names to delete"""
    des = _design(); root = des.rootComponent; ps = [p for p in RIG.parts() if p['name'] in parts]
    names = {nm for p in ps for nm, _ in _part_variants(p)} | set(drop)
    for o in [root.occurrences.item(i) for i in range(root.occurrences.count)]:
        if o.component.name in names: o.deleteMe()
    built = []
    for p in ps:
        for nm, ops in _part_variants(p):
            comp = build_part(root, nm, ops); built.append(nm); _paint(des, comp, p['color'])
    set_pose({})
    return _report(des, built)


# ---------------------------------------------------------------- pose / check / export
def _m3(M):
    m = adsk.core.Matrix3D.create()
    m.setWithArray([M[0][0], M[0][1], M[0][2], M[0][3] / 10, M[1][0], M[1][1], M[1][2], M[1][3] / 10,
                    M[2][0], M[2][1], M[2][2], M[2][3] / 10, 0, 0, 0, 1])
    return m

def set_pose(st):
    root = _design().rootComponent; T = RIG.poses(st)
    for i in range(root.occurrences.count):
        o = root.occurrences.item(i); M = T.get(o.component.name)
        o.transform = _m3(M) if M else adsk.core.Matrix3D.create()

def _nm(e):
    for attr in ('component', 'assemblyContext', 'parentComponent'):
        v = getattr(e, attr, None)
        if v is None: continue
        if attr == 'assemblyContext': return v.component.name
        return v.name
    return type(e).__name__

def sweep(states, skip=()):
    des = _design(); root = des.rootComponent; res = []
    for st in states:
        set_pose(st)
        coll = adsk.core.ObjectCollection.create()
        for i in range(root.occurrences.count):
            if root.occurrences.item(i).component.name not in skip: coll.add(root.occurrences.item(i))
        ii = des.createInterferenceInput(coll); ii.areCoincidentFacesIncluded = False
        r = des.analyzeInterference(ii); hits = []
        for x in r:
            hits.append((_nm(x.entityOne), _nm(x.entityTwo), round(x.interferenceBody.volume * 1000, 1)))
        res.append((st, hits))
    set_pose({})
    return res

def finish():
    des = _design(); root = des.rootComponent; em = des.exportManager
    os.makedirs(f'{HERE}/out/head', exist_ok=True)
    set_pose({})
    em.execute(em.createFusionArchiveExportOptions(f'{HERE}/out/HeadV3.f3d'))
    for i in range(root.occurrences.count):
        o = root.occurrences.item(i)
        if o.component.name.startswith(('Servo_', 'HW_')) or o.component.name in ('MG996R', 'GuideRods'): continue
        em.execute(em.createSTLExportOptions(o, f'{HERE}/out/head/{o.component.name}.stl'))
    return root.occurrences.count

def _base(n): return n[:-2] if n[-2:] in ('_L', '_R') else n

def sweep_bb(states, names=None, minv=0.15):
    """like sweep, but with interference bbox (mm) for hits whose names match any of names"""
    des = _design(); root = des.rootComponent; out = []
    for st in states:
        set_pose(st)
        coll = adsk.core.ObjectCollection.create()
        for i in range(root.occurrences.count): coll.add(root.occurrences.item(i))
        ii = des.createInterferenceInput(coll); ii.areCoincidentFacesIncluded = False
        for x in des.analyzeInterference(ii):
            a, b = _nm(x.entityOne), _nm(x.entityTwo); v = x.interferenceBody.volume * 1000
            if v < minv or (names and not any(n in a or n in b for n in names)): continue
            if frozenset(_base(n) for n in (a, b)) in RIG.JOINED and a[-2:] == b[-2:]: continue
            bb = x.interferenceBody.boundingBox
            out.append((a, b, round(v, 1), [round(c * 10) for c in (bb.minPoint.x, bb.minPoint.y, bb.minPoint.z, bb.maxPoint.x, bb.maxPoint.y, bb.maxPoint.z)]))
    set_pose({})
    return out


# ---------------------------------------------------------------- motion playback (viewport only, nothing saved)
# keyframes: (time s, partial state); unspecified axes return to rest. Ranges live in RIG.RANGE.
def _talk():
    k, t = [(0.0, {})], 0.0
    for jf, lu, lc in ((22, -8, 8), (8, 10, -6), (30, -12, 12), (12, 6, -4), (26, -6, 10), (6, 12, -8), (18, 0, 4)):
        t += 0.28; k.append((t, dict(jaw_f=jf, lip_up=lu, lip_c=lc, gum=-jf * 0.4, smile=jf * 0.4)))
    return k + [(t + 0.35, {})]

def _each_servo():
    k, t = [(0.0, {})], 0.0
    for ax, (lo, hi) in RIG.RANGE.items():
        k += [(t + 0.6, {ax: lo}), (t + 1.4, {ax: hi}), (t + 2.0, {})]; t += 2.0
    return k

def _smile():
    """eyes lead (squint + soft brow lift), smile lines + gums pull up/out, open into a grin with a little laugh, ease off"""
    eyes = dict(blink=0.3, brow=10, brow_c=12)
    closed = dict(eyes, smile=30, gum=-18, nose=8, lip_up=8)
    grin = dict(closed, gum=-24, lip_up=14, lip_c=-10, jaw_f=16, blink=0.4, nose=12)
    return [(0.0, {}),
            (0.35, dict(blink=0.15, brow=5, brow_c=6)),                                  # eyes start to smile
            (0.9, dict(closed, smile=18, gum=-10)),                                      # smile builds
            (1.3, closed), (2.1, closed),                                                # closed-mouth smile, hold
            (2.6, grin),                                                                 # opens into a grin
            (2.8, dict(grin, jaw_f=10, blink=0.45)), (3.0, dict(grin, jaw_f=19)),         # little laugh
            (3.2, dict(grin, jaw_f=11, blink=0.45)), (3.45, grin),
            (4.3, grin),
            (4.9, dict(closed, smile=24, gum=-14)),                                      # settles back to a soft smile
            (5.5, dict(closed, smile=24, gum=-14)),
            (6.2, {})]

SEQS = {
    'blink':   [(0.0, {}), (0.12, dict(blink=1)), (0.3, {}), (1.0, {}), (1.12, dict(blink=1)), (1.3, {})],
    'look':    [(0.0, {}), (0.6, dict(pan=-25)), (1.4, dict(pan=25)), (2.0, dict(tilt=20)), (2.6, dict(tilt=-20, pan=-10)),
                (3.0, dict(tilt=-20, pan=-10, blink=1)), (3.2, dict(tilt=-20, pan=-10)), (3.8, {})],
    'talk':    _talk(),
    'smile':   _smile(),
    'frown':   [(0.0, {}), (0.8, dict(smile=-8, brow=-12, brow_c=-35, lip_c=15, gum=25)), (2.0, dict(smile=-8, brow=-12, brow_c=-35, lip_c=15, gum=25)), (2.8, {})],
    'sad':     [(0.0, {}), (0.9, dict(brow_c=35, brow=-30, smile=-8, gum=25, lip_c=15, blink=0.25, tilt=-10)),
                (2.4, dict(brow_c=35, brow=-30, smile=-8, gum=25, lip_c=15, blink=0.3, tilt=-12)), (3.2, {})],
    'angry':   [(0.0, {}), (0.6, dict(brow_c=-35, brow=30, nose=15, lip_up=18, gum=20, blink=0.35)),
                (1.8, dict(brow_c=-35, brow=30, nose=18, lip_up=22, gum=22, blink=0.4, jaw_f=6)), (2.6, {})],
    'sneer':   [(0.0, {}), (0.6, dict(nose=20, lip_up=25, brow_c=-20, smile=20)), (1.6, dict(nose=20, lip_up=25, brow_c=-20, smile=20)), (2.2, {})],
    'brows':   [(0.0, {}), (0.8, dict(brow=35)), (1.4, dict(brow=35)), (2.2, dict(brow=-35)), (2.8, dict(brow=-35)), (3.6, {}),
                (4.4, dict(brow_c=35)), (5.0, dict(brow_c=35)), (5.8, dict(brow_c=-35)), (6.4, dict(brow_c=-35)),
                (7.2, dict(brow=35, brow_c=-35)), (7.8, dict(brow=35, brow_c=-35)), (8.6, dict(brow=-30, brow_c=35)), (9.2, dict(brow=-30, brow_c=35)), (10.0, {})],
    'nose':    [(0.0, {}), (1.0, dict(nose=-20)), (1.6, dict(nose=-20)), (3.0, dict(nose=20)), (3.6, dict(nose=20)),
                (4.6, dict(nose=-20)), (5.6, dict(nose=20)), (6.6, {})],
    'surprise':[(0.0, {}), (0.5, dict(brow=35, brow_c=35, jaw_f=40, jaw_r=-6, lip_up=-15, lip_c=12)), (1.8, dict(brow=35, brow_c=35, jaw_f=40, jaw_r=-6, lip_up=-15, lip_c=12)), (2.6, {})],
    'jaw':     [(0.0, {}), (1.0, dict(jaw_f=40)), (1.6, dict(jaw_f=40, jaw_r=-12)), (2.2, dict(jaw_r=-12)), (3.0, {})],
    'servos':  _each_servo(),
}

def _state_at(keys, t):
    for (t0, s0), (t1, s1) in zip(keys, keys[1:]):
        if t <= t1:
            f = 0.0 if t1 == t0 else (t - t0) / (t1 - t0); f = f * f * (3 - 2 * f)      # ease in/out
            return {ax: (1 - f) * s0.get(ax, 0.0) + f * s1.get(ax, 0.0) for ax in set(s0) | set(s1)}
    return dict(keys[-1][1])

def animate(names=('blink', 'look', 'talk', 'smile', 'frown', 'sad', 'angry', 'sneer', 'surprise', 'jaw'), fps=12, speed=1.0, frames_dir=None, size=(1280, 960)):
    """play keyframed motions live in the viewport (moves occurrences only). frames_dir: also save numbered PNGs for a video."""
    import time
    app = adsk.core.Application.get(); vp = app.activeViewport; root = _design().rootComponent
    occ = {root.occurrences.item(i).component.name: root.occurrences.item(i) for i in range(root.occurrences.count)}
    moving = set(RIG.poses({}).keys()) & set(occ)
    if frames_dir: os.makedirs(frames_dir, exist_ok=True)
    set_pose({}); T0 = RIG.poses({})
    last = {nm: tuple(round(T0[nm][r][c], 4) for r in range(3) for c in range(4)) for nm in moving}
    n = 0; t_start = time.time(); slow = 0
    for name in names:
        keys = SEQS[name]; dur = keys[-1][0] / speed; nf = max(2, int(dur * fps) + 1)
        for i in range(nf):
            t0 = time.time()
            T = RIG.poses(_state_at(keys, i / (nf - 1) * keys[-1][0]))
            for nm in moving:                                              # only touch parts that moved (each set costs ~4 ms)
                M = T[nm]; key = tuple(round(M[r][c], 4) for r in range(3) for c in range(4))
                if last.get(nm) != key: occ[nm].transform = _m3(M); last[nm] = key
            vp.refresh(); adsk.doEvents()
            if frames_dir: vp.saveAsImageFile(f'{frames_dir}/f{n:05d}.png', *size)
            n += 1; dt = time.time() - t0
            if dt < 1.0 / fps: time.sleep(1.0 / fps - dt)
            else: slow += 1
    set_pose({})
    return dict(frames=n, seconds=round(time.time() - t_start, 1), late_frames=slow)
