> **Current Windows RC** · [Verification, changes and limitations](RC_REPORT.md) · [Guided demo](DEMO_GUIDE.md). Earlier build results remain historical.

# VIGIL AI | Phase 7

> Historical engineering notes. See [the current user guide](USER_GUIDE.md) for present controls and [the current test report](TEST_REPORT.md) for new measurements.

Stationary experimental prototype. Neither the lane fit, distance, collision
logic nor the SOS system is validated for use while driving. Use a working
phone directly for real emergencies. Packaging and field validation remain
separate. Earlier launchers are still available. These changes primarily
apply to Launch.bat. This guide supersedes earlier dashboard and SOS details.

## Setup and dashboard

Open Launch.bat. Settings selects camera indices or a recording. Calibrate
opens the lane toggle, distance setup and event preferences. Start after
applying source settings. Stop before switching capture sources. No new
desktop runtime packages or cloud APIs are needed.

The green path is an estimated paired lane fit. The blue path uses the
existing adjustable center, horizon and near/far widths. Adjust those in
Settings as a starting prior. A narrow-bright-stripe filter and directional
line votes combine recent frames. Robust band medians feed straight or
quadratic boundary fits. Both sides must pass support, perspective, width,
position and temporal checks. The fit can lag changes, jump onto shadows,
adjacent paint or roadside structures, and fail at intersections. The
fallback remains a straight approximation. Disable lane fitting in Calibrate
if it is unreliable. Side objects continue to be tracked. Inward-moving
tracks get an expanded gate and pedestrians an additional margin. Side
approach is a visual cue. The path gates audible risk and surface warnings.

### Distance setup

1. Choose the exact road input. Use a rigid, level mount and undistorted
   stream. Obtain actual camera intrinsics from a separate calibration at
   the same resolution. There are no guessed defaults.
2. Enable measured calibration. Enter frame width/height, focal lengths
   fx/fy and optical center cx/cy in pixels. Enter lens height in meters
   and downward pitch in degrees. The pixel origin is the top left.
3. With the camera stationary on level ground, measure a target's forward
   distance from the camera and enter the ground contact row. Apply requires
   agreement within 12% at that point. Check several distances independently.
   A single reference does not solve lens calibration. Recheck if the mount,
   zoom, camera or video changes. Calibration is session-only and tied to a
   source identifier and resolution. Reusing a camera index can invalidate it.

The projected distance is a forward ground-plane approximation from the
box bottom. Slopes, occlusion, lens distortion, mount motion, crop and roll
can invalidate it. A temporal line fit estimates relative closing motion.
Range requires stable tracking, appropriate geometry and sufficient samples.
The display gives the nearest qualified in-path range. TTC and risk can
refer to another track. Relative motion already includes ego motion. Fresh
GPS is a plausibility check, not added to the measured closing rate.
Recent phone rotation over 0.45 rad/s suppresses motion estimates on live
input. The phone must be fixed relative to the camera. Stale or simulated
motion is excluded. GPS and gyro do not establish calibrated ego pose.

Consistent ground and apparent-size TTCs are averaged. Strong disagreement
returns UNKNOWN. Without a usable ground estimate, the earlier box-expansion
TTC can still appear, with range UNKNOWN. Warning bands retain the original
smoothed size-based thresholds. No reliable TTC was observed on the three
public replays. Synthetic projection tests are not road validation.

### Reliability and privacy

Camera read failures and unchanged 64x40 fingerprints for two seconds
request bounded reopen attempts with delay and tracking reset. An entirely
still scene can be mistaken for a freeze. A blocking native driver can
prevent recovery. The UI flags stalled feeds after 1.5 seconds. Stop and
restart after fixing hardware. Failed detector sessions retry after 10-15
seconds. A retry can stall that worker. Desktop event tracking records
alert transitions, including collision, driver, visibility and surface
warnings. Repeated identical events are rate limited. Playback events are
marked Recorded. Calibrate controls logging and retention (50/200/500/1000).
Lowering the limit trims older events. SOS setup > Event history allows
review and deletion. Windows DPAPI protects the local store as in SOS.md.
Events are not a complete incident recorder. No image recording is added.

## Android and emergency response

Read SOS.md for the USB-only Termux setup, trust assumptions and permission
requirements. Transfer the updated android_sos.py to the paired phone when
hardware validation begins. No phone-side changes were made here.

- The desktop starts disarmed. Test countdown and SIM cannot dispatch.
  Demo Mode, active prerecorded video, GPS simulation and benchmarks force
  simulation. Stop playback and explicitly re-arm on a trusted live session.
- Red SOS or F8 opens the controls. SOS now requests contact SMS immediately.
  Automatic suspected impacts retain the 15-second cancellation window.
  The call controls are deliberate manual actions. No automatic call.
- Dial first contact or select India 112 and Save for phone-confirmed
  dialing. Use --enable-dialer. Android [ACTION_CALL restrictions](https://developer.android.com/reference/android/content/Intent#ACTION_CALL)
  require the dialer for emergency numbers. See [India ERSS](https://www.mha.gov.in/scheme/dial-112-emergency-response-support-system-erss).
- For a consenting private contact only, --allow-contact-call prompts for
  the exact phone-side allowlist number. Call contact uses the saved first
  contact and [termux-telephony-call](https://github.com/termux/termux-api-package/blob/master/scripts/termux-telephony-call.in)
  if the number matches, the command exists and Android permits it.
  Short codes including 112 are rejected. A command request never proves
  connection. Do not use live emergency numbers for tests.
- The bridge checks for airplane mode, absent SIM where exposed and network
  operator indications. Missing permissions, dual SIM, unregistered service
  and carrier outages can yield unknown results. Operator presence never
  confirms service. Known radio-off or absent-SIM states block SMS and
  direct contact calls. The dialer is still an option. Use another working
  phone when disconnected. No silent resend on reconnect. Duplicate SMS
  and dial/direct calls are suppressed for 10 and 15 seconds respectively
  per link. The companion rejects expired and repeated job IDs.
- SMS requested means a command was issued. Failure, mixed failures and
  unconfirmed delivery remain distinct. Termux does not provide verified
  carrier delivery callbacks here. Optional --confirm-reports accepts the
  printed request ID followed by sent, delivered or failed only after the
  phone owner independently checks the outcome for all recipients. These
  reports are explicitly attributed to the phone owner. No automatic
  delivery confirmation is claimed. The one-hour matching window is local
  to this session. Missing location is disclosed as unavailable.

## Phase 7 verification on this laptop

### Road processing before and after

Same DirectML environment, clips, City mode and automatic lighting. Headless,
unpaced, no calibrated intrinsics. Road FPS includes decode and drawing.
Median/p95 processing latency in milliseconds excludes capture and playback
pacing. Model startup excluded. No concurrent driver in this comparison.

| Clip | Frames | Before FPS | After FPS | Before median/p95 | After median/p95 | Tracked / fallback |
|---|---:|---:|---:|---:|---:|---:|
| highway.mp4 | 1260 | 36.18 | 34.21 | 29.0 / 38.4 | 28.0 / 41.3 | 1040 / 220 |
| night-road.mp4 | 1283 | 41.07 | 42.30 | 25.9 / 36.7 | 28.7 / 35.2 | 122 / 1161 |
| hazard-road.mp4 | 375 | 36.31 | 34.61 | 30.8 / 36.9 | 34.8 / 41.8 | 0 / 375 |

Baseline used fixed geometry. Baseline and initial Phase 7 runs took 76.43
and 78.04 s. Peak sampled process RSS was 484 and 486 MiB. The updated
system maintained throughput with a small overall cost. Lane availability
is not accuracy. The marked highway was visually spot-checked. No labelled
boundary ground truth was used. The first lane prototype incorrectly
activated on 62 unmarked frames. The directional and persistence filters
were adjusted on these clips. Generalization to new roads is unknown.
Baseline risk was UNKNOWN throughout. Phase 7 produced four LOW highway
frames and 2,914 UNKNOWN frames. No confirmed hazardous scenario is present
in the annotations. No claim about real crash detection follows.

Sustained final replay, two passes through all clips, 5,836 frames in
157.67 s. FPS 34.01/42.22/35.33 then 32.76/42.28/34.92. Peak RSS
489.84 MiB. Sampled system-wide GPU use rose from 1546 to 1813 MiB.
This is a short stress check, not a thermal endurance or leak guarantee.

### Dashboard check

Muted --night-bench, live camera 0 and enhanced road recording. Both
detectors used DirectML. 536 driver frames at 13.20 FPS and 1,283 road
frames at 30.02 FPS. Tk submitted 536 and 1,103 frames. Processing median/p95
15/16 and 31/47 ms respectively. Processing start to Tk image 31/47 and
47/63 ms. Peak RSS 562.1 MiB. Total GPU use sampled 1556 to 1808 MiB
including other processes. Earlier Phase 5 comparison 10.45/30.01 FPS
and 561 MiB RSS. Webcam exposure was uncontrolled and the driver ended
with Face missing. These timings are not tracking accuracy or end-to-end
latency. No dual live camera test.

### Potholes and unsupported classes

Single-inference confidence comparison, class-specific IoU >= 0.50 matching.
The dashboard admits tentative pothole boxes at 0.20, with the same 0.45
multi-frame warning requirement. Other damage classes and standalone
Hazards.bat retain their original thresholds. Weak detections may affect
tracking and still need human review.

| Set and threshold | TP | FP | FN | Precision | Recall |
|---|---:|---:|---:|---:|---:|
| New 100 test images, 0.25 | 52 | 15 | 217 | 77.61% | 19.33% |
| New 100 test images, 0.20 | 63 | 20 | 206 | 75.90% | 23.42% |
| Earlier 40 images, 0.25 | 29 | 12 | 57 | 70.73% | 33.72% |
| Earlier 40 images, 0.20 | 32 | 16 | 54 | 66.67% | 37.21% |

[New test split](https://huggingface.co/datasets/Ryukijano/Pothole-detection-Yolov8/tree/7191ceeb92bbf46359794d7ba23a884043da96e1)
is independent of earlier project evaluations. Overlap with upstream model
training is unknown. Its data.yaml credits [project-ssayl on Roboflow](https://universe.roboflow.com/project-ssayl/potholes-detection-d4rma/dataset/1)
under CC BY 4.0. The mirror metadata also names OpenRAIL. Test assets
are local and excluded from Git. Verify terms before redistribution.
These are box false positives, not counts of false audible alarms.

[Aditya2302 speed-breaker YOLOv8x](https://huggingface.co/Aditya2302/yolov8x-speed-breaker)
declares AGPL-3.0 but supplies a .pt model without verified local performance
or class reliability. [AbhiChecked road hazards](https://huggingface.co/AbhiChecked/road-hazards-detector)
did not provide verified licensing and debris performance in the catalog.
No selected speed-breaker or debris model was enabled.

### Checks

83 automated tests passed including the earlier 71, plus 23 overlapping
road-environment tests. Dashboard, night, SOS and calibration smoke checks
passed. Isolated countdown completed in 15.09 s. Tests used fake runners
and simulated telemetry for contacts, radio loss, stale input, duplicate
calls, manual dispatch, owner reports, camera recovery and model failures.
No real calls, emergency services or SMS. No hardware or packaging claim.

    .\.venv\Scripts\python.exe -m unittest
    .\.venv-road\Scripts\python.exe -m unittest test_collision test_modes test_hazards test_road test_vehicles
    .\.venv\Scripts\python.exe smoke_desktop.py
    .\.venv\Scripts\python.exe smoke_night.py
    .\.venv\Scripts\python.exe smoke_sos.py
    .\.venv\Scripts\python.exe smoke_phase7.py
    .\.venv\Scripts\python.exe evaluate7.py
    .\.venv\Scripts\python.exe bench_road.py --repeat
    .\Launch.bat --night-bench

evaluate7.py uses a local cache after initial downloads. The last command
accesses the laptop webcam. No other new test requires a camera or modem.
