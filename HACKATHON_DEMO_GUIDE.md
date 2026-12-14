> **Current Windows RC** · [Verification, changes and limitations](RC_REPORT.md) · [Guided demo](DEMO_GUIDE.md). Earlier build results remain historical.

# VIGIL AI | Five-minute stationary demo

> **VIGIL AI release candidate** | [Current scenario guide and controls](DEMO_GUIDE.md). Open release / VIGIL AI RC / VIGIL AI.exe. Earlier release procedures and measurements below are historical.

**Before presenting** use a disposable Windows profile with the authorized models available, a consenting participant and no connected phone. Close other camera apps. Leave real SOS off, clip capture off and contacts empty. Confirm SIM. Check speaker volume privately. Keep all previously stored personal data out of view.

1. **0:00** Open VIGIL AI. Point out which cameras are available. Start Demo Mode → Day / Kranj. The road image is recorded, driver camera is live if available and GPS is simulated. Demonstrate blinking or looking aside while seated. If the face is obscured, discuss uncertainty.
2. **0:45** Explain real model boxes, track IDs and confidence. Green path indicates a lane fit. Fallback uses adjustable geometry. UNKNOWN means evidence is insufficient. Open Demo Mode again while playing. Choose simulated Highway or Stationary. Wait at least 3 or 8 seconds for selection. Demonstrate manual override in Driving Intelligence.
3. **1:30** In Demo Mode choose Synthetic approach. Its separate diagram feeds generated expanding boxes through the risk estimator. Observe the calculated states. Close it. Surface stills runs actual CPU inference on three attributed nighttime photos. The candidate count can be zero. Never describe this curated example as a recall test.
4. **2:30** Stop, allow workers to exit, then Demo Mode → Night / Highway. Open Night Vision and enable road comparison. Explain software enhancement. The night clip uses a fixed external viewpoint and cannot validate an ego-vehicle trajectory. Disable comparison afterward.
5. **3:30** Reopen Demo Mode and press Impact. Three simulated motion samples enter the heuristic. Show the SIMULATION countdown and cancel with Esc. An optional second simulation can run to expiry. No SMS or calls. Never open the real phone bridge or change permissions on stage.
6. **4:30** Review Event History on the disposable profile. Explain known low pothole recall, hardware gaps and the difference between processing and ground truth. Stop and exit.

If camera 0 is unavailable, select Driver Off before starting. If model files are unavailable, disclose the limited mode. Never stage a successful detection or phone confirmation.

## Credits

Day footage by Renato Lozinšek, [Driving through Kranj](https://commons.wikimedia.org/wiki/File:On_the_Road-_Driving_through_Kranj.webm). Night footage by [YouTube Editor](https://www.youtube.com/user/Editor), [Cars driving at night](https://commons.wikimedia.org/wiki/File:Cars_driving_at_night.webm). Both are [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), Commons 480p transcodes, silent playback, with resizing, overlays and possible luminance processing. Still images by [Bumbii12](https://github.com/Bumbii12/Bengkulu-Nighttime-Pothole-Dataset/tree/800cc335276bfe4ba6dc939d96ab01dad32ace24) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), first three sorted images with software enhancement and overlays. No endorsement implied.
