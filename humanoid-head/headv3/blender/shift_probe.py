"""Blender -b out/gen/plates_tripo_rig.blend --python blender/shift_probe.py -- Plate:Carrier,... : how far out (+x, rest frame) a plate must sit to clear the skeleton in every pose"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from common import anim
fr = anim(); SK = {}
for o in bpy.data.collections['Skeleton'].objects:
    if o.name.startswith('_') or o.name.endswith('_R'): continue
    V = np.array([v.co[:] for v in o.data.vertices]); SK[o.name] = (BVHTree.FromPolygons([tuple(v) for v in V], [p.vertices[:] for p in o.data.polygons]), V.min(0), V.max(0))
def M(f, part): return np.array(f['M'][part]) if part in f['M'] else np.eye(4)
for a in sys.argv[sys.argv.index('--') + 1].split(','):
    pl, car = a.split(':'); o = bpy.data.objects['GP_' + pl + '_L']; P0 = np.array([v.co[:] for v in o.data.vertices])[::2]
    for dx in (0, 3, 6, 9, 12, 15):
        P = P0 + (dx, 0, 0); bad = {}
        for f in fr:
            Tc = M(f, car + '_L' if car + '_L' in f['M'] else car)
            for s, (b, lo, hi) in SK.items():
                if s in (car, car + '_L'): continue
                T = np.linalg.inv(M(f, s)) @ Tc; Q = P @ T[:3, :3].T + T[:3, 3]
                m = ((Q > lo - 1) & (Q < hi + 1)).all(1)
                n = sum(1 for q in Q[m] if b.find_nearest(Vector(q), 1.0)[0] is not None)
                if n: bad[s] = max(bad.get(s, 0), n)
        print('SHIFT', pl, 'on', car, 'dx', dx, 'pts<1mm', sum(bad.values()), bad)
