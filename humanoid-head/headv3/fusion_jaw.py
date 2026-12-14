"""Head v3 jaw module for Fusion (run via fusion_mcp_execute: exec this file, then build() / sweep()).
Frame: x = head's left, y = forward, z = up, mm (Fusion works in cm: /10). Everything is placed from layout.py.
Components: JawMount (ground: skull block underside), MG996R (reference), CrankL/CrankR, LinkL/LinkR, Jaw.
Four-bar per side: servo crank S->A, jaw (coupler), swing link B->R.  M2 pins: 2.1 holes in the ground,
3.15 holes (3 mm brass tube bushings) in every moving part.
"""
import adsk.core, adsk.fusion, math, os, importlib.util

HERE = '/Users/ajeet/Desktop/humanoid/humanoid-head/headv3'
_spec = importlib.util.spec_from_file_location('layout', f'{HERE}/layout.py')
L = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(L)

P3 = lambda x, y, z: adsk.core.Point3D.create(x / 10, y / 10, z / 10)
VI = lambda mm: adsk.core.ValueInput.createByReal(mm / 10)
NB, JOIN, CUT = (adsk.fusion.FeatureOperations.NewBodyFeatureOperation, adsk.fusion.FeatureOperations.JoinFeatureOperation,
                 adsk.fusion.FeatureOperations.CutFeatureOperation)

S, A0, B0, R = L.JAW_SERVO_SHAFT, L.JAW_CRANK_PIN, L.JAW_LINK_JAW_PIN, L.JAW_LINK_SKULL_PIN
BUSH, TAP = L.BUSHING_D, L.HOLE_D
# x layout of the side stack (left side; right side mirrored): horn | crank | jaw arm | link | hanger
X_HORN = (26.0, 28.5); X_CRANK = (28.5, 31.5); X_ARM = (32.0, 36.0); X_LINK = (36.5, 39.5); X_HANGER = (40.0, 44.0)
X_IDLER_PLATE = (23.5, 27.5)          # right side: plate carrying the idler pin on the servo axis
# servo (MG996R lying on its side, shaft along +x, shaft near the rear end of the body)
SERVO_TOP = 26.0                      # shaft tip / horn seat
BODY = dict(x=(SERVO_TOP - 42.9, SERVO_TOP - 6.1), y=(S[0] - 10.2, S[0] + 30.5), z=(S[1] - 9.85, S[1] + 9.85))
EAR_X = (BODY['x'][1] - 12.0, BODY['x'][1] - 9.5)
EAR_HOLES_Y = ((BODY['y'][0] + BODY['y'][1]) / 2 - 24.75, (BODY['y'][0] + BODY['y'][1]) / 2 + 24.75)
EAR_HOLES_Z = (S[1] - 5.0, S[1] + 5.0)
# jaw frame
ARM_R = 6.0
ARM_PTS = [B0, A0, (-20.0, -100.0), (2.0, -112.0), (-55.0, -112.0)]     # hull centres (y, z)
TRAY = dict(y=(-60.0, 5.0), z=(-118.0, -114.0))
LIP_SERVO = (22.8, 12.4)              # MG90S pocket (along y, along x)


# ---------------- geometry helpers ----------------
def plane_x(comp, x):
    ci = comp.constructionPlanes.createInput(); ci.setByOffset(comp.yZConstructionPlane, VI(x))
    p = comp.constructionPlanes.add(ci); p.isLightBulbOn = False; return p

def sketch_x(comp, x, name):
    sk = comp.sketches.add(plane_x(comp, x)); sk.name = name
    sk.W = lambda y, z: sk.modelToSketchSpace(P3(x, y, z))
    return sk

def extrude_x(comp, profs, d_mm, op, bodies=None):
    coll = adsk.core.ObjectCollection.create()
    for p in (profs if isinstance(profs, (list, tuple)) else [profs]): coll.add(p)
    ei = comp.features.extrudeFeatures.createInput(coll, op)
    ei.setDistanceExtent(False, VI(d_mm))
    if bodies: ei.participantBodies = bodies
    return comp.features.extrudeFeatures.add(ei)

def all_profiles(sk):
    return [sk.profiles.item(i) for i in range(sk.profiles.count)]

def outer_profile(sk):
    return max(all_profiles(sk), key=lambda p: p.areaProperties().area)

def rounded_hull(sk, pts, r):
    """outline of the convex hull of equal circles (r) at pts: offset lines + arcs, one closed profile"""
    P = sorted(set(pts))
    def cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in P:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0: hi.pop()
        hi.append(p)
    H = lo[:-1] + hi[:-1]                                  # ccw
    n = len(H); Ls = sk.sketchCurves.sketchLines; As = sk.sketchCurves.sketchArcs
    def nrm(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dy); return (dy / l, -dx / l)   # outward for ccw
    for i in range(n):
        a, b = H[i], H[(i + 1) % n]; m = nrm(a, b)
        Ls.addByTwoPoints(sk.W(a[0] + r * m[0], a[1] + r * m[1]), sk.W(b[0] + r * m[0], b[1] + r * m[1]))
        c = H[(i + 1) % n]; m2 = nrm(c, H[(i + 2) % n])
        bis = (m[0] + m2[0], m[1] + m2[1]); bl = math.hypot(*bis); bis = (bis[0] / bl, bis[1] / bl)
        As.addByThreePoints(sk.W(c[0] + r * m[0], c[1] + r * m[1]), sk.W(c[0] + r * bis[0], c[1] + r * bis[1]),
                            sk.W(c[0] + r * m2[0], c[1] + r * m2[1]))

def stadium(sk, c1, r1, c2, r2):
    """two circles joined by their outer tangents (one closed outline)"""
    dx, dy = c2[0] - c1[0], c2[1] - c1[1]; Ln = math.hypot(dx, dy); u = (dx / Ln, dy / Ln); nn = (-u[1], u[0])
    k = (r1 - r2) / Ln; s = math.sqrt(1 - k * k)
    m1 = (k * u[0] + s * nn[0], k * u[1] + s * nn[1]); m2 = (k * u[0] - s * nn[0], k * u[1] - s * nn[1])
    T = lambda c, r, m: (c[0] + r * m[0], c[1] + r * m[1])
    Ls = sk.sketchCurves.sketchLines; As = sk.sketchCurves.sketchArcs
    Ls.addByTwoPoints(sk.W(*T(c1, r1, m1)), sk.W(*T(c2, r2, m1)))
    Ls.addByTwoPoints(sk.W(*T(c1, r1, m2)), sk.W(*T(c2, r2, m2)))
    As.addByThreePoints(sk.W(*T(c1, r1, m1)), sk.W(c1[0] - r1 * u[0], c1[1] - r1 * u[1]), sk.W(*T(c1, r1, m2)))
    As.addByThreePoints(sk.W(*T(c2, r2, m2)), sk.W(c2[0] + r2 * u[0], c2[1] + r2 * u[1]), sk.W(*T(c2, r2, m1)))

def rect(sk, y0, y1, z0, z1):
    sk.sketchCurves.sketchLines.addTwoPointRectangle(sk.W(y0, z0), sk.W(y1, z1))

def holes_x(comp, body, x_mid, pts_d, name, half=20.0):
    """through holes along x at (y, z, d) - one cut, symmetric 40 mm"""
    sk = sketch_x(comp, x_mid, name)
    for y, z, d in pts_d: sk.sketchCurves.sketchCircles.addByCenterRadius(sk.W(y, z), d / 20)
    coll = adsk.core.ObjectCollection.create()
    for p in all_profiles(sk): coll.add(p)
    ei = comp.features.extrudeFeatures.createInput(coll, CUT)
    ei.setSymmetricExtent(VI(half), False); ei.participantBodies = [body]
    comp.features.extrudeFeatures.add(ei)

def plate(comp, xr, draw, name):
    sk = sketch_x(comp, xr[0], name); draw(sk)
    f = extrude_x(comp, outer_profile(sk), xr[1] - xr[0], NB); b = f.bodies.item(0); b.name = name
    return b

def mx(xr): return (-xr[1], -xr[0])


# ---------------- parts ----------------
def jaw_mount(comp):
    """ground: bridge plate (skull block underside), servo ear tabs, idler plate (right), link hangers"""
    bodies = []
    bodies.append(plate(comp, (-44.0, 44.0), lambda sk: rect(sk, -116.0, -39.5, -48.0, -44.0), 'bridge'))
    bodies.append(plate(comp, (-16.0, 16.0), lambda sk: rect(sk, -40.0, -20.0, -48.0, -44.0), 'bridge_tongue'))   # narrow front: clears the mouth-corner servos
    for i, yh in enumerate(EAR_HOLES_Y):                                  # servo ear tabs (on the ears' top face)
        b = plate(comp, (EAR_X[1], EAR_X[1] + 4.0), lambda sk, yh=yh: rect(sk, yh - 4.0, yh + 4.0, -76.0, -44.0), f'ear_tab_{i + 1}')
        holes_x(comp, b, EAR_X[1] + 2, [(yh, z, TAP) for z in EAR_HOLES_Z], f'ear_tab_{i + 1}_holes'); bodies.append(b)
    b = plate(comp, mx(X_IDLER_PLATE), lambda sk: (rect(sk, S[0] - 8, S[0] + 8, -48.0, S[1]),
                                                   sk.sketchCurves.sketchArcs.addByThreePoints(sk.W(S[0] - 8, S[1]), sk.W(S[0], S[1] - 8), sk.W(S[0] + 8, S[1]))),
              'idler_plate')
    holes_x(comp, b, -25.5, [(S[0], S[1], TAP)], 'idler_pin'); bodies.append(b)
    for side, xr in (('L', X_HANGER), ('R', mx(X_HANGER))):
        b = plate(comp, xr, lambda sk: (rect(sk, R[0] - 6, R[0] + 6, -48.0, R[1]),
                                        sk.sketchCurves.sketchArcs.addByThreePoints(sk.W(R[0] - 6, R[1]), sk.W(R[0], R[1] - 6), sk.W(R[0] + 6, R[1]))),
                  f'hanger_{side}')
        holes_x(comp, b, sum(xr) / 2, [(R[0], R[1], TAP)], f'hanger_{side}_pin'); bodies.append(b)
    # one body
    tgt = bodies[0]; coll = adsk.core.ObjectCollection.create()
    for b in bodies[1:]: coll.add(b)
    ci = comp.features.combineFeatures.createInput(tgt, coll); comp.features.combineFeatures.add(ci)
    tgt.name = 'JawMount'

def servo_ref(comp):
    """MG996R reference: body, ears, shaft boss, round horn (blue)"""
    sk = sketch_x(comp, BODY['x'][0], 'body'); rect(sk, BODY['y'][0], BODY['y'][1], BODY['z'][0], BODY['z'][1])
    extrude_x(comp, outer_profile(sk), BODY['x'][1] - BODY['x'][0], NB)
    sk = sketch_x(comp, EAR_X[0], 'ears'); rect(sk, BODY['y'][0] - 6.65, BODY['y'][1] + 6.65, BODY['z'][0], BODY['z'][1])
    extrude_x(comp, outer_profile(sk), EAR_X[1] - EAR_X[0], JOIN, [comp.bRepBodies.item(0)])
    sk = sketch_x(comp, BODY['x'][1], 'shaft'); sk.sketchCurves.sketchCircles.addByCenterRadius(sk.W(*S), 0.6)
    extrude_x(comp, outer_profile(sk), SERVO_TOP - BODY['x'][1], JOIN, [comp.bRepBodies.item(0)])
    sk = sketch_x(comp, X_HORN[0], 'horn'); sk.sketchCurves.sketchCircles.addByCenterRadius(sk.W(*S), 1.0)
    extrude_x(comp, outer_profile(sk), X_HORN[1] - X_HORN[0], JOIN, [comp.bRepBodies.item(0)])
    comp.bRepBodies.item(0).name = 'MG996R'

def crank(comp, side):
    xr = X_CRANK if side == 'L' else mx(X_CRANK)
    b = plate(comp, xr, lambda sk: stadium(sk, S, 7.0, A0, 4.5), f'Crank{side}')
    hs = [(A0[0], A0[1], BUSH)]
    if side == 'L':      # bolts to the round horn: centre screw + 4 horn holes
        hs += [(S[0], S[1], 2.6)] + [(S[0] + 5.0 * math.cos(math.radians(45 + 90 * k)), S[1] + 5.0 * math.sin(math.radians(45 + 90 * k)), 1.6) for k in range(4)]
    else:
        hs += [(S[0], S[1], BUSH)]
    holes_x(comp, b, sum(xr) / 2, hs, f'Crank{side}_holes')

def link(comp, side):
    xr = X_LINK if side == 'L' else mx(X_LINK)
    b = plate(comp, xr, lambda sk: stadium(sk, R, 4.5, B0, 4.5), f'Link{side}')
    holes_x(comp, b, sum(xr) / 2, [(R[0], R[1], BUSH), (B0[0], B0[1], BUSH)], f'Link{side}_holes')

def jaw(comp):
    arms = [plate(comp, xr, lambda sk: rounded_hull(sk, ARM_PTS, ARM_R), f'arm_{s}') for s, xr in (('L', X_ARM), ('R', mx(X_ARM)))]
    tray = plate(comp, (-X_ARM[1], X_ARM[1]), lambda sk: rect(sk, TRAY['y'][0], TRAY['y'][1], TRAY['z'][0], TRAY['z'][1]), 'tray')
    coll = adsk.core.ObjectCollection.create()
    for b in arms: coll.add(b)
    comp.features.combineFeatures.add(comp.features.combineFeatures.createInput(tray, coll))
    tray.name = 'Jaw'
    # pivot bushings (crank pin A, link pin B) through both arms
    holes_x(comp, comp.bRepBodies.item(0), 0.0, [(A0[0], A0[1], BUSH), (B0[0], B0[1], BUSH)], 'pivots', half=40.0)
    # chin skin anchor: hex boss along x at the front of the tray, M3 hole
    sk = sketch_x(comp, -4.0, 'chin_hex')                # 8 mm wide: clears the lower-lip servo ears
    cy, cz, rr = TRAY['y'][1], (TRAY['z'][0] + TRAY['z'][1]) / 2, 6.0
    pts = [(cy + rr * math.cos(math.radians(30 + 60 * k)), cz + rr * math.sin(math.radians(30 + 60 * k))) for k in range(6)]
    for k in range(6): sk.sketchCurves.sketchLines.addByTwoPoints(sk.W(*pts[k]), sk.W(*pts[(k + 1) % 6]))
    extrude_x(comp, outer_profile(sk), 8.0, JOIN, [comp.bRepBodies.item(0)])
    holes_x(comp, comp.bRepBodies.item(0), 0.0, [(cy, cz, 3.2)], 'chin_hole')


PARTS = [('JawMount', jaw_mount), ('MG996R', servo_ref), ('CrankL', lambda c: crank(c, 'L')), ('CrankR', lambda c: crank(c, 'R')),
         ('LinkL', lambda c: link(c, 'L')), ('LinkR', lambda c: link(c, 'R')), ('Jaw', jaw)]
COLORS = {'MG996R': (40, 40, 200), 'Jaw': (230, 225, 210)}


def build():
    app = adsk.core.Application.get()
    for d in list(app.documents):
        if not d.isSaved: d.close(False)
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType); doc.name = 'HeadV3_Jaw'
    des = adsk.fusion.Design.cast(app.activeProduct); root = des.rootComponent
    out = {}
    for name, fn in PARTS:
        occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); comp = occ.component; comp.name = name
        fn(comp)
        out[name] = round(sum(b.volume for b in comp.bRepBodies), 3)
    for i in range(des.timeline.count):
        it = des.timeline.item(i)
        if it.healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState:
            out.setdefault('UNHEALTHY', []).append(f'{it.name}: {it.errorOrWarningMessage}')
    os.makedirs(f'{HERE}/out', exist_ok=True)
    em = des.exportManager
    em.execute(em.createFusionArchiveExportOptions(f'{HERE}/out/HeadV3_Jaw.f3d'))
    for i in range(root.occurrences.count):
        o = root.occurrences.item(i)
        so = em.createSTLExportOptions(o, f'{HERE}/out/{o.component.name}.stl'); em.execute(so)
    return out


# ---------------- motion sweep ----------------
def _rot(p, a, c):
    cs, sn = math.cos(a), math.sin(a); dy, dz = p[0] - c[0], p[1] - c[1]
    return (c[0] + cs * dy - sn * dz, c[1] + sn * dy + cs * dz)

def pose(th):
    """servo angle th (rad) -> (jaw phi, A, B)"""
    A = _rot(A0, th, S); Lr = math.dist(B0, R)
    f = lambda ph: math.dist((lambda q: (q[0] - A0[0] + A[0], q[1] - A0[1] + A[1]))(_rot(B0, ph, A0)), R) - Lr
    a, b = -1.2, 0.3                                     # bracket the opening branch (jaw rotates negative)
    xs = [a + (b - a) * k / 300 for k in range(301)]
    best = min(xs, key=lambda x: abs(f(x)))
    lo, hi = best - 0.01, best + 0.01
    for _ in range(60):
        m = (lo + hi) / 2
        if f(lo) * f(m) <= 0: hi = m
        else: lo = m
    ph = (lo + hi) / 2
    B = (lambda q: (q[0] - A0[0] + A[0], q[1] - A0[1] + A[1]))(_rot(B0, ph, A0))
    return ph, A, B

def _m(angle, center, t=(0.0, 0.0)):
    m = adsk.core.Matrix3D.create()
    m.setToRotation(angle, adsk.core.Vector3D.create(1, 0, 0), P3(0, center[0], center[1]))
    if t != (0.0, 0.0):
        tr = adsk.core.Matrix3D.create(); tr.translation = adsk.core.Vector3D.create(0, t[0] / 10, t[1] / 10)
        m.transformBy(tr)
    return m

def set_pose(root, deg):
    th = math.radians(deg); ph, A, B = pose(th)
    occ = {root.occurrences.item(i).component.name: root.occurrences.item(i) for i in range(root.occurrences.count)}
    occ['CrankL'].transform = _m(th, S); occ['CrankR'].transform = _m(th, S)
    occ['Jaw'].transform = _m(ph, A0, (A[0] - A0[0], A[1] - A0[1]))
    lk = math.atan2(B[1] - R[1], B[0] - R[0]) - math.atan2(B0[1] - R[1], B0[0] - R[0])
    occ['LinkL'].transform = _m(lk, R); occ['LinkR'].transform = _m(lk, R)
    return ph, A, B

def sweep(degs=(0, 15, 30, 45, 55, 65)):
    app = adsk.core.Application.get(); des = adsk.fusion.Design.cast(app.activeProduct); root = des.rootComponent
    res = []
    for d in degs:
        ph, A, B = set_pose(root, d)
        coll = adsk.core.ObjectCollection.create()
        for i in range(root.occurrences.count): coll.add(root.occurrences.item(i))
        ii = des.createInterferenceInput(coll); ii.areCoincidentFacesIncluded = False
        r = des.analyzeInterference(ii)
        hits = [(x.entityOne.parentComponent.name if hasattr(x.entityOne, 'parentComponent') else '?',
                 x.entityTwo.parentComponent.name if hasattr(x.entityTwo, 'parentComponent') else '?',
                 round(x.interferenceBody.volume * 1000, 2)) for x in r]
        res.append((d, round(math.degrees(ph), 1), hits))
    return res
