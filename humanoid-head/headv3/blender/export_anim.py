"""python3 blender/export_anim.py -> out/blender_anim.json
Frames for the Blender skeleton: rest, each servo axis at its limits, the 10-state sweep grid, a talk/smile cycle.
Each frame: state + {component name: 4x4 world matrix (mm)} (rest pose = identity, STLs are exported at rest)."""
import json, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
import rig

def states():
    R = rig.RANGE; out = [('rest', {})]
    for k, (lo, hi) in R.items(): out += [(f'{k}_lo', {k: lo}), (f'{k}_hi', {k: hi})]
    ns = {}; exec(open(os.path.join(HERE, 'sweep_run.py')).read().split('def sweep_run')[0], ns)
    out += [(f'grid{i}', s) for i, s in enumerate(ns['grid'](R))]
    J = R['jaw'][1]
    out += [('talk1', dict(jaw=0.4 * J, lip_up=-8, lip_c=8, gum=-9, smile=9)), ('talk2', dict(jaw=0.15 * J, lip_up=10, lip_c=-6)),
            ('talk3', dict(jaw=0.7 * J, lip_up=-12, lip_c=12, gum=-12, smile=12)),
            ('smile', dict(smile=30, gum=-24, lip_up=14, lip_c=-10, jaw=0.35 * J, blink=0.4, nose=8)),
            ('surprise', dict(brow=12, brow_c=25, jaw=0.9 * J, lip_up=-15, lip_c=12)),
            ('frown', dict(brow=-12, brow_c=-18, smile=-8, lip_up=10, lip_c=-10)),
            ('angry', dict(brow_c=-18, brow=12, nose=8, lip_up=20, gum=22, blink=0.4))]
    return out

if __name__ == '__main__':
    fr = []
    for name, st in states():
        T = rig.poses(st); fr.append(dict(name=name, state=st, M={k: [list(r) for r in M] for k, M in T.items()}))
    # dense: the rig solved at every in-between frame (servo angles interpolated). Blender must NOT interpolate the parts'
    # matrices itself: their origins are the world origin, so loc/rot blending drifts every part off its pivot between keys.
    SUB = 8; dense = []; ks = states(); full = lambda st: dict(rig.REST, **st)
    for i, (name, st) in enumerate(ks):
        a = full(st); b = full(ks[i + 1][1]) if i + 1 < len(ks) else a
        for j in range(SUB if i + 1 < len(ks) else 1):
            t = j / SUB; sj = {k: a[k] + (b[k] - a[k]) * t for k in a}
            T = rig.poses(sj); dense.append(dict(name=name if j == 0 else '', M={k: [list(r) for r in M] for k, M in T.items()}))
    p = os.path.join(HERE, 'out', 'blender_anim.json'); json.dump(dict(units='mm', frames=fr, dense=dense), open(p, 'w'))
    print(len(fr), 'key frames,', len(dense), 'dense frames ->', p)
