# Field app: offline core

Everything a phone needs to record a hand-over, check a code and sync later. It knows no screen. The core is plain TypeScript behind ports. It runs under Node, and nothing in it imports Expo or React Native.

One rule shapes the rest: **a promise that resolves means the record is on disk.** If it rejects, the screen must not show success. Asking again with the same idempotency key is always safe.

## Modules (`src/offline/`)

| Module                           | Job                                                                                                                   |
| -------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| `ports.ts`                       | What the core needs from the phone: store, key store, signer, clock, timer, random source, transport                  |
| `wire/`                          | Signed messages, event bytes and hash, payload checks, batch, answer and grant batch shapes                           |
| `eventLog.ts`                    | The signed chain: append, start-up check and repair, reading what is unsent, retention                                |
| `standing.ts`                    | What the server last said: acknowledged through, device status, clock offset                                          |
| `grantVault.ts`                  | Verifiers pushed by the platform, and the stored state of the shared code rule                                        |
| `codeDesk.ts`                    | Checks a code and records the hand-over it proves, in one transaction                                                 |
| `syncQueue.ts`, `backoff.ts`     | Batches, answers, retries. The only place that retries                                                                |
| `statusFeed.ts`                  | Subscribable snapshot for screens (fits `useSyncExternalStore`)                                                       |
| `startField.ts`                  | The way in: ready, not paired, pair again, or store locked                                                            |
| `pairing.ts`, `pairingMarker.ts` | Creates the keys and the empty log, tells a lost pairing from none, names the old device when a phone is paired again |
| `leftBehind.ts`                  | What a lost key signed and the server lacks: kept as it is, handed in part by part                                    |
| `signing.ts`                     | Checks every signature and tries again a fixed number of times                                                        |
| `checkedKeyStore.ts`             | Turns a secret that was not kept into an error                                                                        |
| `softwareSigningKeys.ts`         | The present signing key, in app memory                                                                                |
| `fieldCore.ts`                   | Wires the parts together. Screens talk to this                                                                        |
| `storage/sqliteRecordStore.ts`   | The store port over any SQL connection. Tested under Node against real SQLite                                         |
| `storage/openStore.ts`           | Opens the database, and makes a key only when there is no database                                                    |
| `adapters/`                      | Thin files for Expo and `fetch`. The Expo ones are type-checked, not run                                              |
| `testing/`                       | In-memory fakes with fault switches                                                                                   |

`wire`, `eventLog`, `codeDesk`, `syncQueue` and the rest depend on `ports.ts` only. `adapters/` depends on the core, never the reverse.

## What is stored where

| Data                                                                                                           | Place                                                      | Why                                                        |
| -------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------- | ---------------------------------------------------------- |
| Events, idempotency keys, head, anchor, acknowledged number, device status, grants, attempt counts, used codes | One SQLite table, encrypted (SQLCipher)                    | They must change together, so they share one transaction   |
| Signing key, verifier key, platform public key, device id, database key                                        | `expo-secure-store`: AES-GCM under an Android Keystore key | They must not leave the phone in a backup or a copied file |
| Typed codes                                                                                                    | Nowhere                                                    | Never stored, logged or put in an error                    |

Beside them lies `pairing.json`, plain and without secrets: device id, key id, algorithm, claimed protection and pairing time. It shows that a phone was paired when the secure store has forgotten.

Android backup is off, and explicit rules exclude everything from cloud backup and phone-to-phone transfer. A restored copy would carry an old log and could reuse numbers.

### Records in the store

`collection`, `key`, `value` (JSON). Collections: `events` (zero-padded sequence), `event_keys` (idempotency key to sequence), `grants` (grant id), `left_events` (old device and sequence, what a lost key left), `state` (named values: `log`, `head`, `anchor`, `standing`, `codes`, `grant_feed`, `last_sync`, `left_logs`).

## How an event is written

One exclusive transaction: look for the idempotency key, read the head, build and sign the event, check the signature against the paired public key (signing again if it is wrong, three times at most), insert under the next number, insert the key, move the head, commit. The core keeps no copy of the head in memory, so two instances of the app on one store cannot take the same number.

A code check adds two things to the same transaction: the attempt or the used mark, and the event. So a power cut cannot leave a code spent with no hand-over, or a wrong guess that was not counted.

## Invariants

| Invariant                                                                        | Enforced by                                                                                      |
| -------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| A reported event is on disk                                                      | Resolve only after commit; `synchronous=FULL`, read back when the store opens                    |
| A number is used once                                                            | Primary key on the sequence, exclusive transaction, head read from disk                          |
| The chain verifies                                                               | Signature checked before commit; hash chain and record checksum walked at start                  |
| Same key, one event                                                              | Primary key on the idempotency key; a different record under the same key is refused             |
| Unacknowledged events are never deleted                                          | Retention stops at the acknowledged number                                                       |
| A code works once on this device; attempts survive restart                       | Shared rule, its state saved in the same transaction                                             |
| A database is never given a new key                                              | `openStore` makes one only when no part of a database exists                                     |
| What a lost key signed is never deleted before the server has it                 | Set aside in the transaction that starts the new log; deleted only up to the number acknowledged |
| One device id, one key                                                           | Pairing after a loss makes a new key and refuses the old device id                               |
| Only a checked code can produce `HANDOVER` or `RETURN_HANDOVER`, or name a grant | The recorder refuses both                                                                        |

## Failure modes

| What fails                                                                                                    | What happens                                                                                                                                                                              |
| ------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Power or storage fails before the commit                                                                      | Rejects. Nothing is stored. Same key again writes it                                                                                                                                      |
| Power fails during or after the commit                                                                        | The caller sees an error or nothing. Same key again returns the stored event                                                                                                              |
| Storage full                                                                                                  | `STORAGE_FULL`. Nothing is stored and no code outcome is shown. Unsent events are untouched                                                                                               |
| Signing key or pairing gone                                                                                   | `PAIR_AGAIN`. No recording until the phone is paired as a new device. Unsent events are set aside in the same transaction and handed in by the new key                                    |
| Database key gone or wrong while the database exists                                                          | `STORE_LOCKED`. No recording, no new key, the file stays as it is                                                                                                                         |
| A secret is not saved                                                                                         | `KEY_NOT_SAVED` or `STORAGE_FAILED`. The step fails and can be repeated                                                                                                                   |
| The key signs wrongly three times                                                                             | `SIGNING_FAILED`. Nothing is stored. During pairing, the key is not registered                                                                                                            |
| Head or key index behind the events                                                                           | Repaired at start, after checking the signatures of the events the head had missed                                                                                                        |
| Event altered, missing or out of order; last events gone; wrong key or device; log gone while the keys remain | Log is `DAMAGED`. Recording and code checks are refused. Intact events before the damage still sync                                                                                       |
| Answer lost                                                                                                   | Same events sent again under a new batch id. The server keeps the first                                                                                                                   |
| Answer for another batch or device, not in shape, or without `conflict_at`                                    | Counts as no answer                                                                                                                                                                       |
| Server acknowledges less than before (restored from backup)                                                   | The phone sends again from there, as far back as it still has events. Older ones are flagged as missing                                                                                   |
| Server acknowledges more than the phone ever wrote                                                            | `SERVER_KNOWS_MORE`: the storage is a copy or was restored. Recording, codes and sending stop until the phone is paired again                                                             |
| Server holds a different event under one of our numbers (`conflict_at`)                                       | `SERVER_HOLDS_ANOTHER_EVENT`: the same stop. The log is kept, the acknowledged mark stays where it was, and the whole batch still counts as unsent, so `unpair` refuses to drop it unseen |
| `SUSPENDED` or `REGISTERED`                                                                                   | Movements are still recorded and sent, because parcels are still in someone's hands. Codes are refused. Grants stay for a return to `ACTIVE`                                              |
| `REVOKED`                                                                                                     | Verifiers are erased, recording and codes stop for good. Events already written are still sent, for review                                                                                |
| Server refuses the batch (4xx)                                                                                | Not retried in this run. Shown as `REFUSED`. Events stay                                                                                                                                  |
| Clock wrong                                                                                                   | `occurred_at` is the device clock as it is. The offset from server time is shown when it exceeds the skew allowance. Deletion never relies on the device clock                            |
| Clock once ran ahead, so codes read as expired                                                                | The latest time seen is lowered to server time at the next answer                                                                                                                         |

## Sync

`sync()` sends one batch at a time from the acknowledged number, until nothing is waiting. A second call while one runs joins it, and the run looks once more before it ends. The acknowledged mark moves to the smaller of `acknowledged_through` and the last number in the answered batch, never further. A higher number may cover events this phone wrote while the answer was on its way, and a restored phone's events are not the ones the server holds. A lost answer moves nothing, so the same events go again and a clash in the lost answer is found the second time.

Failures wait `random(0, min(cap, base * 2^n))`, or longer if the server says so. A run stops after a fixed number of retries. `hurry()` ends a wait at once, for danger. It changes nothing in the order: the server judges a device's records strictly by number, so an alarm that must overtake them is a request of its own. The next trigger (network back, app opened, new event, background task) starts a new run. The transport and the server client must not retry.

## Retention

An event may be deleted only once it is acknowledged, and the newest `minKept` always stay. Beyond that it goes when more than `maxKept` are held, or when it is older than `maxAgeMs` by server time. Only the oldest go, and the hash of the last one deleted is kept so the rest of the chain can still be checked. Keeping acknowledged events for a while lets a server restored from backup ask for them again.

Grants and their attempt counts are deleted once they have been expired for `grantMemoryMs`, by server time.

## Adapters on Android

| Port           | Package                                      | What it gives                                                                                                  | What it does not                                                                                                                                    |
| -------------- | -------------------------------------------- | -------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| Store          | `expo-sqlite` 58.0.20 with SQLCipher         | Atomic commits. In WAL mode with `synchronous=FULL` every commit is fsynced. Own connection, `BEGIN IMMEDIATE` | A phone whose flash lies about fsync can still lose the last commit. Expo's `withExclusiveTransactionAsync` uses a deferred `BEGIN` and is not used |
| Keys           | `expo-secure-store` 58.0.4                   | Values encrypted with a Keystore AES key. The adapter forces the write to disk and reads it back               | The signing key is decrypted into app memory to sign. Malware with root can take it. On Android 11 and lower a Keystore restart can delete values   |
| Files          | `expo-file-system` 58.0.18                   | Whether a database exists, and the pairing marker                                                              | It answers "empty" for a folder it could not read, so the adapter proves each listing with a file of its own                                        |
| Random         | `expo-crypto` 58.0.9                         | The system's secure random source                                                                              |                                                                                                                                                     |
| Signer, hashes | `@noble/curves` 2.5.2, `@noble/hashes` 2.5.1 | Ed25519, P-256 and SHA-256 in plain JavaScript, the same bytes everywhere                                      | Not hardware backed, not constant time in a JavaScript engine                                                                                       |
| Transport      | `fetch`                                      | HTTPS only, abort on timeout                                                                                   | The URL and the signer are passed in                                                                                                                |

A signing key that never leaves the hardware needs a native module behind `SigningKeys`. Its interface, and the tests a phone must pass, are in [README.md](README.md).

## Wire format

Version 1, as the vectors in `packages/rules/vectors/signed_event/` fix it and the device simulator's README describes it. `wire/signedEventVectors.test.ts` runs every file that names `field_app`. Cases marked `"layer": "parse"` are skipped, because `JSON.parse` hides what they are about.

| What                                                                | Where                                                           |
| ------------------------------------------------------------------- | --------------------------------------------------------------- |
| Canonical form, `v`, `alg`, `key_id`, signed bytes, hash, signature | `wire/envelope.ts` only, for events and grant batches           |
| `ed25519` and `p256`                                                | One table in `crypto.ts`                                        |
| DER to `r` and low `s`                                              | `signerFrom` in `crypto.ts`                                     |
| The key that a message must match                                   | `pairing.ts`: its own key, and the platform's key and algorithm |

The phone signs with `ed25519`. It checks grant batches with whatever algorithm the platform's key was registered with. A message that names another algorithm or key is refused before its signature is looked at.

`MANUAL` carries `stated_at_ms`, the time on the paper. Its `occurred_at_ms` is the time of keying, like every other event.

An event already on a phone must be sent as it was signed. After the first real device, a new version means the reader must accept both.

## How the screens use it

- `src/app/Root.tsx` shows a page for every start that is not `READY`, and stops the work when the log is damaged or the server stopped the phone.
- An idempotency key is made with the form and kept until its record is on disk (`useKey`).
- A success is shown after `record` or `checkCode` has resolved. After an error the app reads the log again before it says anything, because the phone can fail just after the commit.
- `RiderDesk` and `ShopDesk` are both a `WorkDesk`: they join the log, the store and the server for one rider or for one shop. `src/work/ticket.ts` writes and reads the square that a rider and a shop show each other.
- A shop's phone has one session for each person who signed in on it. Whose press made a record is written first, under the idempotency key of the record (`app_by`), and stays on the phone.
- `WorkDesk.wake()` sends and then fetches codes: when the app opens or comes to the front, when the network returns and after each record.
- What the server says about each record (`results` in its answer) is kept beside the log by `src/work/outcomes.ts`. A record that becomes confirmed later is not heard of: that needs an operation on the server.
- There is no background task. Android runs one at most every quarter of an hour, some phones stop it when the app is swiped away, and it would open the log a second time beside the screens. Two writers would fork the chain of records, and the server then stops the phone as a copy. It waits until one writer is proven on a real phone. Until then no page promises that a phone in a pocket sends.
- Left for later: photos, the ID check of a proxy, and paper.
