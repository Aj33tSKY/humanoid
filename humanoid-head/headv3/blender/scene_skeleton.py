"""Blender -b --python blender/scene_skeleton.py : posed + animated skeleton, node markers, preview renders -> out/blender/"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from mathutils import Matrix, Vector
from common import *
def preview_skeleton():
    """the current rig.py (fast preview meshes, same as skel_check) instead of the last Fusion STL export"""
    import rig_mesh
    c = coll('Skeleton'); m = mat('skeleton', (0.05, 0.05, 0.055), 0.5); objs = rig_mesh.build()
    for o in objs.values():
        for cc in o.users_collection: cc.objects.unlink(o)
        c.objects.link(o); o.data.materials.append(m)
    return objs
reset(); objs = import_skeleton() if os.environ.get('STL') else preview_skeleton(); fr = anim_dense(); keyframe_all(objs, fr)
# node markers: small orange hexes parented to their part (move with it)
c = coll('Nodes'); mk = mat('node', (1.0, 0.45, 0.05), 0.4)
for i, n in enumerate(nodes()):
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=9.0 * 1.2 / math.sqrt(3) * 0.98, depth=1.0)
    o = bpy.context.object; o.name = f"node_{i:02d}_{n['part']}"
    for cc in o.users_collection: cc.objects.unlink(o)
    c.objects.link(o); o.data.materials.append(mk)
    z = Vector(n['normal']).normalized(); x = Vector(n['hex_vertex_dir']).normalized(); y = z.cross(x)
    R = Matrix((x, y, z)).transposed().to_4x4(); R.translation = Vector(n['front_centre']) + z * 0.5
    o.matrix_world = R
    p = objs.get(n['part'])
    if p: o.parent = p; o.matrix_parent_inverse = Matrix.Identity(4)   # part is at identity at rest
render_setup()
for k, loc in CAMS.items():
    cam = camera(k, loc)
    render(cam, os.path.join(OUT, f'skel_{k}_rest.png'), 1)
cam = bpy.data.objects['three_q']
names = [m.name for m in bpy.context.scene.timeline_markers]
for nm in ('smile', 'surprise', 'jaw_hi'):
    f = next(m.frame for m in bpy.context.scene.timeline_markers if m.name == nm)
    render(cam, os.path.join(OUT, f'skel_three_q_{nm}.png'), f)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'skeleton.blend'))
print('DONE', len(objs), 'parts', len(nodes()), 'nodes')
