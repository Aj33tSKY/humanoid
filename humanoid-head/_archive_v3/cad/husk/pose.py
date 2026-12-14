"""Pose the Husk skeleton: rigid transforms for every part (links follow their end nodes)."""
import numpy as np
from trimesh.geometry import align_vectors
from cad.husk import skeleton as K

_PARTS = None
_REST_N = None


def parts():
    global _PARTS, _REST_N
    if _PARTS is None:
        _PARTS = K.build(); _REST_N = K.rest_nodes()
        for p in _PARTS:
            if p.mesh is None:
                a, b = (_REST_N[e] for e in p.ends)
                p.mesh = K.link_mesh(p, a, b)
    return _PARTS


def _T(p):
    m = np.eye(4); m[:3, 3] = p; return m


def link_tf(a0, b0, a, b, stretch=False):
    v0, v = b0 - a0, b - a
    if np.linalg.norm(v0) < 1e-9:
        return _T(a - a0)
    R = align_vectors(v0, v)
    M = _T(a) @ R
    if stretch:
        u = v0 / np.linalg.norm(v0); k = np.linalg.norm(v) / np.linalg.norm(v0)
        S = np.eye(4); S[:3, :3] += (k - 1) * np.outer(u, u); M = M @ S
    return M @ _T(-a0)


def pose(dof):
    P = parts()
    B, n = K.solve(dof)
    out = {}
    for p in P:
        if p.body in B:
            out[p.name] = B[p.body]
        else:
            a0, b0 = (_REST_N[e] for e in p.ends)
            a, b = (n.get(e, _REST_N[e]) for e in p.ends)
            if np.any(np.isnan(a)) or np.any(np.isnan(b)):
                out[p.name] = None; continue
            out[p.name] = link_tf(a0, b0, a, b, stretch=(p.kind == "spring"))
    return out, n
