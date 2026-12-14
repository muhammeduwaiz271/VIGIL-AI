> **Current Windows RC** · [Verification, changes and limitations](RC_REPORT.md) · [Guided demo](DEMO_GUIDE.md). Earlier build results remain historical.

# VIGIL AI | Phase 5 low-light guide

> Historical engineering notes. See [the current user guide](USER_GUIDE.md) for present controls and [the current test report](TEST_REPORT.md) for new measurements.

Stationary experimental demo. This software does not establish that a road is
safe or that a driver is alert. Missing landmarks never count as eye closure.

## Try the night recording

1. Open Launch.bat and Settings. Set Road camera or file to night-road.mp4
   using the dropdown or Browse. Choose driver camera 0 or Off.
2. In the Night Vision panel set Road to Visible / RGB and Enhanced low-light.
   Enable Compare original. Set Driver independently, normally Automatic.
3. Apply settings and click Start. Demo Mode still uses hazard-road.mp4.
   The left comparison shows the unmodified input and the right shows the
   actual detection view with overlays. Only the latter drives decisions.
4. Lighting settings update live. Stop before changing capture sources.
   Mode changes clear stale observations. Recheck the input type whenever
   changing devices. Older standalone launchers retain their original behavior.

## Modes and hardware

- Automatic uses a trimmed scene mean with smoothing and hysteresis below
  71 and above 86 on an 8-bit scale. It can misjudge backlit faces.
- Normal preserves input pixels for inference. Signal and landmark guards
  remain active. Enhanced low-light forces processing when usable.
- Luminance processing blends mild Gaussian smoothing with adaptive gamma,
  bounded brightness lift and CLAHE. The driver feed adds bounded detail.
  A highlight shoulder reduces intensity without recovering saturated details.
  Noise, halos, shadows and contrast changes can still produce false boxes.
- Infrared requires selecting IR / NIR hardware for that source. IR input*
  means user-declared hardware, never verified wavelengths. The mode converts
  to grayscale and adapts to low light. An ordinary RGB webcam cannot capture
  infrared by software. Bundled visible recordings use the visible path.
- Select an OpenCV-compatible USB camera index. Grayscale 8-bit, full-range
  16-bit and decoded BGR/BGRA frames are accepted. Proprietary packed formats
  and unscaled 10/12-bit feeds may require a vendor decoder. The detector
  models have no verified IR-specific accuracy. Illuminator in night.py is
  an extension point only. No emitter is activated or controlled.
- Quality labels are exposure and contrast checks, not calibrated confidence.
  Blackout disables road estimates. Unreliable face geometry and obscured or
  flat eye regions clear behavior signals. Driver visibility warnings remain
  separate from drowsiness. Blinks are estimated from brief closures of
  50-450 ms, subject to missed samples. No blink count alone triggers an alarm.
  The existing corridor, audio queue and driving modes remain active.
  Speed breakers and loose debris are unsupported.

## Paired image evaluation on the RTX 3050

No retraining. Identical images, confidence-sorted one-to-one matching at IoU
>= 0.50. Detector thresholds 0.35 traffic and 0.25 potholes. Precision and
recall measure boxes, not warning events. A separate lighting state was used
for each still. Percentages are specific to these small, selected samples.

| Class | Mode | TP | FP | FN | Precision | Recall |
|---|---|---:|---:|---:|---:|---:|
| Car | Normal | 72 | 15 | 37 | 82.76% | 66.06% |
| Car | Enhanced | 73 | 16 | 36 | 82.02% | 66.97% |
| Car | Automatic | 72 | 16 | 37 | 81.82% | 66.06% |
| Person | Normal | 98 | 25 | 79 | 79.67% | 55.37% |
| Person | Enhanced | 102 | 27 | 75 | 79.07% | 57.63% |
| Person | Automatic | 103 | 26 | 74 | 79.84% | 58.19% |
| Pothole | Normal | 59 | 18 | 11 | 76.62% | 84.29% |
| Pothole | Enhanced | 61 | 21 | 9 | 74.39% | 87.14% |
| Pothole | Automatic | 61 | 19 | 9 | 76.25% | 87.14% |

- [ExDark test mirror](https://huggingface.co/datasets/fuhao7i/ExDark/tree/46f35580f51258bb1e766d428495836a3fd7c09d)
  by fuhao7i, original ExDark by Loh and Chan. Seed 501, 40 car and 40
  people images. People include non-road subjects. ExDark includes indoor
  low-light scenes. This is not an isolated test of pedestrian crossings.
- [Bengkulu Nighttime Pothole Dataset by Bumbii12](https://github.com/Bumbii12/Bengkulu-Nighttime-Pothole-Dataset/tree/800cc335276bfe4ba6dc939d96ab01dad32ace24),
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). First 40 sorted
  image/label pairs from 70. Original files retained locally. Transformations
  applied in memory. Views can repeat the same pothole. The earlier 33.7%
  recall on a different dataset remains relevant. Do not pool these results.
- [SimmonsZhang nightLaneDetection road clip](https://raw.githubusercontent.com/SimmonsZhang/nightLaneDetection/ef9bb60f6909dad38c72d3d82803f2c8ed29aa32/small_nightRoad.mp4)
  saved as night-road.mp4. No TTC or hazard ground truth. Local testing
  only. Check redistribution permissions before sharing external assets.

## Recorded and live results

1,283 frames at 640x480, City mode, shared vehicle and alternating surface
inference. Normal headless processing 53.4 FPS vs enhanced 43.9 FPS.
Normal produced 297 car, 3 person, 10 truck and 51 bus box observations.
Enhanced produced 385 car, 11 person, 19 truck and 61 bus observations.
Normal produced zero pothole and two crack observations. Enhanced produced
two pothole and 28 crack observations. No surface or collision alerts.
These are repeated box counts. Risk was UNKNOWN on all 1,283 frames in
both runs. No TTC accuracy, false-alarm rate or collision avoidance claim
can be inferred. No low-light alert thresholds were relaxed.

Simultaneous muted dashboard benchmark using DirectML, enhanced road video
and automatic webcam, comparison off. Driver camera illumination uncontrolled.
Recorded before the final driver-specific contrast refinement.

| Stream | Processed / rendered | Processing FPS | Processing median / p95 | To Tk median / p95 |
|---|---|---:|---:|---:|
| Driver | 425 / 425 | 10.45 | 15 / 16 ms | 31 / 47 ms |
| Road | 1283 / 1104 | 30.01 | 31 / 47 ms | 47 / 63 ms |

The latest-frame preview may skip frames. Timing starts after capture/pacing
and excludes screen scanout and alarm persistence. Peak process RSS 561 MiB.
Device-wide sampled GPU usage 1435 to 1691 MiB including other processes.
This is not a measurement of app-only VRAM.

In-memory webcam stress test used a 0.30 digital intensity multiplier. Early
runs accepted no dimmed frames. Final paired run accepted 14/90 original,
0/90 dimmed Normal and 6/90 dimmed Automatic and Enhanced each. Dimmed
Enhanced rejected 79 missing faces and 5 unclear eye frames. No saved
camera frames. These are signal acceptance counts, not landmark accuracy.
Real darkness, IR hardware, blink accuracy, glare recovery and nighttime
drowsiness accuracy remain unverified. The low acceptance is a serious limit.

## Reproduce

Use the existing Phase 4 environment. Normal use needs no network. On a
fresh copy, restore the source clip and test data only when evaluating.

    curl.exe -fL https://raw.githubusercontent.com/SimmonsZhang/nightLaneDetection/ef9bb60f6909dad38c72d3d82803f2c8ed29aa32/small_nightRoad.mp4 -o night-road.mp4
    .\.venv\Scripts\python.exe fetch_night.py
    .\.venv\Scripts\python.exe evaluate_night.py
    .\.venv\Scripts\python.exe evaluate_night_potholes.py
    .\.venv\Scripts\python.exe check_dim_driver.py
    .\.venv\Scripts\python.exe -m unittest
    .\.venv\Scripts\python.exe smoke_desktop.py
    .\.venv\Scripts\python.exe smoke_night.py
    .\Launch.bat --night-bench

The pothole evaluation caches its own public samples. check_dim_driver.py
and --night-bench access camera 0. 51 unit/integration tests and 23
road-environment tests passed. Both dashboard smoke checks passed.
No final application packaging has been performed.
