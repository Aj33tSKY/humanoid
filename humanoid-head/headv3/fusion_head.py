"""Head v3 full skeleton in Fusion. Run via fusion_mcp_execute:
    exec(open(.../fusion_head.py).read()); stage(0) .. stage(N); finish(); sweep([...states])
Geometry + kinematics live in rig.py (pure python); the jaw module comes from fusion_jaw.py. Local export only.
"""
import adsk.core, adsk.fusion, math, os, json, importlib.util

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

SWEEP_ROUND = 0.6                                       # mm: corner radius of every swept bar's profile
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
    L = [sk2.sketchCurves.sketchLines.addByTwoPoints(S[i], S[(i + 1) % 4]) for i in range(4)]
    rr = min(SWEEP_ROUND, 0.4 * min(w, th) * 2) / 10                 # round the profile in the sketch: no 3D fillet on spline edges
    for i in range(4):
        a_, b_ = L[i], L[(i + 1) % 4]
        sk2.sketchCurves.sketchArcs.addFillet(a_, a_.endSketchPoint.geometry, b_, b_.startSketchPoint.geometry, rr)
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

# ---------------------------------------------------------------- polish (fillets last, large before small; fits cut after)
POLISH = dict(blend=1.0, brk=0.4, bed=0.4)           # mm: inside-join blend, outside edge break, bed-face chamfer (elephant foot)
NO_POLISH = ('Servo_', 'HW_', 'MG996R', 'GuideRods', 'Cortex')   # Cortex: hidden under the shells, its fillets are the slowest job in the build (user, 2026-12-15)
_ORIENT = {}
def _down(name):
    if not _ORIENT:
        f = os.path.join(HERE, 'out', 'print_orient.json')
        if os.path.exists(f): _ORIENT.update(json.load(open(f)))
    d = (_ORIENT.get(name) or {}).get('down')
    if d is None and name.endswith('_R'):
        d = (_ORIENT.get(name[:-2] + '_L') or {}).get('down')
        if d and d[1] == 'x': d = ('+' if d[0] == '-' else '-') + 'x'
    if not d: return None
    v = [0.0, 0.0, 0.0]; v['xyz'.index(d[1])] = 1.0 if d[0] == '+' else -1.0
    return v

def _is_cut(op): return op['op'] in ('holes', 'cavity', 'cone') or (op['op'] == 'plate' and op['cut'])

def _ekey(e):
    ev = e.evaluator; ok, a, b = ev.getParameterExtents(); ok, p = ev.getPointAtParameter((a + b) / 2)
    return (round(p.x * 100), round(p.y * 100), round(p.z * 100))

def _edge_map(comp, kind):
    m = {}
    for b in _bodies(comp):
        src = b.concaveEdges if kind == 'concave' else (b.convexEdges if kind == 'convex' else b.edges)
        m.update({_ekey(e): e for e in src})
    return m

FEAT_ERR = []
def _same(a, b):
    try: return a == b or (a.isValid and b.isValid and a.entityToken == b.entityToken)
    except Exception: return False
def _try_feat(comp, kind, es, r):
    """direct-mode design: snapshot the body, try the fillet / chamfer, restore the snapshot if it errors"""
    own = []
    for e in es:
        if not any(e.body == b for b in own): own.append(e.body)
    snaps = [TBM.copy(b) for b in own]; nb = comp.bRepBodies.count
    coll = adsk.core.ObjectCollection.create()
    for e in es: coll.add(e)
    v = adsk.core.ValueInput.createByReal(r / 10); f = None
    try:
        if kind == 'chamfer':
            ci = comp.features.chamferFeatures.createInput2(); ci.chamferEdgeSets.addEqualDistanceChamferEdgeSet(coll, v, True)
            f = comp.features.chamferFeatures.add(ci)
        else:
            fi = comp.features.filletFeatures.createInput(); fi.isRollingBallCorner = True
            fi.edgeSetInputs.addConstantRadiusEdgeSet(coll, v, True); f = comp.features.filletFeatures.add(fi)
        ok = f is not None and f.healthState != adsk.fusion.FeatureHealthStates.ErrorFeatureHealthState and comp.bRepBodies.count == nb \
            and all(b.isSolid for b in _bodies(comp))
    except Exception as ex:
        ok = False; FEAT_ERR.append(str(ex)[:80])
    if not ok:
        keep = [TBM.copy(b) for b in _bodies(comp) if not any(_same(b, o) for o in own)] if comp.bRepBodies.count != nb else None
        if keep is None:                                       # body count intact: swap back only the touched bodies
            for b in _bodies(comp):
                if any(_same(b, o) for o in own) or not b.isSolid: b.deleteMe()
        else:
            for b in _bodies(comp): b.deleteMe()
            for k in keep: comp.bRepBodies.add(k)
        for sn in snaps: comp.bRepBodies.add(sn)
    return ok

POLISH_BUDGET = 60.0                                   # s per pass per part
CHUNK = 24
_ANALYTIC_C = None
def _analytic(e):
    """straight or circular edge between flat / cylindrical faces: the edges a fillet always handles"""
    C, S = adsk.core.Curve3DTypes, adsk.core.SurfaceTypes
    if e.geometry.curveType not in (C.Line3DCurveType, C.Circle3DCurveType, C.Arc3DCurveType): return False
    return all(f.geometry.surfaceType in (S.PlaneSurfaceType, S.CylinderSurfaceType) for f in e.faces)

def _elen(e):
    ok, a, b = e.evaluator.getParameterExtents(); ok, L = e.evaluator.getLengthAtParameter(a, b); return L * 10

def _apply(comp, keys, src, r, analytic_only, budget=None):
    """bounded: one feature for all edges; if it fails, one try per chunk of CHUNK; failing chunks stay sharp. No bisecting."""
    import time
    t_end = time.time() + (budget or POLISH_BUDGET)
    m = _edge_map(comp, src)
    keys = sorted(k for k in keys if k in m and _elen(m[k]) >= 1.5 * r and (not analytic_only or _analytic(m[k])))
    if not keys: return [0, 0, 0]
    if _try_feat(comp, 'fillet', [m[k] for k in keys], r): return [len(keys), 0, 0]
    done = bad = skip = 0
    for i in range(0, len(keys), CHUNK):
        ks = keys[i:i + CHUNK]
        if time.time() > t_end: skip += len(ks); continue
        m = _edge_map(comp, src); es = [m[k] for k in ks if k in m]
        if not es: continue
        if _try_feat(comp, 'fillet', es, r): done += len(es); continue
        if len(keys) > 120: bad += len(es); continue             # big internal frame: no per-edge retries (time, stability)
        for k in ks:                                       # failing chunk: each edge once at r, then r/2 (bounded by the budget)
            if time.time() > t_end: skip += 1; continue
            e = _edge_map(comp, src).get(k)
            if e is None: continue
            if _try_feat(comp, 'fillet', [e], r) or _try_feat(comp, 'fillet', [_edge_map(comp, src).get(k) or e], r / 2): done += 1
            else: bad += 1
        adsk.doEvents()
    return [done, bad, skip]

def _bed_edges(comp, d):
    b = comp.bRepBodies.item(0); D = adsk.core.Vector3D.create(*d)
    ext = max(v.geometry.asVector().dotProduct(D) for v in b.vertices) if b.vertices.count else 0
    keys = set()
    for f in b.faces:
        if f.geometry.surfaceType != adsk.core.SurfaceTypes.PlaneSurfaceType: continue
        ok, n = f.evaluator.getNormalAtPoint(f.pointOnFace)
        if n.dotProduct(D) < 0.999 or abs(f.pointOnFace.asVector().dotProduct(D) - ext) > 0.005: continue
        keys |= {_ekey(e) for e in f.edges}
    return keys

def _polish(comp, name, log, safe=False):
    """blend inside joins (any edge, one try; then flat/cylindrical edges only), then break outside edges
    (flat/cylindrical only). Bed-face edges stay sharp. safe=True (part crashed Fusion before): analytic edges only."""
    log['bodies'] = comp.bRepBodies.count
    d = _down(name); k = POLISH
    if comp.bRepBodies.count > 1:                              # disjoint pieces: polish each on its own (smaller, faster, safer)
        import time
        tot = {'blend': [0, 0, 0], 'brk': [0, 0, 0]}
        for i in range(comp.bRepBodies.count):
            b = comp.bRepBodies.item(i)
            ck = [_ekey(e) for e in b.concaveEdges]
            r = _apply(comp, ck, 'concave', k['blend'], analytic_only=False, budget=15.0)
            tot['blend'] = [x + y for x, y in zip(tot['blend'], r)]
            b = comp.bRepBodies.item(i)
            bed = _bed_edges(comp, d) if d else set()
            cv = [_ekey(e) for e in b.convexEdges if _ekey(e) not in bed]
            r = _apply(comp, cv, 'convex', k['brk'], analytic_only=True, budget=15.0)
            tot['brk'] = [x + y for x, y in zip(tot['brk'], r)]
            adsk.doEvents()
        log.update(tot); return
    cc = list(_edge_map(comp, 'concave'))
    if not safe and cc and _try_feat(comp, 'fillet', list(_edge_map(comp, 'concave').values()), k['blend']):
        log['blend'] = [len(cc), 0, 0]
    else:
        log['blend'] = _apply(comp, cc, 'concave', k['blend'], analytic_only=True)
    bed = _bed_edges(comp, d) if d else set()
    log['brk'] = _apply(comp, [q for q in _edge_map(comp, 'convex') if q not in bed], 'convex', k['brk'], analytic_only=True)

def _post_solids(root, name, ops):
    """indices of solids that fill a cut made before them (they must keep being added after that cut). Cached by ops hash."""
    import hashlib
    idx = [i for i, o in enumerate(ops) if not o.get('late')]
    first_cut = next((i for i in idx if _is_cut(ops[i])), None)
    if first_cut is None or not any(not _is_cut(ops[i]) for i in idx if i > first_cut): return set()
    key = name + ':' + hashlib.md5(repr(ops).encode()).hexdigest()
    f = os.path.join(HERE, 'out', 'post_solids.json'); cache = json.load(open(f)) if os.path.exists(f) else {}
    if key in cache: return set(cache[key])
    g = globals(); ext, ct = g['_extrude'], g['_cut_tool']
    g['_extrude'] = lambda comp, profs, dist, d, op, tg=None: ext(comp, profs, dist, d, FO.NewBodyFeatureOperation)
    g['_cut_tool'] = lambda comp, b: None
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); comp = occ.component; owner = []
    try:
        for i in idx:
            n0 = comp.bRepBodies.count; run_op(comp, ops[i]); owner += [i] * (comp.bRepBodies.count - n0)
    finally:
        g['_extrude'], g['_cut_tool'] = ext, ct
    bs = list(zip(_bodies(comp), owner)); post = set()
    for a, ia in bs:
        if not _is_cut(ops[ia]): continue
        for b, ib in bs:
            if ib <= ia or _is_cut(ops[ib]) or ib in post: continue
            x = TBM.copy(a); TBM.booleanOperation(x, TBM.copy(b), adsk.fusion.BooleanTypes.IntersectionBooleanType)
            if x and x.volume * 1000 > 0.05: post.add(ib)
    occ.deleteMe()
    cache[key] = sorted(post); json.dump(cache, open(f, 'w'))
    return post

POLISH_LOG = {}
def build_part(root, name, ops, polish=True, safe=False):
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); comp = occ.component; comp.name = name
    if name.startswith(NO_POLISH):
        for op in ops:
            try: run_op(comp, op)
            except RuntimeError as ex:                           # as below: a cut whose region is already empty (node spot-face over free air) removes nothing
                if 'No target body' not in str(ex) and 'extrudes.empty' not in str(ex): raise
        _join_all(comp)
    else:                                                       # solids -> one body -> fillets -> every cut / pocket / late op in order
        post = _post_solids(root, name, ops)                     # solids built over an earlier cut keep their place after it
        first = [o for i, o in enumerate(ops) if not o.get('late') and not _is_cut(o) and i not in post]
        rest = [o for i, o in enumerate(ops) if o.get('late') or _is_cut(o) or i in post]
        for op in first: run_op(comp, op)
        _join_all(comp)
        POLISH_LOG[name] = log = {}
        if polish: _polish(comp, name, log, safe)                # iterating builds skip fillets; same solids / cut order otherwise
        for op in rest:
            try: run_op(comp, op)
            except RuntimeError as ex:
                if 'No target body' not in str(ex) and 'extrudes.empty' not in str(ex): raise                  # a cut whose region is already empty: nothing to remove
        _join_all(comp)
        log['tiny'] = sum(1 for b in _bodies(comp) for f in b.faces if f.area * 100 < 0.3)     # sliver faces = features meeting badly
        log['faces'] = sum(b.faces.count for b in _bodies(comp))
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
    eyes = [p for p in ps if p['name'] in ('Yoke', 'Eye', 'EyeCap', 'PanArm', 'TieBar', 'TiltCrank', 'TiltRod')]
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
        o = root.occurrences.item(i); n = o.component.name; M = T.get(n[8:] if n.startswith('HW_Pins_') else n)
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
        was = o.isLightBulbOn; o.isLightBulbOn = True                  # hidden occurrences export empty: show while exporting
        em.execute(em.createSTLExportOptions(o, f'{HERE}/out/head/{o.component.name}.stl'))
        o.isLightBulbOn = was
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
            bb = x.interferenceBody.boundingBox                # ball joints are NOT skipped any more: the real ball sits clear inside its socket cavity
            out.append((a, b, round(v, 1), [round(c * 10) for c in (bb.minPoint.x, bb.minPoint.y, bb.minPoint.z, bb.maxPoint.x, bb.maxPoint.y, bb.maxPoint.z)]))
    set_pose({})
    return out


# ---------------------------------------------------------------- motion playback (viewport only, nothing saved)
# keyframes: (time s, partial state); unspecified axes return to rest. Ranges live in RIG.RANGE.
def _talk():
    k, t = [(0.0, {})], 0.0
    for jf, lu, lc in ((22, -8, 8), (8, 10, -6), (30, -12, 12), (12, 6, -4), (26, -6, 10), (6, 12, -8), (18, 0, 4)):
        t += 0.28; k.append((t, dict(jaw=jf * 0.68, lip_up=lu, lip_c=lc, gum=-jf * 0.4, smile=jf * 0.4)))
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
    grin = dict(closed, gum=-24, lip_up=14, lip_c=-10, jaw=10.8, blink=0.4, nose=12)
    return [(0.0, {}),
            (0.35, dict(blink=0.15, brow=5, brow_c=6)),                                  # eyes start to smile
            (0.9, dict(closed, smile=18, gum=-10)),                                      # smile builds
            (1.3, closed), (2.1, closed),                                                # closed-mouth smile, hold
            (2.6, grin),                                                                 # opens into a grin
            (2.8, dict(grin, jaw=7.0, blink=0.45)), (3.0, dict(grin, jaw=12.8)),         # little laugh
            (3.2, dict(grin, jaw=7.4, blink=0.45)), (3.45, grin),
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
                (1.8, dict(brow_c=-35, brow=30, nose=18, lip_up=22, gum=22, blink=0.4, jaw=3.9)), (2.6, {})],
    'sneer':   [(0.0, {}), (0.6, dict(nose=20, lip_up=25, brow_c=-20, smile=20)), (1.6, dict(nose=20, lip_up=25, brow_c=-20, smile=20)), (2.2, {})],
    'brows':   [(0.0, {}), (0.8, dict(brow=35)), (1.4, dict(brow=35)), (2.2, dict(brow=-35)), (2.8, dict(brow=-35)), (3.6, {}),
                (4.4, dict(brow_c=35)), (5.0, dict(brow_c=35)), (5.8, dict(brow_c=-35)), (6.4, dict(brow_c=-35)),
                (7.2, dict(brow=35, brow_c=-35)), (7.8, dict(brow=35, brow_c=-35)), (8.6, dict(brow=-30, brow_c=35)), (9.2, dict(brow=-30, brow_c=35)), (10.0, {})],
    'nose':    [(0.0, {}), (1.0, dict(nose=-20)), (1.6, dict(nose=-20)), (3.0, dict(nose=20)), (3.6, dict(nose=20)),
                (4.6, dict(nose=-20)), (5.6, dict(nose=20)), (6.6, {})],
    'surprise':[(0.0, {}), (0.5, dict(brow=35, brow_c=35, jaw=27.1, lip_up=-15, lip_c=12)), (1.8, dict(brow=35, brow_c=35, jaw=27.1, lip_up=-15, lip_c=12)), (2.6, {})],
    'jaw':     [(0.0, {}), (1.0, dict(jaw=30.6)), (1.8, dict(jaw=30.6)), (3.0, {})],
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
