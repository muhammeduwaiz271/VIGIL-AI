> **Current Windows RC** · [Verification, changes and limitations](RC_REPORT.md) · [Guided demo](DEMO_GUIDE.md). Earlier build results remain historical.

# VIGIL AI | Performance report

> **VIGIL AI release candidate** | [Current scenario guide and controls](DEMO_GUIDE.md). Open release / VIGIL AI RC / VIGIL AI.exe. Earlier release procedures and measurements below are historical.

## Simultaneous monitoring

Measured on Windows 11, Ryzen 7 7435HS, 16 GB RAM and NVIDIA RTX 3050 Laptop 4 GB. The 900.18-second run started after both streams produced frames. Both ONNX sessions reported DirectML. The laptop driver webcam was real. Road replay alternated the first 45 source seconds of the licensed night and day clips with tracker resets. Driver and road lighting were automatic. No phone, recording, emergency transport or audible playback. The Tk window was minimized after startup. Other testing and ordinary desktop activity occurred concurrently.

| Measurement | Driver | Road |
|---|---:|---:|
| Processed frames | 7,221 | 18,748 |
| Average processed FPS | 8.02 | 20.83 |
| Minimum over approximately 60 s windows | 7.48 | 17.25 |
| Average Tk submissions per second | 7.89 | 19.64 |
| Processing p50 / p95 / p99 ms | 16 / 31 / 32 | 47 / 78 / 94 |
| Processing start to Tk p50 / p95 / p99 ms | 32 / 63 / 63 | 78 / 109 / 125 |
| Longest completion gap ms | 203 | 891 |
| Enhanced frames | 71 | 9,408 |

The minimum is the slowest measured interval, not an instantaneous minimum. In particular, the road stream experienced a gap approaching one second. Latency starts after capture and pacing. It excludes buffer age, actual display scanout, persistence before triggering and audio. Tk samples the latest available frame and can skip others. The timing clock is quantized. Software startup to the first paired stream check was 6.20 seconds including imports and scheduled initialization.

| Resource | Mean | Highest observed |
|---|---:|---:|
| Application CPU, normalized over logical CPUs, minute readings | 9.46% | 9.75% |
| Process working set | 493.5 MiB | 568.7 MiB |
| GPU utilization, entire device | 35.58% | 62% |
| Device memory used, 803 samples | Not aggregated | 1,449 MiB |

GPU readings include other processes. Samples can miss spikes. Working set fell from 556.4 MiB at timing start to 304.5 MiB at the last sample. No persistent increase was evident. This is a finite observation, not proof against leaks. The benchmark retains per-frame timing for analysis beyond the normal bounded session buffer.

## Interpretation

Both models were present for 18,748 steps. There were 9,083 surface scan steps, 1,592 frames with surface boxes, 17,215 frames with live tracker state, 1,500 fitted-path frames and 17,248 fallbacks. Risk was UNKNOWN on 14,568 frames (77.7%), LOW on 749, MODERATE on 1,770 and HIGH on 1,661. These are frame counts with repeated scenes, retained state and a fixed roadside view in the night clip. They are neither unique detections nor confirmed emergencies. No real collision event ground truth. No recorded Tk callback exceptions, model-error frames or process crash during this 15-minute run.

The earlier Phase 8A run averaged 29.92 driver and 14.70 road FPS. This run uses different inputs, lighting, cadence and scheduling. No causal speedup or regression can be inferred. A separate 90-frame camera-only processing probe at 640 × 480 yielded 7.47 FPS. It rejected 84 frames for unclear eyes, five for small faces and one for a missing face. **No usable facial signal in that probe.** The webcam pipeline operated, but this does not establish live driver-state accuracy. Adjust positioning and diffuse lighting before presenting. Never weaken quality gates to make the demo appear successful.

The timed build predates final compact spacing, private model lookup and optional clip controls. See the test report for the follow-up run. Repeat a full endurance test with the deployed executable and two cameras before hardware readiness decisions. Aggregate long-run counters and sampled time series are in vigil_results.json in the source checkpoint. Reproduce with `.venv\Scripts\python.exe audit_soak.py --seconds 900` from the development folder.

## Windows startup

On this machine the first isolated executable self-check reached the dashboard in 20.089 seconds from Python entry, including initial package imports. A subsequent normal launch with a temporary Windows data profile reached the responsive desktop title after 2.78 seconds including polling, then closed with status 0. Warm and cold launch times can differ considerably. These checks used the full local runtime. Initial camera stream timing is measured separately above.

## Additional road-only test

The original bench_road.py completed 2,918 archived frames in 101.65 seconds including setup. Unpaced rates were 23.71 FPS on highway, 36.91 on night road and 27.39 on hazard road. Peak RSS was 485.8 MiB and sampled total GPU memory reached 1,715 MiB. The portable check overlapped part of this supplemental run. It excludes live driver processing, display and pacing. Do not compare these rates directly with the simultaneous benchmark.
