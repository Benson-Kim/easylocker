# Access grants: design

A grant lets one party prove one movement of one parcel with a one-time code.

## Aggregate

`AccessGrant` owns its status, attempt count, the devices it was sent to and the handover that used it. `IssuedGrant` is the one place the plain code exists; it refuses to be serialised. The verifier, its check and the time window come from `packages/rules/python`.

| Command | From | To |
|---|---|---|
| `issue` | none | `ISSUED` |
| `push(device)` | `ISSUED`, `PUSHED`, `ARMED` | `PUSHED`, or stays `ARMED`. Sent again after the device was told to forget it, it has to be confirmed again |
| `acknowledge(device)` | `PUSHED`, `ARMED` | `ARMED`. Too late: no effect |
| `redeem` (code typed online) | live | `CONSUMED`, `LOCKED`, `EXPIRED`, or the attempt is counted |
| `record_device_rejection` | any but `CONSUMED` and `LOCKED` | Counted once per device and sequence, `LOCKED` at the limit. On a closed grant only the count changes |
| `record_device_use` (offline release) | any, if sent to that device | `CONSUMED`. Repeated by the same handover: no effect |
| `revoke` | live | `REVOKED`, or `EXPIRED` when overdue, with a revocation for each device |
| `regenerate` | live, `LOCKED`, `EXPIRED`, once. After `max_codes` codes with a wrong try only when a person was checked | Old grant retired, new one `ISSUED` |
| `stop` | live | `LOCKED`. For a corrected phone when no code may follow by itself |
| `expire` | live and overdue | `EXPIRED` |

`redeem` returns every result and never raises for a wrong code, so the handler can commit the count. `decide_attempt` is a pure limit on wrong codes per parcel, location and source, asked before `redeem`.

## Invariants

| # | Held here by | Still needed |
|---|---|---|
| I14 | `is_armed_on(device, now)` | Guard in locker dispatch |
| I20 | `CONSUMED` accepts only its own `handover_id` | Conditional update or row lock |
| I21 | Expiry checked against the cap at issue; offline use judged by the shared rule | Signed batch |
| I22 | Code never on the aggregate; secrets hidden in `repr` and errors | Encrypted column cleared on every final state; log redaction |
| I23 | Count is part of the aggregate; `codes_tried` bounds new codes | Columns; device counters; failure counts for `decide_attempt` |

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
| `Supplying` | Compares what a device holds with what it needs, and makes the next batch | One for each batch |
| `GrantsForCustody` | The custody applier's port, and wrong codes from devices | Caller's |
| `expire_overdue` | Worker job, one transaction per grant | Its own |

Locks are taken in one order: device, parcel, grants by generation and id. Two uses of one code meet at the grant's row lock, so the second sees `CONSUMED`. `save` also compares the version. A partial unique index is the last guard for "one live grant".

## Keys and secrets

`GRANT_CODE_KEYS` is one ring with versions. HKDF makes two unrelated keys from each version: one for the server's verifiers, one for encryption (AES-256-GCM, bound to the grant's id). `server_key_id` stores the version. A device's verifier is made with that device's own key when a batch is built.

The code exists in clear in three places in memory: when it is made, when a batch needs a device verifier, and when it is sent. The outbox row holds only the grant's id. The consumer opens the ciphertext when it sends, so a message that waited until the code was used or replaced sends nothing, and the kernel's rule that no secret enters the outbox needs no exception. Each opening to send is audited.

The ciphertext stays while the grant is live, not only until the first delivery. A resend must carry the same code (C12), and a device armed later needs a verifier made from it.

## Which device is sent what

`docs/domain/offline-codes.md` has the table. `domain/supply.py` decides it from the parcel, and `Supplying` works on the difference between that and what the device holds. No event tells it that something changed, so nothing can be missed: a parcel redirected, a rider changed or a payment confirmed shows the next time the device asks.

Each batch is made in a transaction of its own under the device's row lock, and locks its grants in one statement in the usual order. Confirming the earlier ones is another transaction. So two devices of one place that ask at once do not wait for each other in a circle.

The hand-over id in a record is made from the grant's id and the holder. Two phones of one rider that report the same collection therefore report the same hand-over, and the second is a repeat.

`grant_batch_item.forgotten_at` says that a later batch withdrew what this one armed. What a device holds is what was armed and not forgotten. A lost device loses every live grant it was ever sent, because it may have been copied.

The answer also has the tracking number of each parcel in its batches, since a phone scans a label and a grant names an id. It is not signed. A wrong one can only make the phone ask for the wrong parcel's code.

## Who receives what

`CodeHolder.require_fit` and a database check say it twice: collect and return to the seller, hand-over to the recipient, deposit to the bound rider. No route and no answer contains a code. The seller's route reaches the collect code only.

## Limits

| Setting | Default | Stops |
|---|---|---|
| `grants.max_tries` | 5 | Guesses on one grant, over the server and all devices |
| `grants.max_codes` | 5 | Codes of one hand-off that had a wrong try. After that a person is checked for each one more |
| `grants.second_person_above_value` | 5000.00 | One person making a code past the limit for goods of more value, or of a value nobody stated |
| `grants.parcel_wrong_tries`, `location_wrong_tries`, `source_wrong_tries` | 15, 60, 20 in `grants.wrong_tries_window_minutes` (60) | Guessing across grants |
| `grants.offline_cap_hours`, `grants.online_cap_hours` | 72 | How long a code works |

### After the last code

A code nobody tried gives a guesser nothing, so it is always replaced when its time is over, however long the parcel waits. Only codes with a wrong try count, since the last one that was used, also when a device reports the try late (`codes_tried`).

When `max_codes` of them had one, nothing follows by itself. Support or operations may replace the code with `person_checked`, one code for each check. Above the value in the setting they name an approval of kind `extra_code` as well, given by two people of whom they are one.

An offline device counts alone until it syncs, so the most guesses for one hand-off is about tries × (devices + 1) × codes: 5 × 3 × 5 = 75 in a million with two devices. Simultaneous guesses on different grants may each pass a window limit once.

## When a code locks

`access_grants.code_locked` leaves with the commit that locked a hand-over code. The recipient hears that somebody typed wrong codes and that support will call. Support gets a task. A code that follows an earlier one is sent with `is_another`, so that the text can end with what to do when they have the parcel already.

## Left for later

- No route redeems a code online. A phone checks what it was sent.
- Locker dispatch (I14) and codes for a locker's controller wait for compartments. Transfer codes are never sent to a device: nobody asks for one yet.
- Looking up the holder's address for a message belongs to the notifier: it is given a holder, not a phone number.
- Service grants have no form in the signed batch, whose records name two holders. They work online only.
- When support has to correct a parcel by hand, nothing issues another code.
- What support asks the person before it says `person_checked` is not recorded as answers, only that it was done and by whom.
- `grant_batch.device_id` has no foreign key until the device registry's table is in the same history.
- `domain/batch.py` writes the canonical bytes itself. Use the shared encoder once it is merged.
