import numpy as np
from hh import kin


def test_parallelogram_rocker_follows_crank():
    # Parallelogram: equal cranks, coupler == ground length -> rocker angle == crank angle
    A, B = (0, 0), (10, 0)
    for th in (10, 30, 55, 80):
        C, D = kin.solve(A, B, 5, 10, 5, th, branch=+1)
        phi = np.degrees(np.arctan2(*(D - np.array(B))[::-1]))
        assert abs(phi - th) < 1e-6


def test_sweep_reports_unit_ratio_for_parallelogram():
    sw = kin.sweep((0, 0), (10, 0), 5, 10, 5, 10, 80, step=1)
    assert sw.all_feasible()
    assert np.allclose(sw.ratio[sw.feasible], 1.0, atol=1e-3)
    assert abs(sw.output_travel_deg() - 70) < 1e-6


def test_unassemblable_is_flagged():
    sw = kin.sweep((0, 0), (10, 0), 5, 2, 2, 0, 90, step=5)   # coupler+rocker too short
    assert not sw.all_feasible()
    assert any("cannot assemble" in f for f in kin.check_sweep(sw))


def test_poor_transmission_flagged():
    # Crank 5, coupler 5, rocker 8, ground 10: at crank ~108 deg coupler+rocker approach collinear (mu ~147 deg)
    sw = kin.sweep((0, 0), (10, 0), 5, 5, 8, 90, 108, step=1)
    assert sw.all_feasible() and sw.min_transmission() < 40
    fails = kin.check_sweep(sw, min_trans_deg=40)
    assert fails, "expected a transmission-angle failure near toggle"
