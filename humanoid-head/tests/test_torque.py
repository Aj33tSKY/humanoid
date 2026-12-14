import pytest
from hh import torque, config


def test_plan_jaw_numbers_reproduce():
    # BUILD_PLAN 7.1: m=0.20 kg, r=85 mm, +/-6 deg @5 Hz -> grav ~0.17, dyn ~0.15, peak ~0.32 N*m, ~190 deg/s
    r = torque.sinusoid_requirement(0.20, 85, 6, 5)
    assert r["gravity_nm"] == pytest.approx(0.1668, abs=1e-3)
    assert r["dynamic_nm"] == pytest.approx(0.1493, abs=2e-3)
    assert r["peak_nm"] == pytest.approx(0.316, abs=3e-3)
    assert r["peak_velocity_dps"] == pytest.approx(188.5, abs=1.0)


def test_params_match_plan_seeds():
    assert config.get("mouth.jaw_mass_kg") == 0.20
    r = torque.sinusoid_requirement(config.get("mouth.jaw_mass_kg"), config.get("mouth.jaw_cg_radius_mm"),
                                    config.get("mouth.speech_amp_deg"), config.get("mouth.speech_freq_hz"))
    assert r["peak_nm"] < 0.4


def test_blink_rate():
    assert torque.blink_rate_dps(85, 0.12) == pytest.approx(708.3, abs=0.5)


def test_unit_conversion_and_derating():
    assert torque.kgcm_to_nm(30) == pytest.approx(2.942, abs=1e-3)
    assert torque.usable_fraction_of_stall(2.942) == pytest.approx(1.03, abs=0.01)


def test_neck_static():
    assert torque.neck_static_pitch_torque(2.0, 40) == pytest.approx(0.785, abs=1e-3)
