# Research 14: device key storage dossier

Compiled 2026-12-24 for the authors of the field app and the device registry. Desk research on public pages, published package source and Android source. **No phone was tested**, so nothing here is a measurement of ours.

**Every source below was read on 2026-12-24.** Source ids (A1, L1...) resolve to URLs and dates in section 11.

| Confidence | Meaning |
|---|---|
| **Primary** | Read in Android, Expo, SQLite or library documentation, in source code, in a vendor's own notice, or in the paper that made the measurement |
| **Secondary** | Third party, or a search-engine summary of a page not opened (marked "summary") |
| **Inferred** | Our reasoning from the sources named |
| **Not found** | Searched, no source located |

## 0. What changes the build

1. **`expo-secure-store` 58.0.4 can permanently lose our keys on Android 11 and lower.** If the system's Keystore process restarts while the app is open, the next read returns `null` and deletes the item. Reported 2026-12-18, still open. The signing key, the pairing and the database key are all kept there today. [L1, Primary report; mechanism confirmed in source, section 5.3]
2. **Hardware P-256 signing is realistic on cheap phones.** In a study of half a billion devices, 92.7% of low-memory phones without StrongBox had a TEE. Nine in ten signatures on low-memory phones took about 63 ms or less. [R1, Primary]
3. **StrongBox is almost absent on this class of phone: 0.2%.** Support it, but do not plan around it. [R1, Primary]
4. **Some Unisoc chips produce wrong ECDSA signatures now and then** (CVE-2025-31719). The affected list includes the T606 and T612, both sold in Kenya under KES 15,000. Verify every signature in software before the event is committed. [R1, V1, K3]
5. **Android never returns our wire format.** The Keystore gives DER with `s` either high or low. We need raw `r` and `s` with low `s`. No library examined lowers `s`. [L2 to L6, Primary]
6. **Do not bind the key to a fingerprint or PIN.** Android destroys such a key when the screen lock is removed, and it needs a prompt. [A3, Primary]
7. **Attestation proves where the key lives, not that the phone is honest.** A 2025 study passed Google's strongest integrity check on a phone with modified firmware, and names Tecno and Infinix models as affected. Record attestation; do not refuse a rider over it. [R3, Primary]
8. **A database commit may not survive a battery pull on every phone.** Some Android phones mount storage so that `fsync` sends no flush to the flash chip. The app cannot repair that; it can sync early and detect the loss. [S5, S6, Primary]
9. **Keys will be lost in the field.** Fast re-pairing, with a new key and a new device record, is part of the feature and not an exception.

## 1. The phones

| Fact | Source | Confidence |
|---|---|---|
| Kenya, mobile web traffic by vendor, November 2026: Samsung 31.6%, Tecno 15.6%, Infinix 7.9%, Xiaomi 7.9%, Oppo 7.2%, HMD 5.4% | K1 | Secondary |
| Kenya, Android versions, November 2026: 15 at 21.3%, 16 at 21.3%, 14 at 15.9%, 13 at 12.3%, 12 at 8.1%, 11 at 6.5% | K2 | Secondary |
| Versions below 11 are not in the top six. The remaining 14.6% is not itemised | K2 | Inferred |
| A 2023 Kenyan list of phones under KES 15,000 gives the chipset of 10 phones: 6 use Unisoc (SC9863A, SC9863A1, T606, T612) and 4 use MediaTek Helio | K3 | Secondary |
| A 2024 Kenyan budget list: mostly MediaTek Helio, two with Unisoc T606 | K4 | Secondary |
| Expo 58 supports Android 7 and later, compiles against API 37 and targets API 36 | E1 | Primary |

These are web-traffic shares, not rider phones. A survey of the riders' own phones is still needed.

## 2. Android Keystore for P-256

### 2.1 Where the key can live

| Rung | What it is | Where found | Confidence |
|---|---|---|---|
| **StrongBox** | Separate secure chip with its own processor and storage. Supports ECDSA P-256 | Optional from Android 9. Still only "strongly recommended" in the Android 16 requirements | Primary [A1, A5, A6] |
| **TEE** | Isolated area of the main processor | Android 11 requires it, with ECDSA and key attestation, for handhelds. **Exception:** a phone that launched on an earlier version and was upgraded, unless it has a fingerprint reader | Primary [A5] |
| **Software** | Held by the Keystore system process, outside the app but not in secure hardware | Phones with neither, and emulators | Primary [A1, L2] |

Measured support, by phone memory [R1, Primary]:

| Tier | StrongBox | TEE, among phones without StrongBox |
|---|---|---|
| Low (under 5 GB) | 0.2% | 92.7% |
| Medium (5 to 12 GB) | 7.2% | 99.2% |
| Premium (12 GB and over) | 8.7% | 97.1% |

- So roughly 7 in 100 low-memory phones have neither. The sample is worldwide; the share for Kenya was **not found**.
- Samsung's Galaxy A15 and A35 have no StrongBox and throw `StrongBoxUnavailableException`. [R2, Primary, tested by its authors]
- With neither, key generation still succeeds, in software. **The app is not warned.** It must ask, through `KeyInfo`. [A1, L2, Primary]
- `KeyInfo.getSecurityLevel()` separates StrongBox from TEE only from Android 12 (API 31). Android 11 says only "inside secure hardware: yes or no". [L2, Primary, library source]. The attestation certificate names the level itself. [A8, Primary]

### 2.2 Key generation parameters

| Parameter | Value | Reason |
|---|---|---|
| Algorithm and curve | EC, `secp256r1` | The only elliptic curve listed for StrongBox [A1, Primary] |
| Purpose | Sign only | Fewer permitted uses. They cannot be changed later [A1, Primary] |
| Digest | SHA-256 | Matches the wire format. The Keystore hashes, so pass the signed bytes, not a hash |
| `setIsStrongBoxBacked` | Try `true` only if the feature is declared; on **any** failure delete the alias and try again without it | Some phones declare StrongBox and then throw a different exception [L2, Primary] |
| `setUserAuthenticationRequired` | `false` | Section 2.3 |
| `setUnlockedDeviceRequired` | Leave unset | On Android 12 to 14, removing the screen lock deleted these keys, and phones without a secure lock could not create them [A3, Primary] |
| `setAttestationChallenge` | Random bytes from the server, at most 128 | Must be given at creation. **A key cannot be attested later** [A2, L2, Primary; "later" inferred from the API] |
| Validity dates | Leave unset | Phone clocks are wrong, and secure hardware usually has no trusted clock to enforce them [A1, Primary] |

### 2.3 Why not bind the key to a fingerprint or PIN

- The key can be created only if a secure screen lock exists. [A3, Primary]
- Removing or force-resetting the lock **destroys the key**. If every use needs authentication, enrolling a new fingerprint also destroys it, by default. [A3, Primary]
- A prompt per hand-off fails a rider in gloves, in rain, or with worn fingertips. [Inferred; no field study was found]
- A time window ("valid for 8 hours after unlock") removes the prompt but keeps the destruction risk. [A3, Primary; judgement ours]

Without binding, anyone holding the unlocked phone with the app open can sign. The app's own PIN and a server-side suspend answer that risk better than losing the key would.

### 2.4 Speed

Times for which 90% of calls were as fast or faster, read by eye from the study's charts, so about ±5 ms [R1, Primary]:

| Operation | Low tier | Medium | Premium |
|---|---|---|---|
| ECDSA sign, TEE | ~63 ms | ~42 ms | ~26 ms |
| ECDSA sign, StrongBox | ~95 ms | ~103 ms | ~92 ms |
| EC key generation, TEE | ~300 ms | ~175 ms | ~97 ms |
| EC key generation, StrongBox | ~250 ms | ~220 ms | ~215 ms |

- Across 130,000 devices the average signing time was under 500 ms, and for most under 100 ms. [R1, Primary]
- StrongBox slows with message size. On a Pixel 8 a 10 KB message took 0.15 s and a 100 KB message 0.99 s; the TEE took 0.02 s and 0.06 s. Our events are about 1 KB. Never sign a photo; sign its hash. [R2, Primary; advice ours]
- The Keystore handles few requests in parallel, and many at once can fail. Sign one event at a time, off the main thread. [A1, L8, Primary]
- The current software signer takes about 16 ms to sign and 26 ms to verify on a busy desktop. Its speed on a phone is unknown. [project hand-over note]

### 2.5 What survives what

| Event | Key without user authentication | Confidence |
|---|---|---|
| App update | Kept. Expo documents that values encrypted with a Keystore key persist across updates | Primary [E2] |
| Phone restart | Kept | Primary [E2] |
| App uninstalled | Deleted, along with app data | Primary [A4, E2] |
| "Clear data" in settings | App files go. Whether the key goes on every version: | **Not found**; treat as lost |
| Factory reset | Deleted | Primary for the reset function [A4] |
| Cloud backup or transfer to another phone | Key never moves. A restored file encrypted with it cannot be read | Primary [E2] |
| Screen lock changed or removed | Kept since Android 6 | Primary [A7]. Older versions wiped keys, Secondary [K5] |
| Android upgrade | Kept by design: the key is upgraded to the new version at first use, and the old form stops working | Primary [A4] |
| Android **downgrade** | Key becomes unusable, by design | Primary [A4] |

### 2.6 Known faults

| Fault | Who | Source | Confidence |
|---|---|---|---|
| Wrong ECDSA signatures with blocks of zero bytes. 64% of 468,200 invalid signatures had this pattern, on 16 Unisoc chipsets with Android 9 to 14 | Unisoc. The CVE lists SC7731E, SC9832E, SC9863A, T310, T606, T610, T612, T616, T618, T750 to T9300, on Android 13 to 16 | R1, V1 | Primary |
| Key created without error, then "invalid key blob" on signing; median failure rate 83.8% within the affected groups | About 1,300 devices, 20 chipsets (Unisoc, Qualcomm, Samsung, MediaTek), Android 9 and 10 | R1 | Primary |
| Predictable random numbers inside ECDSA signatures, which can reveal the key | Six Qualcomm chipsets on Android 10 and 11, and some MediaTek chipsets on older versions | R1 | Primary |
| Hardware keys extracted from the Samsung Galaxy S8 to S21 (published 2022) | Samsung; about 100 million devices | R4 | Primary |
| Apps lose certificates on the upgrade from Android 11 to 12 | Samsung work-profile devices, during its move to Keystore2 | V2, V3 | Primary |
| "No key found" or unusable key after monthly security patches | Samsung, several developers; no official explanation | V4 | Secondary (summary) |
| Key exists but cannot be loaded, on some Android 15 and 16 devices | Unnamed models | L9 | Secondary |
| Keystore "either unstable or unusable" on under 1% of Android devices | Proton, across its own apps | F1 | Primary for its own users |

Over the whole study, 0.04% of raw ECDSA signing calls failed and 0.0002% produced a signature that did not verify. Both are concentrated in particular chipsets. [R1, Primary]

**Consequences** [Inferred]
1. After creating a key, sign and verify a test message in software before registering it. If it fails, drop one rung.
2. Verify every signature in software before the commit. The event log already does this. Retry once or twice: a faulty signature is random, so a second attempt normally succeeds.
3. Do not use the Keystore to verify. The study found chips that accept invalid signatures.
4. Android 13 adds error codes that separate temporary from permanent failure, with a retry policy. Earlier versions do not. [A9, Primary]

## 3. Key attestation

### 3.1 What the certificate chain proves

If the chain ends at a Google root and nothing in it is revoked, the key is in hardware Google believes secure and has the listed properties. [A2, Primary]

| Field | Use |
|---|---|
| Security level | StrongBox, TEE or software. This is the rung, stated by the hardware |
| Challenge | Equals ours, so the chain is fresh |
| Purpose, algorithm, curve, digest, origin | Key was generated inside and can only sign |
| Root of trust | Bootloader locked, verified boot state |
| OS version and patch level | Age of the phone's security updates |
| Application id | Package name and signing certificate. Filled in by Android rather than the secure hardware, so weaker on a compromised phone [Inferred; not confirmed in the text read] |

It does **not** prove that the app is unmodified, that the rider is present, that the clock is right, or that the event is true.

### 3.2 How the server verifies it

1. Issue a random challenge, tied to the pairing session, single use, short life.
2. Receive the chain with the public key. Verify on the server, never on the phone. [A2, Primary]
3. Check every signature up to a Google root, the revocation list and the challenge.
4. Read the extension from the certificate **nearest the root**. Later copies may be forged by extending the chain. [A2, Primary]
5. Compare the attested public key with the key being registered.
6. Store the raw chain, so it can be judged again when rules or revocations change.

Google recommends its Kotlin library over custom verifiers: `android/keyattestation`, Apache-2.0, v0.4 of 2026-10-13. The older `google/android-key-attestation` is archived. [A2, L7, Primary]. Our server is Python, so the choice is a small JVM service or tool, or a Python verifier tested against that library. A maintained Python equivalent was not looked for in depth.

### 3.3 Roots and revocation

| Fact | Source | Confidence |
|---|---|---|
| Google publishes the roots as JSON. Three are listed now: the older RSA root, an ECDSA P-384 root (created 2025-07-17) and a post-quantum root (created 2026-10-30) | A2, A10 | Primary |
| The post-quantum root is used only for post-quantum keys. Google offers a list without it for parsers that cannot read it | A2 | Primary |
| Phones provisioned over the network use only the new ECDSA root since 2026-04-10; phones with factory keys keep the old one. **Trust both** | K6 | Secondary |
| Factory certificates that have expired stay trustworthy unless revoked. Network-provisioned ones must have their dates checked | A2 | Primary |
| The revocation list held 1,824 entries: 1,798 for key compromise, 26 for software flaws. It may be cached for 24 hours | A11, counted by us | Primary |
| Phones that launch with Android 16 use only network provisioning. Without a connection such a phone may have no attestation key ready | A2, A9 | Primary |

So **attestation must happen at pairing, online**, and signing must never depend on it.

### 3.4 How often it is broken on budget phones

**Not found**: no study gives an attestation failure rate by price or chipset. What is known:

- Android 11 requires it for new handhelds, with the exception in section 2.1. [A5, Primary]
- Individual reports show key creation failing outright **once a challenge is set**, while the same phone may create keys without one. They concern other brands and custom firmware. [K7, Secondary, summary]
- Researchers found production firmware signed with public test keys, on models including the Tecno Spark 10 Pro and Infinix Hot 50 Pro. They changed the firmware of locked phones and, in at least one test, still passed `MEETS_STRONG_INTEGRITY`. The authors believe affected phones cannot be fixed. [R3, Primary]

If creation with a challenge fails, create the key without one and record `attestation: failed` with the error. Do not turn the rider away.

### 3.5 Play Integrity

| Question | Answer | Confidence |
|---|---|---|
| What it adds | Whether the app is the Play version, and whether the phone is certified with a locked bootloader (hardware-backed from Android 13) | Primary [G1] |
| What it does not do | It does not say where our key lives, and it needs a server call, so it cannot protect an offline hand-off | Primary [G2]; second half inferred |
| Default limit | 10,000 requests a day per project. An increase needs the app on Google Play and can be reduced | Primary [G3] |
| Per phone | Standard requests: 5 warm-ups a minute, and most warm-ups finish in under 10 seconds. Classic requests: 5 tokens a minute | Primary [G2] |
| Price | No fee is mentioned on the pages read | **Not found** as an explicit statement |
| Apps installed outside Play | Reported as `UNRECOGNIZED_VERSION` or `UNLICENSED`; the optional basic and strong labels are withheld on Android 13 and later | Primary [G1] |

**Verdict:** leave it out of the first release. Consider it later as one signal at pairing and sign-in, if the app is distributed through Play. It never replaces key attestation.

## 4. Reaching the Keystore from Expo 58

### 4.1 Libraries, judged from their published source

Versions and dates from the npm registry; downloads are for the last month.

| Package | Version, date | Licence | Downloads | Signs without a prompt | Returns | Lowers `s` | Attestation | Notes |
|---|---|---|---|---|---|---|---|---|
| **`@animo-id/expo-secure-environment`** [L2] | 0.3.0, 2026-10-28 | Apache-2.0 | 12,413 | Yes, `userAuthentication: false` | Raw `r` and `s`, 64 bytes | **No** | **Yes** | Expo module, Expo 53+. **Android 11+ only.** Reports the rung. Falls back from StrongBox. Commits this month |
| `expo-hardware-key` [L3] | 0.1.0, 2026-03-17 | MIT | 151 | Yes | Raw, 64 bytes | No | No | One release only. Signs a hash given to it |
| `react-native-secure-sign` [L4] | 0.0.2, 2026-05-24 | MIT | 5,941 | Yes | Raw, 64 bytes | No | No | Ships prebuilt Rust binaries |
| `expo-device-crypto` [L5] | 1.4.0, 2026-12-16 | MIT in npm; none detected on GitHub | 1,186 | Yes | DER | No | No | By the author of `expo-secure-signing`, whose own docs call that package beta |
| `react-native-device-binding` [L6] | 1.0.1, 2026-04-20 | MIT | 161 | Yes | DER | No | No; its "attestation" is only a label | One release |
| `react-native-device-crypto` [L6] | 0.1.7, 2022-03-17 | ISC | 19,001 | Yes | DER | No | No | No release since 2022 |

Biometric signing packages (`react-native-biometrics`, `@sbaiahmed1/react-native-biometrics`, `react-native-biometric-signature`) were not examined further: they are built around a prompt.

`@animo-id/expo-secure-environment` is the only serious candidate. Two project stars and a small team make it a dependency to pin and read, not to trust blindly. Its public key is **compressed** (33 bytes); our format needs the 65-byte form, which `@noble/curves` can produce.

### 4.2 Library or our own module

| | Library [L2] | Own Kotlin module |
|---|---|---|
| Work | An adapter | One Kotlin file, about 150 to 250 lines, with tests on devices [our estimate] |
| Android 7 to 10 | Not supported | Possible |
| Retry on temporary faults, clear error classes | Only "not found", "invalidated" and general errors | As we need |
| Self-test, distinguishing "gone" from "cannot answer now" | In our adapter, with limited information | Built in |
| Supply chain | Third party holding our most sensitive call | Ours |

**Choose our own small module**, written with the library's source as a reference. Its surface is five calls: create, public key and rung, attestation chain, sign, delete. The deciding reasons are error handling on Android 11 and control of the signing path. If time is short, the library behind the same port is acceptable, since our target is Android 11 and later.

### 4.3 What it takes in Expo

- Create it with `npx create-expo-module@latest --local`; it lives inside the app. [E3, Primary]
- Expo 55 and later run only on the New Architecture. Modules written with the Expo Modules API support it with no extra work. [E4, Primary]
- `AsyncFunction` runs off the JavaScript thread, and `Uint8Array` maps to `ByteArray`. [E5, Primary]
- **No config plugin is needed:** the Keystore needs no permission or manifest entry. [Inferred from the libraries' source]
- Expo Go cannot load it. Developers need a development build, which SQLCipher already forces. [E6, E7, Primary]
- Native code cannot be shipped by an over-the-air JavaScript update, so the module must be in the **first** build riders install. [Inferred]

### 4.4 From Android's signature to ours

1. `Signature.getInstance("SHA256withECDSA")`, update with the signed bytes, sign. Result: DER.
2. Read `r` and `s`; pad or trim each to 32 bytes.
3. If `s` is above half the group order, replace it with order minus `s`.
4. Encode as 128 lower-case hexadecimal characters.
5. Verify with `@noble/curves` against the **registered** public key.

Steps 2 to 5 belong in shared TypeScript, tested with the existing `sign_p256.json` and `read_event.json` vectors. Signatures are not repeatable, so test by verifying.

### 4.5 A signing key inside a database transaction

`eventLog` signs inside an exclusive SQLite transaction. A hardware call there holds the write lock for about 60 to 100 ms on most phones and longer on a bad one. That is acceptable for one hand-off at a time. The signer must have a timeout and must never call back into the store. [Inferred]

## 5. `expo-secure-store`

### 5.1 What it protects

| Fact | Confidence |
|---|---|
| Each value is encrypted with AES-256-GCM. The AES key is in the Android Keystore; the encrypted value is in the app's shared preferences | Primary [E2, L1b] |
| A copied file, a backup or a restored copy on another phone cannot be read | Primary [E2] |
| It does **not** protect a value while the app uses it. The value comes back as text in app memory, so malware with root, or code inside the app, can take it | Primary for the mechanism [L1b]; consequence inferred |
| It never requests StrongBox and never reports which rung holds its key | Primary [L1b] |
| Expo says not to rely on it as the only source of irreplaceable data | Primary [E2] |

### 5.2 Size

The current documentation and Android source contain no size limit. An old iOS byte-limit warning was removed. [E2, L1b, Primary]. Values are held in one XML file that is loaded into memory, so keep them to a few kilobytes. [Inferred]

### 5.3 How it loses data

| Case | Result | Confidence |
|---|---|---|
| **Android 11 and lower:** the Keystore process restarts or is down while the app runs | Read returns `null` and **deletes** the item. A write replaces the key, which makes all other items unreadable. Android 16 is not affected | Primary report, reproduced on an emulator by its author [L1]. We confirmed in the Android 11 source that a lost connection is reported as "key does not exist" [A12] |
| Keystore key missing for any reason | Item deleted, `null` returned | Primary [L1b] |
| Key permanently invalidated | `null` returned, item kept | Primary [L1b] |
| **Write to disk fails** (for example, storage full) | The failure result is ignored, so `setItemAsync` still **reports success** | Primary, read in source [L1b]; not reproduced |

How often the Keystore process restarts on real phones: **not found**.

**`null` therefore has three meanings: never written, lost for good, and unreadable just now.** Effect on the code on branch `feat/p20-field-eventlog`:

- `openFieldStore` creates a **new** database key whenever it reads `null`. If the old value was still recoverable, it is overwritten and the unsent events are lost.
- `loadPairing` reads `null` as "not paired".

**Do this whichever signing choice is made:**
1. If the database file exists and its key reads as `null`, stop and show a recovery screen. Never generate a key.
2. Read every value back after writing it.
3. Keep a plain, non-secret marker in ordinary storage saying "this phone is paired as device X". It tells "lost" from "never".
4. Put the small-secret store in our own module too: a fresh Keystore connection per call, no deletion on a failed read, and a checked write. This is a small addition to section 4.2, and removes the Android 11 fault without waiting for a fix.

## 6. Storing the event log durably

### 6.1 Options under Expo

| Option | For | Against | Confidence |
|---|---|---|---|
| **`expo-sqlite` 58.0.20** (in use) | Maintained with the SDK. Bundles SQLite 3.53.3, and SQLCipher 4.17.0 by a build flag | Its exclusive-transaction helper is not used here, for reasons recorded in the app's design | Primary [L10] |
| `@op-engineering/op-sqlite` 19.1.0 | Very active, 2.7 million downloads a month, MIT | Another native dependency. No durability advantage was found | Primary [L11] |
| Plain append-only file | Simple | We would have to rebuild atomic commits and recovery | Judgement |

Keep `expo-sqlite`.

### 6.2 Settings

| Setting | Meaning | Confidence |
|---|---|---|
| `journal_mode=WAL`, `synchronous=FULL` | The log file is synced at **every** commit | Primary [S1] |
| `synchronous=NORMAL` in WAL mode | Committed transactions **may roll back** after a power failure. Not acceptable here | Primary [S1] |
| Default in Expo's build | `FULL`: the vendored source defaults to it, and Expo's flags do not change it. Set it anyway and read it back | Primary [L10] |
| WAL when a sync is not honoured | A failed sync at commit can lose the commit but not corrupt the file. Corruption is possible only during a checkpoint | Primary [S2] |

### 6.3 What survives a battery pull

- SQLite states that most consumer storage devices lie about syncing, and that it cannot detect this. [S2, Primary]
- **Android can choose not to flush at all.** The F2FS file system has a mode, `fsync_mode=nobarrier`, in which `fsync` sends no flush command to the flash chip. [S5, Primary]. Google's published configuration for three Pixel generations uses it on the data partition. [S6, Primary]. Which budget phones do: **not found**, but it can be read from `/proc/mounts` on each phone.
- In a 2013 test, 13 of 15 solid-state drives lost data or misbehaved when power was cut. These were computer drives, not phone storage. [S3, Primary]
- No study of power cuts on current budget phones was **found**.

| Event | Expected result [Inferred from the above] |
|---|---|
| App killed or crashes | Every committed event survives |
| Android crashes or restarts by itself | Survives, if the storage chip keeps power |
| Battery pulled or suddenly dead | Survives on honest storage. Otherwise the last events may be missing, and the rest of the log is still valid |
| Phone storage dies | All unsent events are lost |

The last two cases mean the server must expect this: a phone may honestly return with fewer events than it once showed. If any lost event had already been synced, this looks the same as a restored copy. The present design stops such a phone and asks for re-pairing. That is right, but the screen and the support script should not accuse the rider.

**Practical defences:** sync right after each hand-off when online; warn at low battery with events waiting; let both parties' devices record the same hand-off; refuse to start work when free storage is low.

### 6.4 Encryption at rest

| Option | Protects against | Cost | Confidence |
|---|---|---|---|
| Android's own encryption and app isolation | A stolen phone that is locked; other apps | None | Primary for requirement in Android 11 [A5] |
| **SQLCipher with a random key** (in use) | Copied file; root access without the key | Its maker says as little as 5 to 15% overhead. No figure for budget phones was found | Primary, vendor claim [S4] |
| Encrypting some columns | The same, for those columns | Our own cryptography to maintain | Judgement |

- SQLCipher encrypts the write-ahead log too, and each page carries a check value that detects damage or tampering. [S4, Primary]
- Give it a **raw** 256-bit key. With a passphrase it runs 256,000 rounds of key derivation at open, which is slow on a cheap phone. [S4, Primary; speed inferred]
- `PRAGMA key` does nothing, and reports no error, if the build lacks SQLCipher. Check `PRAGMA cipher_version` at start. [E7, Primary]
- **Encryption adds a way to lose data:** when the database key is lost, so are all unsent events. With `expo-secure-store` as it is, this is the largest durability risk in the app. [Inferred, section 5.3]

## 7. Clones, rollback and restore

| Situation | Without a hardware key | With one | What still has to catch it |
|---|---|---|---|
| App data copied to another phone | If secrets are readable (root), the copy can sign | **Copy cannot sign** | - |
| Restored from backup on another phone | Unreadable already, because of the Keystore AES key | Same | Clear message and re-pairing |
| **Older data restored on the same phone** | Can sign | **Can still sign**: the key never left | Server: number reused with different content, or fewer events than acknowledged |
| Rooted phone, attacker present | Key can be stolen and used anywhere, for ever | Key can be **used** while the attacker controls the phone, not taken away | Suspend the device; attestation; patterns in the data |
| Rider lies about an event | Signs it | Signs it | The other party's confirmation, codes, place and time |
| Chip flaw (section 2.6) | - | Key may be extractable | Revocation; replace the key |

A non-exportable key answers "which phone signed this?". It does not answer "is this phone's log complete?". The sequence number, hash chain and `conflict_at` answer that, and they must stay.

**Backup settings.** From Android 12, `allowBackup="false"` stops cloud backup but **not** phone-to-phone transfer. A missing `<device-transfer>` section means everything is transferred except the cache and no-backup folders. [A13, Primary]

- Today the `expo-secure-store` plugin adds rules that include only shared preferences, except its own. The database is therefore left out, but as a side effect. [L1b, A13, Primary; conclusion inferred]
- Add our own rules that exclude everything for cloud and transfer, on both old and new Android, and test the merged manifest.
- Phone makers may offer migration tools that ignore an app's rules; Android sets conditions for these rather than forbidding them. [A6, Primary]

**Same-phone rollback** cannot be fully prevented on the phone. The cheap defence is the server: after each sync the phone knows what was acknowledged, and the server knows the last number and its hash.

## 8. How other apps fail and recover

| App or library | What goes wrong | What they do | Confidence |
|---|---|---|---|
| Proton (mail, VPN, passwords) | Keystore unstable or unusable on under 1% of devices | Detects it, tells the user, and offers to **continue without it** or log out | Primary [F1] |
| Google Tink | Its source calls the Keystore "somewhat unreliable" | Self-test on every key; waits a random moment and retries once | Primary [L8] |
| Signal | Key read fails | Tries a second time, then crashes rather than continue with wrong data | Primary [L12] |
| Stytch (sign-in service) | Keystore not reliable on some phones | Checks reliability before enrolling and refuses by default. Fallback must be chosen by the developer | Primary for its own product [F2] |
| Standard Chartered Kenya | New phone | Registering the security key on a new phone switches the old one off. One phone at a time | Primary [F3] |
| Absa Kenya | App reinstalled | Customer activates authentication again | Primary [F4] |
| KCB, NCBA | New phone or reinstall | Branch visit, or a call or visit for identity checks | Secondary (summary) [F5] |
| M-PESA app | New phone | First sign-in over Safaricom mobile data with the SIM in the phone. Said to work on one device at a time | Secondary (summary) [F6] |
| Google Wallet transit tickets (Motics) | Phone lost | Issuer unlinks the ticket. The old certificate is revoked and moves are limited | Primary [F7] |
| First Bus (UK) | New phone | Log in on the new phone and start a ticket transfer. One phone per account | Primary [F8] |

Not found: a public post-mortem from any bank or mobile-money service about lost Keystore keys.

**The shared pattern:** the key is replaceable and identity is re-proved by another route. One phone is active at a time, and moving revokes the old one. Nobody recovers the old key.

**For our riders** [Recommendation]
1. App finds the key gone. It keeps the database, blocks new signing and says plainly: "This phone must be paired again. N hand-overs are not sent yet."
2. **Signed events do not need the key.** If the database still opens, send them first; their signatures stay valid.
3. Rider proves identity by phone code plus a supervisor or point agent. A phone code alone is weak against SIM swap.
4. The server marks the old device record `KEY_LOST` at its last number and creates a **new** device record with a new key, starting at 1. The old record accepts only events signed before the loss, for review.
5. Paper entry covers the gap. Target: rider working again within 10 minutes. Count these events by phone model.

Do not reuse the device id with a new key. The chain would then contain two keys, and a stolen session could look like a repair.

## 9. Recommendation

### 9.1 First release

1. **Our own small Kotlin module** in the first build: P-256, sign only, no user authentication, created on the phone.
2. **Ladder:** StrongBox if declared and it passes the self-test; otherwise TEE; otherwise software. Use the TEE by default even on phones with StrongBox if tests show unacceptable delay.
3. **Verify every signature in software before commit**, and retry up to twice.
4. **Lower `s` in our code**, tested with the shared vectors.
5. **Move the small secrets** (database key, verifier key) into the same module, or at least apply the four steps in section 5.3. **This is needed even if hardware signing is postponed.**
6. **Attest at pairing, record, do not enforce.**
7. **Re-pairing flow** from section 8, built and rehearsed before the pilot.
8. Keep SQLite with WAL, `synchronous=FULL` and SQLCipher; add explicit backup and transfer rules.

If the module cannot be ready, ship the present Ed25519 signer with the fixes in point 5, and record those phones as `APP_MEMORY`. The server already takes both algorithms. Moving a phone up later means pairing again with a new key.

### 9.2 Later

- Policy by rung: lower cash limits or extra checks for phones on software or failed attestation, once real numbers exist.
- Play Integrity as one more signal, if distributed through Play.
- Planned key replacement (say yearly, or on a new chip flaw), with the old key signing the new one.
- StrongBox-only or a recommended phone list for high-value routes.
- User authentication only for rare acts by supervisors, never for each hand-off.

### 9.3 Fallback ladder and what the server records

| Rung | Value | Meaning | First-release policy |
|---|---|---|---|
| 1 | `STRONGBOX` | Separate secure chip | Full use |
| 2 | `TEE` | Secure area of the main chip | Full use |
| 2 | `SECURE_HARDWARE` | Android 11: hardware, type unknown without attestation | Full use |
| 3 | `KEYSTORE_SOFTWARE` | Outside the app, not in hardware | Full use, flagged |
| 4 | `APP_MEMORY` | Present signer, or a phone whose Keystore fails the self-test | Allowed only if the owner agrees; flagged |

**Store what the phone claims and what we verified in separate fields.** A phone can lie about its rung; only the attestation is evidence.

| Field | Content |
|---|---|
| `key_id`, `alg`, `public_key` | As now |
| `claimed_rung` | The phone's own report |
| `attested_rung` | From a verified chain; empty if none |
| `attestation_result` | `VERIFIED`, `FAILED_ON_DEVICE`, `BAD_CHAIN`, `SOFTWARE_ROOT`, `REVOKED`, `NOT_ATTEMPTED` |
| `attestation_chain`, `verified_at`, `verifier_version` | Raw evidence and when it was judged |
| `boot_state`, `bootloader_locked`, `os_patch_level` | From the chain |
| `manufacturer`, `model`, `chipset`, `android_api`, `app_version` | As reported; for finding bad models |
| `strongbox_tried`, `last_key_error` | Why it dropped a rung |
| `key_created_at`, `key_retired_at`, `retire_reason` | `KEY_LOST`, `REPLACED`, `REVOKED`, `PHONE_CHANGED` |

Fix the rung when the key is registered: an existing key never changes rung. Re-check stored chains against the revocation list daily. The model and chipset help diagnose faults, but with the rider's identity they are personal data: keep only what is needed.

## 10. Proving it

### 10.1 Phones

| # | Phone class | Why |
|---|---|---|
| 1 | Tecno or itel, Unisoc T606 or T612, Android 13 or later | Faulty signatures; commonest cheap class |
| 2 | itel, Unisoc SC9863A, 2 GB, Android 11 or 12 | Slowest case |
| 3 | Infinix or Tecno, MediaTek Helio | The other main chip family |
| 4 | Samsung Galaxy A0x or A1x | Largest vendor; reports of loss after patches |
| 5 | Xiaomi Redmi A or C series | Fourth vendor; aggressive background limits |
| 6 | Any phone on real **Android 11** | Keystore restart fault; rung not reported |
| 7 | A phone upgraded from Android 9 or 10 | May have no TEE or attestation |
| 8 | Google Pixel | StrongBox and network-provisioned attestation |

Buy 1 to 5 in Kenya, second-hand included. An emulator covers only the software rung.

### 10.2 Tests

| Test | Pass |
|---|---|
| Create, self-test, report rung, attest | Works, or drops a rung and says why |
| 10,000 signatures, each verified in software | All good after retries; faults counted. On a Unisoc phone, repeat at 100,000 |
| Time to record a hand-off, cold and hot phone, low battery | 95% under 500 ms [target proposed here] |
| Signature form | Raw, low `s`, accepted by the server's own verifier |
| Restart the Keystore process on Android 11 (rooted or emulator) | Nothing deleted; app recovers |
| App update from the previous release; restart; screen lock added, changed, removed; fingerprint added | Key works, log opens |
| Android upgrade and monthly patch | Same |
| Clear data; uninstall; factory reset | Clean "pair again" |
| Android's transfer and each maker's clone tool to a second phone | Second phone cannot sign and says so |
| Old data restored on the same phone (rooted) | Server detects; phone stops |
| Storage full while writing a secret and an event | No false success |
| **Battery or power cut during writes, 200 times per phone** | No corruption. Lost confirmed events counted per model, with the `/data` mount options |
| Key deleted by hand with 20 unsent events | Events sent, phone re-paired, under 10 minutes |

Cutting power needs phones with removable batteries or a bench supply. Holding the power button is not a full power cut, because the storage chip may keep power.

### 10.3 Open questions

| # | Question | Safe default | How to settle |
|---|---|---|---|
| 1 | Which phones do the riders have? | Assume Android 11, 2 GB, no StrongBox | Survey at recruitment |
| 2 | How often do budget phones in Kenya lack a TEE or attestation? | Record, do not enforce | Pilot data |
| 3 | How often is a key lost? | Plan for 1 in 100 phones a year. **This is a guess**; the nearest figure is Proton's "under 1%" | Pilot data |
| 4 | Do monthly Samsung patches lose keys that need no user authentication? | Assume possible | Test phone 4 for 3 months |
| 5 | Which chips have the Unisoc fix? | Verify every signature | Vendor bulletin, tests |
| 6 | Which cheap phones skip the flush on `fsync`? | Assume all | Read `/proc/mounts` |
| 7 | How often does the Keystore process restart on Android 11? | Assume it happens | Log it in the pilot |
| 8 | Is a phone on `APP_MEMORY` acceptable for cash on delivery? | No | Owner decides |
| 9 | JVM verifier or a Python one? | Store chains now, verify offline | Technical choice before enforcing |
| 10 | Play Store, or direct installation? | Direct works; no Play Integrity | Owner decides |
| 11 | Does "clear data" delete the key on all versions? | Treat as lost | Test |

### 10.4 What could not be verified

- Anything on a real phone. No timing, durability or recovery claim here has been tested by us.
- Attestation failure rates on budget phones, and StrongBox or TEE shares for Kenya.
- The figures in section 2.4 beyond what can be read off a chart.
- The cause and frequency of the Samsung reports. The forum refused automated reading, so only summaries were seen.
- Whether Play Integrity will stay free of charge.
- The `expo-secure-store` ignored-write case was read in source, not reproduced. The Android 11 loss was reproduced by its reporter on an emulator, not by us or by Expo.
- How maker-supplied cloning tools treat our data.

## 11. Sources

All read 2026-12-24. The date in brackets is the page's or publication's own, where shown.

**Android**
- A1 https://developer.android.com/privacy-and-security/keystore (updated 2026-12-23)
- A2 https://developer.android.com/privacy-and-security/security-key-attestation (updated 2026-12-16)
- A3 https://developer.android.com/reference/android/security/keystore/KeyGenParameterSpec.Builder
- A4 https://source.android.com/docs/security/features/keystore
- A5 https://source.android.com/docs/compatibility/11/android-11-cdd (sections 2.2.5, 9.9, 9.11)
- A6 https://source.android.com/docs/compatibility/16/android-16-cdd (sections 9.11.2, 9.16)
- A7 https://developer.android.com/about/versions/marshmallow/android-6.0-changes
- A8 https://source.android.com/docs/security/features/keystore/attestation
- A9 https://developer.android.com/reference/android/security/KeyStoreException
- A10 https://android.googleapis.com/attestation/root
- A11 https://android.googleapis.com/attestation/status (modified 2026-12-22)
- A12 https://android.googlesource.com/platform/frameworks/base/+/refs/tags/android-11.0.0_r1/keystore/java/android/security/KeyStore.java and `keystore/AndroidKeyStoreSpi.java` in the same tree
- A13 https://developer.android.com/identity/data/autobackup

**Google Play Integrity**
- G1 https://developer.android.com/google/play/integrity/verdicts
- G2 https://developer.android.com/google/play/integrity/standard and https://developer.android.com/google/play/integrity/classic
- G3 https://developer.android.com/google/play/integrity/setup

**Expo**
- E1 https://docs.expo.dev/versions/latest/
- E2 https://docs.expo.dev/versions/v58.0.0/sdk/securestore/
- E3 https://docs.expo.dev/modules/get-started/
- E4 https://docs.expo.dev/guides/new-architecture/
- E5 https://docs.expo.dev/modules/module-api/
- E6 https://docs.expo.dev/develop/development-builds/introduction/
- E7 https://docs.expo.dev/versions/latest/sdk/sqlite/

**Library source** (packages downloaded from the npm registry and read)
- L1 https://github.com/expo/expo/issues/55803 (2026-12-18, open)
- L1b `expo-secure-store` 58.0.4 (2026-12-08): `SecureStoreModule.kt`, `AESEncryptor.kt`, `withSecureStore.ts`, `secure_store_data_extraction_rules.xml`
- L2 https://github.com/animo/expo-secure-environment, 0.3.0: `SecureEnvironment.kt`, `src/index.ts`, README
- L3 https://github.com/brian7989/expo-hardware-key, 0.1.0
- L4 https://github.com/react-native-secure-sign/react-native-secure-sign, 0.0.2, and `cryptographic.rs` in the repository
- L5 https://github.com/piotr-pietras/expo-device-crypto, 1.4.0; beta statement for `expo-secure-signing`: summary
- L6 https://github.com/piroposantosdev/react-native-device-binding, 1.0.1; https://registry.npmjs.org/react-native-device-crypto, 0.1.7 (its GitHub repository returns 404)
- L7 https://github.com/android/keyattestation (v0.4, 2026-10-13); https://github.com/google/android-key-attestation (archived)
- L8 https://github.com/tink-crypto/tink-java: `AndroidKeystoreKmsClient.java`, `AndroidKeystoreAesGcm.java`, `AndroidKeystore.java`
- L9 https://github.com/tink-crypto/tink-java/issues/66 (2026-01-22, open)
- L10 `expo-sqlite` 58.0.20 (2026-12-22): `build.gradle`, changelog, vendored `sqlite3.c`
- L11 https://registry.npmjs.org/@op-engineering/op-sqlite (19.1.0, 2026-12-24)
- L12 https://github.com/signalapp/Signal-Android: `KeyStoreHelper.java`

**Research**
- R1 DroidCCT, "Cryptographic Compliance Test via Trillion-Scale Measurement", https://arxiv.org/html/2601.11745v1 (January 2026)
- R2 KeyDroid, "A Large-Scale Analysis of Secure Key Storage in Android Apps", https://arxiv.org/html/2507.07927v1 (July 2025)
- R3 Leierzopf and others, "AVBTestKeyInTheWild", https://www.android-device-security.org/publications/2025-leierzopf-spices/Leierzopf_2025_SPICES_AVBTestKeyInTheWild.pdf (2025)
- R4 Shakevsky, Ronen, Wool, https://eprint.iacr.org/2022/208 (USENIX Security 2022; abstract read)

**Storage**
- S1 https://www.sqlite.org/wal.html
- S2 https://www.sqlite.org/howtocorrupt.html
- S3 Zheng and others, FAST 2013, https://www.usenix.org/system/files/conference/fast13/fast13-final80.pdf (first page read)
- S4 https://www.zetetic.net/sqlcipher/design/ and https://www.zetetic.net/sqlcipher/performance/
- S5 https://docs.kernel.org/filesystems/f2fs.html
- S6 `fstab.hardware` in https://android.googlesource.com/device/google/coral/, `/redbull/` and `/sunfish/` (branch `main`)

**Vendor faults**
- V1 CVE-2025-31719, https://cveawg.mitre.org/api/cve/CVE-2025-31719 (2025-11-11)
- V2 https://docs.samsungknox.com/admin/knox-platform-for-enterprise/kbas/kba-680-certificates-missing-after-updating-samsung-devices/
- V3 https://techcommunity.microsoft.com/t5/intune-customer-success/known-issue-missing-certificates-after-updating-samsung-work/bc-p/3115153/highlight/true (2022-01-20)
- V4 https://forum.developer.samsung.com threads 5917, 31863 and 35942 (summary; dates not seen)

**Kenya and general**
- K1 https://gs.statcounter.com/vendor-market-share/mobile/kenya (November 2026)
- K2 https://gs.statcounter.com/android-version-market-share/mobile/kenya (November 2026)
- K3 https://techweez.com/2023/08/16/best-smartphones-under-15k-kenya/ (2023-08-16)
- K4 https://techweez.com/2024/08/14/best-budget-smartphones-kenya-2024/ (2024-08-14)
- K5 https://doridori.github.io/android-security-the-forgetful-keystore
- K6 https://bayton.org/android/android-enterprise-faq/key-attestation-root-certificate-change/ (2026-04-11)
- K7 https://github.com/GrapheneOS/Auditor/issues/183 and https://github.com/crdroidandroid/issue_tracker/issues/1192 (summary)

**How others recover**
- F1 https://proton.me/support/android-keystore-issues
- F2 https://stytch.com/blog/android-keystore-pitfalls-and-best-practices/
- F3 https://www.sc.com/ke/help/standard-chartered-mobile-key/
- F4 https://absabank.co.ke/security-centre-and-fraud-awareness/absas-security
- F5 https://ke.kcbgroup.com/images/ways-of-banking/New_KCB_App_Frequently_Asked_Questions.pdf and https://ke.ncbagroup.com/faqs/upgrade-from-ncba-mobile (summary)
- F6 https://thekenyatimes.com/explainers/how-safaricom-users-can-transition-from-the-old-m-pesa-app-to-my-one-app/ and https://paybillke.com/guides/new-mpesa-app-2026 (summary)
- F7 https://developers.google.com/wallet/tickets/transit-passes/qr-code/motics/move-unlink-flow
- F8 https://www.firstbus.co.uk/help-and-support/how-do-i-transfer-my-tickets-new-phone

**Refused or unreachable, not worked around:** ke.ncbagroup.com (403), Safaricom's M-PESA app manual (403), iledefrance-mobilites.fr (403), smartprix.com (403), thekenyatimes.com (403); forum.developer.samsung.com, KCB's FAQ file, ruter.no and bam-ticketing.freshdesk.com (404 to automated reading); utsonmobile.indianrail.gov.in (timed out).
