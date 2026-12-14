> **Current Windows RC** · [Verification, changes and limitations](RC_REPORT.md) · [Guided demo](DEMO_GUIDE.md). Earlier build results remain historical.

# VIGIL AI

> **VIGIL AI release candidate** | [Current scenario guide and controls](DEMO_GUIDE.md). Open release / VIGIL AI RC / VIGIL AI.exe. Earlier release procedures and measurements below are historical.

**See beyond. React sooner.**

Perceive. Predict. Protect.

An offline Windows 11 stationary hackathon demonstrator for driver and road monitoring. Never use this prototype to make driving or emergency decisions. It can miss hazards and give false warnings.

## Start

On this machine open **release → VIGIL AI → VIGIL AI.exe**. Keep the complete folder together. For source development double-click **Launch.bat** in the original project folder. The existing folder and protected record location retain their original names for compatibility.

For an offline walkthrough choose **Demo Mode → Day / Kranj**. The road view is recorded, camera 0 is live if enabled, GPS is simulated and phone requests are disarmed. Stop before switching footage. Select **Emergency SOS → Test countdown** only with SIM visible.

## Guides

- [User guide](USER_GUIDE.md) and [hackathon sequence](HACKATHON_DEMO_GUIDE.md)
- [Test results](TEST_REPORT.md) and [performance](PERFORMANCE_REPORT.md)
- [Known limitations](KNOWN_LIMITATIONS.md) and [physical requirements](HARDWARE_REQUIREMENTS.md)
- [Architecture](TECHNICAL_ARCHITECTURE.md) and [change log](CHANGELOG.md)
- [Third-party rights](THIRD_PARTY_LICENSES.md) and [asset inventory](ASSET_LICENSES.md)

## Development

The checked-in sources exclude environments, recordings, models, datasets, secrets and builds. The existing Windows source installation uses CPython 3.12 x64, .venv with requirements.txt, .dashboard with requirements-desktop.txt and a separate .venv-road with requirements-road.txt. Keep the three pins separate. Original Driver.bat, Vehicles.bat, Collision.bat and Hazards.bat remain developer entry points. The Git backup alone cannot restore offline assets. A fresh build needs the exact two authorized WebM files and three credited Bengkulu images listed in build_portable.py, the project runtime, .NET Framework compiler and existing environments.

Review the rights file before use. The local portable build uses separate, verified, per-user road weights and carries private-use dependencies. No public distribution clearance is asserted.
