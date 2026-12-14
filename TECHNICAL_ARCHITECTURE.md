> **Current Windows RC** · [Verification, changes and limitations](RC_REPORT.md) · [Guided demo](DEMO_GUIDE.md). Earlier build results remain historical.

# VIGIL AI | Technical architecture

> **VIGIL AI release candidate** | [Current scenario guide and controls](DEMO_GUIDE.md). Open release / VIGIL AI RC / VIGIL AI.exe. Earlier release procedures and measurements below are historical.

## Execution

The Windows launcher starts isolated CPython with bytecode writes disabled. boot.py adds only the packaged app folder. launch_vigil.py paints a small Tk splash before loading the dashboard. Legacy source paths and the encrypted Windows vault name remain stable. The Tk thread owns widgets. A Session starts independent driver and road threads with latest-value handoff. The dashboard updates Tk images from fresh frames, so display counts can be below processing counts. A bounded deque retains 3,000 timing pairs per stream outside the benchmark. Stop signals workers and returns control to Tk. Close waits briefly for cleanup. A blocked OS camera call can outlast this window.

## Perception

- Driver uses MediaPipe FaceMesh, luminance and eye patch quality gates, normalized landmarks, bilateral eye ratio, mouth ratio and head turn. Blink state and alert timers require new evidence. Missing faces never confirm drowsiness. Nominal persistence is 1.3 s closure, 1.8 s possible yawn and 2 s possible distraction.
- A single road frame feeds bounded lighting correction, YOLOX Tiny at 416, same-class IoU matching with age penalty, optical flow stability, lane fitting, collision estimation and surface inference at 640. DirectML is preferred. CPU fallback is supported. Model failures are exposed and retried independently. Surface scans normally occur every second frame, with an extra frame between scans under HIGH and a 160 ms source-time refresh condition. The newest traffic inference runs every processed usable frame.
- Perspective path fallback, fitted lane limits, crossing margins and entering tracks gate warnings. The inverse apparent width and height regressions need stable motion and fit agreement. Missing evidence and implausible transitions yield UNKNOWN. Ground-plane projection requires entered calibration. GPS and rotation are restricted to current eligible live inputs. Headings alone cannot establish lane position.
- Warning prompts are serialized with SOS. A bounded set of pending categories expires stale alerts. Local speech is optional and generated from fixed strings. Voice and tone data stay in memory. Critical alerts take priority over routine alerts but cannot instantly interrupt a synchronous Windows sound.
- A bounded road-only ring can encode a short incident sequence on one background worker. Windows current-user DPAPI protects the clip and separate contact and event vault before writes. Concurrent snapshots are suppressed. No camera stream is uploaded.

## Phone boundary

Bridge creation is manual. The address is loopback with trusted USB forwarding. Browser updates require matching Host, Origin and key. Signed companion requests and responses use distinct HMAC domains, fresh nonce and time checks. Out-of-order browser locations are rejected. USB forwarding is not TLS. Local processes, an authorized debugging host or a compromised phone remain risks. Lost continuity disarms live response. Capability checks, single-use jobs, duplicate cooldowns and expiration reduce repeated requests. Emergency messaging is unavailable during replay, GPS simulation and the demo.

## Deployment and maintenance

Only locally verified model digests are accepted. Portable road models are deliberately kept in `%LOCALAPPDATA%\VigilAI\Models` outside the application. Each user needs an authorized copy. For this source installation, `.venv\Scripts\python.exe build_portable.py --provision-private` verifies the existing weights and provisions missing copies without overwriting other weights. `.venv\Scripts\python.exe build_portable.py` requires a fresh release target. The build uses the project Python runtime, wheel file records, an explicit media allowlist and the installed Framework compiler. Shipping or commercial use requires separate rights review. The self-check writes aggregate diagnostics to `%LOCALAPPDATA%\VigilAI\selfcheck.txt`.
