"""Planar four-bar kinematics: solve, sweep, transmission angle, mechanical advantage.

Geometry: ground pivots A (crank) and B (rocker). Crank AC, coupler CD, rocker BD.
Angles in degrees, lengths in mm. `branch` = +1/-1 picks which side of line C->B the coupler joint D lies on.
"""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np


def _circle_intersections(p0, r0, p1, r1):
    d = float(np.hypot(*(p1 - p0)))
    if d == 0 or d > r0 + r1 or d < abs(r0 - r1):
        return None
    a = (r0**2 - r1**2 + d**2) / (2 * d)
    h = np.sqrt(max(r0**2 - a**2, 0.0))
    m = p0 + a * (p1 - p0) / d
    perp = np.array([-(p1 - p0)[1], (p1 - p0)[0]]) / d
    return m + h * perp, m - h * perp


def solve(A, B, crank, coupler, rocker, theta_deg, branch=+1):
    """Return (C, D) or None if the linkage cannot assemble at this crank angle."""
    A, B = np.asarray(A, float), np.asarray(B, float)
    th = np.radians(theta_deg)
    C = A + crank * np.array([np.cos(th), np.sin(th)])
    pts = _circle_intersections(C, coupler, B, rocker)
    if pts is None:
        return None
    for D in pts:
        cross = (B - C)[0] * (D - C)[1] - (B - C)[1] * (D - C)[0]
        if np.sign(cross) == np.sign(branch):
            return C, D
    return C, pts[0]  # degenerate (collinear)


def transmission_angle_deg(C, D, B):
    """Angle at D between coupler and rocker. Ideal 90 deg; <40 or >140 = poor force transmission."""
    u, v = C - D, B - D
    cosang = np.dot(u, v) / (np.linalg.norm(u) * np.linalg.norm(v))
    return float(np.degrees(np.arccos(np.clip(cosang, -1, 1))))


@dataclass
class Sweep:
    theta: np.ndarray          # crank angles (deg)
    phi: np.ndarray            # rocker absolute angle (deg), nan where unassemblable
    mu: np.ndarray             # transmission angle (deg)
    ratio: np.ndarray          # output/input torque ratio (frictionless) = |dtheta/dphi|
    feasible: np.ndarray

    def min_transmission(self) -> float:
        m = self.mu[self.feasible]
        return float(np.min(np.minimum(m, 180 - m))) if m.size else float("nan")

    def output_travel_deg(self) -> float:
        p = self.phi[self.feasible]
        return float(p.max() - p.min()) if p.size else 0.0

    def all_feasible(self) -> bool:
        return bool(self.feasible.all())


def sweep(A, B, crank, coupler, rocker, theta_min, theta_max, step=0.5, branch=+1) -> Sweep:
    A, B = np.asarray(A, float), np.asarray(B, float)
    thetas = np.arange(theta_min, theta_max + 1e-9, step)
    phi = np.full(thetas.shape, np.nan)
    mu = np.full(thetas.shape, np.nan)
    ok = np.zeros(thetas.shape, bool)
    for i, t in enumerate(thetas):
        sol = solve(A, B, crank, coupler, rocker, t, branch)
        if sol is None:
            continue
        C, D = sol
        phi[i] = np.degrees(np.arctan2(*(D - B)[::-1]))
        mu[i] = transmission_angle_deg(C, D, B)
        ok[i] = True
    # unwrap rocker angle so it is continuous
    if ok.any():
        phi[ok] = np.degrees(np.unwrap(np.radians(phi[ok])))
    ratio = np.full(thetas.shape, np.nan)
    if ok.sum() > 2:
        dphi = np.gradient(phi[ok], thetas[ok])
        with np.errstate(divide="ignore"):
            ratio[ok] = np.abs(1.0 / dphi)
    return Sweep(thetas, phi, mu, ratio, ok)


def check_sweep(sw: Sweep, min_trans_deg=40.0, singularity_margin_deg=10.0) -> list[str]:
    """Human-readable failures against plan rules (empty list = pass)."""
    fails = []
    if not sw.all_feasible():
        fails.append("linkage cannot assemble across part of the range")
    mt = sw.min_transmission()
    if not np.isnan(mt) and mt < min_trans_deg:
        fails.append(f"transmission angle {mt:.1f} deg < {min_trans_deg} deg")
    if not np.isnan(mt) and mt < singularity_margin_deg:
        fails.append(f"within {singularity_margin_deg} deg of singularity")
    return fails


def solve_array(A, B, crank, coupler, rocker, theta_deg, branch=+1):
    """Vectorised solve over an array of crank angles. Returns (Dy, Dz, ok) arrays; NaN where unassemblable."""
    th = np.radians(np.asarray(theta_deg, float))
    Cy = A[0] + crank * np.cos(th)
    Cz = A[1] + crank * np.sin(th)
    dy, dz = B[0] - Cy, B[1] - Cz
    d = np.hypot(dy, dz)
    with np.errstate(invalid="ignore", divide="ignore"):
        a = (coupler**2 - rocker**2 + d**2) / (2 * d)
        h2 = coupler**2 - a**2
        ok = (d > 1e-9) & (d <= coupler + rocker) & (d >= abs(coupler - rocker)) & (h2 >= 0)
        h = np.sqrt(np.where(ok, h2, np.nan))
        my, mz = Cy + a * dy / d, Cz + a * dz / d
        # perp to C->B direction; branch +1 puts D on the left of C->B (cross>0)
        py, pz = -dz / d, dy / d
        Dy, Dz = my + branch * h * py, mz + branch * h * pz
    return Dy, Dz, ok
