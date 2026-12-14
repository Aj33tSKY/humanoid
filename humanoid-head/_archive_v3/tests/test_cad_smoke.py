import trimesh
from pathlib import Path
from build123d import export_step, export_stl
from cad.common.hardware import servo_envelope, named_bearing

OUT = Path(__file__).resolve().parent.parent / "manufacturing" / "smoke"


def test_servo_envelope_exports_and_is_watertight():
    OUT.mkdir(parents=True, exist_ok=True)
    part = servo_envelope("sts3215_12v")
    assert abs(part.volume - 45.0 * 24.7 * 35.0) < 1.0
    stl = OUT / "sts3215_envelope.stl"
    export_stl(part, str(stl))
    export_step(part, str(OUT / "sts3215_envelope.step"))
    mesh = trimesh.load(stl)
    assert mesh.is_watertight and abs(mesh.volume - part.volume) < 5.0


def test_bearing_geometry():
    b = named_bearing("MR105ZZ")
    bb = b.bounding_box()
    assert abs(bb.size.X - 10.0) < 1e-3 and abs(bb.size.Z - 4.0) < 1e-3
    assert b.volume < 3.14159 * 25 * 4          # bore removed
