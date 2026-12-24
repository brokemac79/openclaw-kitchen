# VeSync · dual-drawer air fryers

The optional [OpenClaw skill](../../skills/vesync-fryer) is installed separately.
Kitchen's timer runs in the browser. It never sends commands to an appliance.

## What you need

- A compatible Cosori dual-drawer fryer already paired in the VeSync app.
  The reference setup uses pyvesync 3.6.0 and its VeSyncDualAirFryer interface.
  A VeSync account alone does not guarantee support for your model.
- A separate OpenClaw skill or adapter with access to that account. Install
  [pyvesync](https://pypi.org/project/pyvesync/3.6.0/) in the adapter's own
  Python environment, not Kitchen's. The adapter authenticates with VeSync's
  cloud service; this is not local-only control.
- Store credentials in a local secret store accessible only to the adapter.
  Do not put them in chat, logs, Kitchen settings or source control.

## How the adapter should behave

1. Start with a read-only status request. Identify the intended fryer and
   refresh both drawers. Stop if the device is ambiguous or offline.
2. Only stage a programme on explicit request. Both drawers must be online,
   off and idle (standby or cookEnd). Never replace a ready or running programme.
3. For Sync Finish, set each drawer's temperature in Celsius and duration
   in seconds. Use ready_start=True so the programme waits for physical Start.
4. Refresh both drawers. Verify ready status, temperature, units, duration and
   sync before reporting success. On a mismatch, stop and inspect rather than retry.
5. The person at the fryer checks the contents and display and presses **Start**
   for each stage, including preheat. A set temperature is not a measured
   food temperature or evidence that food is cooked.

Neither planning a meal nor logging a cook should trigger the fryer.

## Install (on the OpenClaw host)

From the repository root, for a default workspace:

    mkdir -p ~/.config/kitchen ~/.openclaw/workspace/skills
    python3 -m venv ~/.config/kitchen/vesync
    ~/.config/kitchen/vesync/bin/pip install pyvesync==3.6.0
    cp -Rn skills/vesync-fryer ~/.openclaw/workspace/skills/

Create ~/.config/kitchen/vesync.json locally with permissions 0600 **before**
entering credentials. This file is plaintext. Use a private editor, never chat.
Fields: email, password, country (e.g. GB), timezone (e.g. Europe/London).
Only use with a trusted single-user agent. Open a new session and ask for
status first. Exactly one compatible dual fryer must be present. The adapter
supports manual Air Fry only, 80–200°C for 1–60 minutes.
