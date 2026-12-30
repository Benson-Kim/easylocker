# Devices and custody

## Keys the server needs

| Variable | What it does | Rotation |
|---|---|---|
| `DEVICE_VERIFIER_KEYS` | Encrypts the secret each device checks codes with | Add `2:<new key>` in front and keep `1:` for as long as rows written with it exist |
| `PLATFORM_SIGNING_KEY` | Signs what the platform sends to devices. Devices store the public half when they pair | None. A new key means pairing every device again |

Both use the format in [kernel.md](kernel.md#request-hash-key), with a different key for each.

## A phone is lost

1. Revoke it: `POST /devices/{id}/revoke` with `REPORTED_LOST`. Without `after_sequence` the point is the last number held.
   Its codes end within seconds, and the people who hold them get new ones by message.
2. If you know the phone was gone before it sent its last events, give the last number you trust. Events that already moved a parcel stay applied, so look at them yourself.
3. Later events come in as exceptions of kind `revoked_device`. Accept or reject each one.

## A phone lost its key

The rider pairs again and the new record waits. Someone else approves it, after checking with the rider in person or by a call to their known number. The old record is retired in the same step. An exception `missing_events` lists what the phone never sent.

## What the logs and jobs say

| Sign | Meaning | Do |
|---|---|---|
| `custody.log_stopped` | Our own fault stopped one device's log | Fix the cause. The job tries again every minute |
| `custody.apply_failed` | The same, for an event that was waiting | The same |
| Exception `sequence_gap` | A number is missing for longer than `custody.gap_alert_hours` | Ask for the phone to sync. If the event is gone, `POST /devices/{id}/close-gap`. It cannot be undone |
| Exception `unconfirmed` | Only the giver reported a hand-off | Ask the other side what it received |
| `flagged_at` on a device | A bad signature, a broken chain or a number used twice | Suspend it and look at its exceptions |
| `/device-events` answers 503 | The database is busy or two changes met | Devices keep their logs and send again |

Never put the keys in `packages/rules/vectors/signed_event` on a device. They are public, and pairing refuses them.
