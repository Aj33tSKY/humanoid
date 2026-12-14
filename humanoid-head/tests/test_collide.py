import numpy as np
import trimesh
from hh.collide import World, translation
from hh import montecarlo


def box(x, y, z):
    return trimesh.creation.box(extents=(x, y, z))


def test_distance_between_separated_boxes():
    w = World()
    w.add("a", box(10, 10, 10), translation(0, 0, 0))
    w.add("b", box(10, 10, 10), translation(13, 0, 0))   # faces 3 mm apart
    assert abs(w.distance("a", "b") - 3.0) < 1e-3
    assert not w.interferes("a", "b")


def test_overlap_detected():
    w = World()
    w.add("a", box(10, 10, 10), translation(0, 0, 0))
    w.add("b", box(10, 10, 10), translation(8, 0, 0))
    assert w.interferes("a", "b")
    assert w.distance("a", "b") <= 0.0


def test_montecarlo_finds_known_collision_and_respects_tolerance():
    w = World()
    w.add("fixed", box(10, 10, 10), translation(0, 0, 0))
    w.add("slider", box(10, 10, 10), translation(20, 0, 0))
    pose_fn = lambda p: {"slider": translation(20 - p["x"], 0, 0)}   # x=0 -> 10 mm gap, x=10 -> touching
    limits = {"x": (0.0, 10.0)}
    rep = montecarlo.run(w, pose_fn, limits, [("fixed", "slider", 1.0)], n_random=200, seed=3)
    assert rep["violations"], "slider reaches contact so violations must be reported"
    # With a safe sub-range there must be none, and the tolerance offset must tighten the rule
    safe = montecarlo.run(w, pose_fn, {"x": (0.0, 8.5)}, [("fixed", "slider", 1.0)], n_random=200, seed=3)
    assert not safe["violations"]                       # min gap 1.5 mm >= 1.0
    tight = montecarlo.run(w, pose_fn, {"x": (0.0, 8.5)}, [("fixed", "slider", 1.0)],
                           n_random=200, seed=3, tolerance_offset=0.8)
    assert tight["violations"]                          # 1.5 < 1.0 + 0.8
