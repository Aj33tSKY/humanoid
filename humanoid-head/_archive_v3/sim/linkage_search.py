"""Grid search for a crank-coupler-rocker linkage that swings a hinged link through a target angle window.

Convention (rig frame, YZ plane; Y forward, Z up; angles about +X, 0 deg = +Y, positive toward +Z):
  B = rocker (hinge) pivot, A = servo shaft, crank r_c, coupler L, rocker = lug radius r_b about B.
  OPENING of the hinged link = rotation by -theta about +X, so the lug angle phi DECREASES as it opens.
  closed lug angle phi0 = phi at the closed end of the window.
"""
from __future__ import annotations
import itertools
import numpy as np
from hh import kin


def _mu(Cy, Cz, Dy, Dz, B):
    ux, uz = Cy - Dy, Cz - Dz
    vx, vz = B[0] - Dy, B[1] - Dz
    c = (ux * vx + uz * vz) / (np.hypot(ux, uz) * np.hypot(vx, vz))
    return np.degrees(np.arccos(np.clip(c, -1, 1)))


def search(B, A_ys, A_zs, crank_radii, couplers, rocker_radii, window_deg,
           phi0_range=(-65.0, -10.0), min_trans=45.0, speed_range=(0.7, 1.6),
           max_crank_sweep=80.0, theta_step=1.0, top=15, opening_sign=-1):
    """opening_sign=-1: lug angle decreases as link opens (jaw). +1: increases (upper lip lifting forward end)."""
    B = np.asarray(B, float)
    th = np.arange(0.0, 360.0, theta_step)
    out = []
    for Ay, Az, rc, L, rb, br in itertools.product(A_ys, A_zs, crank_radii, couplers, rocker_radii, (1, -1)):
        A = np.array([Ay, Az], float)
        Dy, Dz, ok = kin.solve_array(A, B, rc, L, rb, th, br)
        if ok.sum() < 3:
            continue
        Cy = Ay + rc * np.cos(np.radians(th))
        Cz = Az + rc * np.sin(np.radians(th))
        phi = np.degrees(np.arctan2(Dz - B[1], Dy - B[0]))
        mu = _mu(Cy, Cz, Dy, Dz, B)
        # split into contiguous feasible runs, unwrap phi inside each
        idx = np.flatnonzero(ok)
        runs = np.split(idx, np.flatnonzero(np.diff(idx) != 1) + 1)
        for run in runs:
            if run.size < 4:
                continue
            p = np.degrees(np.unwrap(np.radians(phi[run])))
            dp = np.diff(p)
            # require monotone phi in the run (split further on sign changes)
            sgn = np.sign(dp)
            cuts = np.flatnonzero(sgn[1:] != sgn[:-1]) + 1
            for seg in np.split(np.arange(run.size), cuts + 1):
                if seg.size < 4:
                    continue
                ps, ms, ts = p[seg], mu[run][seg], th[run][seg]
                total = abs(ps[-1] - ps[0])
                if total < window_deg:
                    continue
                direction = np.sign(ps[-1] - ps[0])
                # window: closed end = higher phi when opening_sign=-1
                for i in range(0, seg.size - 1):
                    target = ps[i] + direction * window_deg
                    j = np.searchsorted(direction * ps, direction * target)
                    if j >= seg.size:
                        break
                    w = slice(i, j + 1)
                    # closed end is the end where phi is larger (opening lowers phi) for opening_sign=-1
                    phi_hi, phi_lo = max(ps[i], ps[j]), min(ps[i], ps[j])
                    phi0 = phi_hi if opening_sign < 0 else phi_lo
                    # normalise phi0 to (-180,180]
                    phi0n = (phi0 + 180) % 360 - 180
                    if not (phi0_range[0] <= phi0n <= phi0_range[1]):
                        continue
                    mt = float(np.min(np.minimum(ms[w], 180 - ms[w])))
                    if mt < min_trans:
                        continue
                    dphi_dth = np.abs(np.gradient(ps[w], ts[w])) if (j - i) >= 2 else np.abs(dp[i:j + 1] / theta_step)
                    s_min, s_max = float(dphi_dth.min()), float(dphi_dth.max())
                    if s_min < speed_range[0] or s_max > speed_range[1]:
                        continue
                    sweep = abs(ts[j] - ts[i])
                    if sweep > max_crank_sweep:
                        continue
                    # reward transmission angle only up to 70 deg; prefer compact crank, larger lug radius (lower rod force)
                    score = min(mt, 70.0) - 30 * abs(0.5 * (s_min + s_max) - 1.0) - 0.1 * sweep - 0.2 * rc + 0.1 * rb
                    out.append(dict(score=score, Ay=Ay, Az=Az, r_crank=rc, L_coupler=L, r_rocker=rb, branch=br,
                                    theta_start=float(ts[i]), theta_end=float(ts[j]), crank_sweep=float(sweep),
                                    min_trans=mt, speed_min=s_min, speed_max=s_max, phi0=float(phi0n)))
    out.sort(key=lambda d: -d["score"])
    return out[:top]


if __name__ == "__main__":
    from hh import config
    res = search(B=(0.0, 0.0), A_ys=np.arange(-20, 41, 5), A_zs=np.arange(-110, -59, 5),
                 crank_radii=[30, 35, 40, 45], couplers=[40, 47.12, 55, 62], rocker_radii=[40, 46, 52],
                 window_deg=32.0)
    for r in res[:8]:
        print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()})
    print(len(res), "candidates")
