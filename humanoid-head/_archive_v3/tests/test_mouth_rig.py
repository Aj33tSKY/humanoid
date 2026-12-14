import numpy as np
import pytest
import trimesh
from hh import config
from cad.mouth_rig import design, model
from cad.coupon import tolerance_coupon as tc
from sim import mouth_rig_check as chk


@pytest.fixture(scope="module")
def report():
    return chk.main(n_random=150, write=False)


def test_jaw_linkage_quality():
    jl = design.jaw()
    s = jl.stats()
    assert s["min_transmission_deg"] >= 65
    assert 0.95 <= s["speed_ratio_min"] <= s["speed_ratio_max"] <= 1.05      # ~1:1 jaw:servo
    assert s["crank_sweep_deg"] < 40
    lo, hi = jl.angle_range
    assert lo >= -0.5 and hi >= 28 + 1.0                                     # covers 0..28 operating + open-end margin


def test_lip_linkage_quality():
    ll = design.lip()
    s = ll.stats()
    assert s["min_transmission_deg"] >= 65
    assert ll.angle_range[1] >= 12


def test_coupler_stays_rigid(report):
    assert report["linkage"]["max_coupler_length_error_mm"] < 1e-3


def test_all_parts_watertight_and_printable(report):
    bad = {n: p for n, p in report["parts"].items() if not p["watertight"]}
    assert not bad, bad
    assert all(p["fits_x2d"] for p in report["parts"].values())


@pytest.mark.parametrize("label", ["nominal", "tolerance_stack_0.2mm"])
def test_no_interference_over_sweeps(report, label):
    c = report["clearance"][label]
    assert c["violations"] == 0, c["first_violations"]
    assert c["n_poses"] >= 150


def test_closed_mouth_plate_gap_matches_spec(report):
    d = report["clearance"]["closed_pose_min_by_pair"]
    key = "lower_plates|upper_plates"
    key = key if key in d else "upper_plates|lower_plates"
    assert d[key] == pytest.approx(config.params() and design.load()["lip_gap"], abs=0.05)


def test_servo_torque_with_margin(report):
    assert report["mass"]["servo_check_sts3215_12v"]["torque_ok"]


@pytest.mark.parametrize("fn", [tc.hole_plate, tc.bearing_seat_plate, tc.insert_plate, tc.lid_gap_set])
def test_coupons_build_and_fit_bed(fn):
    part = fn()
    bb = part.bounding_box()
    assert max(bb.size.X, bb.size.Y, bb.size.Z) < 256
    assert part.volume > 100
