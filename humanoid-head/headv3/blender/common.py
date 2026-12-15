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
