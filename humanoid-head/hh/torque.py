"""Hand-calc helpers matching BUILD_PLAN Appendix A. SI inside, friendly units at the edges."""
from __future__ import annotations
import math

G = 9.81


def gravity_torque(mass_kg: float, r_cg_mm: float) -> float:
    """N*m at hinge, horizontal-arm worst case."""
    return mass_kg * G * r_cg_mm / 1000.0


def inertia(mass_kg: float, r_cg_mm: float) -> float:
    """Point-mass approximation about the hinge (kg*m^2)."""
    return mass_kg * (r_cg_mm / 1000.0) ** 2


def sinusoid_requirement(mass_kg, r_cg_mm, amp_deg, freq_hz) -> dict:
    """Peak torque/velocity for a sinusoidal gesture of +/-amp at freq (speech-like)."""
    th0 = math.radians(amp_deg)
    w = 2 * math.pi * freq_hz
    alpha = th0 * w**2
    t_grav = gravity_torque(mass_kg, r_cg_mm)
    t_dyn = inertia(mass_kg, r_cg_mm) * alpha
    return {
        "gravity_nm": t_grav,
        "dynamic_nm": t_dyn,
        "peak_nm": t_grav + t_dyn,
        "peak_velocity_dps": math.degrees(th0 * w),
        "peak_accel_rads2": alpha,
    }


def required_available_torque(peak_nm: float, margin: float = 2.0) -> float:
    """Torque the actuator must deliver continuously-safe, after margin (plan: x2)."""
    return peak_nm * margin


def kgcm_to_nm(kgcm: float) -> float:
    return kgcm * 0.0980665


def usable_fraction_of_stall(stall_nm: float, fraction: float = 0.35) -> float:
    """Rule-of-thumb derating for hobby servos (assumption, replace with bench data)."""
    return stall_nm * fraction


def blink_rate_dps(angle_deg: float, time_s: float) -> float:
    return angle_deg / time_s


def neck_static_pitch_torque(mass_kg: float, cog_offset_mm: float) -> float:
    return mass_kg * G * cog_offset_mm / 1000.0
