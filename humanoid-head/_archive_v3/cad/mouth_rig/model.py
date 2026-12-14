"""Mouth rig geometry (Build123d). Rig frame: hinge axis = X through origin, +Y forward, +Z up. mm.

Parts are built in the CLOSED pose. Plates/chin cup are stand-ins (envelopes), not final cosmetic geometry.
Prototype features that are deliberately simplified (documented in docs/mouth_rig_report.md):
  - no fillets / lightening; fasteners modelled only as holes; servo mounts are blocks, not final brackets.
"""
from __future__ import annotations
import numpy as np
from scipy.spatial import ConvexHull
from build123d import (Box, Cylinder, Pos, Rot, BuildPart, BuildSketch, Plane, Polygon, extrude, mirror, Part)
from hh import config
from cad.mouth_rig import design


# ---------- helpers ----------
def box(x0, x1, y0, y1, z0, z1) -> Part:
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def cylx(y, z, r, x0, x1) -> Part:
    """Cylinder with axis along X between x0 and x1 at (y, z)."""
    return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, x1 - x0)


def slot_x(y, z, w, length, x0, x1, along="z") -> Part:
    """Slot (stadium) cut-tool with axis along X; long direction along z or y."""
    r = w / 2
    body = box(x0, x1, y - (r if along == "z" else length / 2), y + (r if along == "z" else length / 2),
               z - (length / 2 if along == "z" else r), z + (length / 2 if along == "z" else r))
    dy, dz = (0, length / 2) if along == "z" else (length / 2, 0)
    return body + cylx(y + dy, z + dz, r, x0, x1) + cylx(y - dy, z - dz, r, x0, x1)


def hull_plate(circles, extra_pts, x0, x1) -> Part:
    """Convex-hull plate in the YZ plane from circles [(y,z,r)] and extra points, extruded x0..x1."""
    pts = []
    for (cy, cz, r) in circles:
        for a in np.linspace(0, 2 * np.pi, 32, endpoint=False):
            pts.append((cy + r * np.cos(a), cz + r * np.sin(a)))
    pts += list(extra_pts)
    pts = np.array(pts)
    hull = pts[ConvexHull(pts).vertices]
    with BuildPart() as bp:
        with BuildSketch(Plane.YZ):
            Polygon(*[tuple(p) for p in hull], align=None)
        extrude(amount=x1 - x0)
    return Pos(x0, 0, 0) * bp.part


def servo_body(spec: dict, shaft_yz) -> Part:
    L, W, H = config.actuators()[spec["name"]]["dims_mm"]
    sy, sz = shaft_yz
    y1 = sy + spec["shaft_end_offset"]
    y0 = y1 - L
    return box(spec["x"][0], spec["x"][1], y0, y1, sz - W / 2, sz + W / 2)


def lever(length, x0, x1, hub_r=7.0, end_r=4.5, hole_r=1.6) -> Part:
    """Flat link in YZ plane along +Y from origin to (length, 0), with pivot holes at both ends."""
    with BuildPart() as bp:
        with BuildSketch(Plane.YZ):
            Polygon((0, -hub_r), (length, -end_r), (length, end_r), (0, hub_r), align=None)
        extrude(amount=x1 - x0)
    p = Pos(x0, 0, 0) * bp.part
    p = p + cylx(0, 0, hub_r, x0, x1) + cylx(length, 0, end_r, x0, x1)
    return p - cylx(0, 0, hole_r, x0 - 1, x1 + 1) - cylx(length, 0, hole_r, x0 - 1, x1 + 1)


# ---------- the rig ----------
def build(cfg: dict | None = None) -> dict[str, Part]:
    cfg = cfg or design.load()
    P = config.params()
    jl, ll = design.jaw(cfg), design.lip(cfg)
    zb = cfg["base_top"]
    hg, ck, ja, ch = cfg["hinge"], cfg["cheek"], cfg["jaw_arm"], cfg["chin"]
    sm, sl = cfg["servo_main"], cfg["servo_lip"]
    parts: dict[str, Part] = {}

    # --- base with adjustment slots (cheeks along Y, servo cradle along Y)
    bx, by, bt = cfg["base"]["x"], cfg["base"]["y"], cfg["base"]["t"]
    base = box(bx[0], bx[1], by[0], by[1], zb - bt, zb)
    for xs in (-64.0, 64.0):                           # cheek bolts
        for yc in (5.0, 55.0):
            base = base - slot_x(yc, zb - bt / 2, 4.4, 24, xs - 2.2, xs + 2.2, along="y")
    for xs in (-12.0, 8.0):                            # servo cradle bolts
        base = base - slot_x(-10.0, zb - bt / 2, 4.4, 30, xs - 2.2, xs + 2.2, along="y")
    parts["base"] = base

    # --- cheeks (hinge shaft carried in vertical adjusting slot) + crossbar
    for side, sgn in (("R", 1), ("L", -1)):
        x0, x1 = sorted((sgn * ck["x_in"], sgn * (ck["x_in"] + ck["t"])))
        c = box(x0, x1, ck["y"][0], ck["y"][1], zb, ck["z_top"])
        c = c - slot_x(0.0, 0.0, ck["slot_w"], ck["slot_len"], x0 - 1, x1 + 1, along="z")
        parts[f"cheek_{side}"] = c
    cb = cfg["crossbar"]
    parts["crossbar"] = box(-(ck["x_in"] + ck["t"]), ck["x_in"] + ck["t"], cb["y"][0], cb["y"][1], cb["z"][0], cb["z"][1])
    parts["shaft"] = cylx(0, 0, hg["shaft_d"] / 2, hg["shaft_x"][0], hg["shaft_x"][1])

    # --- main servo, cradle, horn, coupler, lug beam
    A = cfg["jaw_linkage"]["A"]
    smb = servo_body(sm, A)
    parts["servo_main"] = smb
    W = config.actuators()[sm["name"]]["dims_mm"][1]
    ycr0, ycr1 = A[0] - (config.actuators()[sm["name"]]["dims_mm"][0] - sm["shaft_end_offset"]) - 2, A[0] + sm["shaft_end_offset"] + 2
    parts["cradle"] = box(sm["x"][0], sm["x"][1], ycr0, ycr1, zb, A[1] - W / 2)
    th0 = jl.crank_angle(0.0)
    horn = lever(jl.rc, *sm["horn_x"])                  # built along +Y at origin
    parts["horn"] = Pos(0, A[0], A[1]) * Rot(th0, 0, 0) * horn
    L = jl.L
    parts["coupler"] = _coupler_at(jl, 0.0, sm["coupler_x"])

    # --- jaw arms (bearing seats outside, shaft clear-hole), lug beam, bridge, chin cup, lower plates
    lug = jl.lug(0.0)
    seat_d = design_bearing_od(hg["bearing"]) + 2 * hg["seat_clear"]
    for side, sgn in (("R", 1), ("L", -1)):
        x0, x1 = sorted((sgn * ja["x_in"], sgn * (ja["x_in"] + ja["t"])))
        arm = hull_plate([(0, 0, ja["boss_r"]), (lug[0], lug[1], 12.0)],
                         [(88, ch["bridge_z"][0]), (104, ch["bridge_z"][0]), (104, ch["bridge_z"][1]), (88, ch["bridge_z"][1])],
                         x0, x1)
        outer0, outer1 = (x1 - hg["seat_depth"], x1) if sgn > 0 else (x0, x0 + hg["seat_depth"])
        arm = arm - cylx(0, 0, seat_d / 2, outer0, outer1) - cylx(0, 0, (hg["shaft_d"] + 1.4) / 2, x0 - 1, x1 + 1)
        # two M3 holes for the lug beam flange (right arm only)
        if side == "R":
            for dy in (-6.0, 6.0):
                arm = arm - cylx(lug[0] + dy, lug[1], 1.7, x0 - 1, x1 + 1)
        parts[f"arm_{side}"] = arm
    bx0 = ja["x_in"]
    pad_x0, pad_x1 = bx0 - 4.0, bx0
    beam = box(sm["beam_x_inner"], pad_x1, lug[0] - 4, lug[0] + 4, lug[1] - 4, lug[1] + 4)
    beam = beam + box(pad_x0, pad_x1, lug[0] - 10, lug[0] + 10, lug[1] - 10, lug[1] + 10)
    beam = beam - cylx(lug[0], lug[1], 1.25, sm["beam_x_inner"] - 1, sm["beam_x_inner"] + 8)     # M3 tap/insert pilot
    for dy in (-6.0, 6.0):
        beam = beam - cylx(lug[0] + dy, lug[1], 2.1, pad_x0 - 1, pad_x0 + 6)                       # insert pilots
    parts["lug_beam"] = beam
    xo = ja["x_in"] + ja["t"]
    parts["bridge"] = box(-xo, xo, ch["bridge_y"][0], ch["bridge_y"][1], ch["bridge_z"][0], ch["bridge_z"][1])
    parts["chin_cup"] = box(-ch["cup_x"], ch["cup_x"], ch["cup_y"][0], ch["cup_y"][1], ch["cup_z"][0], ch["cup_z"][1])
    zl = cfg["mouth_line_z"]
    pt = ch["plate_t"]
    y0p = ch["bridge_y"][1]
    low = None
    for xc in (-31.0, 0.0, 31.0):
        pl = box(xc - 14.5, xc + 14.5, y0p, y0p + pt, zl - 18, zl)
        low = pl if low is None else low + pl
    parts["lower_plates"] = low

    # --- upper-lip carrier: pivot plates, arms, pad, palate, plates, micro servo + linkage
    U = cfg["lip_linkage"]["U"]
    plx0, plx1 = sl["plate_x"]
    for side, sgn in (("R", 1), ("L", -1)):
        a0, a1 = sorted((sgn * sl["plate_x"][0], sgn * sl["plate_x"][1]))
        pl = box(a0, a1, cb["y"][0], U[0] + 18.0, U[1] - 17.0, cb["z"][1])
        parts[f"upper_plate_{side}"] = pl - cylx(U[0], U[1], 1.6, a0 - 1, a1 + 1)
    lug_u = ll.lug(0.0)
    zu0, zu1 = zl + cfg["lip_gap"], zl + cfg["lip_gap"] + 25.5
    for side, sgn in (("R", 1), ("L", -1)):
        a0, a1 = sorted((sgn * sl["arm_x"][0], sgn * sl["arm_x"][1]))
        arm = hull_plate([(U[0], U[1], 6.0), (lug_u[0], lug_u[1], 5.0)],
                         [(90, zu0), (100, zu0), (100, zu1), (90, zu1)], a0, a1)
        arm = arm - cylx(U[0], U[1], 1.6, a0 - 1, a1 + 1)
        if side == "R":
            arm = arm - cylx(lug_u[0], lug_u[1], 1.25, a0, a0 + 3.5)
        parts[f"upper_arm_{side}"] = arm
    ax = sl["arm_x"][1]
    parts["upper_pad"] = box(-ax, ax, ch["bridge_y"][0], ch["bridge_y"][1], zu0, zu1)
    parts["palate"] = box(-35, 35, 40, ch["bridge_y"][0], zu0, zu0 + 3.0)
    up = None
    for xc in (-31.0, 0.0, 31.0):
        pl = box(xc - 14.5, xc + 14.5, ch["bridge_y"][1], ch["bridge_y"][1] + pt, zu0, zu0 + 22.5)
        up = pl if up is None else up + pl
    parts["upper_plates"] = up
    Al = cfg["lip_linkage"]["A"]
    parts["lip_servo"] = servo_body(sl, Al)
    dl = config.actuators()[sl["name"]]["dims_mm"]
    parts["lip_bracket"] = box(sl["x"][0] - 0.5, sl["x"][1] - 3.0, Al[0] - (dl[0] - sl["shaft_end_offset"]) - 2,
                               Al[0] + sl["shaft_end_offset"] + 2, cb["z"][1], Al[1] - dl[1] / 2)
    th0u = ll.crank_angle(0.0)
    parts["lip_horn"] = Pos(0, Al[0], Al[1]) * Rot(th0u, 0, 0) * lever(ll.rc, *sl["horn_x"], hub_r=5.0, end_r=3.5)
    parts["lip_coupler"] = _coupler_at(ll, 0.0, sl["coupler_x"], hub_r=3.5, end_r=3.5)

    # --- hardware stand-ins (for BOM / mass only; excluded from collision)
    return parts


def design_bearing_od(name: str) -> float:
    from cad.common.hardware import BEARINGS
    return BEARINGS[name][0]


def coupler_local(length, x0, x1, hub_r=4.5, end_r=4.5) -> Part:
    """Coupler built along +Y from origin (crank end) to (length, 0) (lug end)."""
    return lever(length, x0, x1, hub_r=hub_r, end_r=end_r)


def _coupler_at(link: design.Linkage, angle: float, xspan, hub_r=4.5, end_r=4.5) -> Part:
    C = link.crank_tip(link.crank_angle(angle))
    D = link.lug(angle)
    v = D - C
    ang = float(np.degrees(np.arctan2(v[1], v[0])))
    return Pos(0, C[0], C[1]) * Rot(ang, 0, 0) * coupler_local(float(np.hypot(*v)), *xspan, hub_r=hub_r, end_r=end_r)
