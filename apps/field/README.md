# Field app

The Android app of riders, shops and pickup points. It records every hand-over offline and sends it later. The design of the offline core is in [DESIGN.md](DESIGN.md). This page covers what happens to keys: how the app starts, what it does when one is gone, and what is still to be built outside it.

## Starting

`startField` is the only way into the core. It returns one of four states, and `startNotice` has the words for the last three.

| State          | Meaning                                                    | What the app may do                                    |
| -------------- | ---------------------------------------------------------- | ------------------------------------------------------ |
| `READY`        | Paired, keys and log present                               | Everything                                             |
| `NOT_PAIRED`   | Nothing shows that this phone was ever paired              | Pair                                                   |
| `PAIR_AGAIN`   | Paired once, and a secret is gone. The log opens           | Send what is signed, then pair as a new device         |
| `STORE_LOCKED` | The database is on the phone and its key is gone or wrong  | Nothing. The file stays as it is. Support has to help  |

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

No screen uses this yet. `App.tsx` is still a placeholder.

## When the signing key or the pairing is lost

1. `startField` returns `PAIR_AGAIN` with the old device, the number of unsent events and an `outbox`.
2. `outbox.send()` sends them. They were signed before the loss, so they need no key.
3. `beginPairing(start.pairing)` makes a new key, proves that it signs correctly, and returns the request for the server. `replaces` names the old device, its key and its last number. It refuses while events are unsent.
4. `completePairing(start.pairing, registration)` needs a new device id and starts a new log at number 1.

Each step can be repeated after an interruption. If the server will not take some events, a person has to look at them first. Only then may the caller pass `{ unsentEvents: n }` with the exact number to give up. **That deletes them.** The app has no way yet to set them aside.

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

| Test                                                                                       | Pass                                                                       |
| ------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------- |
| Fill the storage, then pair                                                                | An error, never success. Pairing works once there is room                  |
| Pair, record, kill the app, delete only `field-offline-core-database_key` (rooted)         | `STORE_LOCKED`, file unchanged. Putting the value back opens it            |
| Pair, record 20 events offline, delete the signing seed (rooted)                           | `PAIR_AGAIN`, 20 sent, paired as a new device in under 10 minutes          |
| Restart the Keystore process on Android 11 while the app is open                           | Never `NOT_PAIRED`, never a new database key                               |
| Open the database with a wrong key in the SQLCipher build                                  | Result code 26, so `STORE_LOCKED` and not a general error                  |
| First start on a new phone, twice                                                          | One key, one database, and the folder check gives no error                 |
| Android's transfer, cloud backup and each maker's clone tool to a second phone             | The second phone shows `NOT_PAIRED` and holds no file of the app           |
| App update, restart, screen lock added, changed and removed, monthly patch                 | `READY`                                                                    |
| Clear data, uninstall and install again                                                    | `NOT_PAIRED`                                                               |

With the Keystore module as well:

| Test                                                                       | Pass                                                                  |
| -------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| Create, sign, and name the rung on every phone in the dossier's list       | Works, or goes down a rung and says why                               |
| 10,000 signatures checked in software, 100,000 on a Unisoc phone           | Every stored signature is right. Wrong ones are counted               |
| The server's own verifier reads the stored signatures                      | All accepted                                                          |
| Time to record a hand-over, cold and hot phone, low battery                | 95% under 500 ms                                                      |
| Stop the Keystore process between `find` and `sign`                        | An error and a working retry. The key is still there                  |
| Create twice, killing the app in between                                   | One usable key, and it is the one that was reported                   |
| Create with a challenge, online and offline                                | A chain that the server accepts, or a key without one                 |
| Copy all app data to another rooted phone                                  | The copy cannot sign                                                  |

## What the server must do

None of this exists yet. The words are those of the device registry.

1. **Register a key.** Take `key`, `claimedProtection` and `replaces`. Store the claim apart from anything an attestation proves. Return a device id, the platform's key and a verifier key. The same public key sent again returns the same device, because the answer can be lost.
2. **Never put a new key on an old device id.** A new key is a new device record with its own log from number 1. The app refuses a registration that reuses the old id.
3. **Prove who is asking before accepting `replaces`.** The request is not signed by the old key, which is gone. Ask for a signed-in person and a second proof, such as a supervisor. The old device must belong to the same person or shop.
4. **Retire the old record in the same transaction**, with the reason `KEY_LOST`, the time and who approved it. Revoke its access grants. Use the highest number the server holds as the revocation point.
5. **Compare `lastSequence` with that number.** A higher one means events were given up on the phone: open a custody exception for each missing number. Null means the old log is gone: open one for the device.
6. **Keep taking the old device's events after the loss**, up to the moment it is retired. The signed-in person sends them, and the signature proves the device. Later ones are kept and go to review.
7. **Do not treat a loss as fraud.** Count losses by phone model and app version.
8. **Give support a view** of phones that stopped sending. A phone in `STORE_LOCKED` cannot report it.
