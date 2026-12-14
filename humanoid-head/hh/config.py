"""Config loading. Leaves in params.yaml are {value, unit, conf, source}; get() returns the value."""
from __future__ import annotations
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "config"


def load_yaml(name: str) -> dict:
    with open(CONFIG_DIR / name) as f:
        return yaml.safe_load(f)


def params() -> dict:
    return load_yaml("params.yaml")


def get(path: str, tree: dict | None = None):
    """get('eye.ipd') -> 74.91. Raises KeyError with the full path if missing."""
    node = tree if tree is not None else params()
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            raise KeyError(f"param not found: {path}")
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


def confidence(path: str) -> str:
    node = params()
    for part in path.split("."):
        node = node[part]
    return node.get("conf", "?")


def actuators() -> dict:
    return load_yaml("actuators/candidates.yaml")


def rig() -> dict:
    return load_yaml("rig.yaml")["channels"]
