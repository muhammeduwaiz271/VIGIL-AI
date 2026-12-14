> **Current Windows RC** · [Verification, changes and limitations](RC_REPORT.md) · [Guided demo](DEMO_GUIDE.md). Earlier build results remain historical.

# VIGIL AI | Phase 6 emergency response

> Historical engineering notes. See [the current user guide](USER_GUIDE.md) for present controls and [the current test report](TEST_REPORT.md) for new measurements.

Experimental stationary demonstration. Do not rely on this prototype for
accident recognition, rescue or message delivery. Use a phone directly for
an actual emergency. No background service, operator or cloud is monitoring it.

## Safe demonstration

1. Open Launch.bat. Leave phone communication disarmed (SIM).
2. Click SOS setup, then Test countdown. This path never queues a message or
   call. There is a distinct alarm even if routine driving sounds are muted.
3. Cancel with Esc, Cancel or the countdown window close control. Closing the
   main app during a countdown returns attention to the popup. Test a second
   time and allow 15 seconds to expire to see the simulation result.
4. Click the red SOS button or press F8 while the application has focus.
   SOS now bypasses the timer. In SIM this only records a demonstration.
   The shortcut opens the controls to prevent accidental sends. It can be
   changed to F6 through F12. It is not a global Windows shortcut.
5. Review Event history. Delete all events removes stored history but leaves
   the configuration. Clear the contacts field and Save to remove contacts.

## Live hardware setup (not validated on a physical Android phone)

Only on a trusted, stationary setup. Never test with emergency services.
Obtain consent before entering numbers or sharing location. No Android tools
or system permissions have been installed by this project.

- Android requires Termux and the matching Termux:API add-on from a compatible
  source, plus the python and termux-api packages inside Termux. Use
  [Termux:API](https://github.com/termux/termux-api) and
  [its command package](https://github.com/termux/termux-api-package).
  Phone OS restrictions, app signing, battery management, permissions and
  sensor availability vary. Grant only required location, motion and SMS
  permissions. Android might prevent sending entirely. Select the correct
  default SIM. Keep Termux active. No permission bypass is provided.
- Transfer android_sos.py to the phone. Windows needs Android platform tools
  and a trusted authorized USB debugging connection. USB debugging gives
  broad device access. Keep wireless debugging off. Sync both clocks.
- In dashboard Settings select Toggle USB phone. On the trusted PC run
  `adb reverse tcp:8765 tcp:8765`. In Termux run `termux-sensor -l` to check
  sensor names. Run `python android_sos.py` and enter the USB key privately.
  This mode streams telemetry only. Choose actual hardware accelerometer
  (including gravity) and gyroscope, e.g. with --accel and --gyro substring
  overrides. Neither a browser-only GPS connection nor a camera supplies
  the SOS motion stream. Avoid using both location clients at once.
- Verify the dashboard reports the phone and active IMU. SIM is the default
  every launch. With automatic countdown enabled but phone requests disarmed,
  motion triggers are simulations. The simulation button always stays simulated.
- To enable real communications after hardware validation, run the phone
  companion with --enable-sms and/or --enable-dialer. In SOS setup enter up
  to three trusted mobile numbers separated by commas, preferably international
  numbers with + and country code. Use Save. Live mode also requires explicitly
  arming the current USB session, with dashboard Demo and simulated GPS off.
  Automatic countdown is a separate checkbox. Save changes before SOS now.
  During a live automatic countdown, expiry or SOS now requests real SMS.
  No automatic calling is performed. A request handed to the phone cannot
  be recalled. Stop stops cameras only. Disarm SOS separately.
- Dial first contact or optionally select the India 112 dialer setting and
  save. The [Indian Ministry of Home Affairs](https://www.mha.gov.in/scheme/dial-112-emergency-response-support-system-erss)
  describes 112. It is dialer-only in this app and is rejected as an SMS
  contact. [Android ACTION_DIAL](https://developer.android.com/guide/components/intents-common#Phone)
  opens the dialer for the phone user to confirm. It can be blocked by Android.
- To end a session, disarm in setup, stop the phone script with Ctrl+C,
  run `termux-sensor -c` if needed, close the USB receiver and run
  `adb reverse --remove tcp:8765`. Revoke debugging authorization.

## Limits and privacy

SMS can operate through a cellular plan without internet. Charges or multiple
segments are possible. SMS and Maps links disclose location to the recipient
and may be retained by the phone/carrier. Opening the link may require data.
The app includes UTC incident/request time and the last reliable phone fix
with its own timestamp, accuracy and a Maps link. A missing or older than
120-second fix is marked unavailable. New fixes need accuracy within 20 m
and freshness within five seconds. GPS simulation never enters the SMS.
Termux may report default zero values for unavailable speed or bearing.
GPS drop alone cannot trigger the crash logic.

The bridge binds only to 127.0.0.1. Signed requests and responses use a
per-session key, timestamp and nonce. Signatures authenticate data but
do not encrypt the loopback HTTP payload. Do not forward over a LAN or
use on shared or untrusted systems. Only a trusted phone should know the
key. The PC holds recent location in RAM. Contacts, preferences and up to
200 UTC event entries are protected by Windows current-user DPAPI in
%LOCALAPPDATA%/NightGuardAI/sos.dat. Logs omit numbers, coordinates and
sensor traces. This does not protect against programs running under the
same account, screenshots, phone-side copies or backups. Deletion replaces
the local store and does not guarantee forensic erasure.

Phone SMS on indicates an enabled command, not SIM service or permission
confirmation. A phone acknowledgement only confirms command invocation,
never delivery. The app cannot verify call connection or cellular coverage.
Failed commands and missing confirmations are distinguished. A request
expires after four seconds if uncollected. No automatic resend on reconnect.
A phone request can block another until acknowledgement or the 20-second
timeout. Duplicate SMS requests within 10 seconds are suppressed.

## Detection and validation

The phone samples at a requested 40 ms interval, streams batches over USB,
and polls GPS. The detector uses distinct accelerometer and gyro vectors
over 550 ms. It looks for multiple impacts plus rapid speed loss corroborated
by spin or a near stop, or repeated severe impacts plus violent rotation.
It never classifies a single reading as proof. Heuristic thresholds in sos.py
are uncalibrated. Phone drops, braking over rough surfaces, loose mounts,
timestamp jitter and bad location estimates can cause false alarms. Slow
sensor polling, sensor clipping, USB/power loss or a stalled PC can miss
incidents. The phone does not independently run the countdown. Sensors
must be available before impact. Cancellation suppresses retriggers for
30 seconds and dispatch for 45 seconds. Manual controls remain available.

Reproduce locally with the following commands. No real transport is attached
to the tests. The simulated command runner never invokes an Android command.

    .\.venv\Scripts\python.exe -m unittest
    .\.venv\Scripts\python.exe smoke_sos.py
    .\.venv\Scripts\python.exe smoke_desktop.py
    .\.venv\Scripts\python.exe smoke_night.py
    .\.venv-road\Scripts\python.exe -m unittest test_collision test_modes test_hazards test_road test_vehicles

71 tests passed including 20 SOS tests. The separate road suite passed 23.
Existing desktop and night smoke checks passed on DirectML. Positive
scripted impact/deceleration and severe rotation cases triggered. Scripted
braking, pothole, speed breaker, single/repeated identical spikes and invalid
samples did not. Signed loopback rejection, location expiry, disconnection,
permission failure, mocked modem errors, duplicate suppression, cancellation,
DPAPI round trip, deletion and unknown delivery were tested. One visible
timer rerun ended early and a further run reported cancellation. A visible
run finished at 15.09 s. Two isolated Tk runs finished at 15.06 and 15.05 s
with 15 mocked alarm callbacks each. These do not validate crash accuracy,
real speakers, Android runtime, permissions, carrier delivery or dialing.
No real SMS, calls or emergency-service contacts occurred. No packaging.
