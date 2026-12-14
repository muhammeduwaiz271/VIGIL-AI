# NightGuard AI | Desktop

[Phase 8A verification](PHASE8A.md) · [Hardware checklist](HARDWARE_TESTING.md) · [Model and dataset rights](ASSET_LICENSES.md)

Open Launch.bat and select Demo Mode. See [DESKTOP.md](DESKTOP.md) for controls, optional USB GPS, setup and measurements.

# NightGuard AI | Phase 1

Windows hackathon prototype. Test while seated and stationary. Never rely on
this prototype to decide whether you are safe to drive.

Double-click Driver.bat. Face the laptop camera head-on in even light.
Press B to test audio and Q or Escape to exit. The preview is mirrored.
Green means monitoring, amber means a condition is pending, red means a
warning. A shared tone repeats at most once every three seconds.

## Stationary demo

- Blink normally, then close both eyes for over 1.3 seconds (mean eye aspect ratio below 0.20).
- Open your mouth wide for over 1.8 seconds (inner lip gap / mouth width above 0.55).
- Turn sideways for over 2 seconds (nose offset above 20% of outer eye span).
- Leave the frame or cover the lens for over 1.5 seconds. Tracking issues
  replace behavior alerts and reset their timers. Return to center between trials.

Thresholds live in measure and Monitor.update in nightguard.py.
Global brightness and contrast checks can miss glare or a shadowed face.
Glasses, speech, camera angle and individual features can cause errors.
Large turns may lose the face. Eye-only glances and looking down may go
undetected. Only one face is tracked and identity is unknown. Processing
gaps above 750 ms reset timers. A blocked camera read can stall alerts.

## Setup and checks

The existing .venv depends on .runtime. Keep both in place. For a fresh
Windows x64 checkout with uv, run in PowerShell from the project folder
(initial downloads need internet).

```powershell
$env:UV_PYTHON_INSTALL_DIR="$PWD\.runtime"
uv venv --python 3.12 .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe check_camera.py
.\Driver.bat
```

The camera check plays a tone and summarizes 90 frames. If camera 0 fails,
close competing apps and check Windows camera access for desktop apps.
Check Windows volume and output device if B is silent. MediaPipe Face Mesh
uses the bundled CPU model. No API keys, cloud calls or frame recording.

Local check on this laptop passed three unit tests. Camera 0 delivered
640x480 at 17.1 fps over 90 frames (69 tracked, 17 poor visibility, 4 missing).
The tone API returned successfully. This test did not establish speaker
audibility or real-world accuracy for any behavior.

## Phase 2 - offline road detection and tracking
See [ROAD.md](ROAD.md) for Vehicles.bat, DirectML setup, camera inputs and benchmarks.


## Phase 5 low-light controls
Open Launch.bat, select Settings and choose night-road.mp4. See [NIGHT.md](NIGHT.md) for the measured results and hardware limitations.

## Phase 6 emergency response
Launch.bat opens the dashboard. Use SOS setup and Test countdown for a safe demonstration. See [SOS.md](SOS.md) for simulation, Android setup, validation and limitations.

## Phase 7
Open Launch.bat and see [PHASE7.md](PHASE7.md) for calibration, lane tracking, event retention, Android contact calling and measured limitations.
