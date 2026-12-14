"""Print jaw load vs candidate actuators. Run: python sim/jaw_budget.py   (all inputs from config/*.yaml)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from hh import config, torque

m, r = config.get("mouth.jaw_mass_kg"), config.get("mouth.jaw_cg_radius_mm")
for amp, f in [(config.get("mouth.speech_amp_deg"), config.get("mouth.speech_freq_hz")), (14, 4), (14, 5)]:
    req = torque.sinusoid_requirement(m, r, amp, f)
    need = torque.required_available_torque(req["peak_nm"])
    print(f"\njaw +/-{amp} deg @ {f} Hz: peak {req['peak_nm']:.2f} N*m, need >= {need:.2f} N*m safe, "
          f"peak vel {req['peak_velocity_dps']:.0f} deg/s")
    for name, s in config.actuators().items():
        tq = s.get("stall_torque_kgcm") or {}
        stall = (torque.kgcm_to_nm(max(tq.values())) if tq else s.get("stall_torque_nm", {}) and max(s["stall_torque_nm"].values()))
        if not stall:
            continue
        usable = torque.usable_fraction_of_stall(stall)
        print(f"  {name:14s} stall {stall:5.2f} N*m  usable(35%) {usable:5.2f}  torque {'OK' if usable>=need else 'LOW'}"
              f"   speed: {'CHECK ON BENCH (no verified loaded speed)'}")
print("\nNOTE: m and r_cg are ASSUMED (conf T). Replace with measured values from the mouth rig.")
