"""Mechanical face plates (reference Valentine/Husk style), built like CAD parts, not sculpted:
  shell  = constant-thickness T slice of ONE simple surface (sphere | vertical cylinder | plane) fitted to the target skin
           under the plate, lifted `lift` mm;
  cutter = the outline (lines + 3-point arcs, filleted corners) drawn in the FRONT view (x, z mm), projected onto the
           surface and extruded along the surface normal -> walls square to the face, crisp edges;
  plate  = shell INTERSECT cutter, 0.5 mm edge break (bevel), Ø9 posts down to the part's face nodes.
Blender -b --factory-startup --python blender/mech_plates.py [-- names]  -> out/blender/plates.blend (+ renders mech_*.png)
check_plates.py runs unchanged on the result.  Left side (x > 0) is drawn; *_L plates are mirrored to *_R."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, math, json
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from common import *

T = 3.0                      # plate thickness (reference plates read ~3 mm)
EYE = (44.9, 0.0)            # eye centre, front view (x, z) mm  (rig EX 37.455 x 1.2)

# ---------------------------------------------------------------- outline geometry (front view, x z mm)
def arc3(p0, pm, p1, step=0.5):
    """circular arc p0 -> p1 through pm"""
    (ax, ay), (bx, by), (cx, cy) = p0, pm, p1
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    r = math.hypot(ax - ux, ay - uy)
    a0, am, a1 = (math.atan2(p[1] - uy, p[0] - ux) for p in (p0, pm, p1))
    def ccw(a, b): return (b - a) % (2 * math.pi)
    if ccw(a0, am) <= ccw(a0, a1): sweep = ccw(a0, a1)               # going ccw from a0 passes am before a1
    else: sweep = -ccw(a1, a0)
    n = max(4, int(abs(sweep) * r / step))
    return np.array([(ux + r * math.cos(a0 + sweep * i / n), uy + r * math.sin(a0 + sweep * i / n)) for i in range(n + 1)])

def outline(spec, rdef=2.0, step=0.4):
    """spec: [start(x,z[,r]), item, ...]; item = (x,z[,r]) straight line to it | ('arc', mid, (x,z[,r])) 3-point arc.
    r = fillet radius at that vertex (default rdef). Closed back to start (line) unless the last item ends on it."""
    st = spec[0]; cur = np.array(st[:2], float); pieces, rads = [], []
    items = list(spec[1:])
    for it in items:
        if isinstance(it[0], str):
            end = it[2]; P = arc3(tuple(cur), it[1], tuple(end[:2]))
        else:
            end = it; P = np.array([cur, end[:2]], float)
        pieces.append(P); rads.append(end[2] if len(end) > 2 else rdef); cur = np.array(end[:2], float)
    if np.linalg.norm(cur - np.array(st[:2])) > 1e-6:
        pieces.append(np.array([cur, st[:2]], float)); rads.append(st[2] if len(st) > 2 else rdef)
    else: rads[-1] = st[2] if len(st) > 2 else rads[-1]
    def dense(P):
        out = [P[0]]
        for a, b in zip(P[:-1], P[1:]):
            n = max(1, int(np.linalg.norm(b - a) / step))
            out += [a + (b - a) * (i / n) for i in range(1, n + 1)]
        return np.array(out)
    pieces = [dense(P) for P in pieces]
    def cum(P): return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    trims = [[0.0, 0.0] for _ in pieces]; corners = []
    for i in range(len(pieces)):                      # join at the end of piece i
        A, B = pieces[i], pieces[(i + 1) % len(pieces)]
        di = A[-1] - A[-2]; do = B[1] - B[0]; di /= np.linalg.norm(di); do /= np.linalg.norm(do)
        turn = math.acos(max(-1, min(1, float(di @ do))))
        r = rads[i]; t = 0.0
        if turn > math.radians(3) and r > 0:
            t = min(r * math.tan(turn / 2), 0.45 * cum(A)[-1], 0.45 * cum(B)[-1])
        trims[i][1] = t; trims[(i + 1) % len(pieces)][0] = t; corners.append(t)
    def at(P, s):
        c = cum(P); j = min(max(np.searchsorted(c, s) - 1, 0), len(P) - 2); f = (s - c[j]) / max(c[j + 1] - c[j], 1e-9)
        return P[j] + (P[j + 1] - P[j]) * f
    out = []
    for i, P in enumerate(pieces):
        c = cum(P); a, b = trims[i][0], c[-1] - trims[i][1]
        seg = [at(P, a)] + [q for q, s in zip(P, c) if a < s < b] + [at(P, b)]
        out += seg
        t = trims[i][1]; B = pieces[(i + 1) % len(pieces)]
        if t > 0:                                     # quadratic fillet through the corner
            p0, ctl, p1 = at(P, b), P[-1], at(B, trims[(i + 1) % len(pieces)][0])
            for k in range(1, 8):
                u = k / 8; out.append((1 - u) ** 2 * p0 + 2 * u * (1 - u) * ctl + u * u * p1)
    out = np.array(out); keep = [0]
    for k in range(1, len(out)):
        if np.linalg.norm(out[k] - out[keep[-1]]) > 0.05: keep.append(k)
    out = out[keep]
    if np.linalg.norm(out[0] - out[-1]) < 0.05: out = out[:-1]
    a = 0.5 * np.sum(out[:, 0] * np.roll(out[:, 1], -1) - np.roll(out[:, 0], -1) * out[:, 1])
    return out if a > 0 else out[::-1]

def pip(P, C):
    x, y = P[:, 0], P[:, 1]; ins = np.zeros(len(P), bool); j = len(C) - 1
    for i in range(len(C)):
        xi, yi, xj, yj = C[i, 0], C[i, 1], C[j, 0], C[j, 1]
        ins ^= ((yi > y) != (yj > y)) & (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi); j = i
    return ins

# ---------------------------------------------------------------- the plates (left side; reference frames plate_frames/eye_t13.png, eye34_t9.png)
# reference measured in eye-relative mm (t13: 7.5 px/mm, eye spacing 64 -> x1.17 to ours).  surf: kind + R (None = fitted, convex)
#   + fit box (x0, x1, z0, z1) shared by plates that must be concentric layers; axis for cylinders.
EX, EZ = EYE
FORE = dict(kind='cyl', R=85.0, axis=(0, -0.37, 0.93), box=(-45, 45, 30, 95))   # axis = the brow sliders' travel: layers stay exact in every pose
NOSE = dict(kind='cyl', R=13.0, axis=(0, 0.44, -0.9), box=(-8, 8, -30, 5))
P = dict(
 # ---- forehead (reference 17.20.14 / 17.20.40): big centre plate under two brow wings; wings' inner edge is one convex sweep
 #      from the temple top down to a point at the frown region.  Both ride sliders moving along FORE's axis -> exact layers.
 BrowC=dict(part='BrowCSlider', surf=FORE, lift=0.5,
     o=[(-80, 93, 4), (80, 93, 4), ('arc', (40, 74), (13, 26, 1.5)), (-13, 26, 1.5), ('arc', (-40, 74), (-80, 93, 4))]),
 Brow_L=dict(part='BrowSlider_L', surf=FORE, lift=4.6,
     o=[(7, 27, 1), ('arc', (EX, 31.5), (82, 26, 3)), (88, 60, 8), (80, 93, 4), ('arc', (50, 84), (25, 67, 6)), ('arc', (12, 50), (7, 27, 1))]),
 # brow crescent (Eyebrow lever): band over the eye from the frown region to the outer top
 Eyebrow_L=dict(part='Eyebrow_L', surf=dict(kind='sphere', R=60.0, tilt=10.0), lift=4.0,
     o=[(12, 16, 1.5), ('arc', (EX, 27.5), (71, 14, 3)), (67, 8, 1.0), ('arc', (EX + 2, 15.5), (13, 10.5, 1.5))]),
 # temple leaf (static, side view y z): frames the outer eye corner, under its neighbours
 Temple_L=dict(part='Forehead', view='side', surf=dict(kind='sphere', R=70.0), lift=0.0,
     o=[(9, 32, 3), ('arc', (10, 12), (5, -6, 3)), (-8, -9, 4), (-16, 6, 6), (-10, 36, 5)]),
 # ---- eye / cheek
 UnderEye_L=dict(part='Cheek_L', surf=dict(kind='sphere', R=55.0), lift=2.5,
     o=[(14, -6, 1), ('arc', (EX, -12.5), (71, -7, 1.5)), ('arc', (EX + 4, -31), (14, -6, 1))]),
 Zygoma_L=dict(part='Cheek_L', surf=dict(kind='sphere', R=70.0), lift=2.0,           # outer cheekbone column
     o=[(60, -29, 2), ('arc', (68, -20), (75, -13, 2)), (91, -17, 5), (95, -58, 6), (89, -65, 2), (58, -49, 2)]),
 SmileUp_L=dict(part='SmileUp_L', surf=dict(kind='sphere', R=70.0), lift=2.5,        # upper cheek band (nose side -> down-out)
     o=[(19, -30, 2), (84, -63, 3), (78, -75, 3), (19, -45, 2)]),
 SmileLow_L=dict(part='SmileLow_L', surf=dict(kind='sphere', R=70.0), lift=2.5,      # nasolabial band, hooks down at the mouth corner
     o=[(16, -46, 2), (75, -78, 3), (68, -88, 3), (60, -101, 3), (51, -101, 3), (51, -88, 2), (17, -64, 2)]),
 SideCheek_L=dict(part='SmileArm_L', view='side', surf=dict(kind='sphere', R=70.0), lift=1.5,
     o=[(8, -56, 4), (12, -80, 6), (2, -106, 6), (-22, -110, 5), (-34, -88, 6), (-26, -58, 6)]),
 MouthCorner_L=dict(part='GumUpper_L', surf=dict(kind='sphere', R=60.0), lift=1.5,
     o=[(35, -99, 2), (48, -104, 2), (58, -112, 3), (53, -126, 3), (37, -122, 3), (32, -108, 2)]),
 # ---- nose
 NoseBridge=dict(part='NoseBridge', surf=NOSE, lift=1.0,
     o=[(-8, 6, 2), (8, 6, 2), (13, -26, 3), (14, -33, 2), (-14, -33, 2), (-13, -26, 3)]),
 NoseTip=dict(part='NoseTip', surf=dict(kind='sphere', R=24.0), lift=1.5,
     o=[(-9, -36, 2), (9, -36, 2), (14, -45, 3), (13, -55, 3), (7, -60, 2), (-7, -60, 2), (-13, -55, 3), (-14, -45, 3)]),
 # ---- mouth: three upper and three lower blocks, chin cup, jaw sides
 LipUpC=dict(part='LipUpLever', surf=dict(kind='sphere', R=60.0), lift=1.0,
     o=[(-7.5, -63, 1.5), (7.5, -63, 1.5), (7.5, -89.5, 1.5), (-7.5, -89.5, 1.5)]),
 LipUp_L=dict(part='LipUpLever', surf=dict(kind='sphere', R=60.0), lift=1.0,
     o=[(9.5, -63, 1.5), (21, -64, 2.5), (28, -88, 2), (9.5, -89.5, 1.5)]),
 LipLowC=dict(part='LipCLever', surf=dict(kind='sphere', R=60.0), lift=1.0,
     o=[(-7.5, -97, 1.5), (7.5, -97, 1.5), (7.5, -114, 1.5), (-7.5, -114, 1.5)]),
 LipLow_L=dict(part='LipCLever', surf=dict(kind='sphere', R=60.0), lift=1.0,
     o=[(9.5, -97, 1.5), (27, -97.5, 2), (22, -110, 3), (9.5, -114, 1.5)]),
 Chin=dict(part='Jaw', surf=dict(kind='sphere', R=40.0), lift=2.0,
     o=[(-24, -119, 4), (24, -119, 4), (30, -138, 6), (20, -163, 8), (-20, -163, 8), (-30, -138, 6)]),
 JawSide_L=dict(part='Jaw', view='side', surf=dict(kind='sphere', R=70.0), lift=1.0,
     o=[(-28, -112, 4), (2, -118, 4), (6, -140, 6), (-10, -160, 6), (-48, -150, 6), (-52, -124, 6)]),
)

# ---------------------------------------------------------------- construction
def skin_bvh():
    bpy.ops.wm.ply_import(filepath=os.path.join(OUT, 'target_head.ply')); h = bpy.context.selected_objects[0]
    b = BVHTree.FromObject(h, bpy.context.evaluated_depsgraph_get()); bpy.data.objects.remove(h); return b

def ray(view, a, b):
    if view == 'side': return Vector((300, a, b)), Vector((-1, 0, 0))
    if view == 'side_r': return Vector((-300, a, b)), Vector((1, 0, 0))
    return Vector((a, 300, b)), Vector((0, -1, 0))

def skin_pts(bvh, C, view='front'):
    lo, hi = C.min(0), C.max(0); g = np.mgrid[lo[0]:hi[0]:1.5, lo[1]:hi[1]:1.5].reshape(2, -1).T
    g = g[pip(g, C)]; out = []
    for x, z in list(g) + list(C[::4]):
        h = bvh.ray_cast(*ray(view, x, z), 600)
        if h[0] is not None: out.append(tuple(h[0]))
    return np.array(out)

def perp(v, ax):
    return v if ax is None else v - np.outer(v @ ax, ax) if v.ndim == 2 else v - (v @ ax) * ax

def fit(sd, S, rmin=35.0):
    """convex-constrained: centre on the patch's inward normal; radius fixed (sd['R']) or searched -> a single CAD surface"""
    ax = None if sd['kind'] == 'sphere' else np.array(sd.get('axis', (0, 0, 1)), float) / np.linalg.norm(sd.get('axis', (0, 0, 1)))
    m = S.mean(0); n = np.linalg.svd(S - m)[2][2]
    out = m - np.array([0.0, -40.0, -30.0]); n = n if n @ out > 0 else -n
    if sd.get('tilt') or sd.get('yaw'):
        t, y_ = math.radians(sd.get('tilt', 0.0)), math.radians(sd.get('yaw', 0.0))
        Rx = np.array([[1, 0, 0], [0, math.cos(t), math.sin(t)], [0, -math.sin(t), math.cos(t)]])   # y -> -z (faces down)
        Rz = np.array([[math.cos(y_), math.sin(y_), 0], [-math.sin(y_), math.cos(y_), 0], [0, 0, 1]])  # y -> +x (faces out)
        n = Rz @ Rx @ n
    if ax is not None: n = perp(n, ax); n /= np.linalg.norm(n)
    best = None
    for R in ([sd['R']] if sd.get('R') else np.geomspace(rmin, 800, 80)):
        for h in np.linspace(-12, 12, 49):                       # slide the centre along n so the surface sits on the skin
            c = m - n * (R + h); e = np.linalg.norm(perp(S - c, ax), axis=1) - R
            sc = float(np.std(e)) + abs(float(np.mean(e)))
            if best is None or sc < best[0]: best = (sc, c, R, float(np.mean(e)))
    return dict(kind=sd['kind'], c=best[1], r=best[2], ax=ax, err=best[0], off=best[3])

def hit(sf, x, z, R, view='front'):
    """first intersection of the view ray through (x, z) with the surface at radius R; returns point, outward normal"""
    o, e = ray(view, x, z); o, e = np.array(o), np.array(e); c, ax = sf['c'], sf['ax']
    pw, pe = perp(o - c, ax), perp(e, ax); A = pe @ pe; B = pw @ pe; C = pw @ pw - R * R
    disc = max(B * B - A * C, 0.0); t = (-B - math.sqrt(disc)) / A
    p = o + t * e; nv = perp(p - c, ax); return p, nv / np.linalg.norm(nv)

def mesh_obj(name, bm):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o); return o

def shell(sf, R, mean_n):
    """closed solid between the surface at R and R - T"""
    bm = bmesh.new()
    if sf['kind'] == 'plane':   # (unused)
        n = Vector(sf['n']); c = Vector(sf['c']) + n * (R - T / 2)
        bmesh.ops.create_cube(bm, size=1.0); M = n.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((400, 400, T, 1))
        M.translation = c; bmesh.ops.transform(bm, matrix=M, verts=bm.verts); return mesh_obj('shell', bm)
    for rad, flip in ((R, False), (R - T, True)):
        tmp = bmesh.new()
        if sf['kind'] == 'sphere':
            bmesh.ops.create_uvsphere(tmp, u_segments=256, v_segments=128, radius=rad)
            ax = Vector(mean_n).orthogonal().normalized(); rot = Vector((0, 0, 1)).rotation_difference(ax).to_matrix().to_4x4()   # poles off the plate
            bmesh.ops.transform(tmp, matrix=rot, verts=tmp.verts)
        else:
            bmesh.ops.create_cone(tmp, cap_ends=True, segments=720, radius1=rad, radius2=rad, depth=600 if not flip else 590)
            bmesh.ops.transform(tmp, matrix=Vector((0, 0, 1)).rotation_difference(Vector(sf['ax'])).to_matrix().to_4x4(), verts=tmp.verts)
        bmesh.ops.translate(tmp, vec=Vector(sf['c']), verts=tmp.verts)
        if flip: bmesh.ops.reverse_faces(tmp, faces=tmp.faces)
        me = bpy.data.meshes.new('t'); tmp.to_mesh(me); tmp.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    return mesh_obj('shell', bm)

def cutter(Q, N, din=25.0):
    """outline loop Q on the surface, normals N: loft from Q - 25N to Q + 25N, fan caps"""
    bm = bmesh.new(); n = len(Q)
    inn = [bm.verts.new(q - din * nn) for q, nn in zip(Q, N)]; out = [bm.verts.new(q + 25 * nn) for q, nn in zip(Q, N)]
    for i in range(n):
        j = (i + 1) % n; bm.faces.new((inn[i], inn[j], out[j], out[i]))
    ci = bm.verts.new(np.mean([v.co for v in inn], 0)); co = bm.verts.new(np.mean([v.co for v in out], 0))
    for i in range(n):
        j = (i + 1) % n; bm.faces.new((inn[j], inn[i], ci)); bm.faces.new((out[i], out[j], co))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return mesh_obj('cut', bm)

FITS = {}
RANK = dict(Temple=0, BrowC=1, JawSide=1.2, SideCheek=1.5, Zygoma=2, Chin=2.5, UnderEye=3, MouthCorner=3.2, LipUpC=3.4, LipUp=3.5, LipLowC=3.6, LipLow=3.7,
            Eyebrow=4, SmileUp=4.2, Brow=5, SmileLow=5.2, NoseBridge=6, NoseTip=7)
LIFTX = json.load(open(os.path.join(OUT, 'mech_lift.json'))) if os.path.exists(os.path.join(OUT, 'mech_lift.json')) else {}
def base(k): return k[:-2] if k.endswith(('_L', '_R')) else k
SCREWS = []
def build(name, d, sbvh, NB, mat_):
    C = outline(d['o'])
    sd = d['surf']
    if sd.get('box'):
        x0, x1, z0, z1 = sd['box']; B = np.array([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], float)
        key = str(sorted((k, str(v)) for k, v in sd.items()))
        if key not in FITS: FITS[key] = fit(sd, skin_pts(sbvh, B))
        sf = FITS[key]
    else: sf = fit(sd, skin_pts(sbvh, C, d.get('view', 'front')))
    R = sf['r'] + d.get('lift', 0.0) + LIFTX.get(base(name[3:]), 0.0) + T   # back face = fitted skin surface + lift (+ auto layering)
    QN = [hit(sf, x, z, R, d.get('view', 'front')) for x, z in C]; Q = np.array([q for q, _ in QN]); N = np.array([nn for _, nn in QN])
    Q = Q - N * (T / 2)                               # loop at mid-thickness
    sh = shell(sf, R, N.mean(0)); cu = cutter(Q, N, min(25.0, 0.6 * (R - T)))
    bo = sh.modifiers.new('b', 'BOOLEAN'); bo.operation = 'INTERSECT'; bo.object = cu; bo.solver = 'EXACT'
    bpy.context.view_layer.objects.active = sh; bpy.ops.object.modifier_apply(modifier='b'); bpy.data.objects.remove(cu)
    sh.name = name; sh.data.name = name
    pb = BVHTree.FromObject(sh, bpy.context.evaluated_depsgraph_get()); posts = []; rep = []
    for nd in NB.get(d['part'], []):
        p, nv = Vector(nd['front_centre']), Vector(nd['normal']).normalized()
        h = pb.ray_cast(p - nv * 30, nv, 80)
        if h[0] is None: rep.append('miss'); continue
        L = (h[0] - p).dot(nv); rep.append(round(L, 1))
        hf = pb.ray_cast(p + nv * 60, -nv, 120)
        if hf[0] is not None:
            bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=2.6, depth=1.0, location=(0, 0, 0))
            sc = bpy.context.object; sc.matrix_world = Matrix.Translation(hf[0] - nv * 0.3) @ nv.to_track_quat('Z', 'Y').to_matrix().to_4x4()
            sc.name = 'SCREW_' + name; SCREWS.append((sc, d['part']))
        if L > 0.2:
            bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=4.5, depth=L + 0.8, location=(0, 0, (L + 0.8) / 2))
            c = bpy.context.object; c.matrix_world = Matrix.Translation(p) @ nv.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ c.matrix_world; posts.append(c)
    for s in bpy.context.selected_objects: s.select_set(False)
    for c in posts: c.select_set(True)
    sh.select_set(True); bpy.context.view_layer.objects.active = sh
    if posts: bpy.ops.object.join()
    bv = sh.modifiers.new('edge', 'BEVEL'); bv.width = 0.5; bv.segments = 2; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(40)
    sh.data.materials.append(mat_)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
    sh['part'] = d['part']; sh['nodes'] = len(rep)
    print('PLATE %-14s on %-13s %-6s R %6.1f fit err %.1f  verts %5d  posts %s' % (name, d['part'], sf['kind'], R, sf.get('err', 0), len(sh.data.vertices), rep))
    return sh

def mirrored(P):
    out = {}
    for k, d in P.items():
        out[k] = d
        if k.endswith('_L'):
            m = dict(d); m['part'] = d['part'][:-2] + '_R' if d['part'].endswith('_L') else d['part']
            def mx(it):
                if isinstance(it[0], str): return (it[0], (-it[1][0], it[1][1]), mx(it[2]))
                return (-it[0],) + tuple(it[1:])
            if d.get('view') == 'side': m['view'] = 'side_r'; m['o'] = list(d['o'])
            else: m['o'] = [mx(it) for it in d['o']]
            out[k[:-2] + '_R'] = m
    return out

if __name__ == '__main__':
    only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else None
    reset(); sbvh = skin_bvh(); sk = import_skeleton(); fr = anim()
    lid_m, eye_m = mat('lid', (0.55, 0.56, 0.58), 0.5), mat('eyeball', (0.97, 0.97, 0.97), 0.3)
    for n_, o_ in sk.items():
        if n_.startswith(('LidUp_', 'LidLow_')): o_.data.materials.clear(); o_.data.materials.append(lid_m)
        elif n_.startswith('Eye_'): o_.data.materials.clear(); o_.data.materials.append(eye_m)
    NB = {}
    for n in nodes(): NB.setdefault(n['part'], []).append(n)
    pm = mat('plate', (0.86, 0.86, 0.84), 0.75); c = coll('Plates')
    for k, d in mirrored(P).items():
        if only and k not in only and k[:-2] + '_L' not in only: continue
        o = build('FP_' + k, d, sbvh, NB, pm)
        for cc in o.users_collection: cc.objects.unlink(o)
        c.objects.link(o)
        if d['part'] in sk: o.parent = sk[d['part']]; o.matrix_parent_inverse = Matrix.Identity(4)
    cs = coll('Screws')
    for sc, part in SCREWS:
        for cc in sc.users_collection: cc.objects.unlink(sc)
        cs.objects.link(sc)
        if part in sk: w = sc.matrix_world.copy(); sc.parent = sk[part]; sc.matrix_parent_inverse = Matrix.Identity(4); sc.matrix_world = w
    keyframe_all(sk, fr)
    render_setup(1200, 1200); bpy.context.scene.display.shading.color_type = 'OBJECT'; bpy.context.scene.display.shading.show_object_outline = True; bpy.context.scene.display.shading.object_outline_color = (0.05, 0.05, 0.05)
    for o_ in bpy.data.objects:
        if o_.type != 'MESH': continue
        o_.color = (0.86, 0.86, 0.84, 1) if o_.name.startswith('FP_') else (0.03, 0.03, 0.03, 1) if o_.name.startswith('SCREW_') else (0.95, 0.95, 0.96, 1) if o_.name.startswith(('Eye_', 'EyeCap_')) else \
                   (0.45, 0.46, 0.48, 1) if o_.name.startswith(('LidUp_', 'LidLow_')) else (0.07, 0.07, 0.075, 1)
    marks = {m.name: m.frame for m in bpy.context.scene.timeline_markers}
    cam = bpy.data.cameras.new('fo'); cam.type = 'ORTHO'; cam.ortho_scale = 300; fo = bpy.data.objects.new('fo', cam)
    bpy.context.scene.collection.objects.link(fo); fo.location = (0, 400, -30); fo.rotation_euler = (math.radians(90), 0, math.radians(180))
    render(fo, os.path.join(OUT, 'mech_front.png'), 1)
    render(camera('q', (300, 420, 20), target=(20, 0, -35), lens=60), os.path.join(OUT, 'mech_three_q.png'), 1)
    for st in ('surprise', 'angry'):
        if st in marks: render(bpy.data.objects['q'], os.path.join(OUT, f'mech_three_q_{st}.png'), marks[st])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'plates.blend')); print('DONE')
