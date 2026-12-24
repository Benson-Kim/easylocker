# Access grants: design

A grant lets one party prove one movement of one parcel with a one-time code.

## Aggregate

`AccessGrant` owns its status, attempt count, the devices it was sent to and the handover that used it. `IssuedGrant` is the one place the plain code exists; it refuses to be serialised. The verifier, its check and the time window come from `packages/rules/python`.

| Command | From | To |
|---|---|---|
| `issue` | none | `ISSUED` |
| `push(device)` | `ISSUED`, `PUSHED`, `ARMED` | `PUSHED`, or stays `ARMED` |
| `acknowledge(device)` | `PUSHED`, `ARMED` | `ARMED`. Too late: no effect |
| `redeem` (code typed online) | live | `CONSUMED`, `LOCKED`, `EXPIRED`, or the attempt is counted |
| `record_device_rejection` | live | Counted once per device and sequence, `LOCKED` at the limit |
| `record_device_use` (offline release) | any, if sent to that device | `CONSUMED`. Repeated by the same handover: no effect |
| `revoke` | live | `REVOKED`, or `EXPIRED` when overdue, with a revocation for each device |
| `regenerate` | live, `LOCKED`, `EXPIRED`, once, up to `max_codes` | Old grant retired, new one `ISSUED` |
| `expire` | live and overdue | `EXPIRED` |

`redeem` returns every result and never raises for a wrong code, so the handler can commit the count. `decide_attempt` is a pure limit on wrong codes per parcel, location and source, asked before `redeem`.

## Invariants

| # | Held here by | Still needed |
|---|---|---|
| I14 | `is_armed_on(device, now)` | Guard in locker dispatch |
| I20 | `CONSUMED` accepts only its own `handover_id` | Conditional update or row lock |
| I21 | Expiry checked against the cap at issue; offline use judged by the shared rule | Signed batch |
| I22 | Code never on the aggregate; secrets hidden in `repr` and errors | Encrypted column cleared on every final state; log redaction |
| I23 | Count is part of the aggregate; `generation` bounds new codes | Columns; device counters; failure counts for `decide_attempt` |

## Choices where the documents differ or are silent

- **Locking** is possible from every live state, not only `ARMED`: a code can also be typed online before any device has it.
- **Offline use after a lock, revocation or expiry** is accepted if it happened inside the grant's window, synced inside the cap, and the grant had been sent to that device. For a lock it must also have happened before the lock, with no skew allowance: a doubtful case goes to support. A revoked, replaced or locked grant raises `KnownRiskUse`, which names the replacement that still opens.
- **Online use and its custody event** share one `handover_id`. After `redeem` the grant expects that one event, and `as_custody_grant` shows it as unspent to that handover only. Judge the event, then call `record_device_use`. Any later event is reuse.
- **A device that was never sent the grant** gets no grant from `as_custody_grant`, so the shared rule answers `BAD_GRANT`.
- **`ARMED` is kept per device.** The status alone cannot say that one particular locker is ready.
- **Online grants are never pushed**, because their cap may be longer.
- **Another rider's attempt** on a bound grant is refused before the code is checked, and is not counted.
- **The server key's id** is stored with the grant. The wrong key is an error, not a wrong code.
- **Purpose `transfer`** is missing from `model.md` and included here.
- A leg is required except for `handover` and `service`; a phone suffix is required for `handover`.

## Storage and commands

| Command | What it does | Transaction |
|---|---|---|
| `Issuing.follow(parcel)` | Reads the parcel and issues, replaces or revokes until its codes match its state. Safe late, twice and out of order | Consumer of `parcel.changed` and `access_grants.needed` |
| `Issuing.issue` | Transfer and service codes, asked for one at a time | Caller's |
| `Sending` | Resend or replace, for a person | Request |
| `Redeeming.redeem` | A code typed online. **The caller commits whatever the answer**, because a wrong code was counted | Caller's |
| `DeviceBatches` | Makes, repeats and acknowledges signed batches | Caller's |
| `GrantsForCustody` | The custody applier's port, and wrong codes from devices | Caller's |
| `expire_overdue` | Worker job, one transaction per grant | Its own |

Locks are taken in one order: device, parcel, grants by generation and id. Two uses of one code meet at the grant's row lock, so the second sees `CONSUMED`. `save` also compares the version. A partial unique index is the last guard for "one live grant".

## Keys and secrets

`GRANT_CODE_KEYS` is one ring with versions. HKDF makes two unrelated keys from each version: one for the server's verifiers, one for encryption (AES-256-GCM, bound to the grant's id). `server_key_id` stores the version. A device's verifier is made with that device's own key when a batch is built.

The code exists in clear in three places in memory: when it is made, when a batch needs a device verifier, and when it is sent. The outbox row holds only the grant's id. The consumer opens the ciphertext when it sends, so a message that waited until the code was used or replaced sends nothing, and the kernel's rule that no secret enters the outbox needs no exception. Each opening to send is audited.

The ciphertext stays while the grant is live, not only until the first delivery. A resend must carry the same code (C12), and a device armed later needs a verifier made from it.

## Who receives what

`CodeHolder.require_fit` and a database check say it twice: collect and return to the seller, hand-over to the recipient, deposit to the bound rider. No route and no answer contains a code. The seller's route reaches the collect code only.

## Limits

| Setting | Default | Stops |
|---|---|---|
| `grants.max_tries` | 5 | Guesses on one grant, over the server and all devices |
| `grants.max_codes` | 5 | New codes for one hand-off |
| `grants.parcel_wrong_tries`, `location_wrong_tries`, `source_wrong_tries` | 15, 60, 20 in `grants.wrong_tries_window_minutes` (60) | Guessing across grants |
| `grants.offline_cap_hours`, `grants.online_cap_hours` | 72 | How long a code works |

An offline device counts alone until it syncs, so the most guesses for one hand-off is about tries × (devices + 1) × codes: 5 × 3 × 5 = 75 in a million with two devices. Simultaneous guesses on different grants may each pass a window limit once.

## Left for later

- Custody events, locker dispatch (I14) and the desk and locker channels call these commands when they exist. No route redeems a code yet.
- Looking up the holder's address for a message belongs to the notifier: it is given a holder, not a phone number.
- Service grants have no form in the signed batch, whose records name two holders. They work online only.
- After the last code, or when support has to correct a parcel by hand, nothing issues another.
- `grant_batch.device_id` has no foreign key until the device registry's table is in the same history.
- `domain/batch.py` writes the canonical bytes itself. Use the shared encoder once it is merged.
