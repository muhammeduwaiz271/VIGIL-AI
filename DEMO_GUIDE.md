# VIGIL AI | Judge presentation

## Start in one click

Open **release → VIGIL AI RC → VIGIL AI.exe**. Keep this folder together. Click **Start Guided Demo** on the welcome screen or sidebar. Use an account with the two authorized models provisioned. No editor, internet service, phone or real emergency contact is required. Use only while stationary. Get consent before starting the driver chapter. To avoid the webcam, choose Camera settings, set Driver to Off, apply, then start the tour.

The current tour supersedes earlier demonstration instructions. On the first chapter explain that real perception, simulated track geometry and simulated emergency response are distinct. The labels above the image identify the input. Captions explain the stage. Move Narration volume above zero to request short English chapter cues from the local Windows voice. Generation takes time. If unavailable, use captions. Warnings are independent with a critical minimum. Use Settings → Test Alarm before presenting. Avoid excessive speaker volume.

## Run of show

| Approximate elapsed | What to show |
|---|---|
| 0–20 s | Welcome and limitations |
| 20–40 s | Live face monitoring or explicit unavailable state |
| 40–60 s | Bengaluru city footage with real model boxes and IDs |
| 60–80 s | Generated highway cruise negative control |
| 80–100 s | Generated closing track and experimental warning lead |
| 100–120 s | Generated pedestrian crossing, algorithmic risk gate |
| 120–140 s | Real surface inference on three labeled-source photographs |
| 140–160 s | Licensed night clip and actual low-light processing |
| 160–190 s | Simulated impact and 15-second cancellation |
| 190–210 s | Warning and response summary |

Use the chapter selector, Previous, Next, Pause, Restart, speed and timeline. Compare switches between processed and paired original/processed images where applicable. Live camera input cannot rewind. Its preview pauses while capture continues. Playback speed applies to chapter time. A running SOS timer always uses real seconds. Use Cancel in the alarm window to end the countdown. Esc in the fullscreen player exits fullscreen first. Pause and speed changes affect the chapter clock only. Navigation, Dashboard, seek and restart are held until cancellation or expiry. Replay starts a finished chapter again. Reset demo clears run summaries and restarts the guided sequence. It keeps encrypted event history. Return to Dashboard → Event History to review. Delete only with consent.

## Choose a scenario

Open Demo Mode → Scenario library. Select a category, then Start Demo. The dashboard day and night buttons remain shortcuts for long playback. The interactive tour uses short excerpts. Synthetic exercises render generated geometry, not recorded detections. The warning logic uses the evolving supplied tracks. They cannot measure model recognition. Still-image examples have no temporal warning ground truth.

- **Driver safety** includes Driver check.
- **Collision prevention** includes Closing fast, Sudden braking, Stationary obstacle, Cut-in, Near miss, Motorcycle merge and Unexpected crossing.
- **Road hazards** includes In-path pothole, Broken pavement, Road cracks, Roadside damage and Night road damage.
- **Nighttime intelligence** includes Dark highway, Poorly lit vehicle, Low-light crossing, Headlight glare and Before and after.
- **Emergency response** includes Suspected crash.
- **Complete system** includes See beyond. React sooner., City traffic, Highway cruise, Traffic signal, Adjacent lane, Congestion and Incident review.

The reconstructed impact feeds simulated 44–46 m/s² and 4–6 rad/s motion samples to the crash heuristic. The fictional GPS location and Alex contact are display examples. Only motion drives this severe-impact test. The SMS and dialer summary is educational. No transport, delivery, real call or rescue is implied. No graphic footage. The player disarms phone actions. Keep USB sharing off and leave real phone contacts unconfigured for the presentation.

## Media and model rights

- [Bengaluru drive by L. Shyamal](https://commons.wikimedia.org/wiki/File:Bangalore_20220814_154815.webm), CC0. See [current media register](RC_REPORT.md). Kranj is available separately in Complete system.

- [Driving through Kranj](https://commons.wikimedia.org/wiki/File:On_the_Road-_Driving_through_Kranj.webm) by Renato Lozinšek and [Cars driving at night](https://commons.wikimedia.org/wiki/File:Cars_driving_at_night.webm) by [Editor](https://www.youtube.com/user/Editor), [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Commons 720p WebM chapters and 480p shortcuts, silent excerpts, resizing, enhancement and overlays. The night camera is roadside. No driving-path alerts are valid there. No Indian location is claimed for either clip.
- [Bengkulu images by Bumbii12](https://github.com/Bumbii12/Bengkulu-Nighttime-Pothole-Dataset/tree/800cc335276bfe4ba6dc939d96ab01dad32ace24), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). First three sorted images, resized and annotated at runtime. All remaining illustrative scenes are drawn locally by scenes.py. No endorsement implied.
- The folder excludes both ONNX weights. Use separately authorized vehicles.onnx and hazard.onnx under %LOCALAPPDATA%\VigilAI\Models. From the source installation with the original local models run `.venv\Scripts\python.exe build_portable.py --provision-private`. See THIRD_PARTY_LICENSES.md for AGPL and redistribution limits. Do not distribute private weights or evaluation datasets.

## If something goes wrong

First startup may take several seconds. Check camera permissions, close conflicting camera apps, then use Settings → Camera & sound. Use even diffuse light. If tracking is uncertain, report it. If a clip is missing or unreadable, restore the original application folder or select another chapter. A failed model must be restored from a trusted source. Never present UNKNOWN as a clear road. Low pothole recall, real collision accuracy, phone delivery and additional hardware remain unverified. Speed breakers and debris remain disabled.
