"""target skin (blender/skin_grid.py bake of out/blender/target_head.ply), model units: the face the skeleton is fitted to.
front_y(x, z): outermost skin y seen from the front; half_w(y, z): skin half-width seen from the side; top_z(x, y): from above"""
import json, os, math
_G = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'skin_grid.json')))
def _bil(tab, a0, a1, xa, xb, flip=False):
    """bilinear on tab[row(a1)][col(a0)], axes xa (cols) and xb (rows) with uniform step; None cells ignored"""
    def idx(ax, v):
        st = ax[1] - ax[0]; f = (v - ax[0]) / st; i = max(0, min(len(ax) - 2, int(math.floor(f)))); return i, f - i
    i, fi = idx(xa, a0); j, fj = idx(xb, a1); acc = wsum = 0.0
    for dj, wj in ((0, 1 - fj), (1, fj)):
        for di, wi in ((0, 1 - fi), (1, fi)):
            v = tab[j + dj][i + di]
            if v is not None and wi * wj > 0: acc += v * wi * wj; wsum += wi * wj
    return acc / wsum if wsum else None
def front_y(x, z): return _bil(_G['front'], abs(x), z, _G['X'], _G['Z'])
def half_w(y, z): return _bil(_G['side'], y, z, _G['Y'], _G['Z'])
def top_z(x, y): return _bil(_G['top'], abs(x), y, _G['X'], _G['Y'])
