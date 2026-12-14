"""exec in Fusion after fusion_head.py: run the motion grid, append each state's hits to out/sweep_grid.json (timeout-safe)"""
import json, os
def grid(R):
    lo = {k: v[0] for k, v in R.items()}; hi = {k: v[1] for k, v in R.items()}
    mix1 = {k: (v[0] if i % 2 else v[1]) for i, (k, v) in enumerate(R.items())}
    mix2 = {k: (v[1] if i % 2 else v[0]) for i, (k, v) in enumerate(R.items())}
    return [{}, lo, hi, mix1, mix2, dict(pan=25, tilt=20, blink=1, smile=30), dict(pan=-25, tilt=-20, smile=-8),
            dict(pan=25, tilt=-20), dict(pan=-25, tilt=20, blink=1), dict(jaw=R['jaw'][1], gum=R['gum'][1], lip_c=R['lip_c'][1], smile=30)]
def sweep_run(g, start=0):
    f = os.path.join(g['HERE'], 'out', 'sweep_grid.json')
    res = json.load(open(f)) if (start and os.path.exists(f)) else {}
    G = grid(g['RIG'].RANGE)
    for i, s in enumerate(G):
        if i < start: continue
        res[str(i)] = dict(state=s, hits=g['sweep_bb']([s])); json.dump(res, open(f, 'w'), indent=1)
    return {k: len(v['hits']) for k, v in res.items()}
