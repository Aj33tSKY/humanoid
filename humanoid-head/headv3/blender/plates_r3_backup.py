"""Face plates: outlines in cylindrical (az deg, z mm) about the vertical axis x=0, y=CY; projected on the smooth guide.
Blender -b --python blender/plates.py [-- names]  -> out/blender/plates.blend, out/blender/plates/*.stl, renders"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, math, json
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
from common import *

CY, R0 = -40.0, 80.0          # cylinder axis y; mm per radian for the (u, v) layout plane
T_PLATE = 3.0                 # plate thickness
ZB = -115.0                  # below this the projection rays tilt down (chin underside)
SEAM = 4.0                    # default seam width (each side insets SEAM/2): dark gaps like the reference

# ---- layout (left side, az > 0; *_L mirrored to *_R).  part = skeleton part the plate rides on
S = 's'   # marks a sharp (pointed) outline vertex
SAME = 1.2  # seam between plates split on the same part (no relative motion)
L = dict(   # v3z round 3 - layered: GumUpper sub-layer (lift -5.4) < smile / side-cheek (-1.0) < Cheek (+3.2); >= 1.2 mm air between layers
 BrowC=dict(part='BrowCSlider', lift=0.5, pts=[(-16, 93), (16, 93), (18, 70), (8, 54), (0, 44, S), (-8, 54), (-18, 70)]),
 Brow_L=dict(part='BrowSlider_L', lift=dict(az=[(58, 4.0), (44, 0.3)]),     # low inboard (tucks under the eyebrow), lifts over the forehead rail outboard
     pts=[(21, 93), (48, 92), (64, 86), (70, 76, S), (62, 70), (54, 60), (46, 51), (36, 50), (24, 52), (19, 58, S)]),
 Eyebrow_L=dict(part='Eyebrow_L', lift=5.3,        # brow ridge: top layer, laps BrowC and the brow plate's lower edge
     pts=[(4, 40, S), (8, 52), (16, 58), (28, 61), (38, 60), (41, 54), (40, 46), (36, 40), (30, 36), (20, 34), (12, 35)]),
 NoseBridge=dict(part='NoseBridge', pts=[(-5, 22), (5, 22), (6.5, 0), (7.5, -20), (8, -34), (-8, -34), (-7.5, -20), (-6.5, 0)]),
 NoseTip=dict(part='NoseTip', lift=0.5, pts=[(-8, -43), (8, -43), (11.5, -52), (9.5, -62), (0, -66), (-9.5, -62), (-11.5, -52)]),
 Cheek_L=dict(part='Cheek_L', deg=6, lift=[(-28, 1.0), (-37, 3.2)],   # graded: 1 at the lid / nose side, 3.2 where it laps the smile plates
     pts=[(10, 18), (18, 18), (21, 8), (21, 0), (20, -6), (22, -12), (25, -16), (29, -20), (33, -24),
     (40, -26), (47, -26), (53, -23), (56, -23), (60, -23), (64, -21), (67, -16), (70, -10, S), (78, -12), (80, -26), (78, -40), (64, -46), (48, -45),
     (36, -39), (30, -32), (26, -26), (22, -22), (19, -18), (15, -15), (11, -12), (10.5, 0), (10, 10)]),       # top layer: laps over smile-up / side-cheek
 SmileLow_L=dict(part='SmileLow_L', lift=-0.8, pts=[(17, -48, S), (26, -56), (31, -74), (29, -88, S), (24, -80), (20, -66)]),
 SmileUp_L=dict(part='SmileUp_L', lift=-1.0, pts=[(20, -38, S), (32, -41), (46, -49), (50, -64), (48, -73), (41, -77), (32, -85, S), (32, -76), (28, -58), (22, -47)]),
 GumUpper_L=dict(part='GumUpper_L', lift=-1.0, pts=[(38, -98), (49, -94), (54, -99), (53, -109), (46, -114, S), (39, -107)]),   # mid layer; travel +-10: seams
 SideCheek_L=dict(part='SmileArm_L', lift=-1.0, pts=[(57, -52), (78, -42), (84, -64), (82, -96), (72, -112, S), (62, -94), (58, -72)]),
 LipUpC=dict(part='LipUpLever', seam_same=True, pts=[(-5, -74), (5, -74), (5, -85), (-5, -85)]),
 LipUp_L=dict(part='LipUpLever', seam_same=True, pts=[(6, -74), (14, -73), (19, -80), (21, -85, S), (6, -85)]),
 LipLowC=dict(part='LipCLever', seam_same=True, pts=[(-5, -99), (5, -99), (5, -113), (-5, -113)]),
 LipLow_L=dict(part='LipCLever', seam_same=True, pts=[(6, -99), (17, -99, S), (14, -106), (6, -112)]),
 Chin=dict(part='Jaw', lift=2.0, pts=[(-22, -120), (22, -120), (28, -140), (22, -160), (0, -166), (-22, -160), (-28, -140)]),
 JawSide_L=dict(part='Jaw', pts=[(40, -124), (64, -118), (80, -128), (80, -150), (62, -160, S), (44, -148)]),
)
def layout():
    out = {}
    for k, d in L.items():
        out[k] = d
        if k.endswith('_L'):
            part = d['part'][:-2] + '_R' if d['part'].endswith('_L') else d['part']
            out[k[:-2] + '_R'] = dict(d, part=part, pts=[(-q[0],) + tuple(q[1:]) for q in reversed(d['pts'])])
    return out

def catmull(P, n=10):
    Q = []
    for q in P: Q += [q[:2]] * (3 if len(q) > 2 else 1)     # tripled vertex -> cusp (pointed tip)
    P = Q; out = []
    for i in range(len(P)):
        p0, p1, p2, p3 = P[i - 1], P[i], P[(i + 1) % len(P)], P[(i + 2) % len(P)]
        for k in range(n):
            t = k / n; t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in range(2)))
    return np.array(out)

def uv(pts): return np.array([(math.radians(q[0]) * R0, q[1]) for q in pts])

def inset(C, d):
    """offset a closed smooth curve inward by d (orientation-independent)"""
    area = 0.5 * np.sum(C[:, 0] * np.roll(C[:, 1], -1) - np.roll(C[:, 0], -1) * C[:, 1]); s = 1 if area > 0 else -1
    T = np.roll(C, -1, 0) - np.roll(C, 1, 0); T /= np.linalg.norm(T, axis=1)[:, None]
    N = s * np.stack([-T[:, 1], T[:, 0]], 1); return C + N * d

def resample(C, step=1.2):
    seg = np.linalg.norm(np.roll(C, -1, 0) - C, axis=1); s = np.concatenate([[0], np.cumsum(seg)]); n = max(12, int(s[-1] / step))
    t = np.linspace(0, s[-1], n, endpoint=False); Cc = np.vstack([C, C[:1]])
    return np.stack([np.interp(t, s, Cc[:, 0]), np.interp(t, s, Cc[:, 1])], 1)

def inside(P, C):
    x, y = P[:, 0], P[:, 1]; res = np.zeros(len(P), bool); j = len(C) - 1
    for i in range(len(C)):
        xi, yi, xj, yj = C[i, 0], C[i, 1], C[j, 0], C[j, 1]
        res ^= ((yi > y) != (yj > y)) & (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi); j = i
    return res

def guide():
    bpy.ops.wm.ply_import(filepath=os.path.join(OUT, 'face_guide.ply')); g = bpy.context.selected_objects[0]; g.name = 'Guide'
    g.hide_render = True; return g, BVHTree.FromObject(g, bpy.context.evaluated_depsgraph_get())

def rays(U):
    O, D = [], []
    for u, v in U:
        a = u / R0
        if v > ZB: d = Vector((math.sin(a), math.cos(a), 0)); org = Vector((0, CY, v))
        else: d = Vector((math.sin(a), math.cos(a), (v - ZB) / 45.0)).normalized(); org = Vector((0, CY, ZB))   # under the chin: rays tilt down
        O.append(org); D.append(d)
    return O, D

def project(bvh, U, lift=0.0, deg=3):
    """(u, v) -> smooth shell: depth along each ray = least-squares polynomial (deg) in (u, v) through the outermost guide
    hits, + lift.  The plate keeps the face's overall curvature but none of the base mesh's local creases/nostrils."""
    O, D = rays(U); t = np.full(len(U), np.nan)
    for k, (org, d) in enumerate(zip(O, D)):
        h = bvh.ray_cast(org + d * 200, -d, 260)
        if h[0] is not None: t[k] = (h[0] - org).dot(d)
    U = np.asarray(U, float); ok = ~np.isnan(t); miss = [False] * len(U)
    if ok.sum() < 12: return [o + d * 60 for o, d in zip(O, D)], [True] * len(U)
    c = U[ok].mean(0); s_ = np.abs(U[ok] - c).max(0) + 1e-6
    def basis(Q):
        x, y = ((Q - c) / s_).T; return np.stack([x ** i * y ** j for i in range(deg + 1) for j in range(deg + 1 - i)], 1)
    A = basis(U[ok]); coef = np.linalg.solve(A.T @ A + 1e-3 * np.eye(A.shape[1]), A.T @ t[ok])
    res = np.abs(A @ coef - t[ok]); print('  FIT deg', deg, 'max dev %.1f  rms %.2f' % (res.max(), np.sqrt((res ** 2).mean())))
    if isinstance(lift, dict):                                   # graded along one layout axis: dict(az=[(a0, l0), (a1, l1)]) or dict(z=...)
        ax, ((za, la), (zb, lb)) = next(iter(lift.items())); cc = np.abs(U[:, 0]) if ax == 'az' else U[:, 1]   # |az|: mirrored R plates
        k = np.clip((cc - zb) / (za - zb), 0, 1); lift = lb + (la - lb) * k
    elif isinstance(lift, (list, tuple)):
        (za, la), (zb, lb) = lift; k = np.clip((U[:, 1] - zb) / (za - zb), 0, 1); lift = lb + (la - lb) * k
    T = basis(U) @ coef + lift
    return [o + d * float(tt) for o, d, tt in zip(O, D, T)], miss

def sheet_smooth(P, faces, n_rim, it, lam=0.5, mu=-0.53):
    """Taubin-smooth the projected sheet (interior only: the outline stays where it was drawn) -> no guide creases"""
    if not it: return P
    nb = [set() for _ in range(len(P))]
    for f in faces:
        for i in range(len(f)): nb[f[i]].add(f[i - 1]); nb[f[i - 1]].add(f[i])
    nb = [list(x) for x in nb]; w = np.ones(len(P)); w[:n_rim] = 0.0; w[[i for i, x in enumerate(nb) if not x]] = 0.0
    for _ in range(it):
        for f in (lam, mu):
            L = np.array([P[x].mean(0) if x else P[i] for i, x in enumerate(nb)]) - P; P = P + (f * w)[:, None] * L
    return P

def plate_mesh(name, pts, bvh, seam=SEAM, grid=1.6, lift=0.0, smooth=0, deg=3):
    C = resample(inset(catmull(uv(pts)), seam / 2), 1.2)
    lo, hi = C.min(0), C.max(0); gx, gy = np.meshgrid(np.arange(lo[0], hi[0], grid), np.arange(lo[1], hi[1], grid)); G = np.stack([gx.ravel(), gy.ravel()], 1)
    G = G[inside(G, C)]; Ci = inset(C, 0.9 * grid); G = G[inside(G, Ci)]                 # keep interior grid clear of the rim
    verts = [Vector((p[0], p[1])) for p in np.vstack([C, G])]; edges = [(i, (i + 1) % len(C)) for i in range(len(C))]
    vo, eo, fo, _, _, _ = delaunay_2d_cdt(verts, edges, [list(range(len(C)))], 1, 1e-6)
    P3, miss = project(bvh, [(v.x, v.y) for v in vo], lift, deg)
    fo = [f for f in fo if not any(miss[i] for i in f)]
    if any(miss): print('  WARN', name, 'guide misses', sum(miss))
    P3 = sheet_smooth(np.array([p[:] for p in P3]), fo, len(C), smooth)
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in P3], [], [list(f) for f in fo]); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    # outward normals: compare with radial direction
    me.calc_normals_split() if hasattr(me, 'calc_normals_split') else None
    c = sum((v.co for v in me.vertices), Vector()) / len(me.vertices); rad = Vector((c.x, c.y - CY, 0)).normalized()
    avg = sum((p.normal for p in me.polygons), Vector())
    if avg.dot(rad) < 0:
        for p in me.polygons: p.flip()
    me.update(); return o

def boss_parts(node, post_len):
    """seat pad + post (round, Ø9) from the node front face up into the plate, hex locating boss into the pocket"""
    z = Vector(node['normal']).normalized(); x = Vector(node['hex_vertex_dir']).normalized(); y = z.cross(x)
    R = Matrix((x, y, z)).transposed().to_4x4(); R.translation = Vector(node['front_centre'])
    objs = []
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=4.5, depth=post_len + 1.2, location=(0, 0, (post_len + 1.2) / 2))
    a = bpy.context.object; a.matrix_world = R @ a.matrix_world; objs.append(a)
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=6.2 / math.sqrt(3), depth=0.8, location=(0, 0, -0.4))
    b = bpy.context.object; b.matrix_world = R @ b.matrix_world; objs.append(b)
    return objs, R

def build(name, d, bvh, nodes_by_part, mat_):
    seam = SAME if d.get('seam_same') else SEAM
    o = plate_mesh(name, d['pts'], bvh, seam=seam, lift=d.get('lift', 0.0), smooth=d.get('smooth', 0), deg=d.get('deg', 3))
    sbvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())     # the smoothed sheet (outer face) for post lengths
    OUTLINE = resample(inset(catmull(uv(d['pts'])), seam / 2), 1.2)
    sol = o.modifiers.new('t', 'SOLIDIFY'); sol.thickness = T_PLATE; sol.offset = -1.0; sol.use_even_offset = True
    bpy.context.view_layer.objects.active = o
    for s in bpy.context.selected_objects: s.select_set(False)
    o.select_set(True); bpy.ops.object.modifier_apply(modifier='t')
    holes = []; posts = []
    for n in nodes_by_part.get(d['part'], []):
        p, nv = Vector(n['front_centre']), Vector(n['normal']).normalized()
        if not inside(uv([(math.degrees(math.atan2(p.x, p.y - CY)), p.z)]), OUTLINE)[0]: continue
        h = sbvh.ray_cast(p + nv * 80, -nv, 200)
        if h[0] is None: h = bvh.ray_cast(p + nv * 80, -nv, 200)
        if h[0] is None: continue
        L_ = (h[0] - p).dot(nv) - T_PLATE                           # node face -> plate back (sheet already lifted)
        if L_ < 0.3: print('  WARN', name, 'post', round(L_, 2), 'mm: plate back sits on/below the node face')
        objs, R = boss_parts(n, max(L_, 0.0)); posts += objs; holes.append(R)
    for b in posts: b.select_set(True)
    o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.join()
    rm = o.modifiers.new('fuse', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = 0.3
    sm = o.modifiers.new('round', 'CORRECTIVE_SMOOTH'); sm.factor = 0.5; sm.iterations = 8; sm.smooth_type = 'LENGTH_WEIGHTED'; sm.use_only_smooth = True
    bpy.ops.object.modifier_apply(modifier='fuse'); bpy.ops.object.modifier_apply(modifier='round')
    for R in holes:                                            # M3 clearance through boss + plate (visible screw head on the face)
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=1.7, depth=40, location=(0, 0, 10)); c = bpy.context.object; c.matrix_world = R @ c.matrix_world
        bo = o.modifiers.new('h', 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.object = c; bo.solver = 'EXACT'
        bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='h'); bpy.data.objects.remove(c)
    o.data.materials.clear(); o.data.materials.append(mat_); bpy.ops.object.shade_smooth()
    o['part'] = d['part']; o['nodes'] = len(holes); return o

if __name__ == '__main__':
    only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else None
    reset(); g, bvh = guide(); sk = import_skeleton(); fr = anim()
    NB = {}
    for n in nodes(): NB.setdefault(n['part'], []).append(n)
    pal = [(0.86, 0.86, 0.84)]; mats = mat('plate', pal[0], 0.75)
    os.makedirs(os.path.join(OUT, 'plates'), exist_ok=True); built = {}
    c = coll('Plates')
    for k, d in layout().items():
        if only and k not in only: continue
        print('PLATE>', k); o = build('FP_' + k, d, bvh, NB, mats); built[k] = o            # FP_ prefix: never collides with skeleton names
        for cc in o.users_collection: cc.objects.unlink(o)
        c.objects.link(o); print('PLATE', k, 'on', d['part'], 'nodes', o['nodes'], 'verts', len(o.data.vertices))
        if d['part'] in sk: o.parent = sk[d['part']]; o.matrix_parent_inverse = Matrix.Identity(4)
    keyframe_all(sk, fr)
    render_setup(); sh = bpy.context.scene.display.shading; sh.light = 'MATCAP'
    marks = {m.name: m.frame for m in bpy.context.scene.timeline_markers}
    for k, loc in CAMS.items(): render(camera(k, loc), os.path.join(OUT, f'plates_{k}.png'), 1)
    for st in ('smile', 'surprise', 'talk3', 'angry'):
        render(bpy.data.objects['three_q'], os.path.join(OUT, f'plates_three_q_{st}.png'), marks[st])
    cl = camera('close', (190, 300, -60), target=(10, 20, -75), lens=55)
    render(cl, os.path.join(OUT, 'plates_close_rest.png'), 1); render(cl, os.path.join(OUT, 'plates_close_smile.png'), marks['smile'])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'plates.blend')); print('DONE')
