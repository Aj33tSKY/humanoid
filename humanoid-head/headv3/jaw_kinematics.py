"""Jaw four-bar in the side plane (y forward, z up), mm. Ground = skull. Crank = jaw servo arm (pivot S).
Coupler = jaw (points A on the crank, B on the rear link, C = chin). Rocker = rear swing link (pivot R).
Solve the jaw pose for each servo angle; report chin travel, jaw rotation, condyle (B) slide and
transmission angles (want 40..140 deg everywhere)."""
import numpy as np
from scipy.optimize import fsolve

S = np.array([-62.0, -62.0])     # servo shaft (MK.2 drawing horn circle)
R = np.array([-95.0, -60.0])     # rear swing-link pivot on the skull
A0 = np.array([-55.0, -80.0])    # crank-to-jaw pin, closed  (crank r = |A0-S|)
B0 = np.array([-92.0, -85.0])    # swing-link-to-jaw pin, closed (link L = |B0-R|)
C0 = np.array([12.0, -125.0])    # chin
rc, Lr = np.linalg.norm(A0 - S), np.linalg.norm(B0 - R)

def rot(p, a, c):
    c_, s_ = np.cos(a), np.sin(a); d = p - c
    return c + np.array([c_ * d[0] - s_ * d[1], s_ * d[0] + c_ * d[1]])

def pose(th, guess):
    A = rot(A0, th, S)                                     # crank turned by th
    def f(x):                                              # jaw: rotate by phi about A0, then move A0 -> A
        phi = x[0]; B = rot(B0, phi, A0) - A0 + A
        return [np.linalg.norm(B - R) - Lr]
    phi = fsolve(f, guess)[0]
    T = lambda p: rot(p, phi, A0) - A0 + A
    return phi, A, T(B0), T(C0)

def ang(u, v):
    return np.degrees(np.arccos(np.clip(u @ v / np.linalg.norm(u) / np.linalg.norm(v), -1, 1)))

print(f"crank r = {rc:.1f}  rear link L = {Lr:.1f}")
g = 0.0
for th_deg in range(0, -61, -10):                           # servo turns clockwise (seen from +x) to open
    phi, A, B, C = pose(np.radians(th_deg), g); g = phi
    tA = ang(A - S, B - A); tB = ang(B - R, A - B)
    print(f"servo {th_deg:4d}  jaw rot {np.degrees(phi):6.1f}  chin d=({C[0]-C0[0]:6.1f},{C[1]-C0[1]:6.1f})  "
          f"condyle d=({B[0]-B0[0]:5.1f},{B[1]-B0[1]:5.1f})  transmission A {tA:5.0f} B {tB:5.0f}")
