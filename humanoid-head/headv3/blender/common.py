"""shared Blender helpers (run inside Blender). 1 Blender unit = 1 mm."""
import bpy, json, os, math
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'out', 'blender'); os.makedirs(OUT, exist_ok=True)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene; s.unit_settings.system = 'METRIC'; s.unit_settings.scale_length = 0.001; s.unit_settings.length_unit = 'MILLIMETERS'
    return s

def mat(name, rgb, rough=0.6):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1.0); m.roughness = rough; return m

def coll(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    return c

def import_skeleton(dark=(0.05, 0.05, 0.055)):
    """current rig.py preview meshes (rig_mesh, same as skel_check); STL=1: the last Fusion STL export (out/head)"""
    c = coll('Skeleton'); m = mat('skeleton', dark, 0.5); objs = {}
    if not os.environ.get('STL'):
        import rig_mesh
        for n, o in rig_mesh.build().items():
            for cc in o.users_collection: cc.objects.unlink(o)
            c.objects.link(o); o.data.materials.append(m); objs[n] = o
        return objs
    d = os.path.join(HERE, 'out', 'head')
    for f in sorted(os.listdir(d)):
        if not f.endswith('.stl'): continue
        bpy.ops.wm.stl_import(filepath=os.path.join(d, f))
        o = bpy.context.selected_objects[0]; o.name = f[:-4]
        for cc in o.users_collection: cc.objects.unlink(o)
        c.objects.link(o); o.data.materials.append(m); objs[o.name] = o
    return objs

def anim():
    return json.load(open(os.path.join(HERE, 'out', 'blender_anim.json')))['frames']

def anim_dense():
    d = json.load(open(os.path.join(HERE, 'out', 'blender_anim.json'))); return d.get('dense') or d['frames']

def keyframe_all(objs, frames, step=None):
    """one key per frame (dense frames from export_anim: the rig is solved at every frame), CONSTANT interpolation: every
    part's origin is the world origin, so Blender's own loc/rot blending would swing parts off their pivots"""
    step = step or (1 if len(frames) > 100 else 10)
    for i, fr in enumerate(frames):
        f = 1 + i * step
        for n, o in objs.items():
            M = fr['M'].get(n)
            o.matrix_world = Matrix(M) if M else Matrix.Identity(4)
            o.rotation_mode = 'QUATERNION'
            o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)
        if fr.get('name'): bpy.context.scene.timeline_markers.new(fr['name'], frame=f)
    for o in objs.values():
        ad = o.animation_data
        if not ad or not ad.action: continue
        fcs = ad.action.fcurves if hasattr(ad.action, 'fcurves') else [fc for l in ad.action.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves]
        for fc in fcs:
            for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
    s = bpy.context.scene; s.frame_start, s.frame_end = 1, 1 + (len(frames) - 1) * step

def nodes():
    return json.load(open(os.path.join(HERE, 'out', 'face_nodes.json')))['nodes']

def camera(name, loc, target=(0, 0, -40), lens=60):
    cam = bpy.data.cameras.new(name); cam.lens = lens; cam.clip_end = 5000
    o = bpy.data.objects.new(name, cam); bpy.context.scene.collection.objects.link(o)
    o.location = loc; d = Vector(target) - Vector(loc); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); return o

def render_setup(w=1100, h=1100):
    s = bpy.context.scene; s.render.engine = 'BLENDER_WORKBENCH'
    sh = s.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'BOTH'
    sh.show_shadows = True; sh.show_specular_highlight = True
    s.render.resolution_x, s.render.resolution_y = w, h; s.render.film_transparent = False
    world = bpy.data.worlds.new('w'); s.world = world; world.color = (0.75, 0.77, 0.8)

def render(cam, path, frame=None):
    s = bpy.context.scene; s.camera = cam
    if frame is not None: s.frame_set(frame)
    s.render.filepath = path; bpy.ops.render.render(write_still=True)

CAMS = dict(front=(0, 620, -40), three_q=(420, 430, 10), side=(620, 0, -40), low=(300, 450, -260))

def print_meshes(SK):
    """pictures show the parts as they print: every skeleton object that has an exported STL (out/print/skeleton) gets that mesh, with its screw holes,
    pin and rod bores, pockets. The scene's own meshes skip drilled holes (blender/rig_mesh.py). STLs are in the rest-pose head frame; a part whose STL
    does not sit where the scene part sits is left alone and reported."""
    from mathutils import Vector
    bpy.context.scene.frame_set(0); bpy.context.view_layer.update(); used, off = 0, []
    for n, o in SK.items():
        f = os.path.join(HERE, 'out', 'print', 'skeleton', n + '.stl')
        if not os.path.exists(f): continue
        bpy.ops.wm.stl_import(filepath=f); t = bpy.context.selected_objects[0]
        c0 = sum((o.matrix_world @ Vector(c) for c in o.bound_box), Vector()) / 8; c1 = sum((Vector(c) for c in t.bound_box), Vector()) / 8
        if (c0 - c1).length > 3.0: off.append((n, round((c0 - c1).length, 1))); bpy.data.objects.remove(t); continue
        me = t.data; me.transform(o.matrix_world.inverted()); bpy.data.objects.remove(t)
        for p in me.polygons: p.use_smooth = False
        o.data = me; used += 1
    print('PRINTMESH used', used, 'of', len(SK), 'not matching', off, 'no STL', sorted(n for n in SK if not os.path.exists(os.path.join(HERE, 'out', 'print', 'skeleton', n + '.stl'))))

def detailed_servos(SK):
    """pictures: every Servo_ object gets a drawn servo in place of the plain block: case with its cover seams, ears with their screw holes,
    gear-case boss and idler bump, splined output shaft, hub, case screws and the cable stub. Sizes from rig.MICRO_MM / rig.BIG_MM, pose from rig.servo_frame."""
    import math, bmesh, sys
    from mathutils import Vector, Matrix
    if HERE not in sys.path: sys.path.insert(0, HERE)
    import rig
    bpy.context.scene.frame_set(0); bpy.context.view_layer.update(); done, off = 0, []
    def box(bm, o, u, v, w, ur, vr, wr):
        P = [bm.verts.new(o + u * a + v * b + w * c) for c in wr for a, b in ((ur[0], vr[0]), (ur[1], vr[0]), (ur[1], vr[1]), (ur[0], vr[1]))]
        for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): bm.faces.new([P[i] for i in f])
    def cyl(bm, c0, c1, r, n=32, teeth=0, depth=0.0):
        a = (c1 - c0).normalized(); u = a.orthogonal().normalized(); v = a.cross(u); m = n if not teeth else teeth * 4
        def rad(i): return r - (depth if teeth and (i % 4) >= 2 else 0.0)
        R = [[bm.verts.new(c + (u * math.cos(2 * math.pi * i / m) + v * math.sin(2 * math.pi * i / m)) * rad(i)) for i in range(m)] for c in (c0, c1)]
        bm.faces.new(R[0][::-1]); bm.faces.new(R[1])
        for i in range(m): bm.faces.new([R[0][i], R[0][(i + 1) % m], R[1][(i + 1) % m], R[1][i]])
    def to_obj(bm, name):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
    def cut(t, tools):
        for tl in tools:
            md = t.modifiers.new('b', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = tl; md.solver = 'EXACT'
            with bpy.context.temp_override(object=t, active_object=t, selected_objects=[t]): bpy.ops.object.modifier_apply(modifier=md.name)
            bpy.data.objects.remove(tl)
    for n in rig.SERVOS:
        big = rig.SERVO_KIND.get(n) is rig.BIG; k = rig.BIG_MM if big else rig.MICRO_MM
        S, w, u, v = rig.servo_frame_mm(n); S, w, u, v = Vector(S), Vector(w), Vector(u), Vector(v)
        L, W, H, tip = k['L'], k['W'], k['H'], k['tip']; a0, a1 = -k['shaft_off'], L - k['shaft_off']; e = (k['ear_span'] - L) / 2; B = S - w * tip; hw_ = W / 2
        cap, top, g = (9.0, 12.0, 0.35) if big else (4.5, 6.5, 0.25)           # bottom cover, top cover heights; seam groove
        bm = bmesh.new()
        box(bm, B, u, v, w, (a0, a1), (-hw_, hw_), (0.0, cap - g)); box(bm, B, u, v, w, (a0 + g, a1 - g), (-hw_ + g, hw_ - g), (cap - g, cap))                    # bottom cover + seam
        box(bm, B, u, v, w, (a0, a1), (-hw_, hw_), (cap, H - top)); box(bm, B, u, v, w, (a0 + g, a1 - g), (-hw_ + g, hw_ - g), (H - top, H - top + g))             # middle + seam
        box(bm, B, u, v, w, (a0, a1), (-hw_, hw_), (H - top + g, H))                                                                                           # top cover
        for a in (a0 + 2.2, a1 - 2.2):                                                                                                                         # 4 case screws under the base
            for b in (-hw_ + 2.2, hw_ - 2.2): cyl(bm, B + u * a + v * b - w * 0.25, B + u * a + v * b + w * 0.1, 1.5 if big else 1.0, 12)
        tb = B + w * H; br = min(hw_ - 0.3, 9.5 if big else 5.9); bh = (tip - H) * 0.7                                                                         # gear-case boss round the shaft
        cyl(bm, tb - w * 0.1, tb + w * bh, br); 
        if not big: cyl(bm, tb + u * 6.0 - w * 0.1, tb + u * 6.0 + w * bh, 2.6, 20)                                                                            # MG90S idler bump
        cyl(bm, tb + w * (bh - 0.1), S, 2.95 if big else 2.4, teeth=25 if big else 20, depth=0.3)                                                             # splined shaft
        cyl(bm, S, S + w * k.get('horn_t', 2.5), k.get('horn_r', 6.0), 40); cyl(bm, S + w * (k.get('horn_t', 2.5) - 0.1), S + w * (k.get('horn_t', 2.5) + 0.6), 2.6 if big else 1.9, 16)   # hub + horn screw head
        ce = B + u * (a0 - 0.1) + w * (1.6 if big else 1.2)                                                                                                     # cable: strain relief + 3 wires, shaft end, at the base
        box(bm, ce, -u, v, w, (0.0, 2.5), (-2.4, 2.4), (-0.9, 0.9))
        for j in (-1, 0, 1): cyl(bm, ce - u * 2.4 + v * (j * 1.3), ce - u * 9.0 + v * (j * 1.3), 0.6, 10)
        body = to_obj(bm, 'sv'); bm = bmesh.new(); box(bm, S, u, v, w, (a0 - e, a1 + e), (-hw_, hw_), k['ear_w']); ear = to_obj(bm, 'ear'); tools = []
        zc = (k['ear_w'][0] - 1.0, k['ear_w'][1] + 1.0)
        if big:
            eh = (k['hole_span'] - L) / 2; pts = [(a, b, 2.2) for a in (a0 - eh, a1 + eh) for b in (-5.0, 5.0)]
        else: pts = [(a0 - e / 2, 0.0, 1.1), (a1 + e / 2, 0.0, 1.1)]
        for a, b, r in pts:
            t = bmesh.new(); cyl(t, S + u * a + v * b + w * zc[0], S + u * a + v * b + w * zc[1], r, 24); tools.append(to_obj(t, 'h'))
        cut(ear, tools); bm = bmesh.new(); bm.from_mesh(body.data); bm.from_mesh(ear.data); bpy.data.objects.remove(body); bpy.data.objects.remove(ear)
        base = bm
        for sfx, mir in (('', False),) if n in rig.CENTRAL else (('_L', False), ('_R', True)):
            o = SK.get('Servo_' + n + sfx)
            if o is None: continue
            b2 = base.copy()
            if mir: b2.transform(Matrix.Scale(-1.0, 4, Vector((1, 0, 0)))); bmesh.ops.reverse_faces(b2, faces=b2.faces[:])
            c0 = sum((o.matrix_world @ Vector(c) for c in o.bound_box), Vector()) / 8; X_ = [x.co for x in b2.verts]; c1 = Vector([(min(q[i] for q in X_) + max(q[i] for q in X_)) / 2 for i in range(3)])
            if (c0 - c1).length > 6.0: off.append((n + sfx, round((c0 - c1).length, 1))); b2.free(); continue
            b2.transform(o.matrix_world.inverted()); me = bpy.data.meshes.new('Servo_' + n + sfx + '_d'); b2.to_mesh(me); b2.free(); o.data = me; done += 1
        base.free()
    print('SERVOMESH detailed', done, 'not matching', off)
