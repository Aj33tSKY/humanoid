"""Husk Mk.2 skeleton - reverse-engineered architecture model (v2).

Source of geometry: reference_material/Sketches.png (HUSK MK.2 PROTOTYPE V.1 drawing), digitised at 3.94 px/mm
(front: x=(px-602)/3.93, z=(1129-py)/3.944; side: y=(2083-px)/3.95). Raw detections: reference/drawing_nodes_px.json.
Node ids F## / S## refer to front / side detections (docs/husk_reverse_engineering.md has the full table).

Head frame: X = viewer's right, Y = forward (0 = rearmost point, face front ~190), Z = up (0 = chin underside).
Confidence per node: V = dimensioned on drawing, D = digitised from drawing, O = seen in video, A = inferred.

Hinge standard (creator, confirmed): plain printed holes sized for M2 screws (drawing O2.1), brass tube bushings
(3 mm OD -> drawing O3.15 seat) on high-wear joints. No shoulder screws.
"""
from __future__ import annotations
import numpy as np
import trimesh
from trimesh.creation import box, cylinder, icosphere
from trimesh.geometry import align_vectors

# ------------------------------------------------------------------ nodes (mm)
EX, EY, EZ = 74.91 / 2, 149.5, 128.7          # eye centres: IPD V(74.91), y,z D(S7, B-B line)
N = {
    # eyes / lids
    "eye_L": (-EX, EY, EZ), "eye_R": (EX, EY, EZ),
    "lidpin_up": (0, 149.2, 144.4), "lidpin_lo": (0, 149.2, 113.7),          # D S3/S11 (x = eye x)
    "rack_shaft_up": (0, 90.5, 135.2), "rack_shaft_lo": (0, 90.5, 121.5),    # D S5/S10
    # brows / forehead
    "brow_shaft_L": (-38.3, 150.0, 206.5), "brow_shaft_R": (38.3, 150.0, 206.5),     # D F0/F1 (y A)
    "brow_horn_L": (-24.8, 152.0, 193.1), "brow_horn_R": (24.0, 152.0, 193.3),       # D F2/F3
    "brow_in_L": (-22.0, 152.0, 142.9), "brow_in_R": (22.0, 152.0, 142.9),           # D F10 (mirrored)
    "brow_out_L": (-59.4, 140.0, 134.5), "brow_out_R": (59.4, 140.0, 134.5),         # D F11 (mirrored)
    "brow_hex_L": (-48.0, 146.0, 176.1), "brow_hex_R": (47.5, 146.0, 175.3),         # D F5/F6, S(y)
    "fh_shaft": (0, 120.1, 187.0), "fh_horn": (0, 112.0, 181.7),                     # D S0/S1
    "fh_node": (0, 150.8, 177.4), "glabella": (0, 152.0, 154.5),                      # D S2 / F7
    "fh_gable_hex": (0, 104.6, 149.0),                                                # D side hex
    # nose / spine
    "nose_top": (0, 158.0, 110.2), "nose_tip": (0, 188.7, 95.7), "nose_low": (0, 179.4, 84.8),  # D F14/S15/S20
    # cheeks
    "cheek_pivot_L": (-38.0, 121.1, 123.1), "cheek_pivot_R": (38.0, 121.1, 123.1),   # D S8
    "cheek_node_L": (-38.5, 149.5, 100.0), "cheek_node_R": (37.8, 149.5, 100.0),     # D F15/F16 + S16
    "cheek_out_L": (-46.2, 150.0, 73.4), "cheek_out_R": (46.2, 150.0, 73.4),         # D F24 (mirrored)
    "nose_side_L": (-15.0, 160.0, 85.2), "nose_side_R": (15.0, 160.0, 85.2),         # D F19/F21/F22/F23
    # upper lip
    "ulip_C": (0, 169.2, 66.8),                                                       # D F25/S25
    "ulip_cnr_L": (-16.4, 162.0, 63.5), "ulip_cnr_R": (15.4, 162.0, 63.5),           # D F26/F27 + S26
    "ulip_piv_L": (-11.0, 166.0, 73.0), "ulip_piv_R": (11.0, 166.0, 73.0),           # A
    # mouth corner five-bar (per side, plane x = +-42)
    "mc_up_shaft": (0, 91.8, 90.4), "mc_up_pin": (0, 100.4, 78.0),                   # D S18 shaft (S17 = rear tab screw) / S22
    "mc_lo_shaft": (0, 91.8, 25.0), "mc_lo_pin": (0, 100.4, 42.5),                   # D S36 shaft (S35 = tab screw) / S32 (35.5 V)
    "mc_corner": (0, 145.2, 57.2),                                                    # D S29 (47.12 V to S32)
    # jaw
    "jaw_hinge": (0, 102.0, 67.0),                                                    # D std-servo shaft, A as hinge
    "llip_C": (0, 158.1, 46.3), "llip_L1": (-12.1, 155.0, 47.0), "llip_R1": (10.8, 155.0, 47.3),
    "llip_L2": (-26.3, 148.0, 40.9), "llip_R2": (25.3, 148.0, 40.9),                 # D F29-F33 / S31-S34
    "chin": (1.7, 140.0, 7.7),                                                        # D F34 (y A)
}
N = {k: np.array(v, float) for k, v in N.items()}
MC_X = 42.0          # A: arc plane offset (front-view horseshoe at x ~ 30..48)
RACK = dict(x=(-39.15, 39.15), y=(73.0, 108.0), z=(100.0, 141.45))     # V 78.3 / 41.45, y D
JAW_SERVO = dict(y=(90.6, 131.3), z=(57.0, 79.0))                       # D (A-A hatched body)
LINK_UP, LINK_LO = 49.4, 47.12                                          # D / V
CR_UP = float(np.linalg.norm(N["mc_up_pin"][1:] - N["mc_up_shaft"][1:]))
CR_LO = float(np.linalg.norm(N["mc_lo_pin"][1:] - N["mc_lo_shaft"][1:]))

# ------------------------------------------------------------------ mesh helpers
def Tr(p):
    m = np.eye(4); m[:3, 3] = p; return m


def frame(xd, zd):
    """4x4 rotation with local x->xd, local z->zd."""
    zd = np.asarray(zd, float) / np.linalg.norm(zd)
    xd = np.asarray(xd, float); xd = xd - zd * xd.dot(zd); xd /= np.linalg.norm(xd)
    m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2] = xd, np.cross(zd, xd), zd; return m


def rot_axis(axis, deg, about=(0, 0, 0)):
    return trimesh.transformations.rotation_matrix(np.radians(deg), axis, about)


def hexboss(c, axis=(0, 1, 0), af=10.0, h=6.0):
    m = cylinder(radius=af / np.sqrt(3), height=h, sections=6)
    m.apply_transform(align_vectors((0, 0, 1), axis)); m.apply_translation(c); return m


def rod(p0, p1, r=1.0):
    return cylinder(radius=r, segment=[p0, p1], sections=10)


def dogbone(p0, p1, w=6.0, t=3.5, normal=(1, 0, 0), end_af=None):
    a = cylinder(radius=w / 2, height=t, sections=20)
    a.apply_transform(align_vectors((0, 0, 1), normal))
    m = trimesh.util.concatenate([a.copy().apply_translation(p0), a.copy().apply_translation(p1)]).convex_hull
    if end_af:
        m = trimesh.util.concatenate([m, hexboss(p0, normal, end_af, t + 2), hexboss(p1, normal, end_af, t + 2)])
    return m


def arc_pts(p0, p1, bulge, n=14, normal=(1, 0, 0)):
    """circular-ish arc from p0 to p1 bowed by `bulge` mm perpendicular to chord in the plane normal to `normal`."""
    p0, p1, nrm = map(lambda v: np.asarray(v, float), (p0, p1, normal))
    c = p1 - p0; perp = np.cross(nrm, c); perp /= np.linalg.norm(perp)
    t = np.linspace(0, 1, n)
    return p0[None] + t[:, None] * c[None] + (4 * bulge * t * (1 - t))[:, None] * perp[None]


def band(pts, w=5.0, t=2.0, normal=(1, 0, 0)):
    segs = [dogbone(pts[i], pts[i + 1], w, t, normal) for i in range(len(pts) - 1)]
    return trimesh.util.concatenate(segs)


def servo(shaft, shaft_dir, len_dir, kind="micro"):
    """Servo with output shaft top at `shaft`. micro = MG90S/SG90 class, std = MG996R/DS3218 class."""
    if kind == "micro":
        L, W, H, off, tabL, tabZ, boss = 22.8, 12.2, 22.7, 5.9, 32.3, 4.5, (6.0, 4.0)
    else:
        L, W, H, off, tabL, tabZ, boss = 40.7, 19.7, 37.0, 10.0, 54.5, 9.0, (10.0, 6.0)
    top = -boss[1]
    parts = [box(extents=(L, W, H), transform=Tr((L / 2 - off, 0, top - H / 2))),
             box(extents=(tabL, W, 2.5), transform=Tr((L / 2 - off, 0, top - tabZ))),
             cylinder(radius=boss[0] / 2, height=boss[1], transform=Tr((0, 0, top + boss[1] / 2)))]
    m = trimesh.util.concatenate(parts)
    m.apply_transform(frame(len_dir, shaft_dir)); m.apply_translation(shaft); return m


def shell(R, upper, front_cut=-4.0):
    s = icosphere(subdivisions=3, radius=R)
    s = trimesh.intersections.slice_mesh_plane(s, (0, 0, 1 if upper else -1), (0, 0, 0))
    return trimesh.intersections.slice_mesh_plane(s, (0, 1, 0), (0, front_cut, 0))


# ------------------------------------------------------------------ static + moving parts
COL = dict(frame="#4a4e55", node="#2f3237", link="#6b7078", servo="#2456b8", std="#1b1b1b", brass="#c9a227",
           eye="#e8f4ff", iris="#25c4ff", lid="#25272b", strip="#8f969e", spring="#b8bcc2")


def mirror_x(p):
    q = np.array(p, float); q[0] = -q[0]; return q


def side_pt(name, s):           # plane points defined at x=0 -> place at side s (-1 L, +1 R)
    q = N[name].copy(); q[0] = s * MC_X; return q


class Part:
    def __init__(self, name, mesh, body, color, kind="part", ends=None):
        self.name, self.mesh, self.body, self.color, self.kind, self.ends = name, mesh, body, color, kind, ends


def build():
    P: list[Part] = []
    add = lambda n, m, b, c, k="part", e=None: P.append(Part(n, m, b, COL[c], k, e))
    # ---- skeleton (fixed)
    add("spine", box(extents=(12, 12, 96), transform=Tr((0, 156, 132))), "fixed", "frame")
    add("rack", trimesh.util.concatenate([
        box(extents=(78.3, 35, 3), transform=Tr((0, 90.5, RACK["z"][0] + 1.5))),
        box(extents=(78.3, 35, 3), transform=Tr((0, 90.5, RACK["z"][1] - 1.5))),
        box(extents=(78.3, 3, 41.45), transform=Tr((0, RACK["y"][0] + 1.5, 120.7))),
        *[box(extents=(3, 35, 41.45), transform=Tr((x, 90.5, 120.7))) for x in (-39.15 + 1.5, -13, 13, 39.15 - 1.5)]]),
        "fixed", "frame")
    gable = band(np.array([[0, 154, 150], [0, 131, 168], [0, 98, 147]]), 7, 5)
    add("gable", trimesh.util.concatenate([gable.copy().apply_translation((x, 0, 0)) for x in (-30, 30)]
                                          + [box(extents=(66, 6, 5), transform=Tr((0, 131, 168)))]), "fixed", "frame")
    for s, tag in ((-1, "L"), (1, "R")):
        c = N[f"eye_{tag}"]
        cup = trimesh.util.concatenate([box(extents=(44, 6, 6), transform=Tr(c + (0, -12, 19))),
                                        box(extents=(44, 6, 6), transform=Tr(c + (0, -12, -19))),
                                        box(extents=(6, 6, 44), transform=Tr(c + (s * 19, -12, 0))),
                                        box(extents=(6, 6, 44), transform=Tr(c + (-s * 19, -12, 0)))])
        add(f"eye_frame_{tag}", cup, "fixed", "frame")
        add(f"eye_deck_{tag}", box(extents=(40, 40, 4), transform=Tr((c[0], 128, 104))), "fixed", "frame")
        for nm in ("brow_hex", "cheek_out", "nose_side"):
            add(f"{nm}_{tag}", hexboss(N[f"{nm}_{tag}"], (0, 1, 0), 10, 6), "fixed", "node")
        add(f"brow_servo_{tag}", servo(N[f"brow_shaft_{tag}"] + (0, -4, 0), (0, 1, 0), (s, 0, -1.2)), "fixed", "servo")
        add(f"brow_bracket_{tag}", dogbone(N[f"brow_hex_{tag}"], N[f"brow_shaft_{tag}"] + (s * 8, -8, -8), 8, 5, (0, 1, 0)), "fixed", "frame")
        # cheek outer link (static) nose_side -> cheek_out
        add(f"cheek_x_{tag}", dogbone(N[f"nose_side_{tag}"], N[f"cheek_out_{tag}"], 6, 3.5, (0, 1, 0)), "fixed", "link")
        # mouth-corner upper servo (skull fixed) + jaw side plates are below
        add(f"mc_up_servo_{tag}", servo(side_pt("mc_up_shaft", s) + (s * 4, 0, 0), (s, 0, 0), (0, -1, 0)), "fixed", "servo")
        add(f"cheek_pivot_{tag}", hexboss(N[f"cheek_pivot_{tag}"], (1, 0, 0), 9, 6), "fixed", "node")
    add("forehead_servo", servo(N["fh_shaft"] + (6, 0, 0), (1, 0, 0), (0, -0.3, 1)), "fixed", "servo")
    add("fh_gable_hex", hexboss(N["fh_gable_hex"], (1, 0, 0), 11, 6), "fixed", "node")
    add("glabella_hex", hexboss(N["glabella"], (0, 1, 0), 13, 7), "fixed", "node")
    add("nose_top_hex", hexboss(N["nose_top"], (0, 1, 0), 11, 6), "fixed", "node")
    add("nose", trimesh.util.concatenate([dogbone(N["nose_top"], N["nose_tip"], 10, 8, (1, 0, 0)),
                                          dogbone(N["nose_tip"], N["nose_low"], 9, 8, (1, 0, 0)),
                                          hexboss(N["nose_tip"], (0, 1, 0), 10, 6)]), "fixed", "frame")
    add("ulip_carrier", trimesh.util.concatenate([
        dogbone(N["nose_low"], N["ulip_C"], 8, 6, (1, 0, 0)), hexboss(N["ulip_C"], (0, 1, 0), 10, 6),
        dogbone(N["ulip_piv_L"], N["ulip_piv_R"], 6, 5, (0, 1, 0))]), "fixed", "frame")
    # rack servos: 3 columns x 2 levels, shafts along x (outboard for L/R)
    for col, x in (("L", -26.0), ("C", 0.0), ("R", 26.0)):
        sd = -1 if col == "L" else 1
        for lev in ("up", "lo"):
            sh = N[f"rack_shaft_{lev}"].copy(); sh[0] = x + sd * 11.5
            add(f"rack_servo_{col}_{lev}", servo(sh, (sd, 0, 0), (0, 1, 0)), "fixed", "servo")
    # jaw servo (std), shaft +x at hinge, body across centre plane (A-A hatched section)
    add("jaw_servo", servo(N["jaw_hinge"] + (24, 0, 0), (1, 0, 0), (0, 1, 0), "std"), "fixed", "std")
    add("jaw_idler", hexboss(N["jaw_hinge"] + (-30, 0, 0), (1, 0, 0), 13, 6), "fixed", "node")

    # ---- eyes (body eye_L/eye_R), lids (lid_up_L ...)
    for s, tag in ((-1, "L"), (1, "R")):
        c = N[f"eye_{tag}"]
        ball = icosphere(subdivisions=3, radius=15.0).apply_translation(c)
        iris = cylinder(radius=6.0, height=1.2, transform=Tr((0, 0, 0)))
        iris.apply_transform(align_vectors((0, 0, 1), (0, 1, 0))); iris.apply_translation(c + (0, 14.6, 0))
        add(f"ball_{tag}", ball, f"eye_{tag}", "eye"); add(f"iris_{tag}", iris, f"eye_{tag}", "iris")
        for lev, up in (("up", True), ("lo", False)):
            sh = shell(15.6 if up else 15.9, up).apply_translation(c)
            pin = N[f"lidpin_{lev}"].copy(); pin[0] = c[0]
            lug = hexboss(pin, (1, 0, 0), 6, 4)
            ring = band(np.array([c + (-16.5 * 1, 0, 0), c + (0, 0, 16.5 if up else -16.5), c + (16.5, 0, 0)]) , 3, 2, (0, 1, 0))
            add(f"lid_{lev}_{tag}", trimesh.util.concatenate([sh, lug]), f"lid_{lev}_{tag}", "lid")
        # brow arc (R20 band over the eye) pivoting at outer brow node
        bpts = np.array([N[f"brow_out_{tag}"], c + (s * 6, 4, 21), N[f"brow_in_{tag}"]])
        add(f"brow_arc_{tag}", trimesh.util.concatenate([band(arc_pts(bpts[0], bpts[2], 7, 10, (0, 1, 0)), 6, 3, (0, 1, 0)),
                                                       hexboss(N[f"brow_in_{tag}"], (0, 1, 0), 8, 6),
                                                       hexboss(N[f"brow_out_{tag}"], (0, 1, 0), 10, 6)]), f"brow_{tag}", "link")
        # cheek lever (rotates about x at pivot)
        add(f"cheek_lever_{tag}", dogbone(N[f"cheek_pivot_{tag}"], N[f"cheek_node_{tag}"], 7, 4, (1, 0, 0), end_af=10), f"cheek_{tag}", "link")
        # upper-lip corner plate (hinged on carrier)
        add(f"ulip_corner_{tag}", trimesh.util.concatenate([dogbone(N[f"ulip_piv_{tag}"], N[f"ulip_cnr_{tag}"], 7, 4, (1, 0, 0)),
                                                          hexboss(N[f"ulip_cnr_{tag}"], (0, 1, 0), 10, 6)]), f"ulipc_{tag}", "node")
        # mouth-corner upper crank (fixed servo) and lower crank (servo rides on jaw)
        add(f"mc_up_crank_{tag}", dogbone(side_pt("mc_up_shaft", s), side_pt("mc_up_pin", s), 7, 3, (1, 0, 0)), f"mcu_{tag}", "link")
        add(f"mc_lo_servo_{tag}", servo(side_pt("mc_lo_shaft", s) + (s * 4, 0, 0), (s, 0, 0), (0, -1, 0)), "jaw", "servo")
        add(f"mc_lo_crank_{tag}", dogbone(side_pt("mc_lo_shaft", s), side_pt("mc_lo_pin", s), 7, 3, (1, 0, 0)), f"mcl_{tag}", "link")
        add(f"jaw_plate_{tag}", trimesh.util.concatenate([
            dogbone(N["jaw_hinge"] + (s * 34, 0, 0), side_pt("mc_lo_shaft", s) * (1, 1, 1) + (-s * 8, 6, 0), 14, 4, (1, 0, 0)),
            dogbone(side_pt("mc_lo_shaft", s) + (-s * 8, 6, 0), N[f"llip_{tag}2"] + (s * 6, -8, -10), 12, 4, (1, 0, 0))]), "jaw", "frame")
    # lower jaw: chin block, lower-lip horseshoe ring + hex nodes, under-bar, chin hex
    ring = arc_pts(N["llip_L2"], N["llip_R2"], 10.5, 14, (0, 0, 1))
    add("llip_ring", band(ring, 6, 4, (0, 0, 1)), "jaw", "frame")
    for k in ("llip_C", "llip_L1", "llip_R1", "llip_L2", "llip_R2"):
        add(k, hexboss(N[k], (0, 1, 0), 10, 6), "jaw", "node")
    add("chin_block", box(extents=(30, 28, 17), transform=Tr((0, 140, 30))), "jaw", "frame")
    add("chin_hex", hexboss(N["chin"], (0, 0, 1), 12, 6), "jaw", "node")
    add("jaw_underbar", band(arc_pts((0, 128, 24), (0, 92, 22), -6, 10), 8, 5), "jaw", "frame")
    add("jaw_crossbar", box(extents=(76, 8, 6), transform=Tr((0, 96, 22))), "jaw", "frame")

    # ---- links between moving nodes (rigid, transform from endpoints)
    L = lambda n, a, b, mesh_fn, c, kind="link": P.append(Part(n, mesh_fn(a, b), "link", COL[c], kind, (a, b)))
    for s, tag in ((-1, "L"), (1, "R")):
        for lev in ("up", "lo"):
            a, b = f"rack_horn_{lev}_{tag}", f"lidpin_{lev}_{tag}"
            P.append(Part(f"lid_rod_{lev}_{tag}", None, "link", COL["link"], "link", (a, b)))
            P.append(Part(f"rack_horn_{lev}_{tag}", None, "horn", COL["link"], "horn", (f"rack_shaft_{lev}_{tag}", a)))
        P.append(Part(f"brow_rod_{tag}", None, "link", COL["brass"], "rod", (f"brow_horn_{tag}", f"brow_in_{tag}")))
        P.append(Part(f"brow_horn_{tag}", None, "horn", COL["link"], "horn", (f"brow_shaft_{tag}", f"brow_horn_{tag}")))
        P.append(Part(f"cheek_tie_{tag}", None, "link", COL["link"], "link", (f"cheek_node_{tag}", f"ulip_cnr_{tag}")))
        P.append(Part(f"mc_arc_up_{tag}", None, "link", COL["link"], "arc", (f"mc_up_pin_{tag}", f"mc_corner_{tag}")))
        P.append(Part(f"mc_arc_lo_{tag}", None, "link", COL["strip"], "strip", (f"mc_lo_pin_{tag}", f"mc_corner_{tag}")))
        P.append(Part(f"mc_spring_{tag}", None, "link", COL["spring"], "spring", (f"llip_{tag}2", f"mc_corner_{tag}")))
        P.append(Part(f"mc_corner_hex_{tag}", None, "link", COL["node"], "hexnode", (f"mc_corner_{tag}", f"mc_corner_{tag}")))
    P.append(Part("fh_horn", None, "horn", COL["link"], "horn", ("fh_shaft", "fh_horn")))
    P.append(Part("fh_rod", None, "link", COL["link"], "link", ("fh_horn", "fh_node")))
    return P


# ------------------------------------------------------------------ kinematics
DOF_LIMITS = dict(eye_pan=(-30, 30), eye_tilt=(-20, 20), lid_up_L=(0, 70), lid_up_R=(0, 70), lid_lo_L=(0, 30),
                  lid_lo_R=(0, 30), brow_L=(-10, 10), brow_R=(-10, 10), forehead=(-8, 8), cheek_L=(-5, 14),
                  cheek_R=(-5, 14), jaw=(0, 24), mc_up_L=(-25, 25), mc_up_R=(-25, 25), mc_lo_L=(-25, 25), mc_lo_R=(-25, 25))
# lid_up = degrees CLOSED from open rest (rest open = 55 deg above equator); lid_lo likewise.
LID_UP_OPEN, LID_LO_OPEN = 55.0, 35.0


def _circ2(c0, r0, c1, r1, near):
    d = np.linalg.norm(c1 - c0)
    if d > r0 + r1 or d < abs(r0 - r1) or d == 0:
        return None
    a = (r0 ** 2 - r1 ** 2 + d ** 2) / (2 * d); h = np.sqrt(max(r0 ** 2 - a ** 2, 0))
    m = c0 + a * (c1 - c0) / d; perp = np.array([-(c1 - c0)[1], (c1 - c0)[0]]) / d
    s1, s2 = m + h * perp, m - h * perp
    return s1 if np.linalg.norm(s1 - near) < np.linalg.norm(s2 - near) else s2


def _crank_for(shaft, r, target, L, near, axis_idx=(1, 2)):
    """2D: point on circle(shaft,r) at distance L from target, nearest `near`."""
    i, j = axis_idx
    p = _circ2(shaft[[i, j]], r, target[[i, j]], L, near[[i, j]])
    out = near.copy()
    if p is not None:
        out[i], out[j] = p
    return out


REST = {}


def solve(dof: dict) -> tuple[dict, dict]:
    """Returns (body transforms, node positions) for a pose. Unspecified DOFs = 0."""
    d = {k: float(dof.get(k, 0.0)) for k in DOF_LIMITS}
    B, n = {"fixed": np.eye(4)}, {}
    for s, tag in ((-1, "L"), (1, "R")):
        c = N[f"eye_{tag}"]
        B[f"eye_{tag}"] = rot_axis((0, 0, 1), d["eye_pan"], c) @ rot_axis((1, 0, 0), d["eye_tilt"], c)
        # lids: shell rest pose is edge-at-equator (closed). open rest rotates upper lid up/back (-x rotation lifts front?)
        up_ang = LID_UP_OPEN - d[f"lid_up_{tag}"]          # degrees above closed
        lo_ang = LID_LO_OPEN - d[f"lid_lo_{tag}"]
        B[f"lid_up_{tag}"] = rot_axis((1, 0, 0), up_ang, c)
        B[f"lid_lo_{tag}"] = rot_axis((1, 0, 0), -lo_ang, c)
        for lev in ("up", "lo"):
            pin = N[f"lidpin_{lev}"].copy(); pin[0] = c[0]
            n[f"lidpin_{lev}_{tag}"] = (B[f"lid_{lev}_{tag}"] @ np.append(pin, 1))[:3]
            sh = N[f"rack_shaft_{lev}"].copy(); sh[0] = s * 40.5
            n[f"rack_shaft_{lev}_{tag}"] = sh
            rest_pin = (rot_axis((1, 0, 0), LID_UP_OPEN if lev == "up" else -LID_LO_OPEN, c) @ np.append(pin, 1))[:3]
            Lr = np.linalg.norm(rest_pin[1:] - (sh[1:] + (10.0, 0)))
            n[f"rack_horn_{lev}_{tag}"] = _crank_for(sh, 10.0, n[f"lidpin_{lev}_{tag}"], Lr, sh + (0, 10.0, 0))
        # brow arc rotates about y-axis through outer node; inner node rises for +brow
        po = N[f"brow_out_{tag}"]
        B[f"brow_{tag}"] = rot_axis((0, 1, 0), -s * d[f"brow_{tag}"], po)
        n[f"brow_in_{tag}"] = (B[f"brow_{tag}"] @ np.append(N[f"brow_in_{tag}"], 1))[:3]
        sh = N[f"brow_shaft_{tag}"]; L0 = np.linalg.norm(N[f"brow_horn_{tag}"] - N[f"brow_in_{tag}"])
        r = np.linalg.norm((N[f"brow_horn_{tag}"] - sh)[[0, 2]])
        ang = np.radians(np.arange(0, 360, 0.5))
        cand = sh[None] + np.stack([r * np.cos(ang), np.zeros_like(ang), r * np.sin(ang)], 1)
        err = np.abs(np.linalg.norm(cand - n[f"brow_in_{tag}"], axis=1) - L0) + 0.02 * np.linalg.norm(cand - N[f"brow_horn_{tag}"], axis=1)
        n[f"brow_horn_{tag}"] = cand[np.argmin(err)]; n[f"brow_shaft_{tag}"] = sh
        # cheek lever
        pv = N[f"cheek_pivot_{tag}"]
        B[f"cheek_{tag}"] = rot_axis((1, 0, 0), d[f"cheek_{tag}"], pv)
        n[f"cheek_node_{tag}"] = (B[f"cheek_{tag}"] @ np.append(N[f"cheek_node_{tag}"], 1))[:3]
        # upper-lip corner: plate rotates about x at ulip_piv so that |cheek_node - ulip_cnr| = const (secondary motion)
        lp, lc0 = N[f"ulip_piv_{tag}"], N[f"ulip_cnr_{tag}"]
        Lt = np.linalg.norm(N[f"cheek_node_{tag}"] - lc0)
        th = np.radians(np.arange(-60, 60.01, 0.25))
        v = lc0 - lp
        cand = np.stack([np.full_like(th, lc0[0]), lp[1] + v[1] * np.cos(th) - v[2] * np.sin(th),
                         lp[2] + v[1] * np.sin(th) + v[2] * np.cos(th)], 1)
        k = np.argmin(np.abs(np.linalg.norm(cand - n[f"cheek_node_{tag}"], axis=1) - Lt))
        B[f"ulipc_{tag}"] = rot_axis((1, 0, 0), np.degrees(th[k]), lp); n[f"ulip_cnr_{tag}"] = cand[k]
    # forehead: centre plate about glabella x-axis
    B["forehead"] = rot_axis((1, 0, 0), d["forehead"], N["glabella"])
    n["fh_node"] = (B["forehead"] @ np.append(N["fh_node"], 1))[:3]
    n["fh_shaft"] = N["fh_shaft"]
    Lf = np.linalg.norm(N["fh_horn"] - N["fh_node"]); rf = np.linalg.norm(N["fh_horn"] - N["fh_shaft"])
    n["fh_horn"] = _crank_for(N["fh_shaft"], rf, n["fh_node"], Lf, N["fh_horn"])
    # jaw
    J = rot_axis((1, 0, 0), -d["jaw"], N["jaw_hinge"]); B["jaw"] = J
    for s, tag in ((-1, "L"), (1, "R")):
        us, up0 = side_pt("mc_up_shaft", s), side_pt("mc_up_pin", s)
        Ru = rot_axis((1, 0, 0), d[f"mc_up_{tag}"], us); B[f"mcu_{tag}"] = Ru
        n[f"mc_up_pin_{tag}"] = (Ru @ np.append(up0, 1))[:3]
        ls, lp0 = side_pt("mc_lo_shaft", s), side_pt("mc_lo_pin", s)
        Rl = J @ rot_axis((1, 0, 0), d[f"mc_lo_{tag}"], ls); B[f"mcl_{tag}"] = Rl
        n[f"mc_lo_pin_{tag}"] = (Rl @ np.append(lp0, 1))[:3]
        corner0 = side_pt("mc_corner", s)
        cc = _circ2(n[f"mc_up_pin_{tag}"][1:], LINK_UP, n[f"mc_lo_pin_{tag}"][1:], LINK_LO, (J @ np.append(corner0, 1))[1:3])
        n[f"mc_corner_{tag}"] = np.array([s * MC_X, *cc]) if cc is not None else corner0 * np.nan
        n[f"llip_{tag}2"] = (J @ np.append(N[f"llip_{tag}2"], 1))[:3]
    return B, n


def link_mesh(part: Part, a, b):
    k = part.kind
    if k == "rod":
        return rod(a, b, 1.0)
    if k == "horn":
        nrm = np.cross(b - a, (0, 0, 1)) if abs((b - a)[2]) < 0.9 * np.linalg.norm(b - a) else (1, 0, 0)
        return dogbone(a, b, 6, 2.5, (1, 0, 0) if part.name.startswith(("rack", "fh")) else (0, 1, 0))
    if k == "arc":
        return band(arc_pts(a, b, 6.0, 12), 5, 3)
    if k == "strip":
        return band(arc_pts(a, b, -5.0, 12), 6, 1.6)          # thin flexible strip (clip 4)
    if k == "spring":
        t = np.linspace(0, 1, 160); ax = b - a; L = np.linalg.norm(ax); u = ax / L
        e1 = np.cross(u, (1, 0, 0)); e1 = e1 / np.linalg.norm(e1) if np.linalg.norm(e1) > 1e-6 else np.cross(u, (0, 1, 0)); e2 = np.cross(u, e1)
        pts = a[None] + t[:, None] * ax[None] + 1.8 * (np.cos(t * 2 * np.pi * 10)[:, None] * e1 + np.sin(t * 2 * np.pi * 10)[:, None] * e2)
        return trimesh.util.concatenate([rod(pts[i], pts[i + 1], 0.35) for i in range(0, len(pts) - 1, 2)])
    if k == "hexnode":
        return hexboss(a, (0, 1, 0), 10, 6)
    return dogbone(a, b, 5.5, 3.5, (1, 0, 0) if abs((b - a)[0]) < 0.5 * np.linalg.norm(b - a) else (0, 1, 0))


def rest_nodes():
    return solve({})[1]
