"""python3 lift_update.py : tactical layering from the last clearance sweep (out/blender/plate_clearance.json) -> out/gen/lift_tripo.json
plate-plate contact: the plate that lies on top (RANK) is raised; plate vs another part of the skeleton: that plate is raised. <= STEP per round, <= CAP in all."""
import json, os
H = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(H, 'out', 'gen', 'lift_tripo.json'); CAP, STEP = 2.5, 1.0
RANK = dict(Skull=0, Temple=1, Ear=1, JawSide=1.5, JawLow=2, SideCheek=2, Chin=2.5, Zygoma=3, JawFront=3, UnderEye=3, LipLowC=3.4, LipLow=3.5, LipUpC=3.6, LipUp=3.7,
            BrowC=4, SmileLow=4.5, SmileUp=5, Eyebrow=5, Brow=6, NoseBridge=7, NoseTip=8)
L = json.load(open(F)) if os.path.exists(F) else {}; add = {}
def b(n): n = n[3:]; return n[:-2] if n.endswith(('_L', '_R')) else n
for a, c, d, fr, w in json.load(open(os.path.join(H, 'out', 'blender', 'plate_clearance.json'))):
    if c.startswith('GP_'):
        if d >= 0.8 or b(a) == b(c): continue
        k = b(a) if RANK[b(a)] > RANK[b(c)] else b(c); need = 0.8 - d + 0.2
    else:
        if d >= 1.0: continue
        k = b(a); need = 1.0 - d
    if k != 'Skull': add[k] = max(add.get(k, 0), min(need, STEP))
for k, v in add.items(): L[k] = round(min(CAP, L.get(k, 0) + v), 2)
json.dump(L, open(F, 'w'), indent=1); print('LIFT', L)
