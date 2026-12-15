"""Blender -b --python blender/lid_cache.py        (once per skeleton change, ~15 s)
Exports the triangles of every part near the left eye, in model units, for each pan/tilt extreme -> out/gen/lid_tris.npz.
blender/lid_fast.py turns them into occupancy grids and searches lid mechanisms in seconds without Blender."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
import rig_mesh; rig = rig_mesh.rig
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
objs = rig_mesh.build(); SC = rig.SC; EX = rig.EX
LO = np.array([EX - 30.0, -90.0, -52.0]); HI = np.array([EX + 30.0, 28.0, 56.0])           # region around the left eye, model units
POSES = [dict(), dict(pan=-25), dict(pan=25), dict(tilt=-20), dict(tilt=20), dict(pan=25, tilt=20), dict(pan=-25, tilt=-20), dict(pan=25, tilt=-20), dict(pan=-25, tilt=20)]
TS = [rig.poses(dict(rig.REST, **d)) for d in POSES]; out = {}
for n, o in objs.items():
    if n.startswith('HW_') or n.endswith('_R'): continue
    me = o.data; me.calc_loop_triangles(); V = np.array([v.co[:] for v in me.vertices]) / SC
    F = np.array([t.vertices[:] for t in me.loop_triangles])
    if not len(F): continue
    Ms = [np.array(T.get(n, np.eye(4))) for T in TS]; uniq = [Ms[0]] + [M for M in Ms[1:] if not np.allclose(M, Ms[0])]
    tris = []
    for M in uniq:
        R = M[:3, :3]; t = M[:3, 3] / SC; W = V @ R.T + t; T3 = W[F]
        keep = ((T3.max(1) > LO) & (T3.min(1) < HI))[:, 1:].all(1); tris.append(T3[keep])      # any x: the winding count along x needs every crossing
    T3 = np.concatenate(tris)
    if len(T3): out[n] = T3.astype(np.float32)
np.savez_compressed(os.path.join(rig_mesh.HERE, 'out', 'gen', 'lid_tris.npz'), LO=LO, HI=HI, **out)
print('LIDCACHE parts', len(out), 'tris', sum(len(v) for v in out.values()))
