# Field app

The Android app of riders, shops and pickup points. It records every hand-over offline and sends it later. The same app is a rider's or a shop's: the first person who signs in decides it, and a shop's phone then speaks for the shop. The design of the offline core is in [DESIGN.md](DESIGN.md), and what every screen does when something goes wrong is in [SCREENS.md](SCREENS.md).

| Folder                                              | What is there                                                                                         |
| --------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| `src/offline`                                       | The offline core. It knows no screen                                                                  |
| `src/work`                                          | What the phone knows per parcel and per visit, and the ports to what the server cannot do yet         |
| `src/server`                                        | Sign-in, pairing and fetching codes over HTTPS                                                        |
| `src/phone`                                         | Camera, position, sound, battery and network, behind one port. `expo/` is the real one                |
| `src/screens`                                       | Pages that only show what they are given. No rules                                                    |
| `src/app`                                           | What riders and shops share: the start, the frame, sign-in, records, scanning, and passing parcels on |
| `src/shop`                                          | A shop's phone: who is on duty, shelves, customers on hold, the end of the day                        |
| `src/rider`                                         | Joins all of it: which page comes next, and what a press records                                      |
| `src/ui`, `src/theme`, `src/i18n`, `src/navigation` | Parts, sizes and colours, words in two languages, the stack of pages                                  |
| `demo`                                              | The app for trying out: the real screens, store, keys and camera, with a made-up server in it         |
| `preview`                                           | Every page in a browser, with made-up work. No build of the app can contain it                        |

## Look at the screens in a browser

```sh
npm run preview --workspace @easylocker/field
```

Open the address it prints. Each state has a link in English, in Swahili and at 200%. `preview/measured.test.ts` measures every state in Chrome on a phone of 360 by 640: nothing hangs over the side, buttons are large enough, and the number pad is whole at every size of letters. It is left out on a computer without Chrome; `CHROME_PATH` names one in another place. "Walk through the app" is the whole app on a phone made of switches. The Swahili is a draft until a native speaker has read it.

## Try the demo on a phone

There is no public server yet, so the real app stops at the sign-in. "EasyLocker Field DEMO" (`ke.easylocker.field.demo`) goes on: it holds a small server of its own, two sample parcels and their codes. It installs beside the real app, says on every page that it is a demo, and has no permission to use the network.

1. On GitHub, open Actions, `field-demo`, the newest green run, and download `easylocker-field-demo` at the bottom of the page. You have to be signed in. It is kept for 14 days.
2. Unpack it, copy `easylocker-field-demo.apk` to the phone and open it. Android asks whether this source may install apps.
3. Press "Codes" in the yellow line for the sign-in code, the sample codes and the sample labels. "Start the demo again" clears everything.

The download is there only when the same commit has been walked through on an emulated phone with Android 14: it opens, signs in, pairs, is closed and opens again as it was. The log of the job `walk` says what stood on the screen at each step.

What this does not prove: the emulated phone has an x86_64 processor, and people's phones have an arm one. The two builds are compared, so nothing but the libraries differs, and every library is there for `arm64-v8a` and `armeabi-v7a` and made for that processor. Whether those libraries load and run, and whether the camera, the position, the sound and the secure storage work on a real phone, stays unproven until a person has opened the demo on one.

It is signed with the throwaway key of Expo's template, so remove an older demo first if Android refuses the new one. `FIELD_VARIANT=demo` chooses this variant when the Android project is written and built, together with `ENTRY_FILE=demo/index.ts`. Without it Metro cannot open `demo/`, `preview/` or a fake, and `src/release.test.ts` and the workflow both check that.

## Run it on your phone

On Ubuntu, once:

```sh
sudo apt install openjdk-17-jdk adb
# Install Android Studio, open it once, and let it install the SDK and platform tools.
echo 'export ANDROID_HOME=$HOME/Android/Sdk' >> ~/.bashrc
echo 'export PATH=$PATH:$ANDROID_HOME/platform-tools' >> ~/.bashrc
source ~/.bashrc
npm ci
```

On the phone, turn on developer options and USB debugging, connect it, and accept the question it shows. `adb devices` must list it. Then:

```sh
cd apps/field
adb reverse tcp:8000 tcp:8000   # the phone reaches the API on this computer as localhost
EXPO_PUBLIC_API_URL=http://localhost:8000 EXPO_PUBLIC_SUPPORT_PHONE=0700000000 npx expo run:android --device
```

This builds and installs a development build and starts the bundler. The first time takes long. For a build that runs without the computer, name a server with HTTPS and add the release variant:

```sh
EXPO_PUBLIC_API_URL=https://your-server EXPO_PUBLIC_SUPPORT_PHONE=0700000000 npx expo run:android --device --variant release
```

A release build refuses every address without HTTPS, `localhost` too. The generated `android/` folder is not kept in the repository.

Try these by hand:

1. Sign in with your number, make it your work phone, and read what is recorded. Close the app and open it: no sign-in.
2. Refuse the position. Start a shift and open a stop. Nothing is blocked, and the record says "position not recorded".
3. Allow the position in the settings. Android's dot for the position appears when you open a stop, and goes when you are done there, press the home button or go back to the list. Between two stops it never appears.
4. Scan a printed label in the sun and in the dark. One beep, one shake. Try the light.
5. Refuse the camera, then type the number. Swap two digits: it is noticed.
6. Turn on aeroplane mode. Collect a parcel with a code: "Saved on this phone, not sent".
7. Still in aeroplane mode, hand a parcel over. After the right code, swipe the app away. Open it: it asks who has the parcel.
8. Turn aeroplane mode off. The line on top goes from waiting to "All sent" without a press.
9. Scan the wrong parcel at the door. It is refused before any code.
10. Set the phone's clock three hours ahead, make a record and send it. Every page says that the clock is wrong. Put it right and send again.
11. Set the letters to the largest size and the language to Swahili. Look for words that are cut off.
12. Turn on TalkBack and hand a parcel over with your eyes closed. Try to take a screenshot while typing a code: it must not work.

And as a shop, with a second phone as the rider's:

1. Sign in with a number of the shop, choose the shop and make it the shop's phone. No question about the position comes.
2. On the rider's phone choose "Hand in at a shop". Scan its square, in the shade and in the sun, with the screen half dark. Scan the parcels and choose a shelf.
3. Let the rider scan the square of the shop. Both phones say who has the parcels.
4. Do the same with both phones in aeroplane mode, and then with the rider's phone switched off.
5. A customer comes: type the five digits, fetch the parcel, scan it, and turn the phone round for the code. Put them on hold in the middle and serve another one.
6. Hand a parcel over, and take it back within half an hour.
7. Leave the phone for half an hour. It asks who is there.
8. End the day. Take one parcel from a shelf before you count.

## Starting

`startField` is the only way into the core. It returns one of four states, and `startNotice` names the page of the last three.

| State          | Meaning                                                   | What the app may do                                   |
| -------------- | --------------------------------------------------------- | ----------------------------------------------------- |
| `READY`        | Paired, keys and log present                              | Everything                                            |
| `NOT_PAIRED`   | Nothing shows that this phone was ever paired             | Pair                                                  |
| `PAIR_AGAIN`   | Paired once, and a secret is gone. The log opens          | Pair as a new device. What was not sent is set aside  |
| `STORE_LOCKED` | The database is on the phone and its key is gone or wrong | Nothing. The file stays as it is. Support has to help |

It rejects when the phone cannot tell, for example when secure storage refuses to answer. Show "try again", never a pairing screen.

```ts
const keys = expoKeyStore;
const start = await startField({
  openStore: () => openFieldStore(keys, expoRandom),
  keys,
  signingKeys: softwareSigningKeys(keys, expoRandom),
  marker: expoPairingMarker,
  transport,
  clock: systemClock,
  timer: systemTimer,
  random: expoRandom,
});
```

`src/app/Root.tsx` does this, and `startNotice` says which page each state gets.

## When the signing key or the pairing is lost

Every event was signed when it was written. The request around a batch is signed as well, and without its key the phone cannot do that for the old device any more. The records are as good as before; only the envelope is missing. So the new key may bring them.

1. `startField` returns `PAIR_AGAIN` with the old device and the number of unsent events. The page says that they are safe and that the office has to say yes to this phone again.
2. `beginPairing(start.pairing)` makes a new key, proves that it signs correctly, and returns the request for the server. `replaces` names the old device, its key and its last number.
3. `completePairing(start.pairing, registration)` needs a new device id. In one transaction it sets the unsent events aside, exactly as they were signed, and starts a new log at number 1. Which codes were used on this phone stays known, and so does what the same person holds. If someone else pairs the phone, that list is erased.
4. `server/handInLeft.ts` offers the old events to the server each time the phone sends, once per time. They are deleted only after the server says that it holds them. Until then every page says "12 older records are still here".

Each step can be repeated after an interruption. Nothing is given up on the way, so a phone that lost its key works again within minutes, with or without the operation below. `unpair` still refuses to drop unsent events, those set aside included, unless it is told their exact number.

### What the server has to accept

`POST /device-events/left-behind`. It does not exist yet, so today the phone hears 404 and keeps the records.

```json
{
  "batch_id": "…",
  "device_id": "the new device",
  "left_by": "the old device",
  "sent_at_ms": 0,
  "events": []
}
```

- `Device-Signature` is made as for a sync, with the key of `device_id` and the purpose `left-behind`. No session.
- Accept it only when `device_id` was registered with `replaces.deviceId` equal to `left_by`, for the same owner. `device_id` may still be `REGISTERED`. An unknown or revoked one gets the same 401 as a wrong signature.
- Check every event against the **old** device's key and chain, as in a sync. Refuse the whole batch when one is not genuine or has a number above `replaces.lastSequence`, and let it take no number. The sender has not proved the old key, so it must not be able to put anything on that device's record.
- Judge them as events of the old device from before the loss. For that, set the revocation point at the approval to `replaces.lastSequence` and not to the highest number held. Today everything that arrives after the approval is a conflict, `REVOKED_DEVICE`.
- Answer with `batch_id`, `left_by`, `acknowledged_through` for the old device, and `results`. A repeat changes nothing.
- Show the approver how many events are still missing, and open the exception about lost events only when they have not come after `custody.gap_alert_hours`.

A wrong implementation is easy to make: the present `POST /device-events` ignores fields that it does not know, and would store the old events as unreadable ones of the new device. That is why this has its own address.

If the database key is lost as well, the state is `STORE_LOCKED` and nothing can be sent. With `expo-secure-store` this is likely, because one fault can take all its values together. There is no way out of this state in the app: clearing the app's data makes the phone usable and destroys the events. Support should decide that, never the rider.

## What never leaves the phone

`plugins/withNoBackup.ts` excludes every folder of the app from cloud backup and from transfer to another phone, on old and new Android. Its test generates the Android project from `app.json` and reads the result. The database, the marker `pairing.json` and the secure values are all covered.

The marker is plain text and holds the device id, key id, algorithm, claimed protection and pairing time. None of these is secret.

## The Keystore module (not built)

Today the signing key is an Ed25519 key in app memory, recorded as `APP_MEMORY`. A Kotlin module can replace it by implementing `SigningKeys` in `src/offline/ports.ts`. Only the wiring above changes. A paired phone keeps its key; moving up a rung means pairing again.

```kotlin
interface DeviceKeyModule {
  /** Null only when the Keystore answered that there is no key. Throws when it could not answer. */
  suspend fun find(): KeyInfo?
  /** Replaces any earlier key. `challenge` comes from the server and is at most 128 bytes. */
  suspend fun create(challenge: ByteArray?): KeyInfo
  /** SHA256withECDSA over the message itself, as DER. Must give up after a time limit. */
  suspend fun sign(message: ByteArray): ByteArray
  /** Certificates from the key to the root, or empty when the phone gave none. */
  suspend fun attestationChain(): List<ByteArray>
  suspend fun remove()
}

data class KeyInfo(
  val publicKey: ByteArray,   // uncompressed point, 65 bytes
  val protection: String,     // STRONGBOX, TEE, SECURE_HARDWARE or KEYSTORE_SOFTWARE
)
```

Rules for it:

- P-256, sign only, SHA-256, no user authentication, no unlocked-device requirement, no validity dates.
- Try StrongBox only if the phone declares it. On any failure delete the key and go down one rung.
- Open a new Keystore connection for each call. A lost connection is an error, never "no key".
- Creating with a challenge may fail. Then create without one and report that attestation failed.
- `create` must not remove the old key before the new one works.
- TypeScript turns DER into `r` and low `s`, checks each signature and tries three times. The module must not do these.
- The challenge and the chain are not in the TypeScript port yet. Add them when the server can issue and check them.
- It should also hold the small secrets (`SecureKeyStore`), with a checked write and no deletion after a failed read. That removes the most likely cause of `STORE_LOCKED`.

## What a phone must pass

Nothing here has run on a phone. The tests use fakes for Android and Expo.

Now, with the present key store:

| Test                                                                               | Pass                                                                            |
| ---------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| Fill the storage, then pair                                                        | An error, never success. Pairing works once there is room                       |
| Pair, record, kill the app, delete only `field-offline-core-database_key` (rooted) | `STORE_LOCKED`, file unchanged. Putting the value back opens it                 |
| Pair, record 20 events offline, delete the signing seed (rooted)                   | `PAIR_AGAIN`, paired as a new device in under 10 minutes, 20 older records kept |
| Restart the Keystore process on Android 11 while the app is open                   | Never `NOT_PAIRED`, never a new database key                                    |
| Open the database with a wrong key in the SQLCipher build                          | Result code 26, so `STORE_LOCKED` and not a general error                       |
| First start on a new phone, twice                                                  | One key, one database, and the folder check gives no error                      |
| Android's transfer, cloud backup and each maker's clone tool to a second phone     | The second phone shows `NOT_PAIRED` and holds no file of the app                |
| App update, restart, screen lock added, changed and removed, monthly patch         | `READY`                                                                         |
| Clear data, uninstall and install again                                            | `NOT_PAIRED`                                                                    |

With the Keystore module as well:

| Test                                                                 | Pass                                                    |
| -------------------------------------------------------------------- | ------------------------------------------------------- |
| Create, sign, and name the rung on every phone in the dossier's list | Works, or goes down a rung and says why                 |
| 10,000 signatures checked in software, 100,000 on a Unisoc phone     | Every stored signature is right. Wrong ones are counted |
| The server's own verifier reads the stored signatures                | All accepted                                            |
| Time to record a hand-over, cold and hot phone, low battery          | 95% under 500 ms                                        |
| Stop the Keystore process between `find` and `sign`                  | An error and a working retry. The key is still there    |
| Create twice, killing the app in between                             | One usable key, and it is the one that was reported     |
| Create with a challenge, online and offline                          | A chain that the server accepts, or a key without one   |
| Copy all app data to another rooted phone                            | The copy cannot sign                                    |

## Signing requests

The server takes pairing and sync requests only when the device has signed them. `src/offline/wire/deviceRequest.ts` signs them and `adapters/httpSyncTransport.ts` sends the same bytes. `deviceRequest.test.ts` proves it against every `request_signature` in `fixtures/`.

| Request                 | Purpose    | Key                                        | Also needed                                   |
| ----------------------- | ---------- | ------------------------------------------ | --------------------------------------------- |
| `POST /devices`         | `pair`     | The new key, the one named in the body     | The person's session and an `Idempotency-Key` |
| `POST /device-events`   | `sync`     | The key of the device named in `device_id` | Nothing. Send no session                      |
| `POST /device-grants`   | `grants`   | The key of the device named in `device_id` | Nothing. Send no session                      |
| `POST /device-outcomes` | `outcomes` | The key of the device named in `device_id` | Nothing. Send no session                      |

**The header** is `Device-Signature`: 128 characters of lower-case hexadecimal, made as for an event. Ed25519, or P-256 as `r` then low `s`, never DER.

**What is signed** is these bytes, one after the other, with single newlines (0x0A) and none at the end:

```
easylocker/device-request/v1
sync
{the request body, byte for byte as it is sent}
```

- Turn the body into bytes once, sign those bytes and send those bytes. Letting the network library write the JSON again breaks the signature. The JSON need not be canonical.
- Nothing else is signed: not the address, the headers or the time. The purpose keeps a pairing request from being used as a sync.
- `alg` and `key_id` are not sent for a sync. The server takes them from the registration.

**Clock allowance: none.** The server does not compare any time in the request with its own, so a phone with a wrong clock can still sync. `sent_at_ms` is required and is only a note. Each event's `occurred_at_ms` has its own rule: more than `custody.clock_skew_minutes` (10) after the server's receipt is `BAD_TIME`.

**Replay rule.** There is no nonce, and a request sent again is always safe. The server keeps each event once by device and `sequence`, answers a repeat with the same marks, and never applies it twice. The same key paired again gives the same device. So after a lost answer, send again; a new `batch_id` and signature are fine. When repeating a pairing, use the same `Idempotency-Key` only with the same body.

| Answer | Meaning                                                             | What the app does                                     |
| ------ | ------------------------------------------------------------------- | ----------------------------------------------------- |
| 401    | No signature, a wrong one, or a device the server does not know     | Keep the log. Do not repeat in a loop; show a problem |
| 422    | The body has the wrong shape, or a pairing has no signature at all  | Keep the log and report it                            |
| 503    | Busy, or a part is not available. Some events may be stored already | Send the same batch again later, with backoff         |

A revoked or suspended device goes on signing. It gets 200 with its `device_status`, and its events are kept for review.

To test it, `request_signature` in each `batch` line of `fixtures/*.jsonl` is the signature over that batch written as JSON with sorted names, no spaces and everything outside ASCII escaped. The simulator's `requests.py` has the same rule in Python.

## Newer records and older servers

A server sets aside for good what it cannot read. So its answer to every batch lists `accepts`, the newer forms it can read, and the phone keeps the last answer. Without a word about a form the phone writes the older one, and where there is none it keeps the matter to itself and says so on the screen.

| Form                      | With it                                                                                                                                                                                  | Without it                                                               |
| ------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| `ATTEMPT_FAILED.visit`    | The whole stop: arrival, wait, calls, why the rider left early. Also a silent seller                                                                                                     | The reason alone. Leaving early stays on this phone                      |
| `RECIPIENT_REFUSED.visit` | A refusal is one, with the visit and whether the rider met the buyer or heard it on the phone. A buyer who gives no reason is recorded as that                                           | The refusal without a visit from a shop, and a failed visit from a rider |
| `HANDOVER.id_seen`        | Where the staff were asked who collects: `RECIPIENT`, `NAMED` with the moment the buyer named them, or `OTHER`, and whether they saw an ID. Never a name, nor anything else about the ID | The hand-over without it. The buyer is not told who came                 |
| `ON_DUTY`                 | Who serves at a shop's counter from here on, and whether a number or a sign-in showed it. Never the number                                                                               | Nothing. The name stays on this phone                                    |
| `position_hash`           | Every record signs a hash of the exact position. The position and its salt go beside the records in the batch, and leave the phone's store once the server has them                      | The exact position inside the record                                     |

A rider reads their own visits from `GET /visits` and what is asked at a door from `GET /visit-terms`. The last answers stay on the phone. A server without these addresses is said to be one, and the usual numbers in `src/work/visits.ts` are asked. A word that a later server uses is shown as a question for a person, never as a no.

`src/realServer.test.tsx` runs this app, screens and all, against a server that really runs. It is left out of the tests unless `FIELD_REAL_SERVER` names one and `FIELD_REAL_STEPS` names who moves its clock and plays the hub. `make app-and-server` starts both, runs it and stops them, also on GitHub.

## Parcels that must stay

Our office can stop a parcel. Every answer to `POST /device-grants` has `must_stay`, the whole list of those that this phone's holder has now, and the reason is never in it.

- The page "This parcel stays with you" stands in front of everything that would let it go, also in the middle of a hand-over. It is left out of what is handed in or given to a rider.
- Once the code was right, the parcel is on record with the buyer. Then the hand-over is finished and not stopped.
- A phone without network keeps the last list. It cannot know of a new one, so a hand-over that it records then stands, and support is told by the server.
- A parcel that comes in is taken in all the same: the record has to say where it is.
- For whoever says that they are from the police there is a page of its own under Help, for riders and for shops: give nothing before the call, do not argue, and let them take it rather than get hurt.

## Who serves at the counter

A shop's phone is shared. Each person taps their name, and where there are several each can have a number of four digits (`src/shop/pins.ts`).

- It says who most likely pressed and no more, because such a number is easily told or seen. The server keeps it as `PIN`, `SIGN_IN` or nothing, and it is never the only thing that is held against somebody.
- It never keeps a customer waiting: "Go on without it" is on every page of it, also during a wait.
- It is kept as a slow salted hash in the phone's key store, and is not sent. After five wrong tries the wait is 30 seconds, then 2 minutes, then 10. It outlives a restart.
- Forgotten: a code by SMS to their own phone, or the person who set up this phone types theirs, which needs no network.
- One person alone is never asked. The app asks nobody for an M-PESA PIN and says so.

## Fetching codes

`POST /device-grants` with `{"device_id": "...", "held_through": 0}`, signed as above with the purpose `grants`.

1. `held_through` is what `GrantVault.accept` returned last, and 0 before the first message.
2. Give each entry of `batches` to `GrantVault.accept`, in order.
3. Ask again with the new number, until `batches` is empty. That confirms them to the server.
4. Keep `parcels`: it has the tracking number of each parcel in those messages, to find the code after a scan.

Ask after every sync, when the app opens, when the network comes back, and every half minute while a buyer waits for the seller to confirm a payment. The recipient's code comes only after that confirmation. A 409 `unknown_batch` means that the store belongs to another pairing: stop and pair again. With a `device_status` other than `ACTIVE` there are no messages.

## Asking what became of a record

`POST /device-outcomes` with `{"device_id": "...", "log_of": "...", "changed_since_ms": null, "after": 0}`, signed with the purpose `outcomes`. `src/server/askAgain.ts` does it.

- `log_of` is this phone, or a phone whose place it took after the key was lost.
- `after` is the number below the oldest record still kept, and then `next_after` of the page before, until that is null. Only then does `through_ms` become the next `changed_since_ms`. A list that was broken off goes on where it stopped.
- The phone asks after sending. While something is open it waits two minutes between two questions, and half an hour when nothing is. An answer to a repeated batch, `DUPLICATE`, is asked about at once.
- What the app shows comes from the answer and from nothing else: `src/work/recordState.ts`. A word it does not know, and no answer yet, are both "not settled yet".
- When the record says that a parcel is no longer with this phone's holder, or is with them after all, a notice says so until somebody has read it.

## What the server does

Built in `apps/api/app/features/devices`. When it pairs, the app may also send `kind`, `locationId`, `appVersion` and `model`.

1. **Register a key.** Take `key`, `claimedProtection` and `replaces`. Store the claim apart from anything an attestation proves. Return a device id, the platform's key and a verifier key. The same public key sent again returns the same device, because the answer can be lost.
2. **Never put a new key on an old device id.** A new key is a new device record with its own log from number 1. The app refuses a registration that reuses the old id.
3. **Prove who is asking before accepting `replaces`.** The request is not signed by the old key, which is gone. Ask for a signed-in person and a second proof, such as a supervisor. The old device must belong to the same person or shop.
4. **Retire the old record in the same transaction**, with the reason `KEY_LOST`, the time and who approved it. Revoke its access grants. Use `replaces.lastSequence` as the revocation point, or the highest number held when that is null.
5. **Compare `lastSequence` with what is held.** A higher one means that the phone still has events to hand in: see "What the server has to accept". Null means the old log is gone: open one custody exception for the device.
6. **Keep taking the old device's events after the loss**, up to `lastSequence`, from the phone that took its place. The signature on each event proves the device. Later ones are kept and go to review.
7. **Do not treat a loss as fraud.** Count losses by phone model and app version.
8. **Give support a view** of phones that stopped sending. A phone in `STORE_LOCKED` cannot report it.
