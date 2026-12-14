"""Parts designed the way a person would model them: simple dimensioned sketches, extrudes, fillets, holes, mirror.
The original meshes are used only to MEASURE dimensions (see probe/ section plots); nothing here is traced.
Run inside Fusion:  exec(open('.../designed_parts.py', encoding='utf-8').read()); build('JawBase')

Coordinates: each part lives in a component whose local frame is the part's design frame. Units in this file are mm;
helpers convert to Fusion's cm. World y/z are kept for the jaw parts (they are axis-aligned); only x is re-centred
so the symmetry plane is local x = 0."""
import adsk.core, adsk.fusion, math, json, os

BASE = '/Users/ajeet/Desktop/humanoid/humanoid-head/headv2'
OUT = f'{BASE}/fusion_out/designed'
VI = adsk.core.ValueInput
P3 = adsk.core.Point3D.create
NB = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
JOIN = adsk.fusion.FeatureOperations.JoinFeatureOperation
CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
ISECT = adsk.fusion.FeatureOperations.IntersectFeatureOperation

# ---------------------------------------------------------------- small helpers (mm in, cm to Fusion)
class Part:
    def __init__(self, name, x_offset_mm=0.0):
        app = adsk.core.Application.get()
        self.doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        self.design = adsk.fusion.Design.cast(app.activeProduct)
        self.design.designType = adsk.fusion.DesignTypes.ParametricDesignType
        m = adsk.core.Matrix3D.create(); m.translation = adsk.core.Vector3D.create(x_offset_mm / 10, 0, 0)
        self.occ = self.design.rootComponent.occurrences.addNewComponent(m)
        self.comp = self.occ.component; self.comp.name = name; self.name = name
        self.params = {}

    def param(self, name, value_mm, note=''):
        self.design.userParameters.add(name, VI.createByString(f'{value_mm} mm'), 'mm', note)
        self.params[name] = value_mm
        return name

    def v(self, expr): return VI.createByString(expr)

    # planes
    def yz_plane(self, x_mm, name=None):
        if abs(x_mm) < 1e-9: return self.comp.yZConstructionPlane
        pi = self.comp.constructionPlanes.createInput()
        pi.setByOffset(self.comp.yZConstructionPlane, VI.createByReal(x_mm / 10))
        p = self.comp.constructionPlanes.add(pi)
        if name: p.name = name
        return p

    def xy_plane(self, z_mm, name=None):
        pi = self.comp.constructionPlanes.createInput()
        pi.setByOffset(self.comp.xYConstructionPlane, VI.createByReal(z_mm / 10))
        p = self.comp.constructionPlanes.add(pi)
        if name: p.name = name
        return p

    # sketches: a mapper from design (a, b) mm to sketch space
    def sketch_yz(self, x_mm, name):
        sk = self.comp.sketches.add(self.yz_plane(x_mm)); sk.name = name
        sk.W = lambda y, z: sk.modelToSketchSpace(P3(x_mm / 10, y / 10, z / 10))
        return sk

    def sketch_xy(self, z_mm, name):
        sk = self.comp.sketches.add(self.xy_plane(z_mm)); sk.name = name
        sk.W = lambda x, y: sk.modelToSketchSpace(P3(x / 10, y / 10, z_mm / 10))
        return sk

    # extrudes
    def extrude(self, profiles, op, start_mm_from_plane=0.0, dist_mm=None, dist_expr=None, bodies=None, symmetric=False, through_all=False):
        coll = profiles if isinstance(profiles, adsk.core.ObjectCollection) else _coll([profiles])
        ei = self.comp.features.extrudeFeatures.createInput(coll, op)
        d = self.v(dist_expr) if dist_expr else VI.createByReal((dist_mm or 0) / 10)
        if through_all: ei.setAllExtent(adsk.fusion.ExtentDirections.SymmetricExtentDirection)
        elif symmetric: ei.setSymmetricExtent(d, True)
        else:
            if start_mm_from_plane: ei.startExtent = adsk.fusion.OffsetStartDefinition.create(VI.createByReal(start_mm_from_plane / 10))
            ei.setDistanceExtent(False, d)
        if bodies is not None: ei.participantBodies = list(bodies)
        return self.comp.features.extrudeFeatures.add(ei)

    def body(self): return max(self.comp.bRepBodies, key=lambda b: b.volume)

    def edges_along_x(self, body, pts_yz, tol_mm=0.15, x_range=None):
        """Linear edges parallel to X whose (y, z) is near one of pts_yz (mm)."""
        out = adsk.core.ObjectCollection.create()
        for e in body.edges:
            if not isinstance(e.geometry, adsk.core.Line3D): continue
            s, t = e.startVertex.geometry, e.endVertex.geometry
            if abs(s.y - t.y) > 1e-4 or abs(s.z - t.z) > 1e-4 or abs(s.x - t.x) < 0.05: continue
            if x_range and not (x_range[0] / 10 - 1e-3 <= min(s.x, t.x) and max(s.x, t.x) <= x_range[1] / 10 + 1e-3): continue
            for (y, z) in pts_yz:
                if math.hypot(s.y * 10 - y, s.z * 10 - z) < tol_mm: out.add(e); break
        return out

    def fillet(self, edges, r_expr):
        if edges.count == 0: return None
        fi = self.comp.features.filletFeatures.createInput()
        try: fi.edgeSetInputs.addConstantRadiusEdgeSet(edges, self.v(r_expr), True)
        except AttributeError: fi.addConstantRadiusEdgeSet(edges, self.v(r_expr), True)
        return self.comp.features.filletFeatures.add(fi)

    def hole_x(self, y, z, x0, x1, d_param, label, bodies=None):
        """Cylindrical cut along X from x0 to x1 (mm), diameter from a user parameter."""
        sk = self.sketch_yz(x0, label)
        c = sk.sketchCurves.sketchCircles.addByCenterRadius(sk.W(y, z), 0.1)
        sk.sketchDimensions.addDiameterDimension(c, sk.W(y + 3, z)).parameter.expression = d_param
        return self.extrude(sk.profiles.item(0), CUT, dist_mm=x1 - x0, bodies=bodies)

    def drill_x(self, y, z, x_face, direction, steps, end, label):
        """A hole the way a Hole feature makes it: starts on the face at x_face and goes in `direction` (+1/-1)
        through `steps` [(diameter, depth), ...] (counterbore first); end = 'drill' (118 deg point), 'flat' or
        'through' (runs 0.5 mm past the last step). One revolve cut of the half-section about the hole axis."""
        sk = self.sketch_xy(z, label)
        L = sk.sketchCurves.sketchLines
        X = lambda t: x_face + direction * t
        pts = [(X(-0.5), y), (X(-0.5), y + steps[0][0] / 2)]
        t = 0.0
        for i, st in enumerate(steps):                     # (d, depth) or a cone (d_start, d_end, depth)
            d0, d1, depth = (st[0], st[0], st[1]) if len(st) == 2 else st
            if i: pts.append((X(t), y + d0 / 2))
            t += depth
            pts.append((X(t + (0.5 if end == 'through' and i == len(steps) - 1 else 0)), y + d1 / 2))
        if end == 'drill':
            pts.append((X(t + steps[-1][0] / 2 / math.tan(math.radians(59))), y))
        else:
            pts.append((pts[-1][0], y))
        lines = []
        for i in range(len(pts)):
            a = lines[-1].endSketchPoint if lines else sk.W(*pts[0])
            b = lines[0].startSketchPoint if i == len(pts) - 1 else sk.W(*pts[i + 1])
            lines.append(L.addByTwoPoints(a, b))
        axis = lines[-1]                                  # closing segment lies on the hole axis
        ri = self.comp.features.revolveFeatures.createInput(sk.profiles.item(0), axis, CUT)
        ri.setAngleExtent(False, VI.createByString('360 deg'))
        f = self.comp.features.revolveFeatures.add(ri); f.name = label
        return f

    def drill_axis(self, o, n, w, steps, end, label):
        """drill_x for any axis: starts at o (mm) on the face, goes along unit n; w is any unit vector normal to n"""
        sk = self.sketch_plane3(o, n, w, label)
        L = sk.sketchCurves.sketchLines
        pts = [(-0.5, 0.0), (-0.5, steps[0][0] / 2)]
        t = 0.0
        for i, st in enumerate(steps):
            d0, d1, depth = (st[0], st[0], st[1]) if len(st) == 2 else st
            if i: pts.append((t, d0 / 2))
            t += depth
            pts.append((t + (0.5 if end == 'through' and i == len(steps) - 1 else 0), d1 / 2))
        pts.append((t + steps[-1][0] / 2 / math.tan(math.radians(59)), 0.0) if end == 'drill' else (pts[-1][0], 0.0))
        lines = []
        for i in range(len(pts)):
            a = lines[-1].endSketchPoint if lines else sk.W(*pts[0])
            b = lines[0].startSketchPoint if i == len(pts) - 1 else sk.W(*pts[i + 1])
            lines.append(L.addByTwoPoints(a, b))
        ri = self.comp.features.revolveFeatures.createInput(sk.profiles.item(0), lines[-1], CUT)
        ri.setAngleExtent(False, VI.createByString('360 deg'))
        f = self.comp.features.revolveFeatures.add(ri); f.name = label
        return f

    def hex_x(self, y, z, x_face, direction, depth, label, af=5.7, ang=0.0):
        """hexagonal nut trap (across flats af) cut from the face at x_face, depth along direction (+1/-1);
        ang = angle of one corner in the (y, z) plane, degrees"""
        x0 = x_face if direction > 0 else x_face - depth
        sk = self.sketch_yz(x0, label)
        rc = af / math.sqrt(3)
        poly(sk, [(y + rc * math.cos(math.radians(ang + 60 * k)), z + rc * math.sin(math.radians(ang + 60 * k))) for k in range(6)])
        f = self.extrude(sk.profiles.item(0), CUT, dist_mm=depth); f.name = label
        return f

    def sketch_plane3(self, o, u, v, name):
        """sketch on the plane through o (mm) spanned by unit vectors u, v; sk.W(a, b) maps o + a u + b v"""
        pts = self.comp.sketches.add(self.comp.xYConstructionPlane); pts.name = name + '_pts'
        pp = [pts.sketchPoints.add(P3(*((o[i] + a * u[i] + b * v[i]) / 10 for i in range(3)))) for a, b in ((0, 0), (1, 0), (0, 1))]
        pts.isVisible = False
        pi = self.comp.constructionPlanes.createInput(); pi.setByThreePoints(*pp)
        pl = self.comp.constructionPlanes.add(pi); pl.name = name + '_plane'
        sk = self.comp.sketches.add(pl); sk.name = name
        sk.W = lambda a, b: sk.modelToSketchSpace(P3(*((o[i] + a * u[i] + b * v[i]) / 10 for i in range(3))))
        return sk

    def edges_circle_x(self, body, x, yz, r, tol=0.1):
        """circular edges in the plane x (mm) centred on yz with radius r"""
        out = adsk.core.ObjectCollection.create()
        for e in body.edges:
            g = e.geometry
            if isinstance(g, (adsk.core.Circle3D, adsk.core.Arc3D)) and abs(g.center.x * 10 - x) < tol and \
               math.hypot(g.center.y * 10 - yz[0], g.center.z * 10 - yz[1]) < tol and abs(g.radius * 10 - r) < tol:
                out.add(e)
        return out

    def mirror_bodies(self, bodies, plane=None):
        mi = self.comp.features.mirrorFeatures.createInput(_coll(bodies), plane or self.comp.yZConstructionPlane)
        return self.comp.features.mirrorFeatures.add(mi)

    def join_all(self):
        bl = [self.comp.bRepBodies.item(i) for i in range(self.comp.bRepBodies.count)]
        if len(bl) < 2: return
        ci = self.comp.features.combineFeatures.createInput(bl[0], _coll(bl[1:]))
        ci.operation = JOIN
        self.comp.features.combineFeatures.add(ci)

    def finish(self):
        if MIRROR.get('as'):                       # build the mirror twin: mirror every body about x = c, drop the source
            if MIRROR['c'] is not None:              # c None: a rotated copy only (same handedness)
                src = [self.comp.bRepBodies.item(i) for i in range(self.comp.bRepBodies.count)]
                self.mirror_bodies(src, self.yz_plane(MIRROR['c'], 'mirror_plane'))
                for b in src: self.comp.features.removeFeatures.add(b)
            self.name = self.comp.name = MIRROR['as']
            if MIRROR.get('T') is not None:          # the twin sits in a different pose: rigid move (4x4, mm)
                T = [list(r) for r in MIRROR['T']]; m = adsk.core.Matrix3D.create()
                # re-orthonormalise the rotation (rounded input): Gram-Schmidt on the columns
                c0 = [T[i][0] for i in range(3)]; c1 = [T[i][1] for i in range(3)]
                nrm = lambda v: [x / math.sqrt(sum(y * y for y in v)) for x in v]
                c0 = nrm(c0); d = sum(a * b for a, b in zip(c0, c1)); c1 = nrm([b - d * a for a, b in zip(c0, c1)])
                c2 = [c0[1] * c1[2] - c0[2] * c1[1], c0[2] * c1[0] - c0[0] * c1[2], c0[0] * c1[1] - c0[1] * c1[0]]
                for i in range(3): T[i][0], T[i][1], T[i][2] = c0[i], c1[i], c2[i]
                m.setWithArray([T[0][0], T[0][1], T[0][2], T[0][3] / 10, T[1][0], T[1][1], T[1][2], T[1][3] / 10,
                                T[2][0], T[2][1], T[2][2], T[2][3] / 10, 0, 0, 0, 1])
                mi = self.comp.features.moveFeatures.createInput2(_coll([self.comp.bRepBodies.item(i) for i in range(self.comp.bRepBodies.count)]))
                mi.defineAsFreeMove(m); self.comp.features.moveFeatures.add(mi)
        os.makedirs(OUT, exist_ok=True)
        em = self.design.exportManager
        fo = em.createFusionArchiveExportOptions(f'{OUT}/{self.name}.f3d'); em.execute(fo)
        so = em.createSTLExportOptions(self.design.rootComponent, f'{OUT}/{self.name}.stl')
        so.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh; em.execute(so)
        b = self.comp.bRepBodies
        return {'part': self.name, 'bodies': b.count, 'faces': sum(x.faces.count for x in b),
                'features': self.design.timeline.count, 'vol_cm3': round(sum(x.volume for x in b), 4),
                'params': {p.name: p.expression for p in self.design.userParameters}}

def _coll(items):
    c = adsk.core.ObjectCollection.create()
    for i in items: c.add(i)
    return c

def poly(sk, pts):
    """Closed polyline of plain lines through design points (mm); returns the lines."""
    L = sk.sketchCurves.sketchLines; lines = []
    for i in range(len(pts)):
        a = lines[-1].endSketchPoint if lines else sk.W(*pts[0])
        b = lines[0].startSketchPoint if i == len(pts) - 1 else sk.W(*pts[i + 1])
        lines.append(L.addByTwoPoints(a, b))
    return lines

def rect(sk, a0, b0, a1, b1):
    return poly(sk, [(a0, b0), (a1, b0), (a1, b1), (a0, b1)])

def profile_containing(sk, a, b, W=None):
    """The sketch profile whose region contains design point (a, b) (smallest such region)."""
    p = (W or sk.W)(a, b); best = None
    for pr in sk.profiles:
        bb = pr.boundingBox
        if not (bb.minPoint.x - 1e-6 <= p.x <= bb.maxPoint.x + 1e-6 and bb.minPoint.y - 1e-6 <= p.y <= bb.maxPoint.y + 1e-6): continue
        # ray-cast test against the profile's curves (sampled)
        inside = False
        for loop in pr.profileLoops:
            pts = []
            for c in loop.profileCurves:
                ev = c.geometry.evaluator; ok, t0, t1 = ev.getParameterExtents()
                for k in range(16):
                    ok, q = ev.getPointAtParameter(t0 + (t1 - t0) * k / 16); pts.append((q.x, q.y))
            # order is fine for crossing-number test only if the loop is sampled in sequence; use a robust count
            n = len(pts); cross = 0
            for i in range(n):
                (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % n]
                if (y1 > p.y) != (y2 > p.y) and p.x < (x2 - x1) * (p.y - y1) / (y2 - y1 + 1e-15) + x1: cross += 1
            if cross % 2: inside = not inside
        if inside:
            a_ = pr.areaProperties().area
            if best is None or a_ < best[0]: best = (a_, pr)
    return best[1] if best else None

def tangent_point(c, r, p, upper=True):
    """Tangent point on circle (c, r) as seen from external point p; upper=True picks the one with larger z."""
    dx, dy = p[0] - c[0], p[1] - c[1]; d = math.hypot(dx, dy)
    a = math.atan2(dy, dx); b = math.acos(r / d)
    t1 = (c[0] + r * math.cos(a + b), c[1] + r * math.sin(a + b)); t2 = (c[0] + r * math.cos(a - b), c[1] + r * math.sin(a - b))
    return max(t1, t2, key=lambda t: t[1]) if upper else min(t1, t2, key=lambda t: t[1])


# ================================================================ JawBase
def JawBase(stage=3):
    P = Part('JawBase', x_offset_mm=-0.12)          # design is symmetric about local x = 0
    # ---- parameters (dimensions measured from the original, rounded; interfaces kept exact)
    xo   = P.param('cheek_outer_x', 30.0, 'outer face of hinge cheeks')
    xc   = P.param('cheek_inner_x', 20.55, 'cheek / wall boundary (= wall outer face)')
    xw   = P.param('wall_inner_x', 12.5, 'inner face of side walls')
    P.param('hinge_bore_d', 5.35, 'JawLink / Part_33 bolt bores')
    P.param('hinge_cbore_d', 7.4, 'counterbore at outer face')
    P.param('hinge_cbore_depth', 1.0, '')
    P.param('pivot_bore_d', 5.35, 'lip-mechanism pivot (M4 shoulder)')
    P.param('screw_d', 3.2, 'M3 clearance')
    P.param('bowl_axis_d', 5.35, 'bowl axis bore in walls')
    P.param('bowl_clear_d', 8.0, 'clearance tunnel along bowl axis')
    P.param('block_bottom_r', 5.0, 'cheek block bottom corners (concentric with bores)')
    P.param('block_top_r', 2.5, 'cheek block top corners')
    X_O, X_C, X_W = 30.0, 20.55, 12.5
    HB1, HB2 = (-5.81, -98.45), (-16.81, -98.27)          # hinge bore centres (match JawLink)
    PIV = (-43.49, -84.87)                                 # lip pivot bore centre
    BAX = (-60.79, -92.40)                                 # bowl axis

    # ---- 1. hinge cheek block: rectangle, extrude cheek_inner_x -> cheek_outer_x, then fillets
    sk = P.sketch_yz(X_C, 'cheek_block')
    rect(sk, -21.75, -103.4, -0.8, -93.4)
    f = P.extrude(sk.profiles.item(0), NB, dist_expr=f'{xo} - {xc}')
    jaw = f.bodies.item(0); jaw.name = 'JawBase'
    P.fillet(P.edges_along_x(jaw, [(-0.8, -103.4), (-21.75, -103.4)]), 'block_bottom_r')
    P.fillet(P.edges_along_x(jaw, [(-0.8, -93.4), (-21.75, -93.4)]), 'block_top_r')

    # ---- 2. pivot arm: bar + boss around the pivot bore (same x span as the cheek)
    sk = P.sketch_yz(X_C, 'pivot_arm')
    r_boss = 3.5
    Z_TOP = -84.85                                         # one top height for the whole front rim
    CHIN0, CHIN_S = (-63.11, -102.56), -0.651              # one chin line: through CHIN0, dz/dy
    chin_z = lambda y: CHIN0[1] + (y - CHIN0[0]) * CHIN_S
    top_front = (-51.1, Z_TOP)
    t_front = tangent_point(PIV, r_boss, top_front, upper=True)
    rear_top = (-23.4, -85.43)
    # rear end: semicircle r 2.515 on the rear of the bar
    poly(sk, [(-59.1, -90.46), (-24.15, -90.46), (-21.64, -87.95), rear_top, (PIV[0], PIV[1] + r_boss), t_front, top_front, (-59.1, Z_TOP)])
    sk.sketchCurves.sketchCircles.addByCenterRadius(sk.W(*PIV), r_boss / 10)
    profs = _coll([p for p in sk.profiles])
    P.extrude(profs, NB, dist_expr=f'{xo} - {xc}')
    # round the rear of the arm (edges at the two rear corners)
    P.fillet(P.edges_along_x(P.body(), [(-24.15, -90.46), (-21.64, -87.95)], x_range=(X_C, X_O)), '2.5 mm')

    # ---- 3. side wall: one side profile, window cut up from below
    sk = P.sketch_yz(X_W, 'side_wall')
    # front of the wall runs long (to y -78) along the common chin line; the U outline trims it later
    wall = [(-78.0, Z_TOP), top_front,
            t_front, (PIV[0], PIV[1] + r_boss), (-18.77, -86.32), (0.61, -83.23), (0.61, -98.45),
            (-0.81, -103.26), (-26.77, -103.26), (-26.77, -90.50), (-50.08, -90.50), (-50.08, CHIN0[1]),
            CHIN0, (-78.0, chin_z(-78.0))]
    poly(sk, wall)
    sk.sketchCurves.sketchCircles.addByCenterRadius(sk.W(*PIV), r_boss / 10)
    P.extrude(_coll([p for p in sk.profiles]), NB, dist_expr=f'{xc} - {xw}')
    P.join_all()
    P.param('wall_corner_r', 2.0, 'window bottom corners and wall top-rear corner')
    P.fillet(P.edges_along_x(P.body(), [(-50.08, CHIN0[1]), (-26.77, -103.26), (0.61, -83.23)], x_range=(X_W, X_C)), 'wall_corner_r')
    # wall rear: between x = wall_inner_x and 18 the wall ends in a slanted face from the top kink down to the bottom
    P.param('wall_tab_x', 18.0, 'only x >= this keeps the full-length rear tab')
    sk = P.sketch_yz(X_W, 'wall_rear_cut')
    poly(sk, [(-18.77, -86.32), (-24.0, -103.4), (-24.0, -110.0), (5.0, -110.0), (5.0, -75.0), (-18.77, -75.0)])
    P.extrude(sk.profiles.item(0), CUT, dist_expr=f'wall_tab_x - {xw}')

    # ---- 5. mirror the right half
    P.mirror_bodies([P.body()])

    if stage >= 2:
        # ---- 6. front bowl: trough with r6 floor concentric with the bowl axis, across the centre
        sk = P.sketch_yz(0.0, 'bowl')
        rr = 6.01
        a_in = (-66.22, -94.94); a_out = (-58.83, -98.07)
        L = sk.sketchCurves.sketchLines
        pts = [(-54.11, -94.31), (-54.11, CHIN0[1]), CHIN0, (-78.0, chin_z(-78.0)), (-78.0, Z_TOP), (-69.73, Z_TOP), a_in]
        lines = []
        for i in range(len(pts) - 1):
            a = lines[-1].endSketchPoint if lines else sk.W(*pts[0])
            lines.append(L.addByTwoPoints(a, sk.W(*pts[i + 1])))
        mid = (BAX[0] + rr * math.cos(math.radians(-90)), BAX[1] + rr * math.sin(math.radians(-90)))
        arc = sk.sketchCurves.sketchArcs.addByThreePoints(lines[-1].endSketchPoint, sk.W(*mid), sk.W(*a_out))
        e_arc = arc.endSketchPoint if arc.endSketchPoint.geometry.distanceTo(sk.W(*a_out)) < 1e-6 else arc.startSketchPoint
        l7 = L.addByTwoPoints(e_arc, sk.W(-57.17, -97.19))
        L.addByTwoPoints(l7.endSketchPoint, lines[0].startSketchPoint)
        P.extrude(sk.profiles.item(0), NB, dist_mm=2 * X_W, symmetric=True)
        # bowl side bosses (|x| 8.9 .. 12.5): solid around the bowl axis, top at -86.33
        sk = P.sketch_yz(8.9, 'bowl_boss')
        poly(sk, [(-50.1, -93.46), (-50.1, CHIN0[1]), CHIN0, (-78.0, chin_z(-78.0)), (-78.0, Z_TOP), (-69.3, Z_TOP),
                  (-68.8, -86.33), (-60.69, -86.33), (-57.13, -87.64), (-51.96, -92.53)])
        fb = P.extrude(sk.profiles.item(0), NB, dist_mm=X_W - 8.9)     # right side: bearing side of the bowl shaft
        # left side plate (x -12.5 .. -9.05): same trough section (open r6 floor, shaft clearance) but run back to
        # y -50.1 so it carries the front-left wall screw
        sk = P.sketch_yz(-X_W, 'bowl_plate_L')
        L = sk.sketchCurves.sketchLines
        pts = [(-52.5, -93.0), (-50.1, -94.2), (-50.1, CHIN0[1]), CHIN0, (-78.0, chin_z(-78.0)), (-78.0, Z_TOP), (-69.73, Z_TOP), a_in]
        lines = []
        for i in range(len(pts) - 1):
            a = lines[-1].endSketchPoint if lines else sk.W(*pts[0])
            lines.append(L.addByTwoPoints(a, sk.W(*pts[i + 1])))
        arc = sk.sketchCurves.sketchArcs.addByThreePoints(lines[-1].endSketchPoint, sk.W(*mid), sk.W(*a_out))
        e_arc = arc.endSketchPoint if arc.endSketchPoint.geometry.distanceTo(sk.W(*a_out)) < 1e-6 else arc.startSketchPoint
        l7 = L.addByTwoPoints(e_arc, sk.W(-57.17, -97.19))
        L.addByTwoPoints(l7.endSketchPoint, lines[0].startSketchPoint)
        P.extrude(sk.profiles.item(0), NB, dist_mm=X_W - 9.05)
        P.join_all()
        # ---- 7. U outline from above: straight tapered sides, r49 blend arcs, r22.32 front arc, square rear
        P.param('front_r', 22.32, 'front arc of the U (centre 0, -54.58)')
        P.param('blend_r', 49.0, 'blend between tapered side and front arc')
        C, R, Rb = (0.0, -54.58), 22.32, 49.0
        p0 = (X_O, -21.81); u = (25.18 - X_O, -49.09 + 21.81); n_ = math.hypot(*u); u = (u[0] / n_, u[1] / n_)
        nin = (-u[1], u[0]) if (-u[1]) < 0 else (u[1], -u[0])          # inward normal (towards -x)
        def B_of(s_): return (p0[0] + s_ * u[0] + Rb * nin[0], p0[1] + s_ * u[1] + Rb * nin[1])
        def f_(s_): B = B_of(s_); return math.hypot(B[0] - C[0], B[1] - C[1]) - (Rb - R)
        lo_, hi_ = 0.0, 80.0
        for _ in range(80):
            m_ = (lo_ + hi_) / 2
            if f_(lo_) * f_(m_) <= 0: hi_ = m_
            else: lo_ = m_
        s_t = (lo_ + hi_) / 2; B = B_of(s_t)
        T1 = (p0[0] + s_t * u[0], p0[1] + s_t * u[1])                    # line / blend tangency
        dcb = (C[0] - B[0], C[1] - B[1]); ln = math.hypot(*dcb)
        T2 = (B[0] + Rb * dcb[0] / ln, B[1] + Rb * dcb[1] / ln)            # blend / front tangency
        def on_arc_mid(cen, r_, a_, b_):
            m = ((a_[0] + b_[0]) / 2 - cen[0], (a_[1] + b_[1]) / 2 - cen[1]); l = math.hypot(*m)
            return (cen[0] + r_ * m[0] / l, cen[1] + r_ * m[1] / l)
        M = lambda q: (-q[0], q[1])
        sk = P.sketch_xy(-110.0, 'top_outline')
        L = sk.sketchCurves.sketchLines; A = sk.sketchCurves.sketchArcs
        rc = 4.78
        def arc3(a_pt, mid, b_xy):
            arc = A.addByThreePoints(a_pt, sk.W(*mid), sk.W(*b_xy))
            tgt = sk.W(*b_xy)
            return arc.endSketchPoint if arc.endSketchPoint.geometry.distanceTo(tgt) < 1e-6 else arc.startSketchPoint
        # walk: rear-left corner -> rear edge -> rear-right corner -> right side -> blend -> front -> blend -> left side
        # square rear corners: the cheek blocks run full length to the rear (a rounded corner cut into the rear counterbore)
        l_rear = L.addByTwoPoints(sk.W(-X_O, 0.61), sk.W(X_O, 0.61))
        l_r1 = L.addByTwoPoints(l_rear.endSketchPoint, sk.W(*p0))
        l_r2 = L.addByTwoPoints(l_r1.endSketchPoint, sk.W(*T1))
        e = arc3(l_r2.endSketchPoint, on_arc_mid(B, Rb, T1, T2), T2)
        e = arc3(e, (0.0, C[1] - R), M(T2))
        e = arc3(e, on_arc_mid(M(B), Rb, M(T2), M(T1)), M(T1))
        l_l2 = L.addByTwoPoints(e, sk.W(*M(p0)))
        L.addByTwoPoints(l_l2.endSketchPoint, l_rear.startSketchPoint)
        P.extrude(sk.profiles.item(0), ISECT, dist_mm=50.0, bodies=list(P.comp.bRepBodies))
    if stage >= 3:
        # ---- 9. rear cross bar tying the halves together along the bottom
        P.param('bar_y_front', -26.77, ''); P.param('bar_y_rear', -20.3, '')
        sk = P.sketch_yz(-X_W, 'rear_cross_bar')
        # trapezoid: flat top at -98.8, rear face slanted parallel to the wall's rear cut
        poly(sk, [(-26.77, -103.26), (-26.77, -98.8), (-20.35, -98.8), (-21.34, -103.26)])
        P.extrude(sk.profiles.item(0), JOIN, dist_mm=2 * X_W, bodies=[P.body()])
        P.fillet(P.edges_along_x(P.body(), [(-26.77, -103.26)], x_range=(-X_W, X_W)), '1.5 mm')
        # ---- 9b. right post behind the side window: closes the gap from the servo bracket to the wall
        sk = P.sketch_yz(7.36, 'rear_post_R')
        poly(sk, [(-26.77, -103.26), (-26.77, -91.10), (-25.45, -84.70), (-17.95, -86.16), (-21.34, -103.26)])   # slanted strut, rear edge parallel to the wall's rear cut
        P.extrude(sk.profiles.item(0), JOIN, dist_mm=X_W - 7.36, bodies=[P.body()])
        # ---- 10. servo bracket (C shape around the MG90 lying along X), asymmetric, x -0.66 .. 7.36
        P.param('bracket_x0', -0.66, 'servo bracket'); P.param('bracket_w', 8.02, '')
        sk = P.sketch_yz(-0.66, 'servo_bracket')
        C_pts = [(-5.24, -77.41), (-15.86, -75.39), (-20.30, -98.27), (-9.0, -100.5), (-9.0, -106.0),
                 (-26.77, -103.26), (-26.77, -91.10), (-23.44, -74.33), (-21.5, -70.0), (-3.2, -73.2), (-3.2, -77.0)]
        poly(sk, C_pts)
        P.extrude(sk.profiles.item(0), JOIN, dist_expr='bracket_w', bodies=[P.body()])
        b = P.body()
        P.fillet(P.edges_along_x(b, [(-21.5, -70.0)], x_range=(-0.66, 7.36)), '4 mm')
        P.fillet(P.edges_along_x(b, [(-3.2, -73.2), (-3.2, -77.0), (-9.0, -106.0)], x_range=(-0.66, 7.36)), '1.5 mm')
    # ---- 11a. three rectangular pockets in the top of the front rim (6.3 x 3.3 x 1.7), tangential to the U
    P.param('rim_pocket_l', 6.3, ''); P.param('rim_pocket_w', 3.3, ''); P.param('rim_pocket_depth', 1.7, '')
    sk = P.sketch_xy(Z_TOP, 'rim_pockets')
    for (cx, cy, ang) in ((0.0, -73.25, 0.0), (17.69, -59.30, 79.4), (-17.69, -59.30, -79.4)):
        a = math.radians(ang); ux, uy = math.cos(a), math.sin(a); vx, vy = -uy, ux
        hl, hw = 6.3 / 2, 3.3 / 2
        poly(sk, [(cx + sx * hl * ux + sy * hw * vx, cy + sx * hl * uy + sy * hw * vy) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    ei = P.comp.features.extrudeFeatures.createInput(_coll([p for p in sk.profiles]), CUT)
    ei.setDistanceExtent(False, P.v('-rim_pocket_depth'))
    P.comp.features.extrudeFeatures.add(ei)
    # ---- 11. hole table (all holes last, so no later solid can fill them). Values from the original's feature
    # table (features.py), in local coordinates: (name, y, z, face x, direction, [(diameter, depth), ...], end)
    HOLES = [
        # hinge bores: counterbore 7.4 x 1, bore 5.35 x 9, drill point, drilled from the outer cheek faces
        ('hinge_rear_R',  *HB1,  30.00, -1, [(7.4, 1.0), (5.35, 9.0)], 'drill'),
        ('hinge_front_R', *HB2,  30.00, -1, [(7.4, 1.0), (5.35, 9.0)], 'drill'),
        ('hinge_rear_L',  *HB1, -30.00, +1, [(7.4, 1.0), (5.35, 9.0)], 'drill'),
        ('hinge_front_L', *HB2, -30.00, +1, [(7.4, 1.0), (5.35, 9.0)], 'drill'),
        # lip pivot (top of the stick): counterbore 7.4 x 0.98, bore 5.35 x 9, drill point
        ('pivot_R', *PIV,  26.86, -1, [(7.4, 0.98), (5.35, 9.0)], 'drill'),
        ('pivot_L', *PIV, -26.86, +1, [(7.4, 0.98), (5.35, 9.0)], 'drill'),
        # wall screws M2 (3.2 clearance)
        ('screw_rear_R',  -24.44, -97.14,  X_C, -1, [(3.2, 8.05)], 'flat'),
        ('screw_rear_L',  -24.44, -97.14, -X_C, +1, [(3.2, 12.21)], 'through'),
        ('screw_front_R', -52.44, -96.67,  X_C, -1, [(3.2, 14.0)], 'through'),
        ('screw_front_L', -52.44, -96.67, -X_C, +1, [(3.2, 14.0)], 'through'),
        # bowl shaft: 8 clearance through the left side, 7.4 x 1 step + 5.35 x 10 flat-bottom bearing bore on the right
        ('bowl_clear_L', *BAX, -23.10, +1, [(8.0, 10.9)], 'through'),
        ('bowl_bore_R',  *BAX,   9.00, +1, [(7.4, 1.0), (5.35, 10.0)], 'flat'),
        # centre servo bracket screws
        ('servo_top',    -9.13,  -74.30, -0.65, +1, [(3.2, 7.85)], 'through'),
        ('servo_bottom', -14.46, -101.79, -0.65, +1, [(3.2, 8.00)], 'through'),
    ]
    for h in HOLES:
        P.drill_x(h[1], h[2], h[3], h[4], h[5], h[6], h[0])
    return P.finish()


def JawLink():
    """Right jaw link: a 6 mm bent strap from the jaw-servo horn (top) down to the hinge plate that bolts to
    JawBase's cheek, plus a foot resting on the cheek. The strap lies in a plane tilted 10.4 deg about X so it
    follows the servo; the hinge plate and foot are square to the axes. Global coordinates."""
    P = Part('JawLink', x_offset_mm=0.0)
    HUB = (-2.36, -40.66)                                  # jaw servo axis (along X)
    HB1, HB2 = (-5.81, -98.45), (-16.81, -98.27)           # hinge bores shared with JawBase
    P.param('strap_t', 6.0, 'strap thickness'); P.param('strap_half_w', 10.5, 'half width = top round radius')
    a = math.radians(10.4)
    UP = (0.0, math.sin(a), math.cos(a)); W = (0.0, -math.cos(a), math.sin(a))
    def tilt(x, u):                                        # (x, u) in the strap plane -> model mm
        return (x, HUB[0] + u * UP[1], HUB[1] + u * UP[2])

    # ---- 1. foot + hinge plate share one top line, so their top faces run flush from x 20.55 to 36.12
    TOP_R, TOP_F = (0.3, -83.8), (-21.3, -86.9)
    sk = P.sketch_yz(20.55, 'foot')
    poly(sk, [TOP_R, (-1.2, -93.4), (-21.5, -93.2), TOP_F])
    P.extrude(sk.profiles.item(0), NB, dist_mm=30.12 - 20.55)
    # ---- 2. hinge plate: JawBase cheek footprint (r5 corners concentric with the bores) up to the same top line
    sk = P.sketch_yz(30.12, 'hinge_plate')
    poly(sk, [(-21.81, -103.45), (-0.81, -103.45), (-0.81, -92.0), TOP_R, TOP_F, (-21.81, -91.0)])
    P.extrude(sk.profiles.item(0), NB, dist_mm=6.0)
    P.join_all()
    b = P.body()
    P.fillet(P.edges_along_x(b, [(-0.81, -103.45), (-21.81, -103.45)], x_range=(30.12, 36.12)), '5 mm')
    P.fillet(P.edges_along_x(P.body(), [TOP_R, TOP_F], x_range=(20.55, 36.12)), '1.5 mm')
    P.fillet(P.edges_along_x(P.body(), [(-1.2, -93.4), (-21.5, -93.2)], x_range=(20.55, 30.12)), '1.5 mm')
    # ---- 3. strap: side profile in the tilted plane through the hub, extruded +-10.5 across
    pts = P.comp.sketches.add(P.comp.xYConstructionPlane); pts.name = 'strap_plane_pts'
    sp = [pts.sketchPoints.add(P3(*(c / 10 for c in tilt(x, u)))) for (x, u) in ((50, 0), (56, 0), (50, 10))]
    pts.isVisible = False
    pi = P.comp.constructionPlanes.createInput(); pi.setByThreePoints(*sp)
    plane = P.comp.constructionPlanes.add(pi); plane.name = 'strap_plane'
    sk = P.comp.sketches.add(plane); sk.name = 'strap_profile'
    Wm = lambda x, u: sk.modelToSketchSpace(P3(*(c / 10 for c in tilt(x, u))))
    # outer edge: x 56, strut line, x 36.12; inner edge: x 50, strut line, x 30.12 (strut lines parallel, 6 mm apart)
    prof = [(56.0, 10.5), (56.0, -28.27), (36.12, -51.0), (36.12, -58.0), (30.12, -58.0), (30.12, -48.2), (50.0, -25.44), (50.0, 10.5)]
    L = sk.sketchCurves.sketchLines; lines = []
    for i in range(len(prof)):
        a_ = lines[-1].endSketchPoint if lines else Wm(*prof[0])
        b_ = lines[0].startSketchPoint if i == len(prof) - 1 else Wm(*prof[i + 1])
        lines.append(L.addByTwoPoints(a_, b_))
    # bend radii (sketch fillets): outer 11 / inner 5 at the top bend, outer 6 / inner 3 at the bottom bend
    for (i, r) in ((1, 11.0), (2, 6.0), (5, 3.0), (6, 5.0)):
        l1, l2 = lines[i - 1], lines[i]
        sk.sketchCurves.sketchArcs.addFillet(l1, l1.endSketchPoint.geometry, l2, l2.startSketchPoint.geometry, r / 10)
    ei = P.comp.features.extrudeFeatures.createInput(sk.profiles.item(0), NB)
    ei.setSymmetricExtent(VI.createByString('strap_half_w'), False)
    P.comp.features.extrudeFeatures.add(ei)
    # full round on top, centred on the hub
    strap = max([P.comp.bRepBodies.item(i) for i in range(P.comp.bRepBodies.count)], key=lambda b_: b_.boundingBox.maxPoint.x)
    tops = []
    for sgn in (1, -1):
        p3 = tilt(53, 10.5); tops.append((p3[1] + sgn * 10.5 * W[1], p3[2] + sgn * 10.5 * W[2]))
    P.fillet(P.edges_along_x(strap, tops, tol_mm=0.3, x_range=(50, 56)), '10.45 mm')
    P.join_all()
    # ---- 4. holes (from the original's feature table / connection list)
    HOLES = [
        ('hub',      *HUB,           56.0,  -1, [(9.0, 6.0)], 'through'),              # servo horn hub
        ('horn_1',   4.76, -42.04,   56.0,  -1, [(4.2, 3.0), (2.6, 3.0)], 'through'),  # 4 x M2 into the horn
        ('horn_2',  -3.73, -47.78,   56.0,  -1, [(4.2, 3.0), (2.6, 3.0)], 'through'),
        ('horn_3',  -9.47, -39.28,   56.0,  -1, [(4.2, 3.0), (2.6, 3.0)], 'through'),
        ('horn_4',  -0.98, -33.54,   56.0,  -1, [(4.2, 3.0), (2.6, 3.0)], 'through'),
        ('hinge_rear',  *HB1,        36.12, -1, [(8.5, 3.0), (4.6, 3.0)], 'through'),  # M4 x 8, head in the counterbore
        ('hinge_front', *HB2,        36.12, -1, [(8.5, 3.0), (4.6, 3.0)], 'through'),
    ]
    for h in HOLES:
        P.drill_x(h[1], h[2], h[3], h[4], h[5], h[6], h[0])
    return P.finish()


def ULLLinkB():
    """Upper-lip crank: a 2.85 mm strap bent like a Z - plate A (x 26.77..29.62) round the M4 shoulder pivot,
    a diagonal web, plate B (x 33.95..36.85) round the M3 shoulder pivot. Full rounds (r4.5) on both ends."""
    P = Part('ULLLinkB')
    H1, H2 = (-52.74, -46.45), (-66.01, -49.74)
    L = math.hypot(H2[0] - H1[0], H2[1] - H1[1]); s_ = ((H2[0] - H1[0]) / L, (H2[1] - H1[1]) / L)
    sd = (0.0, s_[0], s_[1]); xd = (1.0, 0.0, 0.0); nd = (0.0, -s_[1], s_[0])
    sk = P.sketch_plane3((0.0, H1[0], H1[1]), sd, xd, 'strap_profile')      # (s along the link, x)
    k = 1.883                                                             # web slope dx/ds
    e1 = lambda x: 5.21 + (x - 30.84) / k; e2 = lambda x: 8.51 + (x - 30.84) / k
    poly(sk, [(-4.5, 26.77), (e2(26.77), 26.77), (e2(33.95), 33.95), (L + 4.5, 33.95), (L + 4.5, 36.85),
              (e1(36.85), 36.85), (e1(29.62), 29.62), (-4.5, 29.62)])
    ei = P.comp.features.extrudeFeatures.createInput(sk.profiles.item(0), NB)
    ei.setSymmetricExtent(VI.createByString('4.5 mm'), False)
    P.comp.features.extrudeFeatures.add(ei)
    ends = []
    for (c, s0) in ((H1, -4.5), (H2, 4.5)):
        for sg in (1, -1):
            ends.append((c[0] + s0 * s_[0] + sg * 4.5 * nd[1], c[1] + s0 * s_[1] + sg * 4.5 * nd[2]))
    P.fillet(P.edges_along_x(P.body(), ends, tol_mm=0.2), '4.45 mm')
    P.drill_x(*H1, 26.77, +1, [(5.3, 2.85)], 'through', 'pivot_M4_shoulder')
    P.drill_x(*H2, 33.95, +1, [(4.3, 2.9)], 'through', 'pivot_M3_shoulder')
    return P.finish()


def ULLLinkA():
    """Upper-lip servo arm: stadium plate (r4.5 ends, 2.95 thick) from the servo horn axis to the M3 shoulder
    pivot, with a round hub boss on the servo side and a r1.5 fillet at the root."""
    P = Part('ULLLinkA')
    H1, H2 = (-52.74, -34.50), (-66.00, -37.74)
    sk = P.sketch_yz(33.9, 'arm')
    c1 = sk.sketchCurves.sketchCircles.addByCenterRadius(sk.W(*H1), 0.45)
    c2 = sk.sketchCurves.sketchCircles.addByCenterRadius(sk.W(*H2), 0.45)
    L = math.hypot(H2[0] - H1[0], H2[1] - H1[1]); n = (-(H2[1] - H1[1]) / L * 4.5, (H2[0] - H1[0]) / L * 4.5)
    for sg in (1, -1):
        sk.sketchCurves.sketchLines.addByTwoPoints(sk.W(H1[0] + sg * n[0], H1[1] + sg * n[1]), sk.W(H2[0] + sg * n[0], H2[1] + sg * n[1]))
    P.extrude(_coll([p for p in sk.profiles]), NB, dist_mm=36.85 - 33.9)
    P.join_all()
    sk = P.sketch_yz(31.1, 'hub_boss')
    sk.sketchCurves.sketchCircles.addByCenterRadius(sk.W(*H1), 0.45)
    P.extrude(sk.profiles.item(0), JOIN, dist_mm=33.9 - 31.1, bodies=[P.body()])
    P.fillet(P.edges_circle_x(P.body(), 33.9, H1, 4.5, tol=0.3), '1.5 mm')
    P.drill_x(*H1, 36.85, -1, [(3.0, 2.95), (4.4, 2.3), (4.4, 5.4, 0.5)], 'through', 'horn_screw_M2_5')   # 0.5 x 45 deg entry chamfer
    P.drill_x(*H2, 36.85, -1, [(4.3, 2.95)], 'through', 'pivot_M3_shoulder')
    return P.finish()


def UpperLeftLip():
    """Upper lip (right side in assembly coords): a 3.84 mm blade in a tilted plane, carried by a flange plate
    (x 29.3..33.35) that pivots on two M3 shoulder screws; a slot between the pivot lugs."""
    P = Part('UpperLeftLip')
    PV1, PV2 = (-66.00, -37.74), (-66.01, -49.74)
    # ---- 1. flange: YZ outline - round lugs (r4.5) on the pivots, slot (3 wide, r1.5 end) between, slanted front
    sk = P.sketch_yz(29.3, 'flange')
    L = sk.sketchCurves.sketchLines; A = sk.sketchCurves.sketchArcs
    def arc(a, m, b): return A.addByThreePoints(sk.W(*a), sk.W(*m), sk.W(*b))
    zr = 4.5
    a1 = arc((PV2[0], PV2[1] - zr), (PV2[0] + zr, PV2[1]), (PV2[0], PV2[1] + zr))
    l1 = L.addByTwoPoints(a1.endSketchPoint if a1.endSketchPoint.geometry.distanceTo(sk.W(PV2[0], PV2[1] + zr)) < 1e-6 else a1.startSketchPoint, sk.W(-74.5, PV2[1] + zr))
    a2 = arc((-74.5, PV2[1] + zr), (-76.0, -43.74), (-74.5, PV1[1] - zr))
    pA = a2.endSketchPoint if a2.endSketchPoint.geometry.distanceTo(sk.W(-74.5, PV1[1] - zr)) < 1e-6 else a2.startSketchPoint
    pB = a2.startSketchPoint if pA == a2.endSketchPoint else a2.endSketchPoint
    if pB.geometry.distanceTo(l1.endSketchPoint.geometry) < 1e-6: pass
    l2 = L.addByTwoPoints(pA, sk.W(PV1[0], PV1[1] - zr))
    a3 = arc((PV1[0], PV1[1] - zr), (PV1[0] + zr, PV1[1]), (PV1[0], PV1[1] + zr))
    poly_open = [(PV1[0], PV1[1] + zr), (-76.4, -33.24), (-80.4, -54.24), (PV2[0], PV2[1] - zr)]
    for i in range(len(poly_open) - 1):
        L.addByTwoPoints(sk.W(*poly_open[i]), sk.W(*poly_open[i + 1]))
    prof = max([p_ for p_ in sk.profiles], key=lambda p_: p_.areaProperties().area)
    P.extrude(prof, NB, dist_mm=33.35 - 29.3)
    # ---- 2. blade: outline in its own plane (normal n), 3.84 thick
    n = (0.3955, -0.9018, 0.1744); e1 = (-0.070, 0.160, 0.985); e2 = (-0.916, -0.402, 0.0)
    c = (18.3 - 0.06 * n[0], -83.7 - 0.06 * n[1], -51.73 - 0.06 * n[2])
    sk = P.sketch_plane3(c, e2, e1, 'blade')
    poly(sk, [(-21.0, -0.3), (2.1, -13.8), (10.7, -14.0), (13.4, -11.3), (13.0, -8.9), (-5.6, 18.2), (-12.0, 18.8), (-21.0, 18.8)])   # top flush with the flange top (z -33.24)
    ei = P.comp.features.extrudeFeatures.createInput(sk.profiles.item(0), NB)
    ei.setSymmetricExtent(VI.createByString('1.92 mm'), False)
    P.comp.features.extrudeFeatures.add(ei)
    P.join_all()
    # trim anything past the flange's outer face x 33.35
    sk = P.sketch_yz(33.35, 'trim')
    rect(sk, -100, -70, -55, -25)
    P.extrude(sk.profiles.item(0), CUT, dist_mm=10)
    # ---- 3. pivots: 7.4 recess 2.65 deep from the inner face, 3.6 through
    for i, pv in enumerate((PV1, PV2)):                   # M3 shoulder screw into a captive M3 nut
        P.hex_x(*pv, 29.3, +1, 2.65, f'nut_trap_{i + 1}', ang=0.0)
        P.drill_x(*pv, 29.3, +1, [(3.6, 4.05)], 'through', f'pivot_{i + 1}')
    return P.finish()


def _lip_flange(P, x_in, x_out, PT, PB, slot_y, front_top, front_bot, r=4.5):
    """pivot flange of a lip: round lugs (r) on the top and bottom pivots, a 3 mm slot with r1.5 end between
    them reaching slot_y, straight top/bottom at the lug tangents, a straight slanted front edge"""
    sk = P.sketch_yz(x_in, 'flange')
    L = sk.sketchCurves.sketchLines; A = sk.sketchCurves.sketchArcs
    zm = (PT[1] + PB[1]) / 2
    A.addByThreePoints(sk.W(PB[0], PB[1] - r), sk.W(PB[0] + r, PB[1]), sk.W(PB[0], PB[1] + r))
    L.addByTwoPoints(sk.W(PB[0], PB[1] + r), sk.W(slot_y + 1.5, zm - 1.5))
    A.addByThreePoints(sk.W(slot_y + 1.5, zm - 1.5), sk.W(slot_y, zm), sk.W(slot_y + 1.5, zm + 1.5))
    L.addByTwoPoints(sk.W(slot_y + 1.5, zm + 1.5), sk.W(PT[0], PT[1] - r))
    A.addByThreePoints(sk.W(PT[0], PT[1] - r), sk.W(PT[0] + r, PT[1]), sk.W(PT[0], PT[1] + r))
    for a, b in (((PT[0], PT[1] + r), front_top), (front_top, front_bot), (front_bot, (PB[0], PB[1] - r))):
        L.addByTwoPoints(sk.W(*a), sk.W(*b))
    prof = max([p_ for p_ in sk.profiles], key=lambda p_: p_.areaProperties().area)
    return P.extrude(prof, NB, dist_mm=x_out - x_in)


def LowerLeftLip():
    """Lower lip (right side): same family as the upper lip - pivot flange x 27.3..31.35 on two M3 shoulder
    screws, a 3.84 mm blade in a tilted plane."""
    P = Part('LowerLeftLip')
    PT, PB = (-56.56, -81.69), (-56.54, -93.69)
    # slot end y -66.8 (r1.5), front edge from the top at y -79.0 to the bottom at y -64.0
    zt, zb = PT[1] + 4.5, PB[1] - 4.5
    _lip_flange(P, 27.3, 31.35, PT, PB, -67.4, (-79.0, zt), (-64.0, zb))
    n = (0.4354, -0.7326, -0.5233); e1 = (0.267, -0.45, 0.852); e2 = (-0.86, -0.511, 0.0)
    c = tuple(v - 0.1 * nn for v, nn in zip((18.88, -77.52, -85.39), n))      # blade mid-plane
    sk = P.sketch_plane3(c, e2, e1, 'blade')
    poly(sk, [(-17.7, -16.2), (-7.5, -14.7), (10.4, 2.3), (11.2, 3.8), (11.4, 6.6), (10.4, 9.4), (8.5, 10.4),
              (-3.9, 11.1), (-11.0, 7.7), (-15.9, -7.3)])
    ei = P.comp.features.extrudeFeatures.createInput(sk.profiles.item(0), NB)
    ei.setSymmetricExtent(VI.createByString('1.92 mm'), False)
    P.comp.features.extrudeFeatures.add(ei)
    P.join_all()
    sk = P.sketch_yz(31.35, 'trim'); rect(sk, -100, -110, -40, -60)
    try: P.extrude(sk.profiles.item(0), CUT, dist_mm=10)      # nothing to trim if the blade stays inside
    except RuntimeError: sk.deleteMe()
    for i, pv in enumerate((PT, PB)):                     # M3 shoulder screw into a captive M3 nut
        P.hex_x(*pv, 27.3, +1, 2.65, f'nut_trap_{i + 1}', ang=0.0)
        P.drill_x(*pv, 27.3, +1, [(3.6, 4.05)], 'through', f'pivot_{i + 1}')
    return P.finish()


def _arm(name, hub, piv, plate, boss, hub_face, hub_dir, hub_steps, piv_steps, r=4.5, root_r=1.5):
    """Servo arm template: stadium plate (r ends) from the horn hub to the pivot, round hub boss (r) on one side
    with a root fillet, horn-screw hole (counterbored / chamfered) through the hub, pivot hole through the plate."""
    P = Part(name)
    sk = P.sketch_yz(plate[0], 'arm')
    for c in (hub, piv): sk.sketchCurves.sketchCircles.addByCenterRadius(sk.W(*c), r / 10)
    L = math.hypot(piv[0] - hub[0], piv[1] - hub[1]); n = (-(piv[1] - hub[1]) / L * r, (piv[0] - hub[0]) / L * r)
    for sg in (1, -1):
        sk.sketchCurves.sketchLines.addByTwoPoints(sk.W(hub[0] + sg * n[0], hub[1] + sg * n[1]), sk.W(piv[0] + sg * n[0], piv[1] + sg * n[1]))
    P.extrude(_coll([p_ for p_ in sk.profiles]), NB, dist_mm=plate[1] - plate[0])
    P.join_all()
    sk = P.sketch_yz(boss[0], 'hub_boss')
    sk.sketchCurves.sketchCircles.addByCenterRadius(sk.W(*hub), r / 10)
    P.extrude(sk.profiles.item(0), JOIN, dist_mm=boss[1] - boss[0], bodies=[P.body()])
    root_x = plate[0] if abs(boss[1] - plate[0]) < 1e-6 else plate[1]
    if root_r: P.fillet(P.edges_circle_x(P.body(), root_x, hub, r, tol=0.3), f'{root_r} mm')
    P.drill_x(*hub, hub_face, hub_dir, hub_steps, 'through', 'horn_screw')
    pf, pd = (plate[1], -1) if hub_dir < 0 else (plate[0], +1)
    P.drill_x(*piv, pf, pd, piv_steps, 'through', 'pivot')
    return P.finish()


def _zstrap(name, H1, H2, A, B, low, high, xref, slope, h1_steps, h2_steps, r=4.5):
    """Crank template (like ULLLinkB): one strap bent like a Z - plate A (x range A) round H1, plate B (x range B)
    round H2, joined by a slanted web whose edges run s = low/high + (x - xref) * slope (s along H1 -> H2).
    Drawn as one side profile in the (s, x) plane, extruded +-r across, full rounds on both ends."""
    P = Part(name)
    L = math.hypot(H2[0] - H1[0], H2[1] - H1[1]); u = ((H2[0] - H1[0]) / L, (H2[1] - H1[1]) / L)
    sd = (0.0, u[0], u[1]); nd = (0.0, -u[1], u[0])
    sk = P.sketch_plane3((0.0, H1[0], H1[1]), sd, (1.0, 0.0, 0.0), 'strap_profile')
    lo = lambda x: low + (x - xref) * slope; hi = lambda x: high + (x - xref) * slope
    poly(sk, [(-r, A[0]), (hi(A[0]), A[0]), (hi(B[0]), B[0]), (L + r, B[0]), (L + r, B[1]),
              (lo(B[1]), B[1]), (lo(A[1]), A[1]), (-r, A[1])])
    ei = P.comp.features.extrudeFeatures.createInput(sk.profiles.item(0), NB)
    ei.setSymmetricExtent(VI.createByString(f'{r} mm'), False)
    P.comp.features.extrudeFeatures.add(ei)
    ends = [(c[0] + s0 * u[0] + sg * r * nd[1], c[1] + s0 * u[1] + sg * r * nd[2]) for c, s0 in ((H1, -r), (H2, r)) for sg in (1, -1)]
    P.fillet(P.edges_along_x(P.body(), ends, tol_mm=0.2), f'{r - 0.05} mm')
    P.drill_x(*H1, A[0], +1, h1_steps, 'through', 'pivot_1')
    P.drill_x(*H2, B[0], +1, h2_steps, 'through', 'pivot_2')
    return P.finish()


def Part_27():
    return _arm('Part_27', (-43.48, -96.82), (-56.54, -93.69), (31.83, 34.72), (34.72, 36.73),
                31.83, +1, [(4.4, 5.4, 0.5), (4.4, 2.3), (3.0, 2.1)], [(4.3, 2.9)], root_r=3.0)


def Part_31():
    return _arm('Part_31', (-20.26, -44.36), (-30.95, -34.57), (44.5, 47.4), (41.15, 44.5),
                47.4, -1, [(3.0, 3.45), (4.4, 2.3), (4.4, 5.4, 0.5)], [(4.3, 2.9)])


def Part_32():
    return _arm('Part_32', (-23.29, -61.59), (-37.18, -74.11), (41.9, 44.8), (38.55, 41.9),
                44.8, -1, [(3.0, 3.45), (4.4, 2.3), (4.4, 5.4, 0.5)], [(4.3, 2.9)])


def Part_28():
    H1, H2 = (-43.49, -84.87), (-56.56, -81.69)
    return _zstrap('Part_28', H1, H2, (27.48, 30.28), (31.95, 34.85), 4.0, 9.0, 31.16, 1.6, [(5.3, 2.8)], [(4.3, 2.9)])


def Part_30():
    """Lip-drive bellcrank (L). One band, 9.8 mm wide (y -47.4..-37.6), bent like a Z in side view:
    plate A (x 33.9..37.9) round the lower pivot H1, a diagonal strap (~44 deg), plate B (x 40.5..44.5)
    up to the top pivot H2. The plates are trimmed by the strap's own faces so everything is flush;
    the two inside bends get r2 fillets. M3 nut traps at both pivots."""
    P = Part('Part_30')
    H1, H2 = (-54.62, -66.28), (-30.95, -34.57)
    YL, YR = -47.4, -37.6
    zt = lambda x: -57.37 + (x - 33.9) * 0.97             # strap upper face (~44 deg)
    zb = lambda x: -59.3 + (x - 37.9) * 0.94              # strap lower face, 4 mm wall
    plane_o, ux, vz = (0.0, (YL + YR) / 2, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)

    def trim(body, pts, label):                            # cut body with an (x, z) region across the band width
        sk = P.sketch_plane3(plane_o, ux, vz, label); poly(sk, pts)
        ei = P.comp.features.extrudeFeatures.createInput(sk.profiles.item(0), CUT)
        ei.setSymmetricExtent(VI.createByString('6 mm'), False)
        ei.participantBodies = [body]
        P.comp.features.extrudeFeatures.add(ei)

    sk = P.sketch_yz(33.9, 'plate_A')
    L = sk.sketchCurves.sketchLines; A = sk.sketchCurves.sketchArcs
    pa = [(-57.9, -63.2), (YL, -57.2), (YL, -50.0), (YR, -50.0), (YR, -59.3), (-39.6, -61.2), (-42.4, -64.5), (-52.5, -70.2)]
    for a_, b_ in zip(pa[:-1], pa[1:]): L.addByTwoPoints(sk.W(*a_), sk.W(*b_))
    A.addByThreePoints(sk.W(-52.5, -70.2), sk.W(H1[0] - 4.5, H1[1]), sk.W(-57.9, -63.2))
    P.extrude(sk.profiles.item(0), NB, dist_mm=4.0)
    bA = P.comp.bRepBodies.item(P.comp.bRepBodies.count - 1)
    trim(bA, [(33.0, zt(33.0)), (39.0, zt(39.0)), (39.0, -45.0), (33.0, -45.0)], 'trim_A')

    sk = P.sketch_yz(40.5, 'plate_B')
    L = sk.sketchCurves.sketchLines; A = sk.sketchCurves.sketchArcs
    pb = [(-26.7, -36.0), (-28.8, -38.5), (-36.0, -41.1), (YR, -47.0), (YR, -59.0), (YL, -59.0), (YL, -47.0), (-45.0, -39.6)]
    for a_, b_ in zip(pb[:-1], pb[1:]): L.addByTwoPoints(sk.W(*a_), sk.W(*b_))
    A.addByThreePoints(sk.W(-45.0, -39.6), sk.W(-41.5, -33.9), sk.W(-30.3, -30.1))      # outer sweep: one arc
    A.addByThreePoints(sk.W(-30.3, -30.1), sk.W(-27.11, -32.22), sk.W(-26.7, -36.0))
    P.extrude(sk.profiles.item(0), NB, dist_mm=4.0)
    bB = P.comp.bRepBodies.item(P.comp.bRepBodies.count - 1)
    trim(bB, [(39.5, zb(39.5)), (45.5, zb(45.5)), (45.5, -62.0), (39.5, -62.0)], 'trim_B')

    sk = P.sketch_plane3(plane_o, ux, vz, 'corner_strap')
    poly(sk, [(33.9, zt(33.9)), (40.5, zt(40.5)), (44.5, zt(40.5)), (44.5, zb(44.5)), (37.9, zb(37.9)), (33.9, zb(37.9))])
    ei = P.comp.features.extrudeFeatures.createInput(sk.profiles.item(0), NB)
    ei.setSymmetricExtent(VI.createByString(f'{(YR - YL) / 2} mm'), False)
    P.comp.features.extrudeFeatures.add(ei)
    P.join_all()

    # r2 on the two inside bends: straight edges along y at (37.9, zb(37.9)) and (40.5, zt(40.5))
    ec = adsk.core.ObjectCollection.create()
    for e in P.body().edges:
        p0, p1 = e.startVertex.geometry, e.endVertex.geometry
        if abs(p0.x - p1.x) > 1e-3 or abs(p0.z - p1.z) > 1e-3 or abs(p0.y - p1.y) < 0.5: continue
        for xx, zz in ((37.9, zb(37.9)), (40.5, zt(40.5))):
            if abs(p0.x * 10 - xx) < 0.05 and abs(p0.z * 10 - zz) < 0.05: ec.add(e)
    if ec.count: P.fillet(ec, '2 mm')
    P.hex_x(*H1, 33.9, +1, 2.6, 'nut_trap_1', ang=28.3); P.drill_x(*H1, 33.9, +1, [(3.6, 4.0)], 'through', 'pivot_1')
    P.hex_x(*H2, 40.5, +1, 2.6, 'nut_trap_2', ang=16.0); P.drill_x(*H2, 40.5, +1, [(3.6, 4.0)], 'through', 'pivot_2')
    return P.finish()


def Part_29():
    """Lip-drive lever: plate (x 39.0..41.9) on the pivot H with a round end at P (nut trap for the link's M3
    shoulder screw), plus a slanted arm (x 32.66..39.5) reaching inward-forward."""
    P = Part('Part_29')
    H, Pe = (-54.62, -66.28), (-37.18, -74.11)
    sk = P.sketch_yz(39.0, 'plate')
    L = sk.sketchCurves.sketchLines; A = sk.sketchCurves.sketchArcs
    pp = [(-35.3, -78.2), (-38.4, -78.4), (-59.2, -72.6), (-68.4, -72.1), (-67.9, -61.5), (-55.7, -60.8), (-46.8, -66.3), (-35.1, -70.1)]
    for a_, b_ in zip(pp[:-1], pp[1:]): L.addByTwoPoints(sk.W(*a_), sk.W(*b_))
    A.addByThreePoints(sk.W(-35.1, -70.1), sk.W(Pe[0] + 4.5, Pe[1]), sk.W(-35.3, -78.2))
    P.extrude(sk.profiles.item(0), NB, dist_mm=2.9)
    # arm: parallelogram in plan (edges slope dy/dx 2.19), clipped at y -78.2, z -72.2 .. -61.2
    sk = P.sketch_xy(-72.2, 'arm')
    yh = lambda x: -64.1 + (x - 38.79) * 2.19; yl = lambda x: -71.7 + (x - 38.79) * 2.19
    x_clip = 38.79 + (-78.2 + 64.1) / 2.19
    poly(sk, [(39.5, yh(39.5)), (39.5, yl(39.5)), (38.79 + (-78.2 + 71.7) / 2.19, -78.2), (32.66, -78.2), (32.66, yh(32.66))]
         if yh(32.66) > -78.2 else [(39.5, yh(39.5)), (39.5, yl(39.5)), (38.79 + (-78.2 + 71.7) / 2.19, -78.2), (x_clip, -78.2)])
    P.extrude(sk.profiles.item(0), NB, dist_mm=11.0)
    P.join_all()
    P.drill_x(*H, 39.0, +1, [(4.3, 2.9)], 'through', 'pivot')
    P.hex_x(*Pe, 39.0, +1, 2.6, 'nut_trap', ang=44.3); P.drill_x(*Pe, 39.0, +1, [(3.6, 2.9)], 'through', 'link_screw')
    return P.finish()


def _loops(sk, loops):
    L = sk.sketchCurves.sketchLines; A = sk.sketchCurves.sketchArcs
    for loop in loops:
        for sg in loop:
            if sg[0] == 'L': L.addByTwoPoints(sk.W(*sg[1]), sk.W(*sg[2]))
            elif sg[0] == 'C': sk.sketchCurves.sketchCircles.addByCenterRadius(sk.W(*sg[1]), sg[2] / 10)
            else:
                try: A.addByThreePoints(sk.W(*sg[1]), sk.W(*sg[2]), sk.W(*sg[3]))
                except RuntimeError: L.addByTwoPoints(sk.W(*sg[1]), sk.W(*sg[3]))


def layered(name, spec=None):
    """Plate part from a layers.py spec: each layer = one sketch of lines and arcs, extruded over its
    thickness; layers joined; inner loops (holes, slots, nut traps) cut through their layer."""
    spec = spec or json.load(open(f'{BASE}/layers/{name}.json'))
    P = Part(name)
    fr = spec['frame']; o, u, v, n = (fr[k] for k in ('o', 'u', 'v', 'n'))
    planes = []
    for i, ly in enumerate(spec['layers']):
        tm = (ly['t0'] + ly['t1']) / 2; h = (ly['t1'] - ly['t0']) / 2
        oc = [o[k] + tm * n[k] for k in range(3)]
        if ly.get('outer_top'):                       # taper: loft from the bottom outline to the top outline
            ob = [o[k] + ly['t0'] * n[k] for k in range(3)]; ot = [o[k] + ly['t1'] * n[k] for k in range(3)]
            s0 = P.sketch_plane3(ob, u, v, f'taper_{i + 1}_base'); _loops(s0, ly['outer'])
            s1 = P.sketch_plane3(ot, u, v, f'taper_{i + 1}_top'); _loops(s1, ly['outer_top'])
            li = P.comp.features.loftFeatures.createInput(NB)
            li.loftSections.add(max([s0.profiles.item(j) for j in range(s0.profiles.count)], key=lambda p_: p_.areaProperties().area))
            li.loftSections.add(max([s1.profiles.item(j) for j in range(s1.profiles.count)], key=lambda p_: p_.areaProperties().area))
            P.comp.features.loftFeatures.add(li)
        else:
            sk = P.sketch_plane3(oc, u, v, f'layer_{i + 1}')
            _loops(sk, ly['outer'])
            ei = P.comp.features.extrudeFeatures.createInput(_coll([sk.profiles.item(j) for j in range(sk.profiles.count)]), NB)
            ei.setSymmetricExtent(VI.createByString(f'{h:.4f} mm'), False)
            P.comp.features.extrudeFeatures.add(ei)
        planes.append((oc, h, ly['inner']))
    P.join_all()
    # rounded end faces: fillet the outer edges of the layer's end face (planar face at t0 / t1, normal along n)
    for ly in spec['layers']:
        for key, t in (('round0', ly['t0']), ('round1', ly['t1'])):
            if not ly.get(key): continue
            ec = adsk.core.ObjectCollection.create()
            for f in P.body().faces:
                g = f.geometry
                if not isinstance(g, adsk.core.Plane): continue
                nn = g.normal; pt = f.pointOnFace
                if abs(abs(nn.x * n[0] + nn.y * n[1] + nn.z * n[2]) - 1) > 1e-3: continue
                if abs((pt.x * n[0] + pt.y * n[1] + pt.z * n[2]) * 10 - t) > 0.05: continue
                for lp in f.loops:
                    if lp.isOuter:
                        for e in lp.edges: ec.add(e)
            if ec.count:
                try: P.fillet(ec, f"{ly[key]} mm")
                except RuntimeError:
                    try: P.fillet(ec, f"{round(ly[key] * 0.6, 2)} mm")
                    except RuntimeError: pass
    for i, (oc, h, inner) in enumerate(planes):
        if not inner: continue
        sk = P.sketch_plane3(oc, u, v, f'cuts_{i + 1}')
        _loops(sk, inner)
        ei = P.comp.features.extrudeFeatures.createInput(_coll([sk.profiles.item(j) for j in range(sk.profiles.count)]), CUT)
        ei.setSymmetricExtent(VI.createByString(f'{h + 0.01:.4f} mm'), False)
        ei.participantBodies = [P.comp.bRepBodies.item(k) for k in range(P.comp.bRepBodies.count)]
        P.comp.features.extrudeFeatures.add(ei)
    for i, h in enumerate(spec.get('holes', [])):
        dn = h['d']; k = min(range(3), key=lambda j: abs(dn[j]))
        w = [0.0, 0.0, 0.0]; w[k] = 1.0                      # any unit vector normal to the hole axis
        dw = sum(w[j] * dn[j] for j in range(3)); w = [w[j] - dw * dn[j] for j in range(3)]
        nw = math.sqrt(sum(x * x for x in w)); w = [x / nw for x in w]
        P.drill_axis(h['o'], dn, w, h['steps'], h['end'], f'hole_{i + 1}')
    return P.finish()


def revolved(name, spec=None):
    """Turned part from a revolve.py spec: one half-section sketch of lines and arcs revolved 360 deg about
    the part axis; off-axis holes drilled after."""
    spec = spec or json.load(open(f'{BASE}/layers/{name}.rev.json'))
    P = Part(name)
    o, a, w = spec['o'], spec['a'], spec['w']
    sk = P.sketch_plane3(o, a, w, 'half_section')
    _loops(sk, spec['loops'])
    ts = [pt[0] for lp in spec['loops'] for sg in lp if sg[0] != 'C' for pt in sg[1:]]
    ax = sk.sketchCurves.sketchLines.addByTwoPoints(sk.W(min(ts) - 1, 0), sk.W(max(ts) + 1, 0)); ax.isConstruction = True
    prof = max([sk.profiles.item(j) for j in range(sk.profiles.count)], key=lambda p_: p_.areaProperties().area)
    ri = P.comp.features.revolveFeatures.createInput(prof, ax, NB)
    ri.setAngleExtent(False, VI.createByString('360 deg'))
    P.comp.features.revolveFeatures.add(ri)
    for i, h in enumerate(spec.get('holes', [])):
        dn = h['d']; k = min(range(3), key=lambda j: abs(dn[j]))
        ww = [0.0, 0.0, 0.0]; ww[k] = 1.0
        dw = sum(ww[j] * dn[j] for j in range(3)); ww = [ww[j] - dw * dn[j] for j in range(3)]
        nw = math.sqrt(sum(x * x for x in ww)); ww = [x / nw for x in ww]
        P.drill_axis(h['o'], dn, ww, h['steps'], h['end'], f'hole_{i + 1}')
    return P.finish()


MIRROR = {}


def build(name, mirror_as=None, mirror_c=0.0, mirror_T=None, **kw):
    """build a designed part; with mirror_as, build its left/right twin by mirroring about x = mirror_c"""
    MIRROR.clear()
    if mirror_as: MIRROR.update({'as': mirror_as, 'c': mirror_c, 'T': mirror_T})
    fn = globals().get(name) or ((lambda **k: revolved(name, **k)) if os.path.exists(f'{BASE}/layers/{name}.rev.json')
                                 else (lambda **k: layered(name, **k)))
    try: return fn(**kw)
    finally: MIRROR.clear()


def build_twin(dst):
    """build a twin listed in mirror_twins.json: 'mirror' = mirror about x = 0 then a small rigid move;
    'rotate' = a rigid move of the source (same handedness, another pose)"""
    t = json.load(open(f'{BASE}/mirror_twins.json'))[dst]
    if t['mode'] == 'rotate': return build(t['src'], mirror_as=dst, mirror_c=None, mirror_T=t['R'])
    return build(t['src'], mirror_as=dst, mirror_c=0.0, mirror_T=t['T'])
