"""compare skeleton nodes with a uniformly-scaled human face: per node, how far its skin point (node + 4.5 along n) is from the human skin"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from face_fit import *
reset(); o, ex0 = load_base(); V0 = np.array([v.co[:] for v in o.data.vertices])
for s in (1.40, 1.50):
    mesh_set(o, V0 * s); bvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
    print(f'--- uniform scale {s}: human half-IPD {ex0*s:.1f} (ours 44.95)')
    for n in nodes():
        if n['part'].startswith('Gum_'): continue
        p, nv = np.array(n['front_centre']), np.array(n['normal']); nv /= np.linalg.norm(nv); sk = p + nv * STANDOFF
        h = bvh.ray_cast(Vector(sk + nv * 80), Vector(-nv), 200)
        # also y-only offset (depth) for front-facing nodes
        hy = bvh.ray_cast(Vector((sk[0], 300, sk[2])), Vector((0, -1, 0)), 600)
        dn = None if h[0] is None else float(np.dot(sk - np.array(h[0]), nv))
        dy = None if hy[0] is None else sk[1] - hy[0][1]
        print('  %-13s x%6.1f z%7.1f  skin_y %5.1f | human_y %s | too_far_out(normal) %s' % (n['part'], p[0], p[2], sk[1], 'miss' if hy[0] is None else '%5.1f' % hy[0][1], 'miss' if dn is None else '%+5.1f' % dn))
    P = profile(o); print('  human midline profile z:y ', ' '.join(f'{z}:{y:.0f}' for z, y in P if z % 6 == 0 and -170 < z < 100 and y > -10))
