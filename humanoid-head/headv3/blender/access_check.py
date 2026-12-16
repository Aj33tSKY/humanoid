"""Blender -b out/gen/plates_tripo_rig.blend --python blender/access_check.py   (after a Fusion export; ~15 s)
Tool room at every fastener, at the moment it is fitted: a straight column out of the head (screw: head radius for the screw's own
length, then the driver; pin: the pin) is walked until it meets a printed part (exported STLs) or a servo that is already in place.
Parts of the same joint count too (a wall of the part itself can stand in the way). -> out/access.json, rating per fastener:
open / short tool / L-key only / very tight / blocked (screws), fit earlier (a pin that cannot go in at its step)."""
import sys, os, json, glob, math; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import drc as D
T = {}
for f_ in sorted(glob.glob(os.path.join(HERE, 'out', 'print', 'skeleton', '*.stl'))):
    k_ = os.path.basename(f_)[:-4]; bpy.ops.wm.stl_import(filepath=f_); ob = bpy.context.selected_objects[0]; V = np.array([v.co[:] for v in ob.data.vertices])
    T[k_] = (BVHTree.FromPolygons([tuple(v) for v in V], [p.vertices[:] for p in ob.data.polygons]), V.min(0) - 0.1, V.max(0) + 0.1); bpy.data.objects.remove(ob)
bpy.context.scene.frame_set(0); bpy.context.view_layer.update()
for o in bpy.data.collections['Skeleton'].objects:
    if o.type == 'MESH' and o.name.startswith('Servo_'):
        V = np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices]); T[o.name] = (BVHTree.FromPolygons([tuple(v) for v in V], [p.vertices[:] for p in o.data.polygons]), V.min(0) - 0.1, V.max(0) + 0.1)
def inside(tr, q):
    for dv in (Vector((0.5377, 0.6917, 0.4821)), Vector((-0.3015, 0.3015, -0.9045))):
        n = 0; o = Vector(q)
        while n < 200:
            h = tr.ray_cast(o, dv)
            if h[0] is None: break
            n += 1; o = h[0] + dv * 1e-4
        if n % 2 == 0: return False
    return True
GRP = {n: p['group'] for n, p, _ in D.variants()}; FS = json.load(open(os.path.join(HERE, 'out', 'fasteners.json'))); out = []
multi = [f['p'] for f in FS if f['kind'] == 'M3 screw' and len(f['parts']) > 1]
HEAD, SCREW = 3.0, 14.0                                           # M3 head radius + 0.25; room to get an M3x10 into its hole at all
def rate(kind, free, need):
    if kind == 'pin': return 'open' if free >= need else 'fit earlier'
    lim = (SCREW, 25.0, 45.0, 80.0) if kind == 'M3 screw' else (10.0, 30.0, 30.0, 60.0)
    return 'blocked' if free < lim[0] else 'very tight' if free < lim[1] else 'L-key only' if free < lim[2] else 'short tool' if free < lim[3] else 'open'
for f in FS:
    if f.get('side') == '_R': continue
    if f['kind'] == 'M3 screw' and len(f['parts']) == 1 and (f['both'] or any(np.linalg.norm(np.array(f['p']) - np.array(q)) < 0.5 for q in multi)): continue   # spare / neck holes, and a second hole of a joint already listed
    mods = {D.module(x) for x in f['parts']}
    def ok_side(n): return f['side'] is None or n[-2:] not in ('_L', '_R') or n[-2:] == f['side']
    obst = [n for n in T if n in f['parts'] or (
            ((D.module(n) in mods and ok_side(n)) if f['bench'] else D.module(n) <= f['module'])
            and not (f['kind'] in ('servo ear screw', 'M3 screw') and D.module(n) in mods and GRP.get(n) == 'moving')
            and not (f['bench'] and D.bench_rank(n) < 99 and D.bench_rank(n) > max(D.bench_rank(x) for x in f['parts'])))]
    if f['kind'] == 'pin': obst = [n for n in obst if n not in f['parts']]                 # its own bores
    d = np.array(D.unit(f['d'])); e1 = np.cross(d, [0.31, 0.52, 0.79]); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1); tries = [(np.array(f['p']), d)]
    if f.get('both'): tries.append((np.array(f['a']), -d))
    best = (-1.0, [], None)
    for p0, dd in tries:
        free, who = 100.0, []
        for L in np.arange(0.5, 100.01, 1.0):
            r = HEAD if (f['kind'] == 'M3 screw' and L < SCREW) else f['r']
            pts = [p0 + dd * L] + [p0 + dd * L + (e1 * math.cos(a) + e2 * math.sin(a)) * r for a in np.arange(0, 6.28, 0.785)]
            who = sorted({n for n in obst for q in pts if (q >= T[n][1]).all() and (q <= T[n][2]).all() and inside(T[n][0], q)})
            if who: free = L - 0.5; break
        if free > best[0]: best = (free, who, (p0, dd))
    free, who, (p0, dd) = best; r_ = rate(f['kind'], free, f.get('need', 0.0))
    out.append(dict(kind=f['kind'], parts=f['parts'], module=D.MODULES[f['module']][0] if f['module'] < len(D.MODULES) else '?', bench=f['bench'], free=round(float(free), 1), rating=r_, blocked_by=who,
                    p=[round(float(x), 1) for x in p0], d=[round(float(x), 3) for x in dd], x2=f.get('side') == '_L'))
json.dump(out, open(os.path.join(HERE, 'out', 'access.json'), 'w'), indent=1)
import collections
print('ACCESS fasteners (left + centre):', len(out), dict(collections.Counter((o['kind'], o['rating']) for o in out)))
for o in sorted(out, key=lambda o: o['free']):
    if o['rating'] != 'open': print(f"ACCESS {o['rating']:11s} {o['kind']:16s} {'+'.join(o['parts'])[:34]:34s} room {o['free']:5.1f} mm, then {','.join(o['blocked_by'])[:30]:30s} at {o['p']}")
