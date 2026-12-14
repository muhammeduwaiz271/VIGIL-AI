> **Current Windows RC** · [Verification, changes and limitations](RC_REPORT.md) · [Guided demo](DEMO_GUIDE.md). Earlier build results remain historical.

## Demo edition verification

Recovery tag pre-showcase at 30ae6c7. The original release directory remains unchanged. The new folder is release / VIGIL AI Demo. Build size 817 MiB. Review DEMO_GUIDE.md for credits, operating instructions and limitations.

### Final verification ledger

- Main unittest discovery ran 152 unique cases, including 31 new scenario, reset, file-validation and persistence tests. All passed.
- The road interpreter repeated 23 of these successfully. Eight GUI programs passed including camera preview, welcome, gallery, repeated switching, pause, seek, restart, comparison, fullscreen, cancellation and reset. The ordinary simulated countdown ran 15.016 s with 16 intercepted alarms.
- One packaged self-check launched VIGIL AI.exe from an independent working directory under isolated Python 3.12.13. It passed with DirectML and CPU, FaceMesh blank input, playback, guided controls and cancellation. Dashboard readiness after splash took 15.449 s. No clean second-machine test.
- Final ledger totals 184 executions across 161 distinct cases or programs, 184 passed, zero failures and zero skips. Excludes development reruns and rehearsals. The initial outside-path fixture incorrectly included a closing car. The negative-control test failed, the car was made steady and the test passed unchanged. A library resize syntax error was fixed before the full suite.
- Three separate guided rehearsals from new source dashboards reached summary. Two normal-speed runs completed the SMS and dialer simulation in 207.8 s each. One used the webcam and the other disabled it. A faster run reached summary in 105.8 s but recorded cancellation instead of expiry, failing the scripted completion assertion. The cause of cancellation was not established. The final normal-speed rerun passed. Sirens and communication were isolated. Rehearsals spanned development revisions. The complete 208-second sequence was not rerun inside the packaged executable.

### What the player measured

In the last full rehearsal, 139 of 212 processed day frames and 253 of 266 night frames contained at least one traffic track. Surface candidates appeared in 117 of 117 repeated photo renderings from just three pictures. No ground truth for those clips was used. None of these figures measure precision or recall. No day or highway cruise warning requests. Synthetic closing warnings first occurred around 5.5 s and crossing around 5.8 s into each scene. The generated impact approach produced warnings around 4.5 and 7.5 s. These are source times, not validated lead times. The first run issued ten inappropriate risk prompts on the fixed night viewpoint. Its interactive chapter now runs real tracking with ego-path alerts disabled. The original dashboard preview is a separate engineering mode and may still produce invalid estimates on non-driving views.

### Audit boundaries

Playback uses one worker, drops superseded results by generation and resets tracker, lighting and alarm state on discontinuities. Comparison, speed and captions are interactive. Preference storage uses the existing per-user protected vault. Playback positions, live communications, private file paths, muting and video recording are not restored automatically. The demonstration uses a fictional location/contact, calculated motion trigger and the existing simulated timer. It does not send requests. Unsupported speed breakers and debris remain disabled. No second computer, cellular service, new IR hardware, acoustic verification, leakage endurance test, or exhaustive physical verification of every control was performed. Short voice cues depend on installed Windows synthesis. A single application test cannot prove the absence of clipping on all DPI configurations.
