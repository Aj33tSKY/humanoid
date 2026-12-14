"""Sparse voxel sets (pitch 0.5 mm) for every Head_v2 part in a region; cached to motion/vox_<pitch>.npz."""
import glob, numpy as np, trimesh
from pathlib import Path
SRC = "/Users/ajeet/Desktop/humanoid/Head_v2/export/parts/"
HERE = Path(__file__).parent
REGION = np.array([[-90, -120, -120], [90, 30, 0]])
P = 0.5
DIMS = np.ceil((REGION[1] - REGION[0]) / P).astype(int) + 1

def lin(idx): return np.ravel_multi_index(idx.T, DIMS)
def vox_points(m, pitch=P):
    return m.voxelized(pitch).fill().points
def to_lin(points):
    i = np.round((points - REGION[0]) / P).astype(int)
    ok = np.all((i >= 0) & (i < DIMS), 1)
    return np.unique(lin(i[ok]))

def build():
    out = {}
    for f in sorted(glob.glob(SRC + "*__*.stl")):
        m = trimesh.load(f); b = m.bounds
        if np.any(b[0] > REGION[1]) or np.any(b[1] < REGION[0]) or abs(m.volume) > 2e5: continue
        name = f.split('/')[-1][:-4]
        try: out[name] = to_lin(vox_points(m))
        except Exception as e: print("skip", name, e)
    np.savez_compressed(HERE / "vox_0p5.npz", **out); print("cached", len(out))

if __name__ == "__main__": build()
