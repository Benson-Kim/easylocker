# Devices: design

One record is one signing key. A phone that loses its key gets a new record, and no key ever lands on an old one.

## Commands

| Command | Who | Refused when |
|---|---|---|
| `pair` | A rider or point worker for themselves or their location; operations for any location | The request is not signed with the key it registers, the key is published or belongs to someone else, or the key was retired |
| `approve` | Whoever may manage devices, but never the person who paired it or uses it | The device is not waiting |
| `suspend`, `reactivate`, `revoke` | The same people; `reactivate` also needs someone else | The device is in another state |

`revoke` writes `device.revoked`, and custody then ends every code the device was sent.

The first device a person or location ever had works at once. Every further one, and every replacement, waits for a second person.

`DeviceLogs` is what custody uses to lock a device and move its log position. `KnownDevices` answers custody and is never used to answer a person.

## Key loss

The new record names the old one, its key id and the last number the phone remembers. The old device goes on working until someone approves the new one. That one transaction revokes the old record as `KEY_LOST`, activates the new one and writes `device.key_lost`. Custody then revokes the grants the old device held and lists the numbers that never arrived.

## How a device proves who it is

It signs `easylocker/device-request/v1`, a new line, the purpose (`pair`, `sync` or `grants`), a new line and the body as sent. The signature goes in `Device-Signature`. There is no session and no token. A revoked device is still recognised, because what it signed earlier must reach the server.

`claimed_protection` is the device's own word. `verified_protection` stays empty until attestation is checked.

## Concurrency

Pairing takes an advisory lock on the owner before it looks for the key, so two copies of one request make one device, and two new phones cannot both be the first. Every other command, and the sync, locks the device row.

## Left for later

- Attestation of the key, and rate limits on device requests.
- `release_ring` is stored and nothing reads it.
