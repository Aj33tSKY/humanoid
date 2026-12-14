"""Clean, parametric re-designs of Head_v2 parts (functional equivalence, not mesh copies).
Run inside Fusion via MCP:
    exec(open('/Users/ajeet/Desktop/humanoid/humanoid-head/headv2/clean_parts.py').read())
    def run(_c): print(make('ULLLinkA'))
Each part: fresh design -> user parameters -> sketches/features in the part's LOCAL frame (from headv2/probe/<part>.json)
-> placed in assembly position by the occurrence transform -> saved to headv2/fusion_out/clean/<part>.f3d + .stl for checking.
Local frame convention (probe): local axis0 = thinnest, axis2 = longest. Fusion component axes: X=local1, Y=local2, Z=local0."""
import adsk.core, adsk.fusion, json, os, math

BASE = '/Users/ajeet/Desktop/humanoid/humanoid-head/headv2'
OUT = BASE + '/fusion_out/clean'
VI = adsk.core.ValueInput
P3 = adsk.core.Point3D.create

def _frame(part):
    T = json.load(open(f'{BASE}/probe/{part}.json'))['local_to_world']
    col = lambda j: adsk.core.Vector3D.create(T[0][j], T[1][j], T[2][j])
    Z = col(0); Z.normalize()
    X = col(1); d = X.dotProduct(Z); X.x -= d * Z.x; X.y -= d * Z.y; X.z -= d * Z.z; X.normalize()
    Y = Z.crossProduct(X)                      # exact right-handed frame (rounded JSON is not orthonormal)
    m = adsk.core.Matrix3D.create()
    m.setWithCoordinateSystem(P3(T[0][3] / 10, T[1][3] / 10, T[2][3] / 10), X, Y, Z)
    return m

def new_part(part, params):
    app = adsk.core.Application.get()
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    design = adsk.fusion.Design.cast(app.activeProduct)
    design.designType = adsk.fusion.DesignTypes.ParametricDesignType
    for k, (v, unit, note) in params.items():
        design.userParameters.add(k, VI.createByString(f'{v} {unit}' if unit else str(v)), unit, note)
    occ = design.rootComponent.occurrences.addNewComponent(_frame(part))
    occ.component.name = part
    return app, doc, design, occ.component, occ

def finish(doc, design, comp, occ, part):
    os.makedirs(OUT, exist_ok=True)
    em = design.exportManager
    em.execute(em.createFusionArchiveExportOptions(f'{OUT}/{part}.f3d'))
    so = em.createSTLExportOptions(design.rootComponent, f'{OUT}/{part}.stl')   # root = world coordinates
    so.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
    em.execute(so)
    vol = sum(b.volume for b in occ.bRepBodies)
    rep = {'part': part, 'bodies': occ.bRepBodies.count, 'faces': sum(b.faces.count for b in occ.bRepBodies),
           'vol_cm3': round(vol, 4), 'params': {p.name: p.expression for p in design.userParameters}}
    return rep

def ex(comp, prof, dist, op, start=None):
    """Extrude profile(s) by an expression string `dist` (positive = +Z), optional start offset expression."""
    ein = comp.features.extrudeFeatures.createInput(prof, op)
    if start: ein.startExtent = adsk.fusion.OffsetStartDefinition.create(VI.createByString(start))
    ein.setDistanceExtent(False, VI.createByString(dist))
    return comp.features.extrudeFeatures.add(ein)

def plane_at(comp, expr):
    pin = comp.constructionPlanes.createInput()
    pin.setByOffset(comp.xYConstructionPlane, VI.createByString(expr))
    return comp.constructionPlanes.add(pin)

def stadium(sk, half_len, half_w):
    """Slot outline along Y: centres at +/-half_len, radius half_w. Returns the two centre points."""
    L = sk.sketchCurves.sketchLines; A = sk.sketchCurves.sketchArcs
    c1, c2 = P3(0, half_len, 0), P3(0, -half_len, 0)
    l1 = L.addByTwoPoints(P3(half_w, -half_len, 0), P3(half_w, half_len, 0))
    l2 = L.addByTwoPoints(P3(-half_w, half_len, 0), P3(-half_w, -half_len, 0))
    A.addByCenterStartSweep(c1, l1.endSketchPoint, math.pi)
    A.addByCenterStartSweep(c2, l2.endSketchPoint, math.pi)
    return c1, c2

def largest_profile(sk):
    return max(sk.profiles, key=lambda p: p.areaProperties().area)

# ---------------------------------------------------------------- parts
def ULLLinkA():
    part = 'ULLLinkA'
    params = {
        'pitch':      (13.65, 'mm', 'hole centre-to-centre'),
        'width':      (9.0,   'mm', 'link width'),
        'plate_t':    (2.85,  'mm', 'plate thickness'),
        'boss_h':     (2.9,   'mm', 'boss height above plate'),
        'boss_d':     (9.0,   'mm', 'boss disc diameter (around lower hole)'),
        'boss_fillet':(2.5,   'mm', 'concave blend boss->plate'),
        'boss_chamfer':(0.5,  'mm', 'chamfer on boss top edge'),
        'hole_top':   (4.3,   'mm', 'upper pivot hole'),
        'hole_bot':   (3.0,   'mm', 'lower screw hole'),
        'cbore_d':    (4.4,   'mm', 'counterbore in boss'),
    }
    app, doc, design, comp, occ = new_part(part, params)
    NB = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    J = adsk.fusion.FeatureOperations.JoinFeatureOperation
    C = adsk.fusion.FeatureOperations.CutFeatureOperation
    # plate (z from -plate_t to 0)
    sk = comp.sketches.add(comp.xYConstructionPlane); sk.name = 'plate'
    c1, c2 = stadium(sk, 13.65 / 20, 0.45)
    d = sk.sketchDimensions
    arcs = list(sk.sketchCurves.sketchArcs)
    d.addRadialDimension(arcs[0], P3(0.6, 1.3, 0)).parameter.expression = 'width / 2'
    d.addDistanceDimension(arcs[0].centerSketchPoint, arcs[1].centerSketchPoint,
        adsk.fusion.DimensionOrientations.VerticalDimensionOrientation, P3(-0.9, 0, 0)).parameter.expression = 'pitch'
    plate = ex(comp, largest_profile(sk), '-plate_t', NB)
    # boss: round disc around the lower hole, z 0..boss_h
    yb = -(13.65 / 20)
    sk2 = comp.sketches.add(comp.xYConstructionPlane); sk2.name = 'boss'
    bc = sk2.sketchCurves.sketchCircles.addByCenterRadius(P3(0, yb, 0), 0.45)
    sk2.sketchDimensions.addDiameterDimension(bc, P3(0.7, yb, 0)).parameter.expression = 'boss_d'
    ex(comp, largest_profile(sk2), 'boss_h', J)
    body = comp.bRepBodies.item(0)
    def circ_edges(z, rad):
        col = adsk.core.ObjectCollection.create()
        for e in body.edges:
            g = e.geometry
            if hasattr(g, 'center') and hasattr(g, 'radius') and abs(g.center.z - z) < 1e-4 \
               and abs(g.center.y - yb) < 1e-3 and abs(g.radius - rad) < 1e-3:
                col.add(e)
        return col
    # chamfer on the disc's top outer edge
    ce = circ_edges(0.29, 0.45)
    if ce.count:
        ci = comp.features.chamferFeatures.createInput2()
        ci.chamferEdgeSets.addEqualDistanceChamferEdgeSet(ce, VI.createByString('boss_chamfer'), False)
        comp.features.chamferFeatures.add(ci)
    body = comp.bRepBodies.item(0)
    # concave blend where the disc meets the plate top (z = 0)
    fe = circ_edges(0.0, 0.45)
    if fe.count:
        fi = comp.features.filletFeatures.createInput()
        fi.addConstantRadiusEdgeSet(fe, VI.createByString('boss_fillet'), False)
        comp.features.filletFeatures.add(fi)
    # holes as sketch circles cut through (parametric diameters)
    sk3 = comp.sketches.add(comp.xYConstructionPlane); sk3.name = 'holes'
    ct = sk3.sketchCurves.sketchCircles.addByCenterRadius(P3(0, 13.65 / 20, 0), 0.215)
    cb = sk3.sketchCurves.sketchCircles.addByCenterRadius(P3(0, -13.65 / 20, 0), 0.15)
    sk3.sketchDimensions.addDiameterDimension(ct, P3(0.5, 0.9, 0)).parameter.expression = 'hole_top'
    sk3.sketchDimensions.addDiameterDimension(cb, P3(0.5, -0.9, 0)).parameter.expression = 'hole_bot'
    sk3.sketchDimensions.addDistanceDimension(ct.centerSketchPoint, cb.centerSketchPoint,
        adsk.fusion.DimensionOrientations.VerticalDimensionOrientation, P3(-0.8, 0, 0)).parameter.expression = 'pitch'
    for c in (ct, cb):
        prof = [p for p in sk3.profiles if abs(p.areaProperties().area - math.pi * c.radius ** 2) < 1e-4][0]
        ein = comp.features.extrudeFeatures.createInput(prof, C)
        ein.setSymmetricExtent(VI.createByString('20 mm'), True)
        comp.features.extrudeFeatures.add(ein)
    sk4 = comp.sketches.add(comp.xYConstructionPlane); sk4.name = 'counterbore'
    cc = sk4.sketchCurves.sketchCircles.addByCenterRadius(P3(0, -13.65 / 20, 0), 0.22)
    sk4.sketchDimensions.addDiameterDimension(cc, P3(0.5, -1.0, 0)).parameter.expression = 'cbore_d'
    prof = [p for p in sk4.profiles][0]
    ex(comp, prof, 'boss_h + 1 mm', C)
    return finish(doc, design, comp, occ, part)

def _world_part(part, params):
    """Fresh design with a world-aligned component (identity transform)."""
    app = adsk.core.Application.get()
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    design = adsk.fusion.Design.cast(app.activeProduct)
    for k, (v, unit, note) in params.items():
        design.userParameters.add(k, VI.createByString(f'{v} {unit}' if unit else str(v)), unit, note)
    occ = design.rootComponent.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    occ.component.name = part
    return app, doc, design, occ.component, occ

def _yz_plane(comp, x_mm):
    pin = comp.constructionPlanes.createInput()
    pin.setByOffset(comp.yZConstructionPlane, VI.createByReal(x_mm / 10))
    return comp.constructionPlanes.add(pin)

def _poly_on(sk, pts_world_mm):
    """Closed polyline from world points (mm), converted with the sketch's own transform."""
    L = sk.sketchCurves.sketchLines
    sp = [sk.modelToSketchSpace(P3(*(c / 10 for c in p))) for p in pts_world_mm]
    lines = []
    for i in range(len(sp)):
        a = lines[-1].endSketchPoint if lines else sp[0]
        b = lines[0].startSketchPoint if i == len(sp) - 1 else sp[i + 1]
        lines.append(L.addByTwoPoints(a, b))
    return lines

def LowerLeftLip():
    part = 'LowerLeftLip'
    D = json.load(open(f'{BASE}/probe/LowerLeftLip_xsections.json'))
    S, F = D['blade'], D['flange']
    params = {
        'bore_d':     (3.6,   'mm', 'mounting bores (2x, along X)'),
        'flange_x0':  (F['x0'], 'mm', 'flange inner face (world X)'),
        'flange_t':   (F['x1'] - F['x0'], 'mm', 'flange thickness along X'),
        'bore_y':     (-56.55,'mm', 'bore axis Y (world)'),
        'bore_z1':    (-81.69,'mm', 'upper bore Z (world)'),
        'bore_pitch': (12.0,  'mm', 'bore spacing in Z'),
        'nut_af':     (5.7,   'mm', 'M3 nut trap across flats'),
        'nut_depth':  (2.65,  'mm', 'nut trap depth from flange inner face'),
    }
    app, doc, design, comp, occ = _world_part(part, params)
    NB = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    J = adsk.fusion.FeatureOperations.JoinFeatureOperation
    C = adsk.fusion.FeatureOperations.CutFeatureOperation
    # blade: loft through simplified X-sections
    loft = comp.features.loftFeatures; li = loft.createInput(NB)
    for sec in S:
        sk = comp.sketches.add(_yz_plane(comp, sec['x'])); sk.name = f"blade_x{sec['x']:.1f}"
        sk.isComputeDeferred = True
        _poly_on(sk, [(sec['x'], y, z) for y, z in sec['pts']])
        sk.isComputeDeferred = False
        li.loftSections.add(largest_profile(sk))
    li.isSolid = True
    loft.add(li)
    # mounting flange: short loft (its blade-side face curves as it narrows)
    lf = loft.createInput(J)
    for sec in D['flange_sections']:
        sk = comp.sketches.add(_yz_plane(comp, sec['x'])); sk.name = f"flange_x{sec['x']:.1f}"
        sk.isComputeDeferred = True
        _poly_on(sk, [(sec['x'], y, z) for y, z in sec['pts']])
        sk.isComputeDeferred = False
        lf.loftSections.add(largest_profile(sk))
    lf.isSolid = True
    loft.add(lf)
    # bores through the flange along X
    skh = comp.sketches.add(_yz_plane(comp, 0.0)); skh.name = 'bores'
    by, bz1 = -56.55, -81.69
    for bz in (bz1, bz1 - 12.0):
        c = skh.sketchCurves.sketchCircles.addByCenterRadius(skh.modelToSketchSpace(P3(0, by / 10, bz / 10)), 0.18)
        skh.sketchDimensions.addDiameterDimension(c, skh.modelToSketchSpace(P3(0, by / 10 + 0.4, bz / 10))).parameter.expression = 'bore_d'
    prof = adsk.core.ObjectCollection.create()
    for p in skh.profiles: prof.add(p)
    ein = comp.features.extrudeFeatures.createInput(prof, C)
    ein.setDistanceExtent(False, VI.createByString('40 mm'))
    comp.features.extrudeFeatures.add(ein)
    # M3 nut traps on the flange's inner face (flats perpendicular to Z)
    skn = comp.sketches.add(_yz_plane(comp, 27.2)); skn.name = 'nut_traps'
    for bz in (bz1, bz1 - 12.0):
        R = 0.57 / math.sqrt(3)       # circumradius (cm) for 5.7 mm across flats
        pts = [(27.2, by + 10 * R * math.cos(math.radians(60 * k)), bz + 10 * R * math.sin(math.radians(60 * k))) for k in range(6)]
        _poly_on(skn, pts)
    prof = adsk.core.ObjectCollection.create()
    for p in skn.profiles:
        if p.areaProperties().area < 0.5: prof.add(p)
    ein = comp.features.extrudeFeatures.createInput(prof, C)
    ein.setDistanceExtent(False, VI.createByString('nut_depth + 0.15 mm'))
    comp.features.extrudeFeatures.add(ein)
    return finish(doc, design, comp, occ, part)


def loft_chain(comp, profs, op):
    """Smooth loft through all profiles; if Fusion refuses (e.g. ASM_BAD_UV_SKIN_DIR), loft pair by pair and join."""
    loft = comp.features.loftFeatures
    li = loft.createInput(op)
    for p in profs: li.loftSections.add(p)
    li.isSolid = True
    try:
        return loft.add(li)
    except RuntimeError:
        J = adsk.fusion.FeatureOperations.JoinFeatureOperation
        for i in range(len(profs) - 1):
            li = loft.createInput(op if (i == 0) else J)
            li.loftSections.add(profs[i]); li.loftSections.add(profs[i + 1]); li.isSolid = True
            loft.add(li)

def lip(part):
    """Generic 'blade + bolted flange' part from probe/<part>_xsections.json (lip_sections.py)."""
    D = json.load(open(f'{BASE}/probe/{part}_xsections.json'))
    B, N = D['bore'], D['nut']
    by, (bz1, bz2) = B['y'], B['z']
    params = {
        'bore_d':     (B['d'], 'mm', 'mounting bores (2x, along X)'),
        'bore_pitch': (round(abs(bz1 - bz2), 3), 'mm', 'bore spacing'),
        'nut_af':     (N['af'], 'mm', 'M3 nut trap across flats'),
        'nut_depth':  (N['depth'], 'mm', 'nut trap depth from flange inner face'),
    }
    app, doc, design, comp, occ = _world_part(part, params)
    NB = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    J = adsk.fusion.FeatureOperations.JoinFeatureOperation
    C = adsk.fusion.FeatureOperations.CutFeatureOperation
    loft = comp.features.loftFeatures
    for name, secs, op in (('blade', D['blade'], NB), ('flange', D['flange_sections'], J)):
        profs = []
        for sec in secs:
            sk = comp.sketches.add(_yz_plane(comp, sec['x'])); sk.name = f"{name}_x{sec['x']:.1f}"
            sk.isComputeDeferred = True
            _poly_on(sk, [(sec['x'], y, z) for y, z in sec['pts']])
            sk.isComputeDeferred = False
            profs.append(largest_profile(sk))
        loft_chain(comp, profs, op)
    # bores (parametric diameter + pitch)
    skh = comp.sketches.add(_yz_plane(comp, 0.0)); skh.name = 'bores'
    cs = []
    for bz in (bz1, bz2):
        c = skh.sketchCurves.sketchCircles.addByCenterRadius(skh.modelToSketchSpace(P3(0, by / 10, bz / 10)), B['d'] / 20)
        skh.sketchDimensions.addDiameterDimension(c, skh.modelToSketchSpace(P3(0, by / 10 + 0.4, bz / 10))).parameter.expression = 'bore_d'
        cs.append(c)
    prof = adsk.core.ObjectCollection.create()
    for p in skh.profiles: prof.add(p)
    ein = comp.features.extrudeFeatures.createInput(prof, C)
    ein.setDistanceExtent(False, VI.createByString('40 mm'))
    comp.features.extrudeFeatures.add(ein)
    # M3 nut traps on the flange inner face
    x0 = N['x0']
    skn = comp.sketches.add(_yz_plane(comp, x0)); skn.name = 'nut_traps'
    R = N['af'] / math.sqrt(3)
    for bz in (bz1, bz2):
        _poly_on(skn, [(x0, by + R * math.cos(math.radians(60 * k)), bz + R * math.sin(math.radians(60 * k))) for k in range(6)])
    prof = adsk.core.ObjectCollection.create()
    for p in skn.profiles:
        if p.areaProperties().area < 0.5: prof.add(p)
    ein = comp.features.extrudeFeatures.createInput(prof, C)
    ein.setDistanceExtent(False, VI.createByString('nut_depth'))
    comp.features.extrudeFeatures.add(ein)
    return finish(doc, design, comp, occ, part)

def UpperLeftLip(): return lip('UpperLeftLip')
def LowerLeftLip(): return lip('LowerLeftLip')


def _stadium_world_x(sk, c1, c2, r):
    """Slot on a plane normal to world X, drawn as two circles (radius r) + the tangent rectangle between them.
    Select all resulting regions except hole discs to get the slot."""
    import math as _m
    (y1, z1), (y2, z2) = c1, c2
    L = _m.hypot(y2 - y1, z2 - z1); uy, uz = (y2 - y1) / L, (z2 - z1) / L; ny, nz = -uz, uy
    W = lambda y, z: sk.modelToSketchSpace(P3(0, y / 10, z / 10))
    for (y, z) in (c1, c2):
        sk.sketchCurves.sketchCircles.addByCenterRadius(W(y, z), r / 10)
    q = [W(y1 + r * ny, z1 + r * nz), W(y2 + r * ny, z2 + r * nz), W(y2 - r * ny, z2 - r * nz), W(y1 - r * ny, z1 - r * nz)]
    Ls = sk.sketchCurves.sketchLines
    for i in range(4): Ls.addByTwoPoints(q[i], q[(i + 1) % 4])

def ULLLinkB():
    part = 'ULLLinkB'
    D = json.load(open(f'{BASE}/probe/ULLLinkB_profiles.json'))
    (ty, tz, td), (bty, btz, bd) = D['holes_world_yz']
    params = {
        'width':    (9.0,  'mm', 'link width'),
        'end_r':    (D['end_r'], 'mm', 'end radius around the pivots'),
        'hole_top': (td,   'mm', 'upper pivot hole'),
        'hole_bot': (bd,   'mm', 'lower pivot hole'),
    }
    app, doc, design, comp, occ = new_part(part, params)       # probe frame: comp X=l1, Y=l2, Z=l0
    root = design.rootComponent
    NB = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    # 1) S-profile (in the l0-l2 plane) extruded across the width (l1 = comp X)
    sk = comp.sketches.add(comp.yZConstructionPlane); sk.name = 'S_profile'
    sk.isComputeDeferred = True
    pts = [(0.0, l2, l0) for l0, l2 in D['S_l0l2']]
    Ls = sk.sketchCurves.sketchLines; sp = [sk.modelToSketchSpace(P3(*(c / 10 for c in q))) for q in pts]
    lines = []
    for i in range(len(sp)):
        a = lines[-1].endSketchPoint if lines else sp[0]
        b = lines[0].startSketchPoint if i == len(sp) - 1 else sp[i + 1]
        lines.append(Ls.addByTwoPoints(a, b))
    sk.isComputeDeferred = False
    ein = comp.features.extrudeFeatures.createInput(largest_profile(sk), NB)
    ein.setSymmetricExtent(VI.createByString('width'), True)
    comp.features.extrudeFeatures.add(ein)
    # 2) plan view along the pivot axis (world X): slot + holes, in a world-aligned helper component
    occ2 = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); c2 = occ2.component; c2.name = 'ULLLinkB_planX'
    sk2 = c2.sketches.add(c2.yZConstructionPlane); sk2.name = 'plan_along_X'
    _stadium_world_x(sk2, (ty, tz), (bty, btz), D['end_r'])
    for (y, z, d), pn in (((ty, tz, td), 'hole_top'), ((bty, btz, bd), 'hole_bot')):
        c = sk2.sketchCurves.sketchCircles.addByCenterRadius(sk2.modelToSketchSpace(P3(0, y / 10, z / 10)), d / 20)
        sk2.sketchDimensions.addDiameterDimension(c, sk2.modelToSketchSpace(P3(0, y / 10 + 0.4, z / 10))).parameter.expression = pn
    slot = adsk.core.ObjectCollection.create()
    for p in sk2.profiles:
        ap = p.areaProperties(); c = sk2.sketchToModelSpace(ap.centroid)
        def is_hole_piece(y, z, d):
            A = math.pi * (d / 2) ** 2; a = ap.area * 100
            return math.hypot(c.y * 10 - y, c.z * 10 - z) < d / 2 and (abs(a - A) < 0.03 * A or abs(a - A / 2) < 0.03 * A)
        in_hole = any(is_hole_piece(y, z, d) for y, z, d in ((ty, tz, td), (bty, btz, bd)))
        if not in_hole: slot.add(p)
    e2 = c2.features.extrudeFeatures.createInput(slot, NB)
    e2.setSymmetricExtent(VI.createByString('80 mm'), True)
    c2.features.extrudeFeatures.add(e2)
    # 3) keep the overlap
    tools = adsk.core.ObjectCollection.create(); tools.add(occ2.bRepBodies.item(0))
    ci = root.features.combineFeatures.createInput(occ.bRepBodies.item(0), tools)
    ci.operation = adsk.fusion.FeatureOperations.IntersectFeatureOperation
    ci.isKeepToolBodies = False
    root.features.combineFeatures.add(ci)
    return finish(doc, design, comp, occ, part)


def _closed_poly(sk, pts_cm):
    Ls = sk.sketchCurves.sketchLines; lines = []
    for i in range(len(pts_cm)):
        a = lines[-1].endSketchPoint if lines else pts_cm[0]
        b = lines[0].startSketchPoint if i == len(pts_cm) - 1 else pts_cm[i + 1]
        lines.append(Ls.addByTwoPoints(a, b))
    return lines

def two_view(part):
    """part = extrude(side silhouette across width)  INTERSECT  extrude(plan silhouette along world X); stepped holes cut along X."""
    D = json.load(open(f'{BASE}/probe/{part}_twoview.json'))
    diam = sorted({st['d'] for h in D['holes_x'] for st in h['steps']})
    pname = {d: 'd_' + f'{d:.2f}'.replace('.', 'p') for d in diam}
    params = {pname[d]: (d, 'mm', 'hole / counterbore diameter') for d in diam}
    app = adsk.core.Application.get()
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    design = adsk.fusion.Design.cast(app.activeProduct); root = design.rootComponent
    for k, (v, unit, note) in params.items():
        design.userParameters.add(k, VI.createByString(f'{v} {unit}'), unit, note)
    NB = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    C = adsk.fusion.FeatureOperations.CutFeatureOperation
    V3 = adsk.core.Vector3D.create
    ctr = D['centre']
    m = adsk.core.Matrix3D.create()
    Z = V3(*D['e_width']); Z.normalize()
    X = V3(*D['e_side_a']); dd = X.dotProduct(Z); X.x -= dd * Z.x; X.y -= dd * Z.y; X.z -= dd * Z.z; X.normalize()
    Y = Z.crossProduct(X)
    m.setWithCoordinateSystem(P3(*(c / 10 for c in ctr)), X, Y, Z)
    occ = root.occurrences.addNewComponent(m); comp = occ.component; comp.name = part
    # side profile (component XY plane), extruded across the width
    sk = comp.sketches.add(comp.xYConstructionPlane); sk.name = 'side_profile'
    sk.isComputeDeferred = True
    _closed_poly(sk, [P3(a / 10, b / 10, 0) for a, b in D['side']])
    sk.isComputeDeferred = False
    w0, w1 = D['width_range']
    if D.get('side_sections') and D.get('use_side_loft'):
        # loft through real side sections across the width (captures wedges that a single silhouette misses)
        profs = []
        secs = D['side_sections']
        for j, sec in enumerate(secs):
            w = w0 if j == 0 else (w1 if j == len(secs) - 1 else sec['w'])
            pin = comp.constructionPlanes.createInput(); pin.setByOffset(comp.xYConstructionPlane, VI.createByReal(w / 10))
            skw = comp.sketches.add(comp.constructionPlanes.add(pin)); skw.name = f'side_w{w:.1f}'
            skw.isComputeDeferred = True
            _closed_poly(skw, [P3(a / 10, b / 10, 0) for a, b in sec['pts']]); skw.isComputeDeferred = False
            profs.append(largest_profile(skw))
        loft_chain(comp, profs, NB)
    else:
        ein = comp.features.extrudeFeatures.createInput(largest_profile(sk), NB)
        ein.startExtent = adsk.fusion.OffsetStartDefinition.create(VI.createByReal(w0 / 10))
        ein.setDistanceExtent(False, VI.createByReal((w1 - w0) / 10))
        comp.features.extrudeFeatures.add(ein)
    body = occ.bRepBodies.item(0)
    # plan along X (world-aligned helper component)
    occ2 = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); c2 = occ2.component; c2.name = part + '_planX'
    x0, x1 = D['x_range']
    sk2 = c2.sketches.add(_yz_plane(c2, (x0 + x1) / 2)); sk2.name = 'plan_along_X'
    sk2.isComputeDeferred = True
    _closed_poly(sk2, [sk2.modelToSketchSpace(P3((x0 + x1) / 20, y / 10, z / 10)) for y, z in D['plan_yz']])
    sk2.isComputeDeferred = False
    e2 = c2.features.extrudeFeatures.createInput(largest_profile(sk2), NB)
    e2.setSymmetricExtent(VI.createByReal((x1 - x0) / 10 + 1.0), True)
    c2.features.extrudeFeatures.add(e2)
    tools = adsk.core.ObjectCollection.create(); tools.add(occ2.bRepBodies.item(0))
    ci = root.features.combineFeatures.createInput(occ.bRepBodies.item(0), tools)
    ci.operation = adsk.fusion.FeatureOperations.IntersectFeatureOperation; ci.isKeepToolBodies = False
    root.features.combineFeatures.add(ci)
    # optional extra silhouettes (each extruded along its view direction and intersected)
    for k, ev in enumerate(D.get('extra_views', [])):
        Zv = V3(*ev['dir']); Zv.normalize()
        Xv = V3(*ev['a']); dd = Xv.dotProduct(Zv); Xv.x -= dd * Zv.x; Xv.y -= dd * Zv.y; Xv.z -= dd * Zv.z; Xv.normalize()
        mv = adsk.core.Matrix3D.create(); mv.setWithCoordinateSystem(P3(*(c / 10 for c in ctr)), Xv, Zv.crossProduct(Xv), Zv)
        o3 = root.occurrences.addNewComponent(mv); c3 = o3.component; c3.name = f'{part}_view{k}'
        sk3 = c3.sketches.add(c3.xYConstructionPlane); sk3.isComputeDeferred = True
        _closed_poly(sk3, [P3(a / 10, b / 10, 0) for a, b in ev['pts']]); sk3.isComputeDeferred = False
        e3 = c3.features.extrudeFeatures.createInput(largest_profile(sk3), NB)
        e3.setSymmetricExtent(VI.createByReal(20.0), True)
        c3.features.extrudeFeatures.add(e3)
        tl = adsk.core.ObjectCollection.create(); tl.add(o3.bRepBodies.item(0))
        ci = root.features.combineFeatures.createInput(occ.bRepBodies.item(0), tl)
        ci.operation = adsk.fusion.FeatureOperations.IntersectFeatureOperation; ci.isKeepToolBodies = False
        root.features.combineFeatures.add(ci)
    # optional clip: loft through true sections of a twisted region + box beyond it, intersected with the part
    if D.get('clip_loft'):
        CL = D['clip_loft']
        Zc = V3(*CL['z']); Zc.normalize()
        Xc = V3(*CL['x']); dd = Xc.dotProduct(Zc); Xc.x -= dd * Zc.x; Xc.y -= dd * Zc.y; Xc.z -= dd * Zc.z; Xc.normalize()
        mc = adsk.core.Matrix3D.create(); mc.setWithCoordinateSystem(P3(*(c / 10 for c in CL['origin'])), Xc, Zc.crossProduct(Xc), Zc)
        o4 = root.occurrences.addNewComponent(mc); c4 = o4.component; c4.name = f'{part}_clip'
        profs = []
        for sec in CL['sections']:
            pin = c4.constructionPlanes.createInput(); pin.setByOffset(c4.xYConstructionPlane, VI.createByReal(sec['l2'] / 10))
            sk4 = c4.sketches.add(c4.constructionPlanes.add(pin)); sk4.name = f"clip_{sec['l2']:.1f}"
            sk4.isComputeDeferred = True
            _closed_poly(sk4, [P3(a / 10, b / 10, 0) for a, b in sec['pts']]); sk4.isComputeDeferred = False
            profs.append(largest_profile(sk4))
        loft_chain(c4, profs, NB)
        pin = c4.constructionPlanes.createInput(); pin.setByOffset(c4.xYConstructionPlane, VI.createByReal(CL['box_from'] / 10))
        skb = c4.sketches.add(c4.constructionPlanes.add(pin)); skb.name = 'clip_box'
        skb.sketchCurves.sketchLines.addTwoPointRectangle(P3(-6, -6, 0), P3(6, 6, 0))
        eb = c4.features.extrudeFeatures.createInput(largest_profile(skb), NB)
        eb.setDistanceExtent(False, VI.createByReal(12.0)); c4.features.extrudeFeatures.add(eb)
        if CL.get('box_below'):
            pin = c4.constructionPlanes.createInput(); pin.setByOffset(c4.xYConstructionPlane, VI.createByReal(CL['sections'][0]['l2'] / 10))
            skl = c4.sketches.add(c4.constructionPlanes.add(pin)); skl.name = 'clip_box_below'
            skl.sketchCurves.sketchLines.addTwoPointRectangle(P3(-6, -6, 0), P3(6, 6, 0))
            el = c4.features.extrudeFeatures.createInput(largest_profile(skl), NB)
            el.setDistanceExtent(False, VI.createByReal(-12.0)); c4.features.extrudeFeatures.add(el)
        if c4.bRepBodies.count > 1:          # union loft + box first, so the intersect uses one tool
            tj = adsk.core.ObjectCollection.create()
            for k in range(1, c4.bRepBodies.count): tj.add(c4.bRepBodies.item(k))
            cj = c4.features.combineFeatures.createInput(c4.bRepBodies.item(0), tj)
            cj.operation = adsk.fusion.FeatureOperations.JoinFeatureOperation
            c4.features.combineFeatures.add(cj)
        tl = adsk.core.ObjectCollection.create(); tl.add(o4.bRepBodies.item(0))
        ci = root.features.combineFeatures.createInput(occ.bRepBodies.item(0), tl)
        ci.operation = adsk.fusion.FeatureOperations.IntersectFeatureOperation; ci.isKeepToolBodies = False
        root.features.combineFeatures.add(ci)
    # optional slab stack along X (keeps internal hollows); intersected with the hull built above
    if D.get('x_slabs'):
        slab_bodies = []
        for k, sl in enumerate(D['x_slabs']):
            a0, a1 = sl['x0'], sl['x1']
            for j, pc in enumerate(sl['pieces']):
                sks = c2.sketches.add(_yz_plane(c2, a0)); sks.name = f'slab{k}_{j}'
                sks.isComputeDeferred = True
                W = lambda y, z: sks.modelToSketchSpace(P3(a0 / 10, y / 10, z / 10))
                _closed_poly(sks, [W(y, z) for y, z in pc['ext']])
                for hl in pc['holes']: _closed_poly(sks, [W(y, z) for y, z in hl])
                sks.isComputeDeferred = False
                es = c2.features.extrudeFeatures.createInput(largest_profile(sks), NB)
                es.setDistanceExtent(False, VI.createByReal((a1 - a0) / 10))
                f = c2.features.extrudeFeatures.add(es)
                slab_bodies.extend(list(f.bodies))
        tj = adsk.core.ObjectCollection.create()
        for b in slab_bodies[1:]: tj.add(b)
        cj = c2.features.combineFeatures.createInput(slab_bodies[0], tj)
        cj.operation = adsk.fusion.FeatureOperations.JoinFeatureOperation
        c2.features.combineFeatures.add(cj)
        tl = adsk.core.ObjectCollection.create()
        for b in occ2.bRepBodies: tl.add(b)
        ci = root.features.combineFeatures.createInput(max(occ.bRepBodies, key=lambda b: b.volume), tl)
        ci.operation = adsk.fusion.FeatureOperations.IntersectFeatureOperation; ci.isKeepToolBodies = False
        root.features.combineFeatures.add(ci)
    # optional planar cuts: remove everything on the +normal side of each plane
    for k, pc in enumerate(D.get('plane_cuts', [])):
        Zp = V3(*pc['normal']); Zp.normalize()
        Xp = V3(1, 0, 0) if abs(Zp.x) < 0.9 else V3(0, 1, 0)
        dd = Xp.dotProduct(Zp); Xp.x -= dd * Zp.x; Xp.y -= dd * Zp.y; Xp.z -= dd * Zp.z; Xp.normalize()
        mp = adsk.core.Matrix3D.create(); mp.setWithCoordinateSystem(P3(*(c / 10 for c in pc['point'])), Xp, Zp.crossProduct(Xp), Zp)
        o5 = root.occurrences.addNewComponent(mp); c5 = o5.component; c5.name = f'{part}_planecut{k}'
        sk5 = c5.sketches.add(c5.xYConstructionPlane); sk5.name = 'cut_plane'
        if pc.get('rect_world'):                # bounded cut region, given as world corners on the plane
            mi = mp.copy(); mi.invert(); q = []
            for w in pc['rect_world']:
                pt = P3(*(c / 10 for c in w)); pt.transformBy(mi); q.append(P3(pt.x, pt.y, 0))
            _closed_poly(sk5, q)
        else:
            sk5.sketchCurves.sketchLines.addTwoPointRectangle(P3(-6, -6, 0), P3(6, 6, 0))
        e5 = c5.features.extrudeFeatures.createInput(largest_profile(sk5), NB)
        e5.setDistanceExtent(False, VI.createByReal(6.0)); c5.features.extrudeFeatures.add(e5)
        tl = adsk.core.ObjectCollection.create(); tl.add(o5.bRepBodies.item(0))
        ci = root.features.combineFeatures.createInput(max(occ.bRepBodies, key=lambda b: b.volume), tl)
        ci.operation = adsk.fusion.FeatureOperations.CutFeatureOperation; ci.isKeepToolBodies = False
        root.features.combineFeatures.add(ci)
    # stepped holes along X
    for i, h in enumerate(D['holes_x']):
        for st in h['steps']:
            skh = c2.sketches.add(_yz_plane(c2, st['x0'])); skh.name = f"hole{i}_d{st['d']}"
            c = skh.sketchCurves.sketchCircles.addByCenterRadius(skh.modelToSketchSpace(P3(st['x0'] / 10, h['y'] / 10, h['z'] / 10)), st['d'] / 20)
            skh.sketchDimensions.addDiameterDimension(c, skh.modelToSketchSpace(P3(st['x0'] / 10, h['y'] / 10 + 0.3, h['z'] / 10))).parameter.expression = pname[st['d']]
            eh = c2.features.extrudeFeatures.createInput(skh.profiles.item(0), C)
            eh.setDistanceExtent(False, VI.createByReal((st['x1'] - st['x0']) / 10))
            eh.participantBodies = [max(occ.bRepBodies, key=lambda b: b.volume)]
            c2.features.extrudeFeatures.add(eh)
    return finish(doc, design, comp, occ, part)

def JawBase(): return slab_part('JawBase')

def JawLink(): return two_view('JawLink')   # spec built with side_sections; use_side_loft set in the JSON


def draw_segs(sk, segs, W):
    """Draw fitted segments (lines / 3-point arcs) as one closed chain with shared endpoints. W(u, v) -> sketch Point3D.
    Two concentric arcs that close on themselves are drawn as a circle."""
    if len(segs) == 2 and all(g['t'] == 'arc' for g in segs) and abs(segs[0]['r'] - segs[1]['r']) < 0.05:
        c = segs[0]['c']; sk.sketchCurves.sketchCircles.addByCenterRadius(W(*c), segs[0]['r'] / 10); return
    first = prev = None
    for i, g in enumerate(segs):
        last = i == len(segs) - 1
        start = prev if prev is not None else W(*g['p0'])
        end = first if last else W(*g['p1'])
        if g['t'] == 'line':
            e = sk.sketchCurves.sketchLines.addByTwoPoints(start, end)
        else:
            e = sk.sketchCurves.sketchArcs.addByThreePoints(start, W(*g['pm']), end)
        sg = start.geometry if hasattr(start, 'geometry') else start
        sp, ep = e.startSketchPoint, e.endSketchPoint     # arcs are stored CCW, so may be reversed
        s_pt, e_pt = (sp, ep) if sp.geometry.distanceTo(sg) < 1e-6 else (ep, sp)
        if i == 0: first = s_pt
        prev = e_pt

def slab_part(part):
    """Design-intent rebuild from probe/<part>_slabs.json: fitted hull INTERSECT (mirrored + centre slabs), real hole cuts."""
    D = json.load(open(f'{BASE}/probe/{part}_slabs.json')); F = D['frame']; c = D['c']
    app = adsk.core.Application.get()
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    design = adsk.fusion.Design.cast(app.activeProduct); root = design.rootComponent
    NB = adsk.fusion.FeatureOperations.NewBodyFeatureOperation; CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
    V3 = adsk.core.Vector3D.create
    # ---- holes: collect circle spans from slabs (merge contiguous equal circles), round diameters to 0.05
    spans = []
    for sl in D['slabs']:
        for pc in sl['pieces']:
            for (cy, cz, r) in pc['circles']:
                d = round(2 * r / 0.05) * 0.05
                xs_ = [(sl['x0'], sl['x1'])] + ([(2 * c - sl['x1'], 2 * c - sl['x0'])] if sl['mirror'] else [])
                for (a0, a1) in xs_: spans.append([cy, cz, d, a0, a1])
    spans.sort(key=lambda t: (round(t[0], 0), round(t[1], 0), t[2], t[3]))
    holes = []
    for t in spans:
        h = holes[-1] if holes else None
        if h and abs(h[0] - t[0]) < 0.3 and abs(h[1] - t[1]) < 0.3 and abs(h[2] - t[2]) < 0.01 and t[3] <= h[4] + 0.05: h[4] = max(h[4], t[4])
        else: holes.append(list(t))
    holes = [h for h in holes if h[4] - h[3] >= 1.0 and h[2] >= 2.0]     # real holes only (no drill-point cone slices)
    pname = {}
    for d in sorted({h[2] for h in holes}):
        pname[d] = 'd_' + f'{d:.2f}'.replace('.', 'p')
        design.userParameters.add(pname[d], VI.createByString(f'{d:.2f} mm'), 'mm', 'hole diameter')
    design.userParameters.add('sym_x', VI.createByString(f'{c} mm'), 'mm', 'mirror plane x')
    # ---- hull (probe-ish frame: X=e_side_a, Z=e_width)
    Z = V3(*F['e_width']); Z.normalize()
    X = V3(*F['e_side_a']); dd = X.dotProduct(Z); X.x -= dd * Z.x; X.y -= dd * Z.y; X.z -= dd * Z.z; X.normalize()
    m = adsk.core.Matrix3D.create(); m.setWithCoordinateSystem(P3(*(v / 10 for v in F['centre'])), X, Z.crossProduct(X), Z)
    occ = root.occurrences.addNewComponent(m); comp = occ.component; comp.name = part
    sk = comp.sketches.add(comp.xYConstructionPlane); sk.name = 'side_profile'
    draw_segs(sk, D['hull']['side'], lambda u, v: P3(u / 10, v / 10, 0))
    w0, w1 = F['width_range']
    ein = comp.features.extrudeFeatures.createInput(largest_profile(sk), NB)
    ein.startExtent = adsk.fusion.OffsetStartDefinition.create(VI.createByReal(w0 / 10))
    ein.setDistanceExtent(False, VI.createByReal((w1 - w0) / 10)); comp.features.extrudeFeatures.add(ein)
    def intersect_with(o):
        tl = adsk.core.ObjectCollection.create()
        for b in o.bRepBodies: tl.add(b)
        ci = root.features.combineFeatures.createInput(max(occ.bRepBodies, key=lambda b: b.volume), tl)
        ci.operation = adsk.fusion.FeatureOperations.IntersectFeatureOperation; ci.isKeepToolBodies = False
        root.features.combineFeatures.add(ci)
    # plan along X
    occ2 = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); c2 = occ2.component; c2.name = part + '_X'
    x0, x1 = F['x_range']
    skp = c2.sketches.add(_yz_plane(c2, c)); skp.name = 'plan_along_X'
    draw_segs(skp, D['hull']['plan'], lambda y, z: skp.modelToSketchSpace(P3(c / 10, y / 10, z / 10)))
    ep = c2.features.extrudeFeatures.createInput(largest_profile(skp), NB)
    ep.setSymmetricExtent(VI.createByReal((x1 - x0) / 10 + 1.0), True); c2.features.extrudeFeatures.add(ep)
    intersect_with(occ2)
    ctr = F['centre']
    for k, ev in enumerate(D['hull']['views']):
        Zv = V3(*ev['dir']); Zv.normalize()
        Xv = V3(*ev['a']); dd = Xv.dotProduct(Zv); Xv.x -= dd * Zv.x; Xv.y -= dd * Zv.y; Xv.z -= dd * Zv.z; Xv.normalize()
        mv = adsk.core.Matrix3D.create(); mv.setWithCoordinateSystem(P3(*(v / 10 for v in ctr)), Xv, Zv.crossProduct(Xv), Zv)
        o3 = root.occurrences.addNewComponent(mv); c3 = o3.component; c3.name = f'{part}_view{k}'
        sk3 = c3.sketches.add(c3.xYConstructionPlane); sk3.name = 'view'
        draw_segs(sk3, ev['segs'], lambda u, v: P3(u / 10, v / 10, 0))
        e3 = c3.features.extrudeFeatures.createInput(largest_profile(sk3), NB)
        e3.setSymmetricExtent(VI.createByReal(20.0), True); c3.features.extrudeFeatures.add(e3)
        intersect_with(o3)
    # ---- slabs (world-aligned component)
    o4 = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); c4 = o4.component; c4.name = part + '_slabs'
    mir_bodies, all_bodies = [], []
    for k, sl in enumerate(D['slabs']):
        for j, pc in enumerate(sl['pieces']):
            sks = c4.sketches.add(_yz_plane(c4, sl['x0'])); sks.name = f"slab{k}_{j}" + ('_M' if sl['mirror'] else '')
            W = lambda y, z, sks=sks, xx=sl['x0']: sks.modelToSketchSpace(P3(xx / 10, y / 10, z / 10))
            draw_segs(sks, pc['ext'], W)
            for hl in pc['holes']: draw_segs(sks, hl, W)
            es = c4.features.extrudeFeatures.createInput(largest_profile(sks), NB)
            es.setDistanceExtent(False, VI.createByReal((sl['x1'] - sl['x0']) / 10))
            f = c4.features.extrudeFeatures.add(es)
            for b in f.bodies:
                all_bodies.append(b)
                if sl['mirror']: mir_bodies.append(b)
    if mir_bodies:
        pin = c4.constructionPlanes.createInput(); pin.setByOffset(c4.yZConstructionPlane, VI.createByString('sym_x'))
        mp = c4.constructionPlanes.add(pin); mp.name = 'mirror_plane'
        col = adsk.core.ObjectCollection.create()
        for b in mir_bodies: col.add(b)
        mf = c4.features.mirrorFeatures.add(c4.features.mirrorFeatures.createInput(col, mp))
        all_bodies += list(mf.bodies)
    bl = [c4.bRepBodies.item(i) for i in range(c4.bRepBodies.count)]
    tj = adsk.core.ObjectCollection.create()
    for b in bl[1:]: tj.add(b)
    cj = c4.features.combineFeatures.createInput(bl[0], tj)
    cj.operation = adsk.fusion.FeatureOperations.JoinFeatureOperation; c4.features.combineFeatures.add(cj)
    intersect_with(o4)
    # ---- real holes along X
    for i, (cy, cz, d, a0, a1) in enumerate(holes):
        skh = c2.sketches.add(_yz_plane(c2, a0)); skh.name = f'hole{i}_d{d:.2f}'
        cc = skh.sketchCurves.sketchCircles.addByCenterRadius(skh.modelToSketchSpace(P3(a0 / 10, cy / 10, cz / 10)), d / 20)
        skh.sketchDimensions.addDiameterDimension(cc, skh.modelToSketchSpace(P3(a0 / 10, cy / 10 + 0.3, cz / 10))).parameter.expression = pname[d]
        eh = c2.features.extrudeFeatures.createInput(skh.profiles.item(0), CUT)
        eh.setDistanceExtent(False, VI.createByReal((a1 - a0) / 10))
        eh.participantBodies = [max(occ.bRepBodies, key=lambda b: b.volume)]
        c2.features.extrudeFeatures.add(eh)
    return finish(doc, design, comp, occ, part)

def make(name):
    return globals()[name]()
