> **Current Windows RC** · [Verification, changes and limitations](RC_REPORT.md) · [Guided demo](DEMO_GUIDE.md). Earlier build results remain historical.

# VIGIL AI Phase 3 | Manual context modes

> Historical engineering notes. See [the current user guide](USER_GUIDE.md) for present controls and [the current test report](TEST_REPORT.md) for new measurements.

Stationary hackathon demonstration only. Use the Phase 2 environment and
local model in ROAD.md. No internet, GPS, speed or vehicle-state input.
Launch.bat remains independent for driver monitoring.

    .\Collision.bat --mode highway --synthetic
    .\Collision.bat --mode city highway.mp4
    .\Collision.bat --mode stationary 1
    .\Collision.bat --backend gpu
    .\.venv-road\Scripts\python.exe compare_modes.py
    .\.venv-road\Scripts\python.exe -m unittest test_modes test_collision test_road test_vehicles
    .\.venv\Scripts\python.exe -m unittest

Default is City on traffic-demo.mp4. Pass a local file or camera index.
Q/Esc exits, B tests audio, --mute disables sound. Use --headless --mute
for unpaced runs. The preview banner shows the active mode. Press 1, 2 or 3
with preview focused. Switching preserves tracking IDs and resets estimates
and alert timers. Expect UNKNOWN during warmup and possible repeat tones.
ManualMode implements ModeSource.current() in modes.py. A future GPS source
must validate freshness, accuracy and mode changes before returning a valid
mode. No automatic switching or inference of actual motion is implemented.

| Key | Mode | Path width multiplier | Moderate TTC | High TTC | Moderate confirmation / repeat |
|---|---|---:|---:|---:|---:|
| 1 | Highway | 0.85 | 5.5 s | 2.6 s | 0.16 / 4 s |
| 2 | City | 1.12 | 4 s | 2 s | 0.32 / 9 s |
| 3 | Stationary | 1 | 3.5 s | 2 s | 0.36 / 7 s |

HIGH takes priority, confirms in 0.16 s and repeats every 1.5 s.
Immediate escalation bypasses the moderate cooldown. A shared timer may
suppress a second object's tone. City broadens coverage near crossings.
Stationary still tracks all objects and requires sustained growth for alarms.
Stable or receding boxes normally produce LOW. No risk estimate means UNKNOWN.
LOW refers only to evaluated tracks. Uncertain objects can coexist with LOW.

## Estimation limits

Blue lines approximate a straight centered path using box bottom centers
with 5% box-width margin on Highway and 20% otherwise. People including
riders use the same estimator. No lane, intersection, pose or lateral
trajectory model is available. Side crossings without expansion can be missed.
For each ID, linear fits of inverse width and height against file timestamps
or monotonic camera read times estimate fractional growth. TTC is the
reciprocal of consistent positive growth under constant approach and fixed
orientation. No calibrated distance or speed is reported. Camera buffering,
slow zoom, curves, pose, occlusion and ID swaps can distort estimates.

At least six samples spanning 0.48 s within 0.85 s are required. Missed
detections, large box jumps, clipped or small boxes, score below 0.45,
unstable background optical flow, non-increasing timestamps and gaps over
250 ms clear history. Motion rejection can suppress genuine hazards.
A weak fit suppresses classification. Delays include smoothing and inference.

## Measured results

compare_modes.py uses the same tracks and source-time clock for all modes.
Lead is seconds from first eligible tone to assumed impact at 6 s. Positive
fixtures run through 5 s at 25 Hz. They bypass detection and background
motion checks. The interactive synthetic demo also exercises motion checks
with a different box position. Measurements exclude speaker and device latency.

| Synthetic case | Highway | City | Stationary |
|---|---:|---:|---:|
| Approaching car | 5.32 | 3.60 | 3.08 |
| Approaching person | 5.36 | 3.68 | 3.12 |
| Person moving into path while approaching | 3.44 | 3.76 | 3.12 |
| Car missing every tenth frame | missed | missed | missed |

Each mode missed 1/4 positive scenarios including the tracking-loss stress
case. Each had 0/4 false-alarm scenarios on static, mild stop-and-go, far
adjacent and receding fixtures. One ambiguous expanding edge box triggered
all modes (first alerts at 4.00, 2.40 and 2.92 s elapsed respectively).
It has no known collision outcome and is excluded from those counts. These
are tiny scripted samples, with no validation of real-world accuracy.

DirectML adapter 0, silent recorded replay, no warnings in any mode.
The short clip is part of the full video. Counts are UNKNOWN / LOW frames.

| File | Highway | City | Stationary |
|---|---:|---:|---:|
| traffic-demo.mp4 | 250 / 0 | 250 / 0 | 250 / 0 |
| highway.mp4 | 1260 / 0 | 1238 / 22 | 1248 / 12 |

No ground-truth events are available for these clips. Real lead time, missed
warnings and false-alarm rates cannot be determined. Each muted synthetic
preview displayed 126 frames at 25 FPS. Tone eligibility was simulated,
speaker output and physical keyboard switching were not verified.
28 project tests passed, including the 19 road and collision tests.
Phase 1 and 2 application and launcher hashes were unchanged.
