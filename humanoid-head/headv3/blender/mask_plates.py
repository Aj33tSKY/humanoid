"""Chiseled mask pieces (reference Valentine/Husk, frames 17.20.14 / 17.20.40 / 17.21.06): each piece is a SOLID, not a sheet.
  key points = outline corners (+ outline samples) and sculpt points (x, z, dy): each sits on the target skin, pushed toward the
               viewer by the piece's layer `lift` + its own dy (ridges +, leaned areas -);
  solid      = convex hull of the key points and the same points pushed back by the thickness -> planar facets, crisp creases;
  piece      = solid INTERSECT the outline prism (lines / 3-pt arcs / fillets, front or side view), 0.5 mm edge break, posts.
Blender -b --factory-startup --python blender/mask_plates.py [-- names]  -> out/blender/plates.blend + mask_*.png
check_plates.py / mech_update.py (rank lifts -> out/blender/mech_lift.json) run unchanged."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, math, json
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from common import *
from mech_plates import outline, pip, ray, skin_bvh, mesh_obj, EYE, RANK, LIFTX, base

T = 3.0
EX = EYE[0]
P = dict(
 # ---- forehead: centre plate under two brow wings; the wings' lower edge is a heavy brow overhang
 BrowC=dict(part='BrowCSlider', lift=0.5, crease=3, depth=5, f=[(0, 84, 0), (-30, 72, 0), (30, 72, 0), (0, 58, 0), (0, 36, 0.5)],
     o=[(-80, 93, 4), (80, 93, 4), ('arc', (40, 74), (13, 26, 1.5)), (-13, 26, 1.5), ('arc', (-40, 74), (-80, 93, 4))]),
 Brow_L=dict(part='BrowSlider_L', lift=4.5, crease=5, f=[(14, 36, 1.5), (EX, 36, 3.0), (72, 32, 1.5), (30, 60, 0), (52, 76, 0), (78, 56, 0)],
     o=[(7, 27, 1), ('arc', (EX, 31.5), (82, 26, 3)), (88, 60, 8), (80, 93, 4), ('arc', (50, 84), (25, 67, 6)), ('arc', (12, 50), (7, 27, 1))]),
 # brow crescent (Eyebrow lever) with a hidden tongue up behind the wing to the existing node
 Eyebrow_L=dict(part='Eyebrow_L', lift=3.5, crease=14, depth=7, f=[(20, 16, 1.0), (EX, 21, 2.0), (63, 15, 1.0), (EX, 13, 0.5), (38, 38, -2.0)],
     o=[(12, 16, 1.5), ('arc', (24, 25.5), (31, 27, 1)), (31, 46, 4), (46, 46, 4), (46, 27.5, 1), ('arc', (60, 24.5), (71, 14, 3)), (67, 8, 1.0), ('arc', (EX + 2, 15.5), (13, 10.5, 1.5))]),
 Temple_L=dict(part='Forehead', view='side', lift=0.0, crease=4, f=[(5, 24, 0), (2, 0, 0), (-10, 22, 0)],
     o=[(9, 32, 3), ('arc', (10, 12), (5, -6, 3)), (-8, -9, 4), (-16, 6, 6), (-10, 36, 5)]),
 # ---- eye / cheek: under-eye roll, cheekbone column with a ridge, two bands with spines, mouth corner, side leaf
 UnderEye_L=dict(part='Cheek_L', lift=2.0, crease=10, f=[(24, -11, 0), (EX, -20, 0.5), (63, -13, 0)],
     o=[(14, -6, 1), ('arc', (EX, -12.5), (71, -7, 1.5)), ('arc', (EX + 4, -31), (14, -6, 1))]),
 Zygoma_L=dict(part='Cheek_L', lift=2.0, crease=12, f=[(70, -24, 1.5), (87, -27, 0.5), (86, -52, 0), (68, -45, 0)],
     o=[(60, -29, 2), ('arc', (68, -20), (75, -13, 2)), (91, -17, 5), (95, -58, 6), (89, -65, 2), (58, -49, 2)]),
 SmileUp_L=dict(part='SmileUp_L', lift=2.0, crease=10, f=[(30, -36, 0.5), (55, -48, 0.5), (78, -61, 0.5), (28, -44, 0), (53, -57, 0), (76, -70, 0)],
     o=[(19, -30, 2), (84, -63, 3), (78, -75, 3), (19, -45, 2)]),
 SmileLow_L=dict(part='SmileLow_L', lift=2.0, crease=10, f=[(28, -53, 0.5), (52, -65, 0.5), (71, -79, 0.5), (26, -61, 0), (50, -74, 0), (56, -94, 0)],
     o=[(16, -46, 2), (75, -78, 3), (68, -88, 3), (60, -101, 3), (51, -101, 3), (51, -88, 2), (17, -64, 2)]),
 SideCheek_L=dict(part='SmileArm_L', view='side', lift=-1.0, crease=3, f=[(0, -68, 0), (-14, -96, 0), (-26, -72, 0)],
     o=[(8, -56, 4), (12, -80, 6), (2, -106, 6), (-22, -110, 5), (-34, -88, 6), (-26, -58, 6)]),
 MouthCorner_L=dict(part='GumUpper_L', lift=1.0, crease=12, f=[(42, -106, 0), (50, -118, 0)],
     o=[(35, -99, 2), (48, -104, 2), (58, -112, 3), (53, -126, 3), (37, -122, 3), (32, -108, 2)]),
 # ---- nose: bridge with a ridge and flat flanks, tip block with a front facet, wing facets and an underside
 NoseBridge=dict(part='NoseBridge', lift=1.0, crease=16, f=[(-7, -8, 0), (7, -8, 0), (-9, -27, 0), (9, -27, 0)],
     o=[(-8, 6, 2), (8, 6, 2), (13, -26, 3), (14, -33, 2), (-14, -33, 2), (-13, -26, 3)]),
 NoseTip=dict(part='NoseTip', lift=1.0, depth=3.5, crease=22, f=[(0, -40, 0), (-10, -50, 0), (10, -50, 0), (0, -52, 0.5), (0, -59, 0)],
     o=[(-9, -36, 2), (9, -36, 2), (14, -45, 3), (13, -55, 3), (7, -60, 2), (-7, -60, 2), (-13, -55, 3), (-14, -45, 3)]),
 # ---- mouth: faceted lip blocks, chin cup, jaw sides
 LipUpC=dict(part='LipUpLever', lift=1.0, crease=10, f=[(-4, -72, 0), (4, -72, 0), (0, -86, 0)],
     o=[(-7.5, -63, 1.5), (7.5, -63, 1.5), (7.5, -89.5, 1.5), (-7.5, -89.5, 1.5)]),
 LipUp_L=dict(part='LipUpLever', lift=1.0, crease=10, f=[(15, -70, 0), (21, -83, 0)],
     o=[(9.5, -63, 1.5), (21, -64, 2.5), (28, -88, 2), (9.5, -89.5, 1.5)]),
 LipLowC=dict(part='LipCLever', lift=1.0, crease=14, f=[(0, -101, 0), (0, -111, 0)],
     o=[(-7.5, -97, 1.5), (7.5, -97, 1.5), (7.5, -114, 1.5), (-7.5, -114, 1.5)]),
 LipLow_L=dict(part='LipCLever', lift=1.0, crease=12, f=[(14, -101, 0), (17, -109, 0)],
     o=[(9.5, -97, 1.5), (27, -97.5, 2), (22, -110, 3), (9.5, -114, 1.5)]),
 Chin=dict(part='Jaw', lift=1.5, crease=12, f=[(-12, -128, 0), (12, -128, 0), (0, -144, 1.0), (-17, -150, 0), (17, -150, 0), (0, -160, 0)],
     o=[(-24, -119, 4), (24, -119, 4), (30, -138, 6), (20, -163, 8), (-20, -163, 8), (-30, -138, 6)]),
 JawSide_L=dict(part='Jaw', view='side', lift=0.0, crease=3, f=[(-14, -124, 0), (-32, -140, 0), (-4, -146, 0)],
     o=[(-28, -112, 4), (2, -118, 4), (6, -140, 6), (-10, -160, 6), (-48, -150, 6), (-52, -124, 6)]),
)

def halfspace_poly(planes, lo, hi):
    """convex polytope: box [lo, hi] cut by planes (point p, outward normal n): keeps (x - p).n <= 0"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector([lo[i] + (v.co[i] + 0.5) * (hi[i] - lo[i]) for i in range(3)])
    for p, n in planes:
        g = bm.verts[:] + bm.edges[:] + bm.faces[:]
        r = bmesh.ops.bisect_plane(bm, geom=g, plane_co=p, plane_no=n, clear_outer=True)
        ed = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
        if ed: bmesh.ops.holes_fill(bm, edges=ed, sides=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm

def inset(C, w):
    """outline offset inward by w (dense closed polyline, CCW or CW)"""
    n = len(C); area = 0.5 * np.sum(C[:, 0] * np.roll(C[:, 1], -1) - np.roll(C[:, 0], -1) * C[:, 1]); sg = 1 if area > 0 else -1
    t = np.roll(C, -1, 0) - np.roll(C, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9
    nin = sg * np.stack([-t[:, 1], t[:, 0]], 1); Ci = C + nin * w
    from mech_plates import pip
    keep = np.array([np.min(np.linalg.norm(C - q, axis=1)) > w * 0.8 for q in Ci]) & pip(Ci, C)
    Ci = Ci[keep]; return Ci[::2] if len(Ci) > 20 else None

def solid(name, d, sbvh, view):
    from mech_plates import pip
    C = outline(d['o']); lift = d.get('lift', 0.0) + LIFTX.get(base(name[3:]), 0.0); _, e = ray(view, 0, 0)
    lo, hi = C.min(0), C.max(0); G = np.mgrid[lo[0]:hi[0]:1.5, lo[1]:hi[1]:1.5].reshape(2, -1).T; G = G[pip(G, C)]
    S, Q = [], []
    for a, b in G:
        h = sbvh.ray_cast(ray(view, a, b)[0], e, 600)
        if h[0] is not None: S.append(np.array(h[0])); Q.append((a, b))
    S, Q = np.array(S), np.array(Q); seeds = np.array([(a, b) for a, b, _ in d['f']])
    lab = np.argmin(((Q[:, None, :] - seeds[None]) ** 2).sum(-1), 1); ctr3 = S.mean(0); E = -np.array(e)
    fr, bk = [], []
    for i, (a, b, dy) in enumerate(d['f']):
        P = S[lab == i]
        if len(P) < 6: P = S[np.argsort(((Q - seeds[i]) ** 2).sum(1))[:40]]
        c = P.mean(0); w, V = np.linalg.eigh(np.cov((P - c).T)); n = V[:, 0] * (1 if V[:, 0] @ E > 0 else -1)
        t = c - ctr3; t = t - n * (t @ n)
        if np.linalg.norm(t) > 1e-6: n = n + math.tan(math.radians(d.get('crease', 0.0))) * t / np.linalg.norm(t); n /= np.linalg.norm(n)
        off = np.max((P - c) @ n) + lift + dy + T; p = c + n * off
        fr.append((Vector(p), Vector(n))); bk.append((Vector(p - n * T), Vector(n)))
    D = d.get('depth', 5.0); W = 2.5
    big = np.vstack([S.min(0), S.max(0)]); lo3 = big[0] - 60; hi3 = big[1] + 60
    def poly(pl, k, pad=0): return mesh_obj(k, halfspace_poly(pl, lo3 - pad, hi3 + pad))
    def prism(Cc, k):
        bm = bmesh.new(); vin, vout = [], []
        for a, b in Cc:
            oo, _ = ray(view, a, b); vin.append(bm.verts.new(oo + e * 450)); vout.append(bm.verts.new(oo - e * 50))
        n_ = len(Cc)
        for i in range(n_):
            j = (i + 1) % n_; bm.faces.new((vin[i], vin[j], vout[j], vout[i]))
        bm.faces.new(vin[::-1]); bm.faces.new(vout)
        bmesh.ops.triangulate(bm, faces=bm.faces[:]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return mesh_obj(k, bm)
    def apply(o, op, ob):
        m = o.modifiers.new('b', 'BOOLEAN'); m.operation = op; m.object = ob; m.solver = 'EXACT'
        bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='b'); bpy.data.objects.remove(ob)
    ENV[name] = (fr, view, C, lo3, hi3)
    A = poly(fr, 'A')
    apply(A, 'DIFFERENCE', poly([(p - n * (D - T), n) for p, n in bk], 'B', 5))      # face + skirt, D deep in all
    apply(A, 'INTERSECT', prism(C, 'pr'))
    hf = [min(((Vector(q3) - p) .dot(n)) / max(-e.dot(n), 0.05) for p, n in fr) for q3 in S]   # envelope height above skin, along the view
    cap = min(float(np.array(S[i]) @ E) + h for i, h in enumerate(hf)) - D - 1.0              # back cap: nothing deeper than D below the lowest front
    apply(A, 'DIFFERENCE', poly([(Vector(list(np.array(E) * cap)), Vector(list(-E)))], 'cap', 8))
    Ci = inset(C, W)
    if d.get('hollow') and Ci is not None and D > T + 0.5:
        core = poly(bk, 'core', 3); apply(core, 'INTERSECT', prism(Ci, 'pri')); apply(A, 'DIFFERENCE', core)   # hollow behind the face
    A.name = name; A.data.name = name; return A

SCREWS = []
ENV = {}
RELIEF, GROW = 1.5, 4.0
def relief(objs):
    """back relief: each piece loses whatever lies behind (front + RELIEF) of every lower-ranked piece it laps over"""
    rk = lambda n: RANK.get(base(n[3:]), 0)
    for top in objs:
        for bot in objs:
            if bot is top or rk(bot.name) >= rk(top.name): continue
            if {base(top.name[3:]), base(bot.name[3:])} <= {'LipUpC', 'LipUp', 'LipLowC', 'LipLow'}: continue
            bt = [top.matrix_world @ Vector(b) for b in top.bound_box]; bb = [bot.matrix_world @ Vector(b) for b in bot.bound_box]
            if any(max(v[i] for v in bt) < min(v[i] for v in bb) - 1 or max(v[i] for v in bb) < min(v[i] for v in bt) - 1 for i in range(3)): continue
            fr, view, C, lo3, hi3 = ENV[bot.name]
            R = mesh_obj('R', halfspace_poly([(p + n * RELIEF, n) for p, n in fr], lo3 - 10, hi3 + 10))
            G = C + (C - C.mean(0)) / (np.linalg.norm(C - C.mean(0), axis=1)[:, None] + 1e-9) * GROW
            pr = prism_of(G, view)
            m = R.modifiers.new('b', 'BOOLEAN'); m.operation = 'INTERSECT'; m.object = pr; m.solver = 'EXACT'
            bpy.context.view_layer.objects.active = R; bpy.ops.object.modifier_apply(modifier='b'); bpy.data.objects.remove(pr)
            n0 = len(top.data.vertices)
            m = top.modifiers.new('r', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = R; m.solver = 'EXACT'
            bpy.context.view_layer.objects.active = top; bpy.ops.object.modifier_apply(modifier='r'); bpy.data.objects.remove(R)
            if len(top.data.vertices) != n0: print('RELIEF', top.name, 'over', bot.name)

def prism_of(Cc, view):
    _, e = ray(view, 0, 0); bm = bmesh.new(); vin, vout = [], []
    for a, b in Cc:
        oo, _ = ray(view, a, b); vin.append(bm.verts.new(oo + e * 450)); vout.append(bm.verts.new(oo - e * 50))
    n_ = len(Cc)
    for i in range(n_):
        j = (i + 1) % n_; bm.faces.new((vin[i], vin[j], vout[j], vout[i]))
    bm.faces.new(vin[::-1]); bm.faces.new(vout)
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return mesh_obj('pr', bm)

def build(name, d, sbvh, NB):
    view = d.get('view', 'front'); o = solid(name, d, sbvh, view)
    pb = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get()); posts, rep = [], []
    for nd in NB.get(d['part'], []):
        p, nv = Vector(nd['front_centre']), Vector(nd['normal']).normalized()
        h = pb.ray_cast(p - nv * 30, nv, 90)
        if h[0] is None: rep.append('miss'); continue
        L = (h[0] - p).dot(nv); rep.append(round(L, 1))
        hf = pb.ray_cast(p + nv * 80, -nv, 160)
        if hf[0] is not None:
            bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=2.6, depth=1.0)
            sc = bpy.context.object; sc.matrix_world = Matrix.Translation(hf[0] - nv * 0.3) @ nv.to_track_quat('Z', 'Y').to_matrix().to_4x4()
            sc.name = 'SCREW_' + name; SCREWS.append((sc, d['part']))
        if L > 0.2:
            bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=4.5, depth=L + 0.8, location=(0, 0, (L + 0.8) / 2))
            c = bpy.context.object; c.matrix_world = Matrix.Translation(p) @ nv.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ c.matrix_world; posts.append(c)
    for s in bpy.context.selected_objects: s.select_set(False)
    for c in posts: c.select_set(True)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    if posts: bpy.ops.object.join()
    o['part'] = d['part']; o['nodes'] = len(rep)
    print('PLATE %-16s on %-13s verts %5d  posts %s' % (name, d['part'], len(o.data.vertices), rep)); return o

def mirrored(P):
    out = {}
    for k, d in P.items():
        out[k] = d
        if k.endswith('_L'):
            m = dict(d); m['part'] = d['part'][:-2] + '_R' if d['part'].endswith('_L') else d['part']
            def mx(it):
                if isinstance(it[0], str): return (it[0], (-it[1][0], it[1][1]), mx(it[2]))
                return (-it[0],) + tuple(it[1:])
            if d.get('view') == 'side': m['view'] = 'side_r'
            else: m['o'] = [mx(it) for it in d['o']]; m['f'] = [(-a, b, dy) for a, b, dy in d['f']]
            out[k[:-2] + '_R'] = m
    return out

if __name__ == '__main__':
    only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else None
    reset(); sbvh = skin_bvh(); sk = import_skeleton(); fr = anim()
    NB = {}
    for n in nodes(): NB.setdefault(n['part'], []).append(n)
    c = coll('Plates'); built = []
    for k, d in mirrored(P).items():
        if only and k not in only and k[:-2] + '_L' not in only: continue
        o = build('FP_' + k, d, sbvh, NB); built.append((o, d))
    relief([o for o, _ in built])
    for o, d in built:
        bv = o.modifiers.new('edge', 'BEVEL'); bv.width = 0.6; bv.segments = 2; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(50)
        k = o.name[3:]
        for cc in o.users_collection: cc.objects.unlink(o)
        c.objects.link(o)
        if d['part'] in sk: o.parent = sk[d['part']]; o.matrix_parent_inverse = Matrix.Identity(4)
    cs = coll('Screws')
    for sc, part in SCREWS:
        for cc in sc.users_collection: cc.objects.unlink(sc)
        cs.objects.link(sc)
        if part in sk: w = sc.matrix_world.copy(); sc.parent = sk[part]; sc.matrix_parent_inverse = Matrix.Identity(4); sc.matrix_world = w
    keyframe_all(sk, fr)
    render_setup(1200, 1200); sh = bpy.context.scene.display.shading; sh.color_type = 'OBJECT'; sh.show_object_outline = True
    sh.object_outline_color = (0.05, 0.05, 0.05); sh.light = 'STUDIO'; sh.studio_light = 'outdoor.sl' if 'outdoor.sl' in [s.name for s in bpy.context.preferences.studio_lights] else sh.studio_light
    for o_ in bpy.data.objects:
        if o_.type != 'MESH': continue
        o_.color = (0.86, 0.86, 0.84, 1) if o_.name.startswith('FP_') else (0.03, 0.03, 0.03, 1) if o_.name.startswith('SCREW_') else \
                   (0.95, 0.95, 0.96, 1) if o_.name.startswith(('Eye_', 'EyeCap_')) else (0.45, 0.46, 0.48, 1) if o_.name.startswith(('LidUp_', 'LidLow_')) else (0.07, 0.07, 0.075, 1)
    for o_ in bpy.data.objects:
        if o_.name.startswith('FP_'): bpy.context.view_layer.objects.active = o_; o_.select_set(True); bpy.ops.object.shade_flat(); o_.select_set(False)
    marks = {m.name: m.frame for m in bpy.context.scene.timeline_markers}
    cam = bpy.data.cameras.new('fo'); cam.type = 'ORTHO'; cam.ortho_scale = 300; fo = bpy.data.objects.new('fo', cam)
    bpy.context.scene.collection.objects.link(fo); fo.location = (0, 400, -30); fo.rotation_euler = (math.radians(90), 0, math.radians(180))
    render(fo, os.path.join(OUT, 'mask_front.png'), 1)
    render(camera('q', (300, 420, 20), target=(20, 0, -35), lens=60), os.path.join(OUT, 'mask_three_q.png'), 1)
    render(camera('q2', (-260, 380, 120), target=(0, 0, -30), lens=55), os.path.join(OUT, 'mask_three_q_r.png'), 1)
    render(camera('sd', (520, 60, -30), target=(0, 0, -30), lens=60), os.path.join(OUT, 'mask_side.png'), 1)
    for st in ('angry', 'smile'):
        if st in marks: render(bpy.data.objects['q'], os.path.join(OUT, f'mask_three_q_{st}.png'), marks[st])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'plates.blend')); print('DONE')
