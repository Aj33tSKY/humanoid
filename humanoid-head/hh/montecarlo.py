"""Pose-space clearance sweeps (replaces the blueprint's 120-frame test; plan section 11.3).

Usage:
    limits = {"jaw": (0, 28), "lip_up_C": (0, 10)}
    pairs  = [("lip_plate", "chin_cup", 1.0), ...]       # (a, b, min_distance_mm)
    def pose_fn(pose: dict[str, float]) -> dict[str, 4x4]: ...   # part name -> transform
    report = run(world, pose_fn, limits, pairs, n_random=100_000, seed=1)
"""
from __future__ import annotations
import itertools
import numpy as np
from .collide import World


def _corner_poses(limits: dict[str, tuple[float, float]], max_axes: int = 10, rng=None):
    names = list(limits)
    if len(names) <= max_axes:
        for combo in itertools.product(*[(limits[n][0], limits[n][1]) for n in names]):
            yield dict(zip(names, combo))
    else:  # too many corners: sample them
        for _ in range(2 ** max_axes):
            yield {n: limits[n][int(rng.integers(2))] for n in names}


def per_axis_sweeps(limits, step_frac=0.02):
    """Each axis swept alone, others at lower limit."""
    base = {n: lo for n, (lo, hi) in limits.items()}
    for n, (lo, hi) in limits.items():
        for v in np.linspace(lo, hi, int(1 / step_frac) + 1):
            p = dict(base)
            p[n] = float(v)
            yield p


def run(world: World, pose_fn, limits, pairs, n_random=10_000, seed=0,
        tolerance_offset=0.0, stop_after=200) -> dict:
    """Return {'n_poses', 'violations':[{pose,pair,distance,required}], 'worst':{pair:min_distance}}.

    tolerance_offset (mm) is ADDED to each required distance to model print-tolerance stack-up.
    """
    rng = np.random.default_rng(seed)
    names = list(limits)

    def poses():
        yield from per_axis_sweeps(limits)
        yield from _corner_poses(limits, rng=rng)
        for _ in range(n_random):
            yield {n: float(rng.uniform(*limits[n])) for n in names}

    violations, worst, count = [], {}, 0
    for pose in poses():
        count += 1
        for part, T in pose_fn(pose).items():
            world.set_pose(part, T)
        for a, b, need in pairs:
            d = world.distance(a, b)
            key = f"{a}|{b}"
            worst[key] = min(worst.get(key, np.inf), d)
            if d < need + tolerance_offset:
                violations.append({"pose": pose, "pair": key, "distance": d,
                                   "required": need + tolerance_offset})
                if len(violations) >= stop_after:
                    return {"n_poses": count, "violations": violations, "worst": worst, "truncated": True}
    return {"n_poses": count, "violations": violations, "worst": worst, "truncated": False}
