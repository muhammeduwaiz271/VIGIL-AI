# VIGIL AI | Windows release candidate

Use release / VIGIL AI RC / VIGIL AI.exe. The two authorized ONNX models are external. Keep the portable folder together. See DEMO_GUIDE.md for the run of show. This prototype is for stationary demonstrations only.

## Media register

- [Bangalore 20220814 154815](https://commons.wikimedia.org/wiki/File:Bangalore_20220814_154815.webm) by L. Shyamal, C V Raman Road, [CC0](https://creativecommons.org/publicdomain/zero/1.0/). Bengaluru city chapter.
- [Driving through Kranj](https://commons.wikimedia.org/wiki/File:On_the_Road-_Driving_through_Kranj.webm) by Renato Lozinšek and [Cars driving at night](https://commons.wikimedia.org/wiki/File:Cars_driving_at_night.webm) by [Editor](https://www.youtube.com/user/Editor), [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). The latter is a fixed roadside view. The gallery uses Commons VP9 1280×720 transcodes with silent playback, excerpts, scaling, enhancement and runtime overlays. The dashboard shortcuts retain the earlier 480p versions. Asset hashes are pinned in build_portable.py.
- [Bengkulu night images](https://github.com/Bumbii12/Bengkulu-Nighttime-Pothole-Dataset/tree/800cc335276bfe4ba6dc939d96ab01dad32ace24) by Bumbii12, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), three scaled and annotated photos. No endorsement implied.
- No licensed real collision clip is claimed. Braking, crossing, near-miss, collision, highway cruise and animated surface examples use generated geometry. Their warnings exercise algorithms with supplied tracks and do not demonstrate object recognition. The simulated coordinates and IMU samples are fictional. No real emergency action occurs. See THIRD_PARTY_LICENSES.md before any redistribution.

## Changes and operating instructions

Checked the engineering camera and Demonstration Edition reports. Recovery tag `pre-rc-155e7e9` points to `155e7e9`. Original portable directories remain separate. No system installer or global package changes.

1. Double-click `C:\projects\NightGuard\release\VIGIL AI RC\VIGIL AI.exe`. Keep all 975 MiB together. Use the provisioned Windows account. Copying this folder alone to another account does not provision either private model.
2. Stop monitoring before changing cameras. In Settings choose Camera & sound, preview Driver and Road separately and Use inputs, then Apply settings. For a file, use Browse first. Driver Off avoids webcam capture. Use different indices. The wizard rejects duplicates and an empty file choice. Test Alarm uses the Windows default output.
3. Choose Start Guided Demo. Demonstrate the driver feed with consent, city inference, negative cruise control, approach, crossing, damage photos and side-by-side night processing. Use the impact chapter to show brake lights, increasing target size, algorithmic risk, simulated multi-sample impact, a 15-second cancellation window and the incident summary. Review Event History. For Kranj use Scenario library → Complete system.
4. Chapter counters, representative thumbnails, wheel scrolling over cards, Replay and time-stamped warnings help navigation. Original and processed comparison is available on visual chapters. The driver view is live and cannot seek. Pause stops its preview only. Narration is optional. Tests did not assess voice intelligibility or speaker output acoustically.

### Timer investigation

The prior 2× failure was real. Playback cleanup could call the emergency cancel handler on seek, chapter change or reset. Escape also propagated from the fullscreen window to the application cancellation binding. No trace identifies which event caused the original cancellation. Cleanup now only releases playback resources. During simulated impact the media timeline holds at 8 s. The emergency controller uses a monotonic deadline, independent of speed and playback position. The popup Cancel action and explicit SOS now remain available. Navigation, reset, timeline changes and closing the player wait for the response. Escape in the fullscreen player first exits fullscreen. A paused player stays paused after expiry until resumed. This simulation never verifies delivery or places a call.

### Image processing and reliability

The eye check converts just the two eye patches to grayscale. Minimum landmark support, 9-pixel eye width, glare and local contrast gates are unchanged. Unreliable tracking now gives corrective guidance. Low-light protection of near-black pixels uses a masked OpenCV copy. No change to the detector, surface scan frequency, driver cadence, hazard thresholds or DirectML provider. The player timestamps recorded frames by source index and source FPS, skipping intervening frames as necessary. It does not guarantee every source frame is analyzed. Warning logs use submitted frame time. The short chapter player is separate from the continuously running dashboard.

## Verification ledger

The final regression group contains **186 passing executions, zero failed, zero skipped**. This counts 153 discovered unittest cases across 15 files, 23 repeat cases under the road interpreter, nine GUI scripts including the matrix as one script, and one independent packaged self-check. This is 163 distinct tests or scripts. The initial 153-case discovery and initial matrix also passed and are excluded from the final count. One separate accelerated guided run and the performance run are outside this count.

- GUI checks covered encrypted history, deletion, deduplication, GPS fallback, motion simulation, calibration, camera preview, stopping, navigation, settings rejection, voice generation, fullscreen, alarms and demo interlocks. Dashboard checks exercised 980×600, 1366×720 and 1520×860. Code review and scripted interaction do not certify every control at every Windows scaling factor.
- The matrix sampled 27 chapters at 0.5×, 1×, 1.5× and 2× (108 combinations). It exercised play, pause, seek and near-end replay where applicable, compare, captions, restart, rate changes, fullscreen, previous, next and reset. During each impact the test attempted navigation, Dashboard, Library, reset, seek and restart, changed speed and resumed. The original deadline survived. Final observed seconds were 15.140, 15.093, 15.110 and 15.094. Initial observations were 15.110, 15.062, 15.062 and 15.078. Driver input was disabled in this matrix. These are sampled control checks, not 108 uninterrupted full-length runs. The separate SOS smoke expired after 15.063 s with 15 alarm callbacks. Explicit cancellation also passed.
- Source guided run at 2× with webcam off reached the end in 115.2 s, including simulated expiry. Packaged `VIGIL AI.exe --check` ran from TEMP with `VIGIL_CHECK_WEBCAM=1`, isolated CPython 3.12.13, temporary vault, network blocked and siren intercepted. Splash to dashboard was 19.001 s under concurrent test load. Both quick clips, CPU inference, DirectML, blank-face handling, seek, explicit cancellation and the full 1× tour passed. All ten chapters completed in 211.03 s, including 253 driver samples and a 15.110 s timer. No clean second-machine validation.
- Of 184 processed Bengaluru frames, 184 had a track. Of 229 night frames, 215 had a track. One city crack alert at 19.9 s lacks ground truth. Simulated approach warnings occurred at 5.7 and 8.4 source seconds, crossing at 5.6 and 8.4, impact at 4.5 and 7.4 before the scripted 8 s impact. Cruise had zero prompts. These are observations on one run, not real collision lead time or accuracy. Repeated still renderings are not independent observations.
- All eleven additional camera, lane, model, mode and road scripts completed after two initial failures. `evaluate_hazards.py` and `compare_modes.py` could not import onnxruntime under plain .venv. Both passed using .venv-road. This leaves **11 successful and 2 failed attempts** in the supplementary set. Use the road interpreter for these standalone scripts. Earlier shell staging hit the Windows command length limit and was retried in smaller writes. The completed build was verified separately.
- Reproduce with `.venv\Scripts\python.exe -m unittest`, `.venv-road\Scripts\python.exe -m unittest test_collision test_modes test_hazards test_road test_vehicles`, and each smoke_*.py under .venv. Stop any other monitoring before webcam tests. The portable check writes %LOCALAPPDATA%\VigilAI\selfcheck.txt.

### Recognition limits

The standalone 640×480 webcam probe tracked a face on 90/90 frames at 14.9 FPS. The 32 eye-closure signals have no observer labels. A second 90-frame comparison accepted all normal frames, rejected all 30%-brightness raw inputs as eyes unclear and accepted all auto and enhanced inputs. Artificial dimming is not IR or real nighttime validation.

| Evaluation | Precision | Recall |
|---|---:|---:|
| 100 daytime holdout images, automatic, threshold 0.25 | 77.61% | 19.33% |
| Same at 0.15 | 70.71% | 26.02% |
| 40 Bengkulu night images, automatic, 0.25 | 76.25% | 87.14% |
| Separate 40-image road sample, 86 labels | 70.73% | 33.72% |

Daytime recall remains low. Lowering the threshold increased false positives from 15 to 29 for only 18 additional true positives. No threshold change. The night set is small and selected. No speed breaker or debris model enabled. Lane tracking was active on 1046/1260 highway, 74/1283 night and 0/375 hazard frames. Fallback geometry and UNKNOWN remain common. These counts do not measure lane accuracy. The three mode policies emitted no recorded traffic or highway alerts in compare_modes. No ground truth establishes missed alerts. Synthetic static, stops, receding, adjacent and loss controls emitted zero alerts in all modes.

### Security and deployment

[PYSEC-2026-1805](https://osv.dev/vulnerability/PYSEC-2026-1805) affects Protobuf 4.25.9. MediaPipe 0.10.21 requires >=4.25.3 and <5. The isolated resolver found no 4.25.10 or later compatible 4.x candidate. The uv index command was unsupported. The first patched 5.29.6 is outside this constraint and the prior engineering trial failed FaceMesh initialization. No incompatible override shipped. No direct project use of json_format or ParseDict was found. This does not rule out transitive exposure. Use only trusted files. Keep this RC local pending dependency migration, license review and independent security testing.

No real messages, emergency calls, GPS delivery tests, additional cameras, IR illumination, vehicle trials or safety certification. The portable folder excludes both private ONNX files and personal recordings. Software licenses and model restrictions still apply.

