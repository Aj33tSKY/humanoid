"""Blender -b out/gen/plates_tripo_rig.blend --python blender/static_hits.py
Rest-pose check of EVERY plate against EVERY skeleton part, its own carrier included (check_plates skips a plate's own carrier).
A plate's own screw seats (within 9 mm of a node) are not counted. Prints plate, part, points inside, worst depth, where."""
import bpy, json, os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); dg = bpy.context.evaluated_depsgraph_get()
N = [Vector(m['new']) for m in json.load(open(os.path.join(H, 'out', 'gen', 'static_nodes.json')))]
try:
    import node_moves; N += [Vector(m['new']) for m in node_moves.MOVES if 'new' in m]
except Exception as e: print('SH nodes', e)
fn = json.load(open(os.path.join(H, 'out', 'face_nodes.json')))
for k in ('nodes', 'nodes_raw'):
    N += [Vector(n['front_centre']) for n in fn.get(k, [])]
kd = KDTree(len(N))
for i, p in enumerate(N): kd.insert(p, i)
kd.balance(); SK = []
def _odd(bv, p, d):
    c = 0; q = p.copy()
    for _ in range(40):
        h = bv.ray_cast(q, d)
        if h[0] is None: break
        c += 1; q = h[0] + d.normalized() * 1e-3
    return c % 2 == 1
for o in bpy.data.objects:
    if o.type != 'MESH' or o.name.startswith('GP_') or not o.visible_get(): continue
    me = o.evaluated_get(dg).to_mesh(); W = o.matrix_world
    if len(me.polygons) < 4: continue
    V = [W @ v.co for v in me.vertices]; lo = Vector([min(v[i] for v in V) for i in range(3)]); hi = Vector([max(v[i] for v in V) for i in range(3)])
    SK.append((o.name, BVHTree.FromPolygons(V, [p.vertices[:] for p in me.polygons]), lo, hi))
bad = 0
for o in sorted(bpy.data.objects, key=lambda o: o.name):
    if not o.name.startswith('GP_') or o.type != 'MESH': continue
    P = [o.matrix_world @ v.co for v in o.evaluated_get(dg).to_mesh().vertices]; P = [p for p in P if not kd.find_range(p, 9.0)]
    for name, bv, lo, hi in SK:
        n = 0; worst = (0.0, None)
        for p in P:
            if any(p[i] < lo[i] - 1 or p[i] > hi[i] + 1 for i in range(3)): continue
            h = bv.find_nearest(p, 15.0)
            if h[0] is None or (p - h[0]).dot(h[1]) >= 0: continue
            if sum(1 for d in (Vector((1, 0.13, 0.07)), Vector((-0.11, 1, 0.05)), Vector((0.09, -0.06, 1))) if _odd(bv, p, d)) < 2: continue
            d = (p - h[0]).length
            if d > 0.3:
                n += 1
                if d > worst[0]: worst = (round(d, 2), tuple(round(c) for c in p))
        if n: bad += 1; print('SH', o.name[3:], name, 'points', n, 'worst', worst)
print('SH pairs', bad)
