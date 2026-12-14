"""Full verification of the mouth rig: linkage stats, pose-space clearance, mass/torque, print fit, report.
Run: PYTHONPATH=. python sim/mouth_rig_check.py [n_random]
"""
from __future__ import annotations
import json, sys, tempfile, itertools
from pathlib import Path
import numpy as np
import trimesh
from hh import config, torque
from hh.collide import World
from hh import montecarlo
from cad.mouth_rig import design, model

ROOT = Path(__file__).resolve().parent.parent

CLASS = {}
for n in ["arm_L", "arm_R", "lug_beam", "bridge", "chin_cup", "lower_plates"]: CLASS[n] = "jaw"
for n in ["upper_arm_L", "upper_arm_R", "upper_pad", "palate", "upper_plates"]: CLASS[n] = "upper"
CLASS.update({"horn": "horn", "coupler": "coupler", "lip_horn": "lip_horn", "lip_coupler": "lip_coupler"})
FIXED_NAMES = ["base", "cradle", "cheek_L", "cheek_R", "crossbar", "upper_plate_L", "upper_plate_R",
               "servo_main", "lip_servo", "lip_bracket", "shaft"]
for n in FIXED_NAMES: CLASS[n] = "fixed"

# densities g/cm3 (effective printed density incl. infill) -- ASSUMPTIONS
EFF_DENSITY = {"petg": 1.27 * 0.5, "pla_plate": 1.24 * 0.9}
MASS_OVERRIDE_KG = {"chin_cup": 0.045}                       # real cup is a thin shell, box stand-in is solid
SERVO_KG = {"servo_main": 0.055, "lip_servo": 0.012}


def to_mesh(part) -> trimesh.Trimesh:
    v, f = part.tessellate(0.15, 0.3)
    return trimesh.Trimesh(vertices=[(p.X, p.Y, p.Z) for p in v], faces=f, process=True)


def rotx(angle_deg, point=(0, 0, 0)):
    return trimesh.transformations.rotation_matrix(np.radians(angle_deg), [1, 0, 0], point)


def link_pose(link: design.Linkage, angle: float, kind: str):
    """local->world 4x4 for horn (kind='horn') or coupler (kind='coupler') at link opening `angle`."""
    th = link.crank_angle(angle)
    if kind == "horn":
        return trimesh.transformations.translation_matrix([0, link.A[0], link.A[1]]) @ rotx(th)
    C, D = link.crank_tip(th), link.lug(angle)
    v = D - C
    return trimesh.transformations.translation_matrix([0, C[0], C[1]]) @ rotx(np.degrees(np.arctan2(v[1], v[0])))


def make_pose_fn(jl, ll):
    inv = np.linalg.inv
    j_h0, j_c0 = link_pose(jl, 0, "horn"), link_pose(jl, 0, "coupler")
    l_h0, l_c0 = link_pose(ll, 0, "horn"), link_pose(ll, 0, "coupler")
    U = ll.B

    def pose_fn(pose):
        a, b = pose["jaw"], pose["lip"]
        out = {}
        Tj = rotx(-a)
        for n, c in CLASS.items():
            if c == "jaw": out[n] = Tj
        Tl = rotx(b, (0, U[0], U[1]))
        for n, c in CLASS.items():
            if c == "upper": out[n] = Tl
        out["horn"] = link_pose(jl, a, "horn") @ inv(j_h0)
        out["coupler"] = link_pose(jl, a, "coupler") @ inv(j_c0)
        out["lip_horn"] = link_pose(ll, b, "horn") @ inv(l_h0)
        out["lip_coupler"] = link_pose(ll, b, "coupler") @ inv(l_c0)
        return out
    return pose_fn


def build_pairs(cfg, mesh_names):
    P = config.params()
    mech_min = config.get("clearance.mech_min", P)
    plate_dyn = config.get("clearance.plate_min_dynamic", P)
    special = cfg["contact_clearance_min"]
    exempt = {frozenset(x) for x in [("arm_L", "shaft"), ("arm_R", "shaft"), ("cheek_L", "shaft"), ("cheek_R", "shaft"),
                                      ("upper_plate_L", "upper_arm_L"), ("upper_plate_R", "upper_arm_R")]}
    pairs = []
    for a, b in itertools.combinations(mesh_names, 2):
        ca, cb = CLASS[a], CLASS[b]
        if ca == cb:
            continue                                   # same rigid group (or both fixed)
        if frozenset((a, b)) in exempt:
            continue
        need = special.get(f"{a}|{b}", special.get(f"{b}|{a}", mech_min))
        if {a, b} == {"lower_plates", "upper_plates"}:
            need = plate_dyn
        pairs.append((a, b, need))
    # upper arms pivot on the frame plates: they share a pin, so keep the radial (lateral) gap rule only via mesh dist
    pairs = [(a, b, n) for (a, b, n) in pairs if not ({a, b} <= {"upper_arm_R", "upper_plate_R"})]
    return pairs


def main(n_random=3000, write=True):
    cfg = design.load()
    P = config.params()
    jl, ll = design.jaw(cfg), design.lip(cfg)
    parts = model.build(cfg)
    meshes = {n: to_mesh(p) for n, p in parts.items()}
    rep: dict = {"parts": {}, "linkage": {}, "clearance": {}, "mass": {}}

    # --- part facts
    vol_lim = config.get("print.build_volume", P)
    for n, p in parts.items():
        bb = p.bounding_box()
        size = sorted([bb.size.X, bb.size.Y, bb.size.Z], reverse=True)
        fits = size[0] <= max(vol_lim) and size[1] <= sorted(vol_lim)[-2] and size[2] <= sorted(vol_lim)[0]
        rep["parts"][n] = {"bbox_mm": [round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1)],
                           "volume_cm3": round(p.volume / 1000, 2), "watertight": bool(meshes[n].is_watertight),
                           "fits_x2d": bool(fits)}

    # --- linkage
    rep["linkage"]["jaw_operating"] = jl.stats()
    rep["linkage"]["jaw_incl_stops"] = jl.stats(*jl.angle_range)
    rep["linkage"]["lip_operating"] = ll.stats()
    rep["linkage"]["lip_incl_stops"] = ll.stats(*ll.angle_range)
    # coupler length consistency (rigid): |lug - crank tip| must equal L at all angles
    errs = []
    for lk, rng in ((jl, np.linspace(*jl.angle_range, 40)), (ll, np.linspace(*ll.angle_range, 40))):
        for a in rng:
            errs.append(abs(np.hypot(*(lk.lug(a) - lk.crank_tip(lk.crank_angle(a)))) - lk.L))
    rep["linkage"]["max_coupler_length_error_mm"] = float(max(errs))

    # --- clearance sweeps
    world = World()
    for n, m in meshes.items():
        world.add(n, m)
    pairs = build_pairs(cfg, list(meshes))
    pose_fn = make_pose_fn(jl, ll)
    limits = {"jaw": tuple(jl.angle_range), "lip": tuple(ll.angle_range)}      # INCLUDING mechanical stops
    closed = pose_fn({"jaw": 0.0, "lip": 0.0})
    for n, T in closed.items():
        world.set_pose(n, T)
    rep["clearance"]["closed_pose_min_by_pair"] = {f"{a}|{b}": round(world.distance(a, b), 2) for a, b, _ in pairs}
    for label, tol in (("nominal", 0.0), ("tolerance_stack_0.2mm", config.get("clearance.tol_stack_print", P))):
        r = montecarlo.run(world, pose_fn, limits, pairs, n_random=n_random, seed=7, tolerance_offset=tol, stop_after=60)
        worst = sorted(r["worst"].items(), key=lambda kv: kv[1])[:8]
        rep["clearance"][label] = {"n_poses": r["n_poses"], "violations": len(r["violations"]),
                                   "truncated": r["truncated"],
                                   "worst_pairs_mm": {k: round(float(v), 2) for k, v in worst},
                                   "first_violations": [{"pair": v["pair"], "d": round(v["distance"], 2), "req": v["required"],
                                                         "pose": {k: round(x, 1) for k, x in v["pose"].items()}}
                                                        for v in r["violations"][:6]]}

    # --- mass & load (ASSUMED densities)
    def part_mass(n):
        if n in MASS_OVERRIDE_KG: return MASS_OVERRIDE_KG[n]
        if n in SERVO_KG: return SERVO_KG[n]
        rho = EFF_DENSITY["pla_plate"] if n.endswith("plates") else EFF_DENSITY["petg"]
        return parts[n].volume / 1000.0 * rho / 1000.0
    jaw_names = [n for n, c in CLASS.items() if c == "jaw"]
    m = {n: part_mass(n) for n in jaw_names}
    M = sum(m.values())
    com = sum(m[n] * meshes[n].center_mass for n in jaw_names) / M      # closed pose, mm
    Ixx = sum(m[n] * ((meshes[n].center_mass[1] ** 2) + (meshes[n].center_mass[2] ** 2)) for n in jaw_names) * 1e-6
    ang = np.linspace(0, 28, 57)
    grav = [M * torque.G * (com[1] * np.cos(np.radians(a)) + com[2] * np.sin(np.radians(a))) / 1000 for a in ang]
    sr = torque.sinusoid_requirement(M, float(np.hypot(com[1], com[2])), config.get("mouth.speech_amp_deg", P),
                                     config.get("mouth.speech_freq_hz", P))
    dyn = Ixx * np.radians(config.get("mouth.speech_amp_deg", P)) * (2 * np.pi * config.get("mouth.speech_freq_hz", P)) ** 2
    rep["mass"] = {"jaw_group_kg_est": round(M, 3), "jaw_cog_closed_mm_(x,y,z)": [round(float(c), 1) for c in com],
                   "gravity_torque_max_Nm": round(float(max(grav)), 3), "dynamic_torque_Nm_speech": round(float(dyn), 3),
                   "peak_total_Nm": round(float(max(grav) + dyn), 3), "peak_velocity_dps": round(sr["peak_velocity_dps"], 0),
                   "assumption": "effective densities PETG 0.5 fill, PLA plates 0.9; chin cup 45 g override; replace with weighed values"}
    stall = torque.kgcm_to_nm(30)
    need = (max(grav) + dyn) * 2.0
    rep["mass"]["servo_check_sts3215_12v"] = {"usable_35pct_Nm": round(torque.usable_fraction_of_stall(stall), 2),
                                             "needed_with_2x_margin_Nm": round(need, 2),
                                             "torque_ok": bool(torque.usable_fraction_of_stall(stall) >= need * rep['linkage']['jaw_operating']['speed_ratio_max'])}

    if write:
        (ROOT / "logs" / "mouth_rig_report.json").write_text(json.dumps(rep, indent=1, default=float))
    return rep


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    rep = main(n)
    print(json.dumps({k: rep[k] for k in ("linkage", "mass")}, indent=1, default=float))
    for lab in ("nominal", "tolerance_stack_0.2mm"):
        c = rep["clearance"][lab]
        print(f"\n[{lab}] poses={c['n_poses']} violations={c['violations']} truncated={c['truncated']}")
        print("  worst pairs:", c["worst_pairs_mm"])
        for v in c["first_violations"]:
            print("  VIOL", v)
    bad = [n for n, p in rep["parts"].items() if not p["watertight"] or not p["fits_x2d"]]
    print("\nnon-watertight / non-fitting parts:", bad or "none")
