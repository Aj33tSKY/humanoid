"""Blender -b --python blender/pieces_check.py : every printed part must be ONE piece. Each part's solids (rig.py ops) are
built separately and linked where they really overlap; more than one group = a loose piece (a node off its arm, a cheek
with no tie). Hardware groups (pins, guide rods, servos) are skipped. Should print 0."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils.bvhtree import BVHTree
import rig_mesh; rig = rig_mesh.rig
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bad = []; n_parts = 0
for name, ops in rig_mesh.variants():
    if name.startswith(('HW_', 'Servo_')) or name in ('GuideRods',) or name.endswith('_R'): continue
    S = []
    for i, o in enumerate(ops):
        if rig_mesh.is_cut(o) or o['op'] == 'holes': continue
        ob = rig_mesh.solid(f'{name}.{i}', o)
        if ob is None or not len(ob.data.polygons): continue
        V = [(ob.matrix_world @ v.co)[:] for v in ob.data.vertices]; F = [p.vertices[:] for p in ob.data.polygons]
        S.append((i, o['op'], np.array(V), BVHTree.FromPolygons(V, F))); bpy.data.objects.remove(ob)
    if len(S) < 2: n_parts += 1; continue
    par = list(range(len(S)))
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    def inside(bv, p):                                         # ray parity: is p inside the closed solid?
        d = (0.5377, 0.6511, 0.5354); c = 0; q = np.array(p)
        for _ in range(60):
            h = bv.ray_cast(tuple(q), d)
            if h[0] is None: break
            c += 1; q = np.array(h[0]) + np.array(d) * 1e-4
        return c % 2 == 1
    for a in range(len(S)):
        for b in range(a + 1, len(S)):
            if find(a) == find(b): continue
            if (S[a][2].min(0) > S[b][2].max(0)).any() or (S[b][2].min(0) > S[a][2].max(0)).any(): continue
            if S[a][3].overlap(S[b][3]) or inside(S[b][3], S[a][2][0]) or inside(S[a][3], S[b][2][0]): par[find(a)] = find(b)
    groups = {}
    for k in range(len(S)): groups.setdefault(find(k), []).append(f'{S[k][0]}:{S[k][1]}')
    n_parts += 1
    if len(groups) > 1: bad.append((name, sorted(groups.values(), key=len)))
print(f'PIECES parts checked {n_parts}, in more than one piece: {len(bad)}')
for name, g in bad: print('PIECES  ', name, 'loose:', g[:-1])
