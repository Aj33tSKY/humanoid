"""Linkage design tables derived from config/mouth_rig.yaml (computed from kin, never hard-coded)."""
from __future__ import annotations
import numpy as np
import yaml
from hh import config, kin


def load() -> dict:
    with open(config.CONFIG_DIR / "mouth_rig.yaml") as f:
        return yaml.safe_load(f)


class Linkage:
    """Crank (A) -> coupler -> lug on a link hinged at B. `angle` = link opening angle, 0 at design closed pose."""

    def __init__(self, B, spec: dict):
        self.B = np.asarray(B, float)
        self.A = np.asarray(spec["A"], float)
        self.rc, self.L, self.rb = spec["r_crank"], spec["L_coupler"], spec["r_rocker"]
        self.branch = spec["branch"]
        self.s = spec["opening_sign"]
        self.margin = spec["margin_deg"]
        self.op = spec["op_range_deg"]
        th = np.linspace(spec["theta_start"], spec["theta_end"], 641)
        Dy, Dz, ok = kin.solve_array(self.A, self.B, self.rc, self.L, self.rb, th, self.branch)
        if not ok.all():
            raise ValueError("linkage does not assemble over its whole design window")
        phi = np.degrees(np.unwrap(np.arctan2(Dz - self.B[1], Dy - self.B[0])))
        closed_end = phi.max() if self.s < 0 else phi.min()
        self.phi0 = closed_end + self.s * self.margin
        ang = self.s * (phi - self.phi0)                 # opening angle at each crank angle
        order = np.argsort(ang)
        self._ang, self._th, self._phi = ang[order], th[order], phi[order]
        Cy = self.A[0] + self.rc * np.cos(np.radians(th))
        Cz = self.A[1] + self.rc * np.sin(np.radians(th))
        u, v = np.stack([Cy - Dy, Cz - Dz]), np.stack([self.B[0] - Dy, self.B[1] - Dz])
        c = (u * v).sum(0) / (np.hypot(*u) * np.hypot(*v))
        self.mu = np.degrees(np.arccos(np.clip(c, -1, 1)))[order]
        self.dphi_dth = np.abs(np.gradient(phi, th))[order]

    @property
    def angle_range(self):
        return float(self._ang[0]), float(self._ang[-1])

    def crank_angle(self, angle: float) -> float:
        return float(np.interp(angle, self._ang, self._th))

    def crank_tip(self, th_deg: float):
        t = np.radians(th_deg)
        return self.A + self.rc * np.array([np.cos(t), np.sin(t)])

    def lug(self, angle: float):
        """Lug position at opening `angle` (deg)."""
        phi = np.radians(self.phi0 + self.s * angle)
        return self.B + self.rb * np.array([np.cos(phi), np.sin(phi)])

    def stats(self, lo=None, hi=None) -> dict:
        lo = self.op[0] if lo is None else lo
        hi = self.op[1] if hi is None else hi
        m = (self._ang >= lo) & (self._ang <= hi)
        mu = self.mu[m]
        return {
            "min_transmission_deg": float(np.min(np.minimum(mu, 180 - mu))),
            "speed_ratio_min": float(self.dphi_dth[m].min()),     # |d(link angle)/d(crank angle)|
            "speed_ratio_max": float(self.dphi_dth[m].max()),
            "crank_sweep_deg": float(abs(self.crank_angle(hi) - self.crank_angle(lo))),
            "stop_range_deg": self.angle_range,
        }


def jaw(cfg=None) -> Linkage:
    cfg = cfg or load()
    return Linkage((0.0, 0.0), cfg["jaw_linkage"])


def lip(cfg=None) -> Linkage:
    cfg = cfg or load()
    return Linkage(cfg["lip_linkage"]["U"], cfg["lip_linkage"])
