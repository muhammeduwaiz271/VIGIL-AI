> **Current Windows RC** · [Verification, changes and limitations](RC_REPORT.md) · [Guided demo](DEMO_GUIDE.md). Earlier build results remain historical.

# VIGIL AI | Phase 8A completion report

> Historical engineering notes. See [the current user guide](USER_GUIDE.md) for present controls and [the current test report](TEST_REPORT.md) for new measurements.

14 December 2026 · Local software audit · Experimental stationary prototype

**Proceed to controlled bench validation only.** The unified app processed both streams for 15 minutes. The road pipeline fell below source rate, lane fallback dominated and collision risk rarely had sufficient evidence. These results establish execution and resource usage. They cannot establish alert accuracy, reliable crash recognition, rescue capability or suitability for driving.

[Hardware test plan](HARDWARE_TESTING.md) · [Asset review](ASSET_LICENSES.md) · [Recorded aggregate metrics](verification_metrics.json) · [Phase 7 behavior](PHASE7.md)

## Scope and configuration

Reviewed the 59-file baseline including driver logic, road inference, trackers, calibration, lighting, lane and risk algorithms, phone client, browser and bridge, emergency workflow, persistence, UI, launchers, evaluation tools, tests, dependency lists and documentation. External environments and media were inventoried separately. Review covers project sources and call paths, without a source audit of third-party binaries.

Windows 11 Home Single Language 10.0.26300, AMD Ryzen 7 7435HS, 16 GB RAM, RTX 3050 Laptop GPU with 4096 MiB, Windows Python 3.12 environments and the existing dashboard dependencies. One USB2.0 HD UVC WebCam was available. No second physical feed, IR device, paired Android test phone or local road map was verified. ADB was absent from PATH. No system-wide installs, purchases, packaging, live emergency traffic or cloud inference.

## Performance

The long run started on the Phase 7 baseline (local rollback commit `dc5e6c6`) before fixes. A separate shorter run exercised the patched software. The latter has additional provider and lighting counters. Neither run establishes 15-minute endurance of the final version with two physical cameras. Timings use wall elapsed time after the first processed frame on both feeds.

| Run and stream | Processed frames | Processing FPS | Tk FPS | Processing p50 / p95 / p99 ms | To Tk p50 / p95 / p99 ms |
|---|---:|---:|---:|---:|---:|
| 900.05 s driver | 26,928 | 29.92 | 16.50 | 16 / 32 / 47 | 47 / 63 / 78 |
| 900.05 s road | 13,228 | 14.70 | 13.12 | 62 / 125 / 141 | 109 / 172 / 188 |
| 90.21 s patched driver | 2,703 | 29.96 | 19.50 | 16 / 31 / 32 | 47 / 63 / 78 |
| 90.21 s patched road | 1,623 | 17.99 | 16.97 | 47 / 94 / 110 | 79 / 141 / 172 |

Peak RSS reached **609.8 MiB** in the long run and **595.8 MiB** in the short run. Device-wide GPU memory peaked at **1,341 MiB** (808 samples) and **1,351 MiB** (85 samples), respectively. Short-run provider checks found DirectML first on both sessions across all 1,623 road steps. Enhancement ran on 1,227 road frames. No driver enhancement was counted in that run. Lane fits were active on 496 frames. Risk remained UNKNOWN throughout the short run with no reported model or Tk callback errors. Different durations and scene mix prevent attributing the FPS difference to fixes.

The JSON sample rows contain elapsed seconds, cumulative driver frames, cumulative road frames, RSS MiB and total GPU memory used in MiB. The code hash covers the seven files specified by audit_soak.py. The short run adds instrumentation absent from the original long run.

- The real Tk dashboard and Session workers used camera 0 for driver input and a looping playlist of night-road, highway and hazard-road for road input. Replay advances sequentially using source timestamps, adjusts offsets at file changes and resets tracking on shape change. Cuts and repeated scenes limit interpretation. Slower processing stretches replay. A live camera can buffer or drop frames differently.
- Both inputs used automatic lighting. Vehicle and pothole inference shared the road view with tracking, path and collision logic. DirectML device 0 was active for road inference and MediaPipe used the CPU. Provider selection does not establish per-operation GPU placement. Audio muted, transport blocked, personal vault bypassed, window minimized after startup. Other desktop workloads and Windows scheduling may affect rates.
- Processing spans post-read and post-pacing work through annotations and resizing. Tk latency starts at the same point and ends at image submission. The UI samples latest frames. FPS there excludes superseded frames. Timing resolution is coarse. Capture buffers, physical display, warning audibility and end-to-end response are unmeasured. RSS is process working set. NVIDIA readings include other processes. Sampled maxima can miss spikes. Instrumentation retains timing arrays.
- Long run saw 8,203 frames with live tracker state, 6,618 scheduled hazard passes and 2,200 frames with hazard boxes. Tracking may retain unmatched state and boxes persist between scans. These counts cannot be interpreted as unique objects, true hazards or alerts. Lanes tracked on 5,121 frames (38.7%) and used perspective fallback on 8,107. Risk was UNKNOWN on 13,212 (99.88%), LOW on 16 and never MODERATE or HIGH. Missing eligible in-path tracks and insufficient motion evidence can both yield UNKNOWN. Their separate frequencies were not measured. No synchronized truth was available. Treat UNKNOWN as unresolved.
- The measured road rate varied from about 11.5 to 22.5 FPS across minute intervals. The longest processing completion gap was 390 ms on road and 157 ms on driver. No reported road model error frames or Tk callback exceptions in the long run. Background operation, finite duration and RSS fluctuations preclude a leak-free or real-time guarantee.

## Test record

Run from the project directory in PowerShell. Use the existing local models and authorized fixtures. The soak opens the webcam and writes ignored aggregate JSON. The GUI checks need a Windows desktop. No personal history, phone permissions or real contacts are required.

```powershell
.venv\Scripts\python.exe -m unittest
.venv-road\Scripts\python.exe -m unittest test_collision test_modes test_hazards test_road test_vehicles
.venv\Scripts\python.exe smoke_desktop.py
.venv\Scripts\python.exe smoke_night.py
.venv\Scripts\python.exe smoke_phase7.py
.venv\Scripts\python.exe smoke_sos.py
.venv\Scripts\python.exe smoke_audit.py
.venv\Scripts\python.exe audit_soak.py --seconds 900
.venv\Scripts\python.exe audit_soak.py --seconds 90
```

| Coverage | Result and evidence boundary |
|---|---|
| Discovery | 93 tests passed in 1.800 s including 10 new regression cases. The road environment passed 23 overlapping tests in 0.514 s. Fault injections intentionally print test failure and missing-video diagnostics. |
| Desktop, night and Phase 7 GUI | All three passed. Road preview with DirectML, simulated Highway selection, manual Stationary override, Stop and worker shutdown, enhanced comparison, calibration, event controls and simulated SOS interlocks. |
| Simulated SOS | Manual simulation, cancellation and 15.03 s countdown passed with 16 alarm invocations and zero communication callbacks. Alarm invocations were intercepted. No acoustic or delivery verification. |
| New GUI checks | Temporary Windows DPAPI vault, event deduplication, persistence, history display and deletion passed using injected events. Time-stepped GPS exercises Highway, City and Stationary, stale-fix fallback and simulated impact, cancellation and immediate manual demo. No connected handset. |
| Fault tests | Synthetic frozen input, low frame cadence, missing or undecodable input, initial stall, isolated model failure, missing speed, old sensor samples, failed storage writes, link interruption and unconfirmed handoff. Hardware unplug and cellular failure remain physical tests. |

## Corrections and remaining risks

Seven failures were reproduced in the initial targeted test run. The targeted suite passed after correction. Additional preventive changes came from review.

- Repeated camera frames could build false eye-closure evidence before a freeze timeout. Ignore duplicates, clear stale state and retain camera retry behavior. Surface initial stalls, stale feeds and invalid first video frames. Exact-repeat detection can miss noise on a frozen scene or suppress a perfectly static input. An OS-level blocking read may still require restarting capture.
- Pending emergency work could outlive disconnect or a switch into simulation. Invalidate stale sessions and fixes, recheck capability and cellular state at collection, disarm on lost continuity and preserve uncertainty after handoff. A request already collected by a phone cannot be recalled. Hardware delivery remains unverified.
- A failed event deletion could leave memory inconsistent with disk. Restore the previous state on failed writes and show the error. Guard against applying calibration after a source change. Physical changes behind the same camera index require manual revalidation.
- Cache road lookup for repeated UI polls of the same fix. Isolate GUI checks from personal history and phone listeners. Event history stores timestamped records. No video incident recorder was validated.

## Readiness by function

| Classification | Findings |
|---|---|
| Working in tested software conditions | Launch path, simultaneous camera and replay, dashboard refresh, manual controls, offline model execution, low-light processing, tracking, path fallback and local history. Processing a webcam frame alone cannot establish that a face was present or a driver state was correct. |
| Simulated or injected | GPS transitions, sensor loss, synthetic approach and impact scenarios, emergency actions and statuses, event insertion, frozen frames and model faults. No carrier acknowledgement, 112 call or real emergency delivery. |
| Experimental | Driver state inference, lane geometry, entry into path, approximate TTC, calibrated flat-road projection, potholes, night enhancement and crash heuristics. [Previous holdout](PHASE7.md) at 0.20 reported 63 true positives, 20 false positives and 206 misses (23.42% recall). This is historical evidence. Phase 8A did not repeat dataset scoring or establish new precision, recall, lead time or false-alarm rates. |
| Disabled or unsupported | Reliable speed-breaker, generic debris and broader road-damage alerts, true IR from RGB, uncalibrated metric distance, guaranteed delivery or autonomous emergency calling. |
| Hardware-dependent | Simultaneous physical cameras, near-IR illumination, actual exposure and mounting, speaker audibility, USB GPS, map matching on real roads, phone sensors and permissions, cellular service, power and thermal behavior. |

## Checkpoint and next gate

Local Git tag `phase-8a-audit` identifies the audited source, tests, documentation and sanitized metrics. The baseline commit allows comparison. Environments, weights, datasets, clips, device settings, maps, personal vaults and raw run outputs stay outside the checkpoint. A fresh checkout needs the runtime and separately authorized assets. No remote publication. See the asset inventory before any redistribution.

Repeat the sustained run on the final build with two actual cameras, measure wall-to-display lag, evaluate annotated in-path encounters including misses, review the high UNKNOWN share, and resolve asset permissions before broader demonstration. Follow the hardware checklist and keep emergency communication disarmed. Windows packaging remains deferred.
