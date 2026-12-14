> **Current Windows RC** · [Verification, changes and limitations](RC_REPORT.md) · [Guided demo](DEMO_GUIDE.md). Earlier build results remain historical.

# VIGIL AI | Known limitations

> **VIGIL AI release candidate** | [Current scenario guide and controls](DEMO_GUIDE.md). Open release / VIGIL AI RC / VIGIL AI.exe. Earlier release procedures and measurements below are historical.

**Stationary proof of concept only.** No functional safety certification, automotive testing, guaranteed response, emergency service integration approval or permission to rely on these alerts.

| Area | Boundary |
|---|---|
| Driver | No labeled driver accuracy study. Low cadence, reflections, head pose and obscured eyes can defeat face tracking. Brief blinks may fall between frames. |
| Traffic | A small general detector can miss or confuse vehicles and people. Greedy track matching can swap IDs. Stale track state is not evidence of a visible vehicle. |
| Risk | Many frames yield UNKNOWN. A missing warning cannot establish a clear road. Expansion assumes stable perspective and approximately steady closing. Turning, crop, pitch, occlusion, braking and lateral movement break assumptions. No real crash truth. |
| Lanes | Bright structures can mimic markings. Curves, intersections and unmarked roads often use the adjustable fallback. |
| Road surface | Low pothole recall on the mixed holdout. Crack classes have no independent score here. Speed breakers, general debris and unsupported damage types disabled. |
| Night | Enhancement can amplify noise and glare. RGB cannot provide infrared. Declaring IR does not verify a sensor. |
| Sensors | Manual policy never proves motion. GPS timing, map alignment and Android sensor availability require physical checks. No bundled offline road map. |
| Emergency | Impact detection is heuristic. The countdown requires a running responsive desktop and eligible phone. A local request does not prove delivery. Owner-reported SMS states are not carrier receipts. |
| Audio | Mute and hardware routing affect audibility. Speech may fall back to tones. Active sound can delay subsequent warnings. |
| Evidence | Event recording is local. Optional low-rate road preview clips are short pre-event samples, not continuous video. No driver recording. Storage failure, abrupt exit or OS permissions can prevent persistence. |
| Security | A known Protobuf advisory remains pinned for FaceMesh compatibility. Media parsers and model loaders require trusted files. DPAPI does not isolate other software running as the user. No penetration test, binary signing or public distribution clearance. |

Physical validation of a second camera, IR, actual Android, cellular, GNSS, mount, speaker, battery and long-term thermal behavior is deferred. Repeat endurance testing after changes and on the intended two-camera hardware.
