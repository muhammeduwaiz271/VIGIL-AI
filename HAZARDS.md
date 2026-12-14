> **Current Windows RC** · [Verification, changes and limitations](RC_REPORT.md) · [Guided demo](DEMO_GUIDE.md). Earlier build results remain historical.

# VIGIL AI Phase 3B | Road hazards

> Historical engineering notes. See [the current user guide](USER_GUIDE.md) for present controls and [the current test report](TEST_REPORT.md) for new measurements.

Stationary demo only. The model missed 57 of 86 labelled potholes in the
local sample. Never interpret silence as a clear road.

Double-click Hazards.bat or use PowerShell from NightGuard:

    .\Hazards.bat
    .\Hazards.bat "D:\Videos\road.mp4" --mute
    .\Hazards.bat 1
    .\Hazards.bat hazard-samples\Data\images\train\pothole_road_001.jpg
    .\Hazards.bat --headless
    .\Hazards.bat --cpu --headless

Numeric input selects a camera. B plays the ascending test chime, Q or Esc
exits. A still image waits for a key and does not trigger automatic audio.
Headless runs silently at processing speed. --device selects a DirectML
adapter, default 0. No previous modules need to be running. Uses the
existing .venv-road environment from ROAD.md. No network at inference.

## Setup, attribution and reuse

Local assets already downloaded. To restore missing files from PowerShell:

    curl.exe -fL https://huggingface.co/daros10/road-damage-yolov8s-quito-mobile/resolve/main/best_640.onnx -o hazard.onnx
    curl.exe -fL https://raw.githubusercontent.com/kc-codes/Urban-Mobility-Solution/main/sample_video.mp4 -o hazard-road.mp4
    .\.venv-road\Scripts\python.exe fetch_hazard_samples.py

Unmodified [daros10 Quito YOLOv8s](https://huggingface.co/daros10/road-damage-yolov8s-quito-mobile)
is marked [AGPL-3.0](https://www.gnu.org/licenses/agpl-3.0.html) by its publisher.
The program checks the published SHA-256 before loading. Review attribution,
source availability and license compatibility before distribution or hosting.
The [kc-codes video](https://github.com/kc-codes/Urban-Mobility-Solution/blob/main/sample_video.mp4)
and [BhagyaSreeV29 image labels and images](https://github.com/BhagyaSreeV29/Pot-Hole-Detection/tree/b4fcbf29d8725ccf4f7c2662d1e9051719c64a4f/Data)
were used for local tests only. Redistribution rights were not verified.
Keep test media separate from published builds.

## How warnings work

One 640x640 RGB inference per frame with centered letterboxing. Display
threshold 0.25, class-aware NMS IoU 0.55. Orange boxes fall in a fixed
straight corridor. Gray boxes are outside. Alert eligibility requires
confidence at least 0.45 for three or more consecutive tracked frames
spanning at least 80 ms. Source timestamps drive the filter. Missing or
non-increasing timestamps can suppress alerts. Potholes take priority
and use a rising three-note tone. Longitudinal, transverse and alligator
cracks share a falling tone. A four-second global cooldown can silence
nearby hazards. Track fragmentation can cause repeated alerts.
Context reserves optional coordinates and three-axis acceleration for future
time-aligned sensor input. No GPS, phone connection or sensor fusion is active.
No verified speed-breaker or loose-debris class is available. The model
cannot establish depth, severity, lane boundaries or safe stopping distance.

## Measurements on this laptop

    .\.venv-road\Scripts\python.exe evaluate_hazards.py
    .\.venv-road\Scripts\python.exe -m unittest test_hazards test_collision test_modes test_road test_vehicles
    .\.venv\Scripts\python.exe -m unittest

- 40 public images, all positive, 86 class-0 pothole labels. Confidence-sorted
  one-to-one matching at IoU >= 0.50 gave 29 TP, 12 FP, 57 FN. Precision
  70.7%, recall 33.7%. This is one operating point, not mAP. Three crack
  predictions were unscored. No negative-image specificity, crack accuracy
  or independence from the original model training set was established.
- DirectML, 375 frames over 15 seconds. 57.6 FPS headless excluding model
  load, 25.0 FPS paced preview. 320 frames with detections, 590 pothole
  boxes and seven transverse-crack boxes including repeated observations.
  Pothole alerts at 2.00, 7.20 and 14.16 s. Video has no ground truth for
  event-level false alarms or misses. Water, shadows and patches can confuse
  detection. Audio calls were issued. Actual audibility was not verified.
- All 32 tests passed, including four warning-filter tests. The road
  environment separately passed 23 tests. No external camera, simultaneous
  modules, peak VRAM or night lighting benchmark was run.
