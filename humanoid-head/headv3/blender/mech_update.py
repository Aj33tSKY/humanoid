"""python3 blender/mech_update.py : read out/blender/plate_clearance.json (check_plates) and raise plates to clear:
plate-plate -> the higher-RANK plate of the pair (reference stacking); plate-skeleton -> that plate.  Lips meeting lips is skipped.
Accumulates into out/blender/mech_lift.json (per base name, both sides)."""
import json, os, re
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(HERE, 'out', 'blender')
src = open(os.path.join(HERE, 'blender', 'mech_plates.py')).read()
RANK = eval(re.search(r'RANK = (dict\(.*?\))\n', src, re.S).group(1))
def base(n):
    n = n[3:] if n.startswith('FP_') else n
    return n[:-2] if n.endswith(('_L', '_R')) else n
LIPS = {'LipUpC', 'LipUp', 'LipLowC', 'LipLow'}
P = os.path.join(OUT, 'mech_lift.json'); X = json.load(open(P)) if os.path.exists(P) else {}
need = {}
for a, b, d, fr, w in json.load(open(os.path.join(OUT, 'plate_clearance.json'))):
    A = base(a)
    if b.startswith('FP_'):
        B = base(b)
        if A in LIPS and B in LIPS: continue
        top = A if RANK.get(A, 0) >= RANK.get(B, 0) else B
        lim = 0.8
    else: top, lim = A, 1.0
    need[top] = max(need.get(top, 0.0), max(0.4, lim - d + 0.3))
for k, v in need.items(): X[k] = round(min(X.get(k, 0.0) + v, 8.0), 2)
json.dump(X, open(P, 'w'), indent=1); print('LIFT', need, '->', X)
