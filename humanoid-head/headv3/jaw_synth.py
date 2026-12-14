"""Synthesise the jaw four-bar: choose the crank pin A0, swing-link pins B0/R (S = servo shaft fixed by the
layout) so the jaw opens 20 deg with a TMJ-like forward slide of the condyle, good transmission angles."""
import numpy as np
from scipy.optimize import minimize, fsolve
from jaw_kinematics import rot, ang

S = np.array([-62.0, -62.0]); C0 = np.array([12.0, -125.0])
TH = np.radians(np.linspace(0, 70, 15))          # servo sweep, both senses tried
TARGET_PHI = np.radians(-20.0); TARGET_SLIDE = np.array([6.0, -3.0])

def sweep(x, sense):
    A0, B0, R = x[0:2], x[2:4], x[4:6]
    Lr = np.linalg.norm(B0 - R); out = []; g = 0.0
    for th in TH * sense:
        A = rot(A0, th, S)
        f = lambda p: [np.linalg.norm(rot(B0, p[0], A0) - A0 + A - R) - Lr]
        sol, info, ier, _ = fsolve(f, [g], full_output=True)
        if ier != 1: return None
        g = sol[0]; B = rot(B0, g, A0) - A0 + A
        out.append((g, A, B))
    return out

def cost(x, sense):
    A0, B0, R = x[0:2], x[2:4], x[4:6]
    rc, Lr = np.linalg.norm(A0 - S), np.linalg.norm(B0 - R)
    if not (10 <= rc <= 25 and 12 <= Lr <= 35): return 1e4
    sw = sweep(x, sense)
    if sw is None: return 1e4
    phi, A, B = sw[-1]
    c = 10 * (np.degrees(phi - TARGET_PHI)) ** 2 + np.sum((B - B0 - TARGET_SLIDE) ** 2)
    for p, A, B in sw:
        for t in (ang(A - S, B - A), ang(B - R, A - B)):
            if t < 45 or t > 135: c += (min(abs(t - 45), abs(t - 135)) + 5) ** 2
    ph = [s[0] for s in sw]
    if np.any(np.diff(ph) * np.sign(TARGET_PHI) < -1e-4): c += 1e3     # must open monotonically
    # keep pins inside the jaw region (behind chin, below/behind the servo)
    for p in (A0, B0):
        if not (-110 < p[0] < -20 and -110 < p[1] < -60): c += 100
    if not (-130 < R[0] < -60 and -90 < R[1] < -40): c += 100
    return c

best = None
rng = np.random.default_rng(1)
for sense in (1, -1):
    for k in range(40):
        x0 = np.array([rng.uniform(-80, -40), rng.uniform(-95, -65), rng.uniform(-105, -80), rng.uniform(-95, -70),
                       rng.uniform(-115, -75), rng.uniform(-80, -45)])
        r = minimize(cost, x0, args=(sense,), method='Nelder-Mead', options=dict(maxiter=1500, xatol=0.05, fatol=0.01))
        if best is None or r.fun < best[0]: best = (r.fun, r.x, sense)
c, x, sense = best
A0, B0, R = x[0:2], x[2:4], x[4:6]
print(f"cost {c:.2f} sense {sense}  A0 {A0.round(1)}  B0 {B0.round(1)}  R {R.round(1)}  crank r {np.linalg.norm(A0-S):.1f}  link L {np.linalg.norm(B0-R):.1f}")
for (p, A, B), th in zip(sweep(x, sense), TH):
    Cc = rot(C0, p, A0) - A0 + A
    print(f"servo {np.degrees(th)*sense:5.0f}  jaw {np.degrees(p):6.1f}  chin d=({Cc[0]-C0[0]:5.1f},{Cc[1]-C0[1]:6.1f})  "
          f"condyle d=({B[0]-B0[0]:5.1f},{B[1]-B0[1]:5.1f})  trans A {ang(A-S,B-A):4.0f} B {ang(B-R,A-B):4.0f}")
np.save('jaw_fourbar.npy', np.r_[x, sense])
