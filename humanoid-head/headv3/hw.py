"""Hardware features from docs/BUILD_STANDARD.md. Every helper returns rig ops (holes are 'late': cut after all solids).
P = point on the face the feature enters from, n = outward normal of that face (the hole goes into -n)."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ---- numbers (mm) -- coupon-confirmed values replace these
INS_D, INS_L, INS_BOSS = 4.0, 5.0, 8.0          # M3 short heat-set insert hole, depth, boss OD
M3_CLR, M3_CB_D, M3_CB_H = 3.4, 6.2, 3.2        # M3 clearance, SHCS counterbore
M3_HEAD = (5.5, 3.0)                            # SHCS head d, h
M2_PILOT, M2_CLR = 1.7, 2.2                     # M2 self-tap pilot, clearance
BUSH_D, PIN_EYE = 3.15, 7.0                     # brass tube seat, eye OD around it
PIN_D = 2.0                                     # PIVOT STANDARD: 2 mm pin, glued in ONE part. v4n: cut from 2 mm BRASS rod (3 mm heavy pins: stock steel dowels)
PIN_FIX, PIN_RUN = 2.0, 2.25                    # glue bore (snug; CA / epoxy) | running bore in every part that turns on it *(coupon)*
PIN3_FIX, PIN3_RUN = 3.0, 3.25                   # HEAVY PIVOTS (jaw crank + link, 2026-12-15): 3 mm dowel, glue bore | running bore *(coupon)*
BRG_OD, BRG_W, BRG_SEAT = 8.0, 4.0, 5.6         # jaw hinge: F693ZZ flanged ball bearing 3 x 8 x 4 on an M3 screw; seat ring that clamps the inner race
PIN_EYE_OD = 6.0                                # min eye OD round a pin bore (1.9 wall)
SERVO_PILOT = 1.7                               # MG90S supplied self-tappers
HORN_PILOT, HORN_DRIVER = 1.5, 5.5
ROD_PRESS, ROD_SLIDE = 3.0, 3.2
WALL, WALL_MIN = 3.0, 2.4
ARM_T = {'MICRO': 2.5, 'BIG': 5.0}              # arm thickness on the horn. Torque bends the arm IN its plane, so the
                                                # width (>= 7) carries it: 2.5 x 7 PLA ~10 MPa at MG90S stall. BIG 5-6 for pin thread.
LINK_T, LINK_W = 3.0, 7.0
MG996R_HOLES_V = 5.0                            # big servo (now DS3225): ear holes +-5 across the ear (pattern 10.0 x 49.5)
MG996R_HORN_R = (18.5, 24.5)                    # slot ends for the 25T metal arm's two M3 holes: sellers list 19-20 and 23.5-24 from the shaft (MEASURE)
MG996R_HORN_PILOT = 1.8
M3_TF_PILOT = 2.5                               # M3 thread-forming screw pilot in PLA/PETG (unused since v4m: the jaw servo ears screw into heat-set inserts)

R = None                                        # set by rig.py on import (Fusion loads rig without sys.modules)
def _rig():
    return R

def _hole(P, n, t, d):
    R = _rig(); h = R.holes(R.perp_frame(P, n), t, [(0.0, 0.0, d)]); h['late'] = True; return h

def insert(P, n, depth=INS_L):
    """heat-set insert hole entering the face at P"""
    return [_hole(P, n, (-depth, 0.2), INS_D)]

def bolt(P, n, length, cb=True):
    """M3 clearance through `length` of material from the face at P, optional SHCS counterbore at P"""
    o = [_hole(P, n, (-length - 0.2, 0.2), M3_CLR)]
    if cb: o.append(_hole(P, n, (-M3_CB_H, 0.2), M3_CB_D))
    return o

def boss(P, n, h, od=INS_BOSS):
    """solid cylinder from P along n for h (merge it into a wall; then put insert() at its end face)"""
    R = _rig(); return [R.cyl(P, R.add(P, R.mul(n, h)), od / 2)]

def pilot(P, n, depth, d=M2_PILOT):
    return [_hole(P, n, (-depth, 0.2), d)]

def through(frame, t, pts):
    """plain through-holes in a plate frame (cut last)"""
    R = _rig(); h = R.holes(frame, (t[0] - 0.1, t[1] + 0.1), pts); h['late'] = True; return h

TIE_SLOT = (4.0, 2.0)            # 2.5 mm zip ties: pair of 4 x 2 slots, 6 apart, strap goes in one and out the other

def tie_slots(frame, t, c, along=(1.0, 0.0), gap=6.0):
    """zip-tie slot pair through a plate (frame (a, b), t-range) centred at c, the pair spaced along `along`"""
    R = _rig(); L, W = TIE_SLOT; ua = (along[0], along[1]); vb = (-along[1], along[0])
    out = []
    for s in (-gap / 2, gap / 2):
        cx, cy = c[0] + ua[0] * s, c[1] + ua[1] * s
        pts = [(cx + ua[0] * da * W / 2 + vb[0] * db * L / 2, cy + ua[1] * da * W / 2 + vb[1] * db * L / 2) for da, db in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        p = R.plate(frame, (t[0] - 0.1, t[1] + 0.1), R.seg_poly(pts), cut=True); p['late'] = True; out.append(p)
    return out
