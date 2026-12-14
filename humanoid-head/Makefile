.PHONY: setup check smoke
setup:
	uv venv --python 3.12 .venv && . .venv/bin/activate && uv pip install -e . 2>/dev/null || uv pip install build123d trimesh numpy scipy pyyaml python-fcl pytest
check:
	. .venv/bin/activate && pytest -q
smoke:
	. .venv/bin/activate && pytest -q tests/test_cad_smoke.py
