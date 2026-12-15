"""python3 joint_check.py -> every pin joint stays together in every animation state.
Joints are found at rest: two parts whose pin holes (TAP/BUSH) share an axis. In each state both parts' axes are
transformed by their poses; the gap between the two axis lines (at the joint) must stay ~0, else that part is posed
without following its mate (an arm that 'swings around as if not connected')."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'blender'))
import rig
from export_anim import states
PIN = (round(rig.TAP, 3), round(rig.BUSH, 3))

def pins():
    out = []
    for p in rig.parts():
        vs = [(p['name'], p['ops'])] if p['side'] == 'C' else [(p['name'] + '_L', p['ops']), (p['name'] + '_R', [rig.mirror_op(o) for o in p['ops']])]
        for nm, ops in vs:
            if nm.startswith('HW_'): continue
            for o in ops:
                if o['op'] != 'holes': continue
                w = rig.unit(rig.cross(o['u'], o['v']))
                for h in o['pts']:
                    a, b, d = h[:3]
                    if d > 5.0 or d < 1.6: continue                  # horn screw holes (1.5) are not pins
                    c = rig.add(rig.add(o['o'], rig.mul(o['u'], a)), rig.mul(o['v'], b))
                    out.append((nm, c, w))
    return out

def ap(M, p, v=False): return [sum(M[i][j] * p[j] for j in range(3)) + (0 if v else M[i][3]) for i in range(3)]
def linedist(c1, w1, c2, w2):
    d = rig.sub(c2, c1); n = rig.cross(w1, w2); nn = rig.norm(n)
    if nn < 1e-3: return rig.norm(rig.cross(d, w1))               # parallel axes: distance between the lines
    return abs(rig.dot(d, n)) / nn

SLIDE = ('Slider',)                          # sliders run along their guide rods (a sliding joint, not a pin)
SEPARATE = {frozenset(('Lid', 'Yoke')), frozenset(('Eye', 'Lid'))}   # lid pins and eye tilt pins share an axis at rest only
def known(a, b):
    if any(k in a or k in b for k in SLIDE) and ('Forehead' in (a, b) or 'Base' in (a, b)): return True
    ka, kb = a.rstrip('_LR').replace('Up', '').replace('Low', ''), b.rstrip('_LR').replace('Up', '').replace('Low', '')
    return frozenset((ka, kb)) in SEPARATE
P = pins(); joints = {}
for i, (a, ca, wa) in enumerate(P):
    for b, cb, wb in P[i + 1:]:
        if a == b or abs(abs(rig.dot(wa, wb)) - 1) > 1e-3: continue
        if linedist(ca, wa, cb, wb) < 0.06:
            t = rig.dot(rig.sub(cb, ca), wa)                  # bores of one pin: coaxial and close along it (not across the head)
            if abs(t) < 7.2 and (a[-2:] == b[-2:] or a[-2:] not in ('_L', '_R') or b[-2:] not in ('_L', '_R')):
                joints.setdefault(tuple(sorted((a, b))), (ca, wa) if a < b else (cb, wb))
print('joints', len(joints))
bad = {}
for name, st in states():
    T = rig.poses(st); I = rig.m_id()
    for (a, b), (c, w) in joints.items():
        Ma, Mb = T.get(a, I), T.get(b, I)
        if Ma is Mb or Ma == Mb or known(a, b): continue
        g = rig.norm(rig.sub(ap(Ma, c), ap(Mb, c)))                    # same material point carried by both parts
        if g > 0.05 and g > bad.get((a, b), (0,))[0]: bad[(a, b)] = (g, name)
for (a, b), (g, n) in sorted(bad.items(), key=lambda r: -r[1][0]):
    print(f'  BROKEN {a:16s} {b:16s} gap {g:6.2f} mm worst at {n}')
print('BROKEN', len(bad))
