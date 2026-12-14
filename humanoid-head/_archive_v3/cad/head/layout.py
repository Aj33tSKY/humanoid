"""Full-head LAYOUT mockup (envelopes only, not final geometry).
Head coords: X right, Y forward (face), Z up; origin = centre of skull back, z=0 at chin underside.
Everything here is a stand-in used to find packing conflicts BEFORE detailed CAD. Seeds live in config/params.yaml
where they exist (frame, eye); the rest are layout assumptions flagged LAYOUT in LAYOUT_PARAMS.
"""
import numpy as np, trimesh
from trimesh.creation import box, icosphere
from hh import config

P = config.get
FRAME_W, FRAME_H, FRAME_D = P("frame.width"), P("frame.height"), P("frame.depth")
IPD, BALL_R, LID_R = P("eye.ipd"), P("eye.ball_radius"), P("eye.lid_outer_radius")
RACK_W, RACK_H = P("frame.rear_rack_width"), P("frame.rear_rack_height")

LAYOUT_PARAMS = dict(      # LAYOUT assumptions (human-proportion guesses scaled to the 221.88 frame) - all adjustable
    eye_y=150.0, eye_z=118.0, mouth_line_z=48.0, mouth_front_y=186.0,
    servo_micro=(23.0, 12.0, 24.0),
)
L = LAYOUT_PARAMS
HW = FRAME_W / 2


def T(x=0, y=0, z=0):
    m = np.eye(4); m[:3, 3] = (x, y, z); return m


def rot(axis, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a); m = np.eye(4)
    if axis == "x": m[1, 1], m[1, 2], m[2, 1], m[2, 2] = c, -s, s, c
    if axis == "z": m[0, 0], m[0, 1], m[1, 0], m[1, 1] = c, -s, s, c
    return m


def bx(cx, cy, cz, sx, sy, sz):
    return box(extents=(sx, sy, sz), transform=T(cx, cy, cz))


def _cap(radius, upper):
    s = icosphere(subdivisions=3, radius=radius)
    s = trimesh.intersections.slice_mesh_plane(s, (0, 1, 0), (0, 4, 0), cap=True)      # keep front (y>4)
    s = trimesh.intersections.slice_mesh_plane(s, (0, 0, 1 if upper else -1), (0, 0, 0), cap=True)
    return s


def eye_centres():
    return {"L": (-IPD / 2, L["eye_y"], L["eye_z"]), "R": (IPD / 2, L["eye_y"], L["eye_z"])}


def build_static():
    """name -> (mesh, kind). kind: frame | servo | face"""
    m = {}
    t = 3.0
    m["side_L"] = (bx(-HW + t / 2, 100, 112, t, 180, 206), "frame")
    m["side_R"] = (bx(HW - t / 2, 100, 112, t, 180, 206), "frame")
    m["top"] = (bx(0, 100, FRAME_H - t / 2, FRAME_W, 180, t), "frame")
    m["back"] = (bx(0, 14, 120, FRAME_W - 2 * t, t, 200), "frame")
    m["rear_rack"] = (bx(0, 28, 100 + RACK_H / 2, RACK_W, 24, RACK_H), "servo")
    sx, sy, sz = L["servo_micro"]
    for side, (xc, yc, zc) in eye_centres().items():
        sg = -1 if side == "L" else 1
        m[f"eye_pan_servo_{side}"] = (bx(xc + sg * 6, 100, zc - 18, sx, sz, sy), "servo")          # lying flat behind/below ball
        m[f"eye_tilt_servo_{side}"] = (bx(xc + sg * 26, 120, zc, sy, sz, sx), "servo")
        m[f"lid_servo_{side}"] = (bx(xc + sg * 4, 118, zc + 34, sx, sz, sy), "servo")
        m[f"brow_servo_{side}"] = (bx(sg * 50, 112, FRAME_H - 24, sx, sz, sy), "servo")
    m["brow_bar"] = (bx(0, 174, L["eye_z"] + 36, 140, 4, 5), "face")
    m["nose"] = (bx(0, 181, 110, 16, 24, 36), "face")
    return m


def build_eye():
    """local meshes about the ball centre (origin)"""
    return {"ball": icosphere(subdivisions=3, radius=BALL_R), "lid_up": _cap(LID_R, True), "lid_lo": _cap(LID_R, False)}


def eye_pose(side, pan=0.0, tilt=0.0, lid_up=0.0, lid_lo=0.0):
    c = eye_centres()[side]
    base = T(*c) @ rot("z", pan) @ rot("x", tilt)
    return {"ball": base, "lid_up": base @ rot("x", lid_up), "lid_lo": base @ rot("x", -lid_lo)}


def rig_shift(rig_meshes):
    """transform taking mouth-rig coords (hinge at origin) to head coords"""
    ymax = max(rig_meshes["lower_plates"].bounds[1][1], rig_meshes["upper_plates"].bounds[1][1])
    return T(0, L["mouth_front_y"] - ymax, L["mouth_line_z"] + 20.0)   # rig mouth_line_z is -20
