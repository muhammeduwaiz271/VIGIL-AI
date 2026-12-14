> **Current Windows RC** · [Verification, changes and limitations](RC_REPORT.md) · [Guided demo](DEMO_GUIDE.md). Earlier build results remain historical.

# VIGIL AI | Verification report

> **VIGIL AI release candidate** | [Current scenario guide and controls](DEMO_GUIDE.md). Open release / VIGIL AI RC / VIGIL AI.exe. Earlier release procedures and measurements below are historical.

## Execution ledger

Baseline was 93 tests passed before modification. Counts below describe final runs. Repeated debugging runs are excluded.

| Group | Passed | Failed | Skipped |
|---|---:|---:|---:|
| Main unittest discovery, including 24 additional cases | 117 | 0 | 0 |
| Separate road environment, overlapping cases | 23 | 0 | 0 |
| GUI smoke programs | 6 | 0 | 0 |

The 146 source executions include repeats. The 117 discovered cases are distinct. The GUI programs cover file and night preview, GPS simulation, policy switching, worker Stop, calibration, source isolation, event persistence, SOS interlocks, desktop controls and application shutdown. Automated SMS, call and receipt paths use mocks or simulation. No real emergency communication was attempted. The final timer completed in 15.015 s with 16 intercepted alarm invocations and no communication callbacks. All seven offline phrases were synthesized into memory. No acoustic pass is claimed.

New tests cover malformed driver timestamps, drowsiness escalation, sparse detector decoding, stale track competition, invalid collision inputs, crossing, lane loss, grayscale and unsupported input, model initialization and CPU fallback, bounded retention, shutdown, GPS credential length and replay, oversized maps, invalid location, recipients, disconnect and failure behavior, countdown cancellation, simulated routing, encrypted video retention and deletion and audio priority. Tests use synthetic fixtures, isolated Windows DPAPI storage and blocked transports. Camera reconnect and freeze are simulated. The packaged runtime is checked separately.

The UI ran at 980 × 600, 1366 × 720 and 1520 × 860 window sizes. Compact layout increased the driver canvas from 64 to 150 px high at the first size. Fullscreen toggle, rejected camera alias and URL, navigation, simulation launch and impact cancellation passed. The initial offline-map check, two new mock fixtures and compact GUI check failed during development. Map input handling, model fixture fidelity and layout were corrected and rerun. The Protobuf upgrade trial failed and was excluded from the runtime. See the license review for the unresolved advisory.

## Annotated files

Source command `.venv\Scripts\python.exe evaluate_vigil.py`. One-to-one matching by class at IoU ≥ 0.50, sorted by confidence. Existing local subsets, reused for comparisons, with unknown training overlap. Image-level inference cannot establish alert performance after temporal and path filtering. Review [asset restrictions](ASSET_LICENSES.md).

| Potholes | Threshold | TP | FP | FN | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|
| Mixed holdout, 100, normal and auto each | 0.25 | 52 | 15 | 217 | 77.61% | 19.33% |
| Same | 0.20 | 63 | 20 | 206 | 75.90% | 23.42% |
| Same | 0.15 | 70 | 29 | 199 | 70.71% | 26.02% |
| Bengkulu, 40 night, auto | 0.25 | 61 | 19 | 9 | 76.25% | 87.14% |
| Same | 0.20 | 61 | 21 | 9 | 74.39% | 87.14% |
| Same | 0.15 | 61 | 33 | 9 | 64.89% | 87.14% |

At 0.15 the mixed holdout gains seven detections and adds nine false positives compared with 0.20. Bengkulu adds twelve false positives without more true positives. Retained 0.20 for tentative displays and 0.45 with persistence for audible warnings. Do not pool datasets. Repeated night views can inflate generalization expectations.

| ExDark 80 images | TP / FP / FN | Precision | Recall |
|---|---|---:|---:|
| Car normal | 72 / 15 / 37 | 82.76% | 66.06% |
| Car enhanced | 73 / 16 / 36 | 82.02% | 66.97% |
| Car auto | 72 / 16 / 37 | 81.82% | 66.06% |
| Person normal | 98 / 25 / 79 | 79.67% | 55.37% |
| Person enhanced | 102 / 27 / 75 | 79.07% | 57.63% |
| Person auto | 103 / 26 / 74 | 79.84% | 58.19% |

The person category includes non-road scenes. No comparable independent labels were available for live facial states, lane geometry, cracks, tracking IDs, crash detection or real collision warnings.

## Synthetic collision experiments

First warning lead in seconds relative to a generated six-second contact time. Ideal tracks at 25 Hz with stable camera. This exercises the policy and alarm logic, excluding capture, path fitting, actual inference and speaker delay.

| Approach | Highway | City | Stationary |
|---|---:|---:|---:|
| Car | 5.32 | 3.60 | 3.08 |
| Person | 5.36 | 3.68 | 3.12 |
| Crossing | 3.44 | 3.76 | 3.12 |

All nine scripted approach-policy pairs warned. Static, intermittent stop, receding and adjacent tracks produced zero warnings in twelve negative pairs. Deliberately removing every tenth detection from a positive approach caused no warnings across all three modes, a known missed-warning failure under intermittent tracking. Never infer real-road false alarm or lead time from this fixture.

## Reproduce in the source directory

```powershell
.venv\Scripts\python.exe -m unittest
.venv-road\Scripts\python.exe -m unittest test_collision test_modes test_hazards test_road test_vehicles
foreach ($file in Get-ChildItem smoke_*.py) { .venv\Scripts\python.exe $file.FullName }
.venv\Scripts\python.exe evaluate_vigil.py
```

See [performance](PERFORMANCE_REPORT.md) and [remaining limits](KNOWN_LIMITATIONS.md). Additional hardware validation is intentionally deferred.

The 65.02-second post-layout integration run with the same webcam and night replay processed 487 driver and 1,229 road frames (7.49 and 18.90 FPS). No model-error frames or Tk callback failures were recorded. The first submission may carry over from warmup. Both DirectML providers were active. Recording remained disabled. This short check does not replace a fresh 15-minute run on the final deployed folder.

## Original diagnostic and evaluation programs

The three original camera and lane diagnostics ran locally. The tone call returned. In the 90-frame exposure stress test, the original signal had 80 unclear-eye and 10 missing-face frames. Reducing intensity digitally to 30% caused 90 poor-visibility rejections. Software enhancement and automatic mode each accepted 18 of those 90 artificially dimmed frames. This is signal acceptance only, not a measured improvement in eye-state accuracy. The separate webcam probe and throughput are in PERFORMANCE_REPORT.md.

| Archived clip | Lane fit active / processed |
|---|---:|
| Highway | 1,046 / 1,260 |
| Night road | 74 / 1,283 |
| Hazard road | 0 / 375 |

No boundary ground truth. The older 40-image pothole sample at 0.25 returned 29 TP, 12 FP and 57 FN with three unscored cracks. At 0.20 it returned 32 TP, 16 FP and 54 FN. The original night-road comparison classified all 1,283 frames UNKNOWN under both normal and enhanced processing. The original mode comparison produced no approach warnings on either the 250-frame excerpt or 1,260-frame highway clip. Those clips lack collision truth.

## Windows build checks

The local build is in `release\VIGIL AI`. VIGIL AI.exe --check completed with exit 0 using isolated Python 3.12.13 and imports inside the release tree. Final self-check time to dashboard was 5.205 seconds. Both CC BY clips produced frames with DirectML on vehicle and surface sessions. The night sample showed software enhancement. Both CPU sessions ran on a blank frame. MediaPipe initialized and rejected blank input. The check used a temporary vault, blocked Python socket creation during monitoring, simulated countdown cancellation and manual SOS, and verified worker exit. A separate normal-launch test detected a responsive pythonw dashboard and closed only its test window with status 0. The normal-launch check preceded final idle placeholder and settings-validation refinements. No VS Code, developer virtual environment or remote communication was needed for these launches.

**148 verification executions passed, 0 failed, 0 skipped** in the final ledger counting 117 main cases, 23 overlapping road cases, six source GUI programs and two distinct Windows checks. This is not a count of unique tests. Benchmarks, score sweeps, supplemental diagnostic scripts, initial failures and repetitions are reported separately. The portable app was exercised on this Windows installation only. No second PC, physical dual-camera rig, Android carrier, IR, actual crash, road-driving or certified performance test was performed.
