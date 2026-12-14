# humanoid-head

Code-driven CAD + simulation harness for the expressive animatronic head. Master plan: `docs/BUILD_PLAN.md`.

```
source .venv/bin/activate
make check          # all tests (kinematics, torque, collision, CAD smoke)
python sim/jaw_budget.py   # jaw load vs candidate actuators
```

- `config/params.yaml` — master parameters (each has value, conf tag, source). `config/rig.yaml` — logical channel map. `config/actuators/` — candidate specs.
- `hh/` — kinematics (`kin`), torque calcs (`torque`), mesh clearance (`collide`), pose-space sweeps (`montecarlo`), config loader.
- `cad/` — Build123d parts (`common/hardware.py` = servo/bearing envelopes).
- `tools/extract_frames.sh` — pull reference frames; annotate into `reference/annotations.csv`.
- Python 3.12 venv (`.venv`, managed by uv). MCP server for interactive CAD: `.mcp.json` -> `build123d-mcp`.

## Mouth rig (P3a) — CAD done, not yet printed
```
PYTHONPATH=. python sim/linkage_search.py          # (re)solve linkage geometry
PYTHONPATH=. python sim/mouth_rig_check.py 20000   # kinematics + clearance sweeps + mass/torque -> logs/mouth_rig_report.json
PYTHONPATH=. python -m cad.mouth_rig.export        # STEP/STL per part, assembly STEP, bom/mouth_rig_bom.csv
PYTHONPATH=. python -m cad.coupon.tolerance_coupon # tolerance coupons -> manufacturing/coupon/
PYTHONPATH=. python tools/render_side.py           # docs/mouth_rig_side_view.png
```
Design inputs: `config/mouth_rig.yaml`. Report: `docs/mouth_rig_report.md`.

Status: harness (P1) tested; mouth rig CAD + sweeps pass in simulation. **Nothing has been printed or bench-tested.** Next: print coupons (PLA+PETG), then the rig; bench scripts.
