> **Current Windows RC** · [Verification, changes and limitations](RC_REPORT.md) · [Guided demo](DEMO_GUIDE.md). Earlier build results remain historical.

# VIGIL AI | Camera recovery release

## Plan and baseline

Preserve 3767d54 and copy the working release. Isolate blocking capture, bound frame age, then address driver quality, incomplete tracks and alert playback. Gate detection changes on measured results and verify the Windows folder separately. See TEST_REPORT.md and PERFORMANCE_REPORT.md for earlier results. This note supersedes their camera and short-gap behavior.

## Smartphone setup

1. Stop monitoring. Connect the phone in its installed DroidCam Windows client, or start OBS Virtual Camera. Confirm motion in that client. Close competing preview apps. A GPS USB bridge does not provide video.
2. In Settings open Camera & sound. Choose the backend in the road row. Scan 0–5 probes indices sequentially on that backend (Auto probes DirectShow first). It can take up to eight seconds per startup. These are indices, not device names. Select an index and press Road. Move the phone to verify identity and freshness. Use Stop between previews.
3. If frames repeat, check the source client first. Try MSMF instead of DSHOW, then native format or 640×480 and 15 FPS. Zero FPS selects the backend default. Check the actual preview dimensions. Drivers may ignore requests. Auto alternates backends on reopen. Indices can map to different devices across backends. Use a fixed backend after verification. Direct URL streams are intentionally unsupported.
4. Preview Driver separately. Use distinct camera indices. Select Calibrate with a well-lit frontal face and relaxed open eyes. Thirty consecutive usable observations set a conservative session-only eye threshold for that index and format. Stop, select Use inputs, then Apply settings and Start. Recalibrate after any change in device identity. A tracked face cannot establish attention.
5. If automatic attempts are exhausted, Stop and Start to reconnect. Open failed, read failed, worker exit, startup timeout and repeated frames identify observed failure stages. Neither Windows nor the program necessarily exposes the underlying phone fault. Sound previews use Windows default output at reduced waveform level. Use Windows to change output routing.

## Engineering and evidence

Capture now runs in a disposable local process per live input, with a latest-frame mailbox, eight-second startup and two-second read deadlines. Frames older than 400 ms at handoff are rejected. Tk suppresses processing data older than 550 ms. Exact duplicates use a downsampled fingerprint. A virtual camera can insert noise, moving timestamps or placeholder frames that defeat this heuristic. Perfectly still content can trigger false freezes. A driver-level lock may persist beyond process closure. No guarantee of identifying every stale frame.

Camera 0 read 30 frames each on DirectShow, MSMF and DirectShow reopen at 30.43, 31.45 and 29.93 FPS in short bursts. The setup panel preview and Stop were exercised with the webcam. The prior 7.47 FPS observation in a camera-only driver probe implicated capture cadence or the environment, but the cause was not isolated. The previous 90 rejected frames remain a serious concern. No live eye-state accuracy verification or hardware calibration success is claimed.

A 60.18 s run with real webcam and recorded night replay measured 1,308 driver frames and 1,062 road frames, 21.74 and 17.65 FPS. Processing p50/p95 was 16/31 and 47/79 ms respectively. Peak process RSS 547.1 MiB, system GPU memory 1,445 MiB. Both DirectML sessions were active. No callback or road model errors were recorded. Other checks overlapped. UNKNOWN occurred 662 times, lane fallback on every road step. The roadside viewpoint lacks collision ground truth. The earlier 15-minute run used the previous version.

Dashboard reasons distinguish no detection, no path target, unstable motion, unavailable detector and insufficient track evidence. A stable, temporarily absent ID can retain motion history for 120 ms. Missing frames receive no predicted boxes or risk. Synthetic intermittent loss reached HIGH in all three modes and 12 negative mode pairs did not warn. Standalone legacy Risk defaults remain conservative. No reliable physical deceleration or stationary recognition was established.

Crop experiment at 0.20 added a second lower-central inference requiring 0.35 confidence. On the 40-image tuning set precision/recall was 64.15/39.53%. On the separate reused 100-image holdout the result was 66 TP, 20 FP, 203 FN, 76.74/24.54% versus 75.90/23.42%. The small gain and additional inference did not justify enabling it. The paired ExDark rerun matched the earlier table including automatic car recall 66.06% and person recall 58.19%. No new weights or unsupported classes were enabled.

121 main cases, 23 overlapping road tests and six existing GUI programs passed on the final run. One earlier desktop check had no road result at its five-second deadline. Intermittent startup latency remains open. Eight tone waveforms passed distinctness and amplitude checks. No subjective sound test. The portable self-check passed with CPU and DirectML and took 16.11 s to reach the dashboard. Emergency callbacks stayed simulated.

## Open work

No physical DroidCam, OBS, second camera, IR or Android communication validation. Scan does not enumerate device names. No new model qualification, full interface overhaul, dedicated audio-device selector, certified microsleep classification, independent security assessment or dependency migration. The [Protobuf advisory](https://osv.dev/vulnerability/PYSEC-2026-1805) remains unresolved. The prior patched trial failed FaceMesh startup. Keep trusted media and models only. See THIRD_PARTY_LICENSES.md. No personal media, pairing keys, telemetry or user vaults are included in the source checkpoint.
