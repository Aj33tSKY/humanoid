"""Mesh clearance checking via python-fcl (through trimesh BVH builder).

World holds named meshes; set poses with 4x4 transforms; query minimum distance per named pair.
Distance <= 0 means contact/interference (FCL does not give penetration depth for BVH meshes).
"""
from __future__ import annotations
import numpy as np
import trimesh
import fcl


class World:
    def __init__(self):
        self._objs: dict[str, fcl.CollisionObject] = {}

    def add(self, name: str, mesh: trimesh.Trimesh, T: np.ndarray | None = None):
        obj = fcl.CollisionObject(trimesh.collision.mesh_to_BVH(mesh), fcl.Transform())
        self._objs[name] = obj
        if T is not None:
            self.set_pose(name, T)

    def set_pose(self, name: str, T: np.ndarray):
        T = np.asarray(T, float)
        o = self._objs[name]
        o.setTransform(fcl.Transform(T[:3, :3], T[:3, 3]))

    def distance(self, a: str, b: str) -> float:
        req = fcl.DistanceRequest()
        res = fcl.DistanceResult()
        d = fcl.distance(self._objs[a], self._objs[b], req, res)
        return float(d)

    def interferes(self, a: str, b: str) -> bool:
        req = fcl.CollisionRequest()
        res = fcl.CollisionResult()
        return fcl.collide(self._objs[a], self._objs[b], req, res) > 0

    def names(self):
        return list(self._objs)


def translation(x=0.0, y=0.0, z=0.0) -> np.ndarray:
    T = np.eye(4)
    T[:3, 3] = [x, y, z]
    return T


def rotation_about(axis, angle_deg, point=(0, 0, 0)) -> np.ndarray:
    """4x4 rotation about an axis through `point`."""
    R = trimesh.transformations.rotation_matrix(np.radians(angle_deg), axis, point)
    return R
