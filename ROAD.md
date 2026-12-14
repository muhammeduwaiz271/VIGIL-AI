> **Current Windows RC** · [Verification, changes and limitations](RC_REPORT.md) · [Guided demo](DEMO_GUIDE.md). Earlier build results remain historical.

# VIGIL AI Phase 2 | Stationary road demo

> Historical engineering notes. See [the current user guide](USER_GUIDE.md) for present controls and [the current test report](TEST_REPORT.md) for new measurements.

Double-click Vehicles.bat for the bundled highway clip. Drag a local video
onto the launcher or run these examples from PowerShell in NightGuard.

    .\Vehicles.bat --realtime
    .\Vehicles.bat "D:\Videos\road test.mp4" --realtime
    .\Vehicles.bat 1
    .\Vehicles.bat --start 600 --frames 120 --backend gpu
    .\Vehicles.bat --start 600 --frames 120 --backend cpu

Camera numbers depend on Windows. Try 0 for the first camera or 1 for the
second. Close other camera apps first. Q or Esc exits. --headless omits
the window. Default playback runs at processing speed. --realtime limits
preview speed to the video's nominal frame rate. FPS uses a rolling 30-frame
window and includes input and display delays. The console average excludes
model loading. DirectML uses adapter 0 by default. Use --device 1 to select
a different GPU or --backend cpu to force CPU. Auto falls back on GPU setup
failure. No frames are saved or sent anywhere.

## Rebuild on Windows x64 with uv (downloads required only for setup)

    $env:UV_PYTHON_INSTALL_DIR="$PWD\.runtime"
    uv venv --python 3.12 .venv-road
    uv pip install --python .venv-road\Scripts\python.exe -r requirements-road.txt
    .\.venv-road\Scripts\python.exe -m unittest test_vehicles test_road

Keep [YOLOX-Tiny](https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_tiny.onnx) as vehicles.onnx and
[Udacity video](https://raw.githubusercontent.com/udacity/CarND-Vehicle-Detection/master/project_video.mp4)
as highway.mp4 in this folder. Phase 1 uses its original environment.

416px YOLOX input, score threshold 0.35, per-class NMS at 0.45.
Person boxes use the pedestrian label even for seated people or riders.
Same-class overlap tracking retains IDs for up to five missed frames.
Crossings, occlusion and class changes can switch IDs. Small or poorly lit
objects can be missed. Box totals include repeated sightings. This is a
stationary demo without validated safety or accuracy guarantees.
