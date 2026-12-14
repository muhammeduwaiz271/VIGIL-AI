> **Current Windows RC** · [Verification, changes and limitations](RC_REPORT.md) · [Guided demo](DEMO_GUIDE.md). Earlier build results remain historical.

# VIGIL AI | Desktop

> Historical engineering notes. See [the current user guide](USER_GUIDE.md) for present controls and [the current test report](TEST_REPORT.md) for new measurements.

Stationary hackathon demonstration only. The system can miss hazards.
Do not use it to make driving decisions.

Double-click Launch.bat. Demo Mode starts camera 0 and the public
hazard-road.mp4 unless another driver source was selected. The camera
continues after the clip ends. Press Stop before restarting or changing
inputs. Driver.bat preserves the original Phase 1 entry point. Vehicles.bat,
Collision.bat and Hazards.bat still run independently.

## Settings

- Driver accepts a Windows camera number or Off. Road accepts a different
  camera number or a local video. Browse for traffic-demo.mp4, highway.mp4
  or your own clip. Click Apply settings and Start. For a phone road camera
  choose its Windows UVC or virtual webcam index. There is no IP stream input.
- Choose City (default), Highway, Stationary or Auto. Manual choices override
  automatic selection. Center and horizon are percentages of frame width
  and height respectively. Near and far are half-widths in percent of frame
  width before mode scaling. Adjust until the shaded corridor follows the
  road. Changes apply live and reset risk history. Settings are per session.
- The region widens toward the bottom of the frame. Outside objects remain
  tracked. Pedestrians have extra lateral margin. Hazard labels show visible
  detections including gray peripheral boxes. Only persistent in-path surface
  tracks qualify for sound. There is no lane recognition or turn prediction.
- Driver monitoring runs independently. The road worker processes traffic
  first, then damage every second frame on the same image before drawing.
  Surface boxes can lag one frame. Both models use DirectML by default.
  A failed model is marked offline while the other can continue. Stop and
  Start after reconnecting. If a Windows capture driver blocks, the preview
  reports stalled after 1.5 s. Restart the app if the driver cannot release.
- Audio is serialized. High collision, driver, moderate collision, pothole
  and crack alerts use different patterns in that priority order. Pending
  duplicate names coalesce and stale sounds expire. Mute is in Settings.
- Approximate TTC is derived from box growth. UNKNOWN means insufficient
  evidence. LOW applies to evaluated tracks only. See COLLISION.md and
  HAZARDS.md. Pothole recall was 33.7% on 40 images. Speed breakers and loose
  debris are unsupported. These results are not a validation of the dashboard.

## Optional Android phone location over a trusted USB cable

No network listener is enabled at startup. Use a trusted PC and phone only.
The bridge binds to 127.0.0.1:8765, checks Host, Origin and a random session
key, and keeps only the latest fix in memory. Transport is HTTP inside a USB
loopback tunnel. Do not expose the port to a LAN, use wireless debugging,
share the session key or use this on an untrusted computer. USB debugging
grants broad device access. No Android tools or drivers were installed.

1. In Settings toggle USB GPS on. The pairing key is shown in Settings.
2. With Android platform tools already available and a trusted USB debugging
   session authorized on the phone, run this on the computer:

       adb reverse tcp:8765 tcp:8765

3. On the phone open http://127.0.0.1:8765/ and enter the key. Tap Share
   location, allow precise location and keep the page visible. The browser
   provides device location, which may be fused. Actual GNSS and offline fix
   availability depend on the phone. Sync the phone and PC clocks.
4. Leave simulation Off. Select Auto for automatic mode selection. Position
   older than 5 s, accuracy worse than 20 m or invalid values are suppressed.
   Missing speed or heading stays unknown. The receiver stays active through
   camera Stop. To end sharing, tap Stop on the phone, toggle USB GPS off,
   run adb reverse --remove tcp:8765 and revoke USB debugging when finished.

The display explicitly marks simulated location. Select GPS simulation plus
Auto to exercise transitions without a phone or map. These fixed synthetic
fixtures supply their own road category. They do not test real positioning.
Avoid mixing current physical location with unrelated recorded videos.

## Offline road data

Place a small trusted local roads.geojson FeatureCollection beside the launcher.
Apply settings to reload. Use WGS84 LineString features with [longitude,latitude]
coordinate pairs and a properties.highway value. No map is bundled or fetched.
Motorway and trunk map to Highway. Primary, secondary, tertiary, residential,
living_street and unclassified map to City. These are rough profile heuristics.
Other road types, conflicting matches or absent data prevent a moving-mode
decision. Matching uses accuracy plus 5 m proximity and, when available above
2 m/s, road alignment within 35 degrees in either direction. No route planner.
Large extracts can slow the UI. Use small local excerpts.

Auto requires accuracy within 12 m and a speed reading. Moving modes require
at least 1 m/s and 3 s of consistent map matches. Stationary requires at least
8 s of fresh fixes at or below 0.45 m/s, independent of map coverage.
Otherwise the dashboard shows CITY / fallback as a policy choice, without
asserting actual road type or motion. GPS errors and parallel roads can
misclassify modes. No GPS, map or camera frames are uploaded by this app.

## Setup and tests

Keep existing environments and models from README.md, ROAD.md and HAZARDS.md.
The desktop uses Phase 1 Python with a project-only dependency overlay. To
restore the overlay with uv after initial setup:

    uv pip install --python .venv\Scripts\python.exe --target .dashboard --no-deps -r requirements-desktop.txt
    .\.venv\Scripts\python.exe -m unittest
    .\.venv\Scripts\python.exe smoke_desktop.py
    .\Launch.bat --bench

The benchmark uses the webcam, a muted 15-second road video and nvidia-smi.
No video is saved. Use the normal launcher for interactive operation.

## Measured results on RTX 3050 laptop

42 tests passed, including loopback authentication, rejected origins and stale
fixes, automatic selection, a small in-memory map, path gating and isolated
failure tests. 23 road-environment tests also passed. The desktop smoke test
exercised file playback, settings, simulated Highway, manual override and Stop.

Second simultaneous run, webcam and hazard-road.mp4 with both DirectML
models. The webcam started later than video. Rates are per active stream.
All values include normal scheduling variation.

| Stream | Processed | Submitted to Tk | Processing FPS | Processing median / p95 | Processing start to Tk median / p95 |
|---|---:|---:|---:|---:|---:|
| Driver | 198 | 198 | 14.97 | 15 / 16 ms | 31 / 47 ms |
| Road | 375 | 327 | 25.07 | 31 / 47 ms | 47 / 78 ms |

Latest-frame display skips old frames. Timing excludes capture buffering,
playback pacing, monitor scanout, temporal confirmation and speaker delay.
Peak process RSS was 598 MiB. Device-wide VRAM sampled roughly once per
second rose from 1883 to 2150 MiB, including unrelated processes. This is
not an isolated application allocation. An earlier run peaked at 622 MiB
RSS and 2202 MiB total GPU use. No dual physical camera test, Android
hardware, real map, audible output check or sustained thermal test was done.
No Windows packaging was performed.
