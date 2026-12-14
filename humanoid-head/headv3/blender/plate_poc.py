"""quality test: one cheekbone plate on the Cheek_L node, fully scripted (outline -> curved shell -> solidify -> rolled rim -> boss)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, math
from mathutils import Matrix, Vector
from common import *

def frame_at(node):
    z = Vector(node['normal']).normalized(); up = Vector((0, 0, 1))
    u = up.cross(z).normalized()            # horizontal, toward the face centre for the left side... sign handled by outline
    v = z.cross(u).normalized()
    M = Matrix((u, v, z)).transposed().to_4x4(); M.translation = Vector(node['front_centre']); return M

def catmull(pts, n=12):
    out = []; P = pts
    for i in range(len(P)):
        p0, p1, p2, p3 = P[i - 1], P[i], P[(i + 1) % len(P)], P[(i + 2) % len(P)]
        for k in range(n):
            t = k / n; t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in range(2)))
    return out

def shell(name, M, outline, Ru, Rv, lift=0.0, thick=2.5, cell=1.2, mat_=None):
    """smooth plate: outline (local u,v mm) filled, domed (radii Ru,Rv), thickened inward, rim rolled"""
    bm = bmesh.new(); vs = [bm.verts.new((x, y, 0)) for x, y in catmull(outline)]
    bm.faces.new(vs)
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=bm.edges[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    # uniform remesh-like density: subdivide the cap with a voxel remesh after a thin solidify is messy -> use grid fill via edge subdivide
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.delete(type='ONLY_FACE'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.fill_grid(span=max(2, int(len(outline) * 12 / 4)), use_interp_simple=False) if False else bpy.ops.mesh.edge_face_add()
    bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.mesh.subdivide(number_cuts=6); bpy.ops.mesh.vertices_smooth(factor=0.5, repeat=5)
    bpy.ops.object.mode_set(mode='OBJECT')
    for v in me.vertices:
        x, y = v.co.x, v.co.y
        v.co.z = lift - (x * x / (2 * Ru) + y * y / (2 * Rv))
    sol = o.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = thick; sol.offset = -1.0; sol.use_even_offset = True; sol.use_rim = True
    rm = o.modifiers.new('remesh', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = 0.3; rm.use_smooth_shade = True
    sm = o.modifiers.new('round', 'CORRECTIVE_SMOOTH'); sm.factor = 0.6; sm.iterations = 12; sm.smooth_type = 'LENGTH_WEIGHTED'; sm.use_only_smooth = True
    o.matrix_world = M
    if mat_: me.materials.append(mat_)
    bpy.ops.object.shade_smooth(); return o

def boss(name, M, thick=2.5, mat_=None):
    """hex locating boss on the back (6.2 AF x 0.8) + M3 clearance hole + counterbore on the front"""
    r = 6.2 / math.sqrt(3)
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=r, depth=0.8 + 0.6, location=(0, 0, -(0.8 + 0.6) / 2 + 0.6))
    b = bpy.context.object; b.name = name + '_boss'
    T = Matrix.Translation((0, 0, -0.6)) ; b.matrix_world = M @ Matrix.Translation((0, 0, -(0.8) / 2 + 0.3)) @ Matrix.Rotation(math.radians(0), 4, 'Z')
    return b

reset(); objs = import_skeleton(); fr = anim(); keyframe_all(objs, fr)
N = [n for n in nodes() if n['part'] == 'Cheek_L'][0]
M = frame_at(N)
light = mat('plate', (0.82, 0.82, 0.80), 0.7)
# outline: a cheekbone crescent, local mm (u -> toward the ear for Cheek_L, v up)
OUT_L = [(-30, 10), (-12, 16), (8, 14), (24, 8), (34, -2), (30, -12), (14, -12), (-4, -6), (-22, 0), (-34, 2)]
ca, sa = math.cos(math.radians(-28)), math.sin(math.radians(-28))
OUT_L = [(x * ca - y * sa, x * sa + y * ca) for x, y in OUT_L]          # sweep down toward the nose, like the reference
P = shell('CheekPlate_L', M @ Matrix.Translation((0, 0, 2.5)), OUT_L, 70.0, 140.0, mat_=light)
render_setup()
bpy.context.scene.display.shading.light = 'MATCAP'
for k, loc in dict(front=(0, 620, -40), three_q=(420, 430, 10), close=(230, 200, -10)).items():
    cam = camera(k, loc, target=(40, 0, -35) if k == 'close' else (0, 0, -40), lens=60 if k != 'close' else 50)
    render(cam, os.path.join(OUT, f'poc_{k}.png'), 1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'plate_poc.blend'))
print('DONE')
