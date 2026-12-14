# Bench test plan and shopping list (gate G2 — actuator decision)

Status: DRAFT. Budget not strict (user, 9 Dec). Part numbers below are candidates from the plan; I have **not** verified
stock/price/exact variants. Check each listing against the spec column before buying.

## What we are trying to learn (decides the actuator choice)
| Question | Test | Pass signal |
|---|---|---|
| Is the jaw servo fast enough? (C10) | Load with a printed lever + mass equal to jaw (0.15–0.30 kg at ~85 mm); command ±6°@5 Hz, ±14°@4 Hz; film at 240 fps + log position | Tracks command within 10 % amplitude, no stall/fault |
| Is torque enough with margin? | Same, log current; hold at 28° for 60 s | current < rated, case ≤ 60 °C |
| Do micro servos jitter at hold? (analog vs digital) | Hold position 5 min, camera + gauge on horn | jitter < 0.3° |
| Blink speed | 85° swing with representative lid mass | ≤ 130 ms close |
| Peak current at expression onset | Command all micro-servos together from neutral, log supply current | Peak < rail rating with headroom |

## Shopping list
| Item | Qty | Spec / why | Notes |
|---|---|---|---|
| Feetech STS3215, **12 V** (30 kg·cm) | 2 | Jaw/neck candidate | check exact model code; gear-material variants exist |
| Feetech STS3215, **7.4 V** (19.5 kg·cm) | 1 | Comparison on a lower rail | optional |
| Dynamixel XL330-M288-T + U2D2/TTL adapter | 1 | Compact smart-servo comparison (20×34×26 mm, 0.52 N·m @5 V) | only if footprint can fit rack |
| Bus-servo USB/UART adapter for STS | 1 | Half-duplex bus driver | [B] Waveshare-type adapter commonly used; confirm |
| Micro servos, **digital metal-gear**, ~23×12×24 mm | 6 | Lids/brows; compare with analog ES08MA II | choose 2–3 brands/models |
| EMAX ES08MA II (analog) | 2 | Reference part used in plan | to quantify analog jitter |
| ESP32-S3 DevKitC | 2 | Motion controller (+spare) | |
| PCA9685 16-ch PWM board | 2 | Micro-servo drive | |
| Bench PSU 0–30 V, ≥10 A, current display | 1 | Rails during bench tests | or 6 V ≥20 A + 12 V ≥10 A fixed |
| Inline current/voltage logger (INA219/INA260 or USB meter) | 1 | Logging | |
| 6-axis IMU (MPU-6050 / BNO055) | 1 | Rocking / reaction measurement | |
| Digital caliper, dial gauge, 0.1 g scale | 1 each | Mass/CoG, backlash, tolerance coupon | |
| Phone with 120/240 fps slow-mo + tripod | 1 | Timing | |
| 5 A / 10 A blade fuses + holders, E-stop switch, contactor | kit | Safety wiring | |
| Bearings MR63ZZ, MR105ZZ, 608ZZ | 10 each | Pivots | |
| Ground steel rod Ø2, Ø3 (+ M2/M3 threaded rod, ball links) | assorted | Linkages/guides | |
| Heat-set inserts M2/M2.5/M3, screws, nuts | kit | Fastening | |
| Springs assortment | 1 | Counterbalance trials | |

## Filament on hand
PLA + PETG on X2D. Structural = PETG; plates = PLA. No CF/ASA/resin (see BUILD_PLAN §17a).

## Scripts to write next (agent)
`bench/sweep.py`, `bench/step_response.py`, `bench/hold_jitter.py`, `bench/duty_speech.py`, `bench/peak_current.py` — each logs CSV to `logs/` with config hash and fills `bench_*` fields in `config/actuators/candidates.yaml`.
