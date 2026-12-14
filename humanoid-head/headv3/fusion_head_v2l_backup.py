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
    core = [p for p in ps if p['name'] in ('Core', 'NeckBlock', 'Forehead', 'GuideRods', 'CheekFrame')]
    servos = [p for p in ps if p['name'].startswith('Servo_')]
    eyes = [p for p in ps if p['name'] in ('Yoke', 'Eye', 'PanArm', 'TieBar', 'TiltCrank', 'TiltRod')]
    lids = [p for p in ps if p['name'].startswith('Lid')]
    face = [p for p in ps if p['name'] == 'Cheek' or p['name'].startswith(('Mouth', 'Brow', 'Nose', 'Smile', 'Lip', 'Chin'))]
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
        if o.component.name.startswith('Servo_') or o.component.name == 'MG996R': continue
        em.execute(em.createSTLExportOptions(o, f'{HERE}/out/head/{o.component.name}.stl'))
    return root.occurrences.count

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
            bb = x.interferenceBody.boundingBox
            out.append((a, b, round(v, 1), [round(c * 10) for c in (bb.minPoint.x, bb.minPoint.y, bb.minPoint.z, bb.maxPoint.x, bb.maxPoint.y, bb.maxPoint.z)]))
    set_pose({})
    return out
