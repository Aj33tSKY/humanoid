"""Hardware envelope models. ENVELOPES ONLY: label unverified ones, never freeze a pocket on them.

Dimensions come from config/actuators/candidates.yaml (dims_mm = [L, W, H]).
"""
from __future__ import annotations
from build123d import Box, Cylinder, Align, Part
from hh import config


def servo_envelope(name: str, clearance: float = 0.0) -> Part:
    """Rectangular envelope, centred on XY, base on Z=0. `clearance` grows each side (for pockets)."""
    spec = config.actuators()[name]
    L, W, H = spec["dims_mm"]
    part = Box(L + 2 * clearance, W + 2 * clearance, H + clearance,
               align=(Align.CENTER, Align.CENTER, Align.MIN))
    part.label = f"{name}_envelope{'' if spec.get('conf') == 'V' else '_UNVERIFIED'}"
    return part


def bearing(od: float, id_: float, width: float, label: str = "bearing") -> Part:
    ring = Cylinder(od / 2, width) - Cylinder(id_ / 2, width)
    ring.label = label
    return ring


# Standard bearings used in the plan (OD x ID x W, mm)
BEARINGS = {
    "608ZZ": (22.0, 8.0, 7.0),
    "MR105ZZ": (10.0, 5.0, 4.0),
    "MR63ZZ": (6.0, 3.0, 2.5),
}


def named_bearing(name: str) -> Part:
    od, id_, w = BEARINGS[name]
    return bearing(od, id_, w, label=name)
