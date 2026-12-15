"""Blender -b --python blender/torque.py : servo torque check by virtual work over each servo's whole range.
Masses: preview part volumes (PLA 1.24 g/cm3 x FILL) + real servo masses + a face plate (PLATE_G) on every face node.
Per servo: gravity torque dU/dtheta of everything it moves (theta = its own horn/arm rotation), plus inertia for a fast
move (J_eq = sum m |dp/dtheta|^2, alpha = ALPHA), x friction/binding allowance FRIC. Margin = stall / need (want >= 3).
-> out/torque.json"""
import sys, os, json, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy, bmesh
import rig_mesh; rig = rig_mesh.rig; HERE = rig_mesh.HERE
SC = rig.SC; FILL = float(os.environ.get('FILL', 0.8)); PLATE_G = float(os.environ.get('PLATE_G', 3.0))
ALPHA = float(os.environ.get('ALPHA', 200.0)); FRIC = float(os.environ.get('FRIC', 1.5))
STALL = {'MICRO': 0.196, 'BIG': 0.92}                       # N m at 4.8 V: MG90S 2.0 kg cm, MG996R 9.4 kg cm
SERVO_G = {'MICRO': 13.4, 'BIG': 55.0}
KIND = lambda n: 'BIG' if n in ('jaw', 'jaw_b') else 'MICRO'
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
objs = rig_mesh.build()
mass, cen = {}, {}
for n, o in objs.items():
    bm = bmesh.new(); bm.from_mesh(o.data); vol = abs(bm.calc_volume()) * SC ** 3; bm.free()   # mm3 real
    V = np.array([v.co[:] for v in o.data.vertices]) * SC
    mass[n] = vol * 1.24e-3 * FILL; cen[n] = V.mean(0) if len(V) else np.zeros(3)
    if n.startswith('Servo_'): mass[n] = SERVO_G['BIG' if n.startswith(('Servo_jaw',)) else 'MICRO']
pts = {n: [(mass[n], cen[n])] for n in objs}               # point masses per part (rest frame, real mm)
for nn in rig.face_nodes(): pts.setdefault(nn['part'], []).append((PLATE_G, np.array(nn['front_centre'])))
def wpos(T, n, p):
    M = np.array(T.get(n, np.eye(4))); return M[:3, :3] @ p + M[:3, 3]
def angle(T0, T1, n):
    R = np.array(T1[n])[:3, :3] @ np.array(T0[n])[:3, :3].T; return math.acos(max(-1, min(1, (np.trace(R) - 1) / 2)))
G = {   # control -> [(servo label, kind, arm part, parts it carries (None = every part the control moves), share)]
    'jaw': [('jaw x2', 'BIG', 'JawCrank', None, 0.5)], 'pan': [('eye_pan', 'MICRO', 'PanArm', None, 1)],
    'tilt': [('eye_tilt', 'MICRO', 'TiltCrank', None, 1)],
    'blink': [('lid_up_L', 'MICRO', 'LidUpArm_L', ('LidUp_L', 'LidUpArm_L', 'LidUpRod_L'), 1),
              ('lid_low_L', 'MICRO', 'LidLowArm_L', ('LidLow_L', 'LidLowArm_L', 'LidLowRod_L'), 1)],
    'brow': [('brow_L', 'MICRO', 'BrowArm_L', ('BrowArm_L', 'BrowLink_L', 'BrowSlider_L', 'Eyebrow_L', 'EyebrowArm_L'), 1)],
    'brow_c': [('brow_c', 'MICRO', 'BrowCArm', None, 1)], 'nose': [('nose', 'MICRO', 'NoseArm', None, 1)],
    'smile': [('smile_L', 'MICRO', 'SmileArm_L', ('SmileUp_L', 'SmileLow_L', 'SmileLink_L', 'SmileArm_L', 'SmileDrive_L', 'Gum_L', 'GumUpper_L'), 1)],
    'lip_up': [('lip_up', 'MICRO', 'LipUpArm', None, 1)], 'lip_c': [('lip_c', 'MICRO', 'LipCArm', None, 1)],
    'gum': [('gum_L', 'MICRO', 'GumArm_L', ('GumArm_L', 'Gum_L', 'GumUpper_L'), 1)]}
res = []
for k, groups in G.items():
    lo, hi = rig.RANGE[k]; N = 12; d = (hi - lo) / N / 4
    T_ref = rig.poses({})
    moved = [n for n in T_ref if not np.allclose(np.array(T_ref[n]), np.array(rig.poses({k: lo + (hi - lo) * 0.37})[n]))]
    for lab, kind, arm, parts, share in groups:
        parts = [p for p in (parts or moved) if p in pts]; worst = (0, 0, 0, None)
        for i in range(N + 1):
            v = lo + (hi - lo) * i / N; a, b = max(lo, v - d), min(hi, v + d)
            Ta, Tb = rig.poses({k: a}), rig.poses({k: b}); dth = angle(Ta, Tb, arm)
            if dth < 1e-6: continue
            dU, J = 0.0, 0.0
            for n in parts:
                for m, p in pts[n]:
                    pa, pb = wpos(Ta, n, p), wpos(Tb, n, p)
                    dU += m * 1e-3 * 9.81 * (pb[2] - pa[2]) * 1e-3; J += m * 1e-3 * (np.linalg.norm(pb - pa) * 1e-3 / dth) ** 2
            tg = abs(dU / dth) * share; tj = J * ALPHA * share; need = (tg + tj) * FRIC
            if need > worst[0]: worst = (need, tg, tj, round(v, 1))
        m_tot = sum(m for n in parts for m, _ in pts[n]); st = STALL[kind]
        res.append(dict(servo=lab, kind=kind, moved_g=round(m_tot, 1), need_Nm=round(worst[0], 4), grav_Nm=round(worst[1], 4),
                        inertia_Nm=round(worst[2], 4), at=worst[3], stall_Nm=st, margin=round(st / worst[0], 1) if worst[0] else None))
print(f'TORQUE (FILL {FILL}, plate {PLATE_G} g/node, alpha {ALPHA} rad/s2, friction x{FRIC}); margin = stall / need, want >= 3')
print(f"  {'servo':10s} {'kind':5s} {'moved g':>8s} {'grav':>7s} {'inert':>7s} {'need':>7s} {'stall':>6s} {'margin':>7s}  at")
for r in res: print(f"  {r['servo']:10s} {r['kind']:5s} {r['moved_g']:8.1f} {r['grav_Nm']:7.3f} {r['inertia_Nm']:7.3f} {r['need_Nm']:7.3f} {r['stall_Nm']:6.3f} {str(r['margin']):>7s}  {r['at']}")
json.dump(res, open(os.path.join(HERE, 'out', 'torque.json'), 'w'), indent=0)
