# Research 12: locker hardware dossier

Compiled 2026-12-24 for whoever chooses, builds and fields the first batch of locally built lockers (ADR 0005), and for the authors of the lock adapter, controller firmware (P45) and simulator (P32). Desk research on public pages only. **No hardware was bought, opened or tested, no supplier was contacted, and no quote was requested.** Not legal, electrical or structural advice.

**All sources were read on 2026-12-24.** Source ids such as [L1] resolve to URLs and document dates in section 15.

| Tag | Meaning |
|---|---|
| **C** | Confirmed: the page or PDF was opened and the claim read there |
| **CV** | Confirmed as a *maker's or seller's claim*. The document says it; nobody independent was found to have tested it |
| **S** | Secondary: a search-engine summary only, or a page that refused to open. Not confirmed |
| **A** | Assumption: our reasoning, arithmetic or design choice |
| **Not found** | Searched, nothing located |

A price tagged C means a listing showed that price on 2026-12-24. It is not a quote. KES 130 = USD 1.

## What could not be verified

1. **No public failure rate for parcel lockers, locks or lock boards exists that we could find**, in English, German, Polish, Czech, Russian, Ukrainian or Chinese. Every failure rate used in planning is an assumption until the pilot measures it.
2. **No official protocol document for Kerong or Winnsen boards was found.** The frames published by third parties conflict (section 2.3).
3. **Whether the Communications Authority (CA) requires the finished locker to be type approved when its modem is already approved.** No CA text answers this.
4. **Whether KEBS requires a Standardization Mark on lockers we build and run ourselves**, and against which standard. The KEBS site could not be opened.
5. **The cost of the steel cabinet.** No Kenyan price for 1.2 or 1.5 mm sheet, and no fabricator quote. It is the largest line in the bill of materials and the weakest.
6. **Mains quality at a Kenyan site.** No published count of sags, swells or surges. The legal low-voltage limit is in a code that refused to open.
7. **Lightning ground-strike density** for any Kenyan city, and any figure at all for Nairobi or Mombasa.
8. **Kenyan IoT SIM, private-network and static-address prices.** Operators publish none.
9. **SD card and eMMC behaviour in power cuts.** Studies exist for SSDs only.
10. **Kenyan accessibility dimensions, wiring rules on earth-leakage breakers and earth resistance, and adoption of IEC 62368-1 or IEC 60529 as Kenya Standards.**
11. **Prices of motorised latches and sunlight-rated scanners.**
12. All cabinet temperatures, wind-overturning figures and battery sizes here are our calculations, not measurements.

Of the sources that carry the reference design, these were opened a second time to check the reading: [B1] [B2] [B10] [B11] [L1] [L9] [M1] [K1] [K2] [K6] [K11] [C1] [D1] [D4] [D9] [N1] [P1] [P4] [T1] [X1] [X2] [X3] [X4] [Z1] [F1]. The SGS page [K4] was read once; it refused the second visit. The common tariff [T3] did not load the second time. The two wiring-guide pages [P11] [P12] also refused a later visit.

## 0. What changes the build

1. **The same reply bytes mean opposite things on two boards of one protocol family.** `8A 01 01 11 9B` is "opened" on a Kaisheng board and "failed, still locked" on a LockIT board. It is also identical to the unlock command, so an echo on the bus looks like a result. [B1][B2, C]
2. **A lost reply is not a failed unlock.** Read the door state before any retry. With one feedback switch per door, "lock did not move" and "switch is broken" cannot be told apart. The design needs a second door switch and a pulse-current measurement (section 2.6).
3. **The signing algorithm is a part choice.** The common ATECC608B chip and Infineon's parts sign with ECDSA P-256 only. Ed25519 needs NXP SE050/SE051 or ST STSAFE-A120. The repository does not yet name an algorithm: carry `alg` and `key_id` on every signature and accept P-256. [D1-D6]
4. **A child can fit in a large compartment.** In the UK in 2025 a child's oxygen fell dangerously in a locker with no vents [X3, C]. Doors of the L size (37 cm high, about 99 litres) need vents and a mechanical inside release, and should not ship until both are tested.
5. **Type approval is on the critical path.** CA's own form says sample testing may take up to six months [K1, C]. Start before the cabinet design is finished.
6. **Colour and shade decide whether the electronics survive**, more than cooling does. Our model puts a controller bay in Mombasa sun at about 50 °C in weathered white and 72 °C in dark grey (section 6.2, A).
7. **The bill of materials in research 04 is too low.** Our figure is USD 2,330 to 4,260 a unit before freight and duty, about USD 2,760 to 5,070 landed, against USD 1,150 to 3,510 (section 10.4, A on listed prices).
8. **Build the cabinet here, import the electronics.** For the year from 1 July 2026 Kenya charges 45% duty on finished metal furniture and 0% on lithium batteries [T1, C].
9. **Fail-secure locks and a power cut leave parcels shut in.** Every unit needs a keyed mechanical release that works with no power and no software.

## 1. Lock mechanisms

### 1.1 The three families

| | Solenoid spring latch | Motorised latch | Electromagnetic (maglock) |
|---|---|---|---|
| Action | A pulse pulls the latch; the door springs open and relatches when pushed shut | A small motor turns a cam; an on-board chip times it | Holds a steel plate while powered |
| Typical draw | 24 to 29 W for under a second | 2 to 7 W for about a second | About 6 W **continuously** per door |
| Power lost | Stays locked (fail secure) | Stays locked (models read) | **Opens** (fail safe) |
| Typical feedback | One switch | Two or three separate signals on better models | Bond sensor on some |
| Weak point | Jams when a full compartment pushes on the door; coil burns if held on | Price, slower, controller chip | 24 doors draw 12 A and all open in a blackout |
| Fit | **Default for S and M doors** | **Candidate for L doors and hard-used sites** | **Rejected**, except as KEBA's idea in section 9.4 |

Table is A, built on the parts below. A US government bulletin defines the terms: *fail safe* means unlocked when power is absent, *fail secure* means locked when power is absent [L10, C]. A bistable solenoid keeps whichever state it was in, so it is neither: a cut just after "unlock" leaves the door unlocked (A).

### 1.2 Parts with published figures

| Part | Electrical | Limits | Feedback | Tag |
|---|---|---|---|---|
| **Kerong parcel-locker latch** | 12 V 2.4 A or 24 V 1.2 A | "500000 times"; -20 to +60 °C; door 0.5 to 10 kg | One detection switch; emergency release | CV [L9] |
| XG-07H solenoid latch | 12 V 2 A | **Energise 1 to 3 s only**; 300,000 cycles | Not stated | CV [L2] |
| LY-2454 solenoid latch | 12 V 3 A or 24 V 2 A | 0 to 5 s; about 10 cycles a minute at most | Not stated | CV [L3] |
| DFRobot FIT0620 | 9 to 12 V 1.5 A | 735 N holding; "over 500k" | One signal; manual release | CV [L4] |
| **Euro-Locks 3793 motor latch** | 12 V, 300 mA maximum, 1.4 mA standby | 60,000 cycles; pull-out 3,000 N; **opens under loads up to 150 N** | **Latch present, locked, latched**; key and cable override | CV [L1] |
| **Southco R4-EM-9 motor latch** | 12 to 24 V, under 500 mA at 12 V | Cycles and temperature not in the sheet | **Separate latch and door status** | CV [L5] |
| dormakaba ML100 | 12 to 28 V, 165 mA | -10 to +45 °C | **Separate lock and door contacts** | CV [L6] |
| Seco-Larm E-941SA-600 maglock | 12 V 500 mA continuous | 272 kg holding; -10 to +55 °C | Bond sensor relay | CV [L7] |

- The Euro-Locks part is the only one found with a published release-under-load figure.
- Two of these stop at 45 or 50 °C, which a sun-heated cabinet can exceed (section 6.2).
- Cycle life is not the constraint. At four openings a day, a door makes 1,460 a year, so 60,000 cycles is about 40 years (A). Expect failures from alignment, water, wiring and heat.

### 1.3 Lock state against door state

These are different facts and most cheap latches report only one:

- **Lock (hook) state**: is the mechanism holding the striker?
- **Door state**: is the door in its frame?

With one switch on the hook, a door pushed shut but not caught, and a door standing wide open, can read the same (A). On the Euro-Locks part, "latched" is always low when the latch is unlocked, so its signals are related, not independent [L1, C]. **Fit a separate door switch on every door, wired to a different board from the hook switch** (A), so that one failed board cannot take both signals.

### 1.4 Failure modes

| Failure | What the controller sees | What to do | Basis |
|---|---|---|---|
| Overfilled compartment pushes on the door | Normal pulse current, no movement | Ask the user to push the door in, then pulse again; choose latches rated under load | Rating C [L1]; rest A |
| Striker misaligned, door rubbing | Slow or intermittent opening | Slotted brackets, levelling feet, check after transport and after anchoring | C, repair guide [F2] |
| Voltage drop on a long or thin wire | Works alone, fails when hot or when several fire | 18 AWG wire; one door at a time. At 2.4 A over 6 m the drop is about 0.6 V in 18 AWG and 2.4 V in 24 AWG | A |
| Burnt coil | No pulse current | Cap the pulse in hardware. Makers warn against long energising | C [L2][L3] |
| Welded relay | Current continues after the pulse | Independent cut-off of the lock supply. A plain diode across a *relay* coil slows release and can lead to contact welding | C [L8]; cut-off is A |
| Shorted lock or wire | Board reports a short, or a fuse blows | One fuse per channel group | C [B1] |
| Stuck switch | State never changes over several openings | Mark suspect, raise a ticket, rely on the second switch | A |

**Pulse rule (A):** 500 ms by default, 1 s hard limit, at most three attempts, then rest. A Kerong distributor manual gives 500 ms for solenoid and 1,000 ms for motor locks [B4, C]. The research bench uses 600 ms, which fits.

## 2. RS-485 lock boards

### 2.1 Boards found

| Board | Doors | Protocol and check | Address | Serial | Output | Status |
|---|---|---|---|---|---|---|
| LockIT | 24 | `8A/80/82`, XOR | Switches; "up to 11 boards" and "1 to 99 devices" in the same manual | 9600 8N1 | not stated in this manual | 0 = open, 1 = closed ("standard" type) |
| Kaisheng LCM05-24-396FB | 24 | `8A/80/81/82`, XOR | Buttons, 1 to 99 | **115200** 8N1 | under 3 A | 1 = open; **a button inverts it** |
| Kaisheng LCM01-24-254 | 24 | Same family | Buttons, 1 to 15 | 9600 | not noted | 1 = open |
| Kaisheng LCM02-24-5557 | 8, 12, 24 | `FF` header, XOR | Buttons | not found | not noted | Reply gives the state **before** opening |
| Kerong CU16, CU48 | 16, 48 | Not published | 0 to 9 | not stated | 0.2 to 3 A | CU16 has separate occupancy inputs; pulse settable 0 to 24,000 ms |
| Dingchang DC-12, DC-24 | 12, 24 | `DC` header, 8-bit sum | Switches or buttons | 9600 | 3 A | 150 ms pulse (DC-24) |
| Voung / Anyan | 12, 25, 36 | `WKLY` header, XOR | 0 to 254 | 9600 | 3 A | **0 = open**; settable; 200 ms pulse |
| Winnsen 16-door | 16 | `90 .. 03`, **no check at all** | 1 to 255 | 9600 | not stated | 1 = open (third-party code) |
| Eboxlock AL2448 | 24 | "Open protocol", not published | not stated | not stated | 4 A | "Door status" |
| **Waveshare 8-relay, 8-input (D)** | 8 | **Modbus RTU, CRC-16, published** | 1 to 255 | 9600 8N1, settable | relay | Relays **and 8 inputs** |
| Waveshare 32-relay | 32 | Modbus RTU, CRC-16, published | 1 to 255 | 9600 8N1 | relay, up to 10 A at 30 V DC | Relay state only, no door feedback |
| Eletechsup N4D3E16 | 16 + 16 inputs | Modbus RTU | 64 | 9600 | **300 mA: too weak for a latch** | 16 inputs |

Sources: [B1] to [B12]. All CV except Winnsen, whose frames come from an integrator's code [B8]. **No board found documents separate hook and door status for each door.**

Voung's open command can carry an order number that comes back unchanged. It was the only board found that ties a reply to one request [B7, CV].

Research 04 gave the LockIT output as 1 to 2 A. If that holds, it is below the 2.4 A a Kerong latch draws at 12 V: do not pair them.

### 2.2 The `8A` family trap

| Frame | Kaisheng [B1, C] | LockIT "standard" [B2, C] |
|---|---|---|
| Unlock door 1 | `8A 01 01 11 9B` | `8A 01 01 11 9B` |
| Reply `8A 01 01 11 9B` | **opened** | **failed, still locked** |
| Reply `8A 01 01 00 8A` | **failed** | **opened** |
| Reply `8A 01 01 22 A8` | lock short circuit | not documented |
| Open all | door byte `FF`: `8A 01 FF 11 65` | door byte `00`: `8A 01 00 11 9A` |
| Query one | `80 01 01 12 92` | `80 01 01 33 B3` |
| Query all | `80 01 00 33 B2` | `80 01 00 33 B2` |
| Query-all reply | 4 state bytes, 1 = open | 3 state bytes, 1 = closed |
| Header `82` | firmware version or board id | unsolicited door event |

Checksums were recomputed and match. LockIT also sells a "custom" type with the reply meaning reversed. On the Kaisheng board, double-clicking the open-all button changes the feedback polarity, and holding it cycles every lock [B1, C]. **A technician can invert or open every door by accident.** Record polarity per board at commissioning, store it with the board's identity, and put boards behind the tamper switch.

### 2.3 Other frames, and what not to build from

- **Waveshare Modbus**, pulse relay 1 for 500 ms: `01 05 02 00 00 05 0C 71`. Address `0x0200` upwards is "flash on" in units of 100 ms. The board ends the pulse, not the master. Read eight inputs: `01 02 00 00 00 08 79 CC`. [B10, C; checksums recomputed]
- **Never use plain "on" (`0x0000`) for a lock**: if the bus dies before "off", the coil stays energised (A). The flash value can reach 55 minutes, so clamp it in the driver. Address 0 is broadcast: block it. "Linkage" mode lets an input drive its own relay, so a door switch could fire a lock: confirm the mode is "normal" at commissioning.
- **Dingchang DC-12**, open door 1: `DC 02 01 10 01 01 13` [B6, CV]. Its manual contradicts its own examples. Capture real replies.
- **Winnsen**, open: `90 06 05 <station> <lock> 03` [B8]. With no check, one flipped bit turns "open 5" into a valid "open 1, 4, 7 or 13".
- **Kerong**: one third-party program sends `02 00 00 61 03 66` [B9]; another page gives `02 addr 4F lock chk 03` (research 04). They conflict. **Do not write a driver from either.** Get the document with the sample.

### 2.4 Bus rules

| Topic | Rule | Source |
|---|---|---|
| Shape | One daisy chain, no star, very short stubs | [M2][M3, C] |
| Length | About 1,000 m at 9600 baud. A cabinet needs a few metres | [M1, C] |
| Termination | At the **two ends only**, never more than two. TI: 120 Ω. Modbus: 150 Ω, or 120 Ω with 1 nF where biased | [M1][M2, C] |
| Biasing | One place only: pull-up on D1, pull-down on D0, 450 to 650 Ω | [M1, C] |
| Why bias | A terminated idle bus sits near 0 V, where older receivers read noise. Newer parts such as THVD1450 read idle, open and shorted as a steady high | [M4][M5, C] |
| Common wire | A third conductor is required, tied to earth at one point | [M1, C] |
| Loads | 32 unit loads; 1/8-load parts allow up to 256 nodes | [M2, C] |
| Surge | Suppressor diodes with a stand-off of 12 V or more, plus 10 to 20 Ω series resistors | [M6, C] |
| Timing | Frames separated by 3.5 characters (about 4 ms at 9600; fixed 1.75 ms above 19200) | [M1, C] |
| Timeout | "1s to several second at 9600 bps" | [M1, C] |
| Broadcast | Address 0, **no reply is ever sent** | [M1, C] |

The distance is electrically easy. The real threats inside a cabinet are ground shift from lock current, coil noise and loose connectors (A). Run lock power separately from the data pair and use an isolated transceiver.

**Check strength (our computation).** For two flipped bits in an unlock frame, XOR misses 80 of 780 cases; ten of those are a valid unlock for another door or board, such as `8A 01 03 11 99`. CRC-16 missed 0 of 2,016. Random corruption passes an 8-bit check once in 256 and CRC-16 once in 65,536.

### 2.5 A noisy or cut bus

| Fault | What is seen | Response |
|---|---|---|
| Cut pair | Boards beyond the cut stop answering | The first silent address locates the cut |
| Shorted pair | Every board silent | Whole-bus fault: stop unlocking, use the second bus |
| Command lost | No reply, nothing moved | Read status, then decide |
| **Reply lost** | No reply, **door did open** | Same: read status first |
| Command corrupted but passes the check | **Another door opens** | Read **all** doors after every unlock |
| Two boards with one address | Both fire; replies collide | Add boards one at a time at commissioning |
| Board resets during the pulse | No reply; pulse may be cut short | Separate logic supply |
| Local echo | Own command read back | Turn echo off or discard the bytes sent |
| Unsolicited `81` or `82` frame | Arrives where a reply is expected | Match header, address and door; turn reports off if possible |
| Idle noise | Stray `00` or `FF` bytes | Flush before sending; resynchronise on a full valid frame |

All A, from the rules above, except the unsolicited frames [B1][B2, C]. An integrator reports replies slower than 500 ms and timed-out unlocks that had fired (research 04, confirmed there). **A Modbus exception reply is an answer**: the board is alive and refused. Do not count it as silence.

### 2.6 "Lock did not move" against "no answer"

Four signals are needed (design, A):

- **R**: a valid reply matched to the request
- **I**: lock supply current during the pulse; one shared sensor is enough because one door fires at a time
- **H**: hook switch
- **D**: separate door switch on another board

| R | I | H | D | Conclusion | Tell the user |
|---|---|---|---|---|---|
| yes | normal | moved | open | **Opened** | Take your parcel |
| yes | normal | moved | closed | Released, door stuck or not yet pulled | Pull the door |
| yes | normal | not moved | closed | **Lock did not move** | Push the door in; retry |
| yes | normal | not moved | open | **Hook switch failed**, door is open | Take your parcel |
| yes | none | not moved | closed | Coil, wire or driver open | Door out of service |
| yes | too high, or continues | any | any | Short or welded output: **cut lock supply** | Door out of service |
| **no** | normal | any | open | Reply lost, **command worked** | Take your parcel |
| **no** | normal | not moved | closed | Pulse fired, lock did not move, reply lost | Push the door in; retry |
| **no** | none | no change | no change | **No answer** from the board | Please wait |
| **no** | not known | not readable | not readable | **Outcome unknown** | Never say "failed" |
| none sent | - | moved | open | Forced, manual release or stray command | Alarm |

Rules: never turn a timeout into "closed" or "failed". Wait at least 1 s, read state, and pulse again only if the door is still closed. Wire switches so a cut wire reads "open or fault", never "closed". `OUTCOME_UNKNOWN` in the plan stays a real state, resolved only by a reading or a person.

## 3. Controller

### 3.1 Linux board or microcontroller

| | Industrial Linux gateway | Microcontroller plus modem |
|---|---|---|
| Idle energy | 2.88 W = about 69 Wh a day [C1, CV] | About 0.3 W = 7 Wh a day (A) |
| Screen, database, TLS, diagnostics | Easy | Hard |
| Power-cut safety | Must be engineered | Smaller, easier to reason about |
| Update size | Tens to hundreds of MB | 1 to 2 MB |
| Boot after power returns | Tens of seconds | About a second |
| Skills | Ordinary | Embedded C |

**Verdict (A): the plan's lean to a small Linux board holds** for a mains site with a screen, with one addition: a very small independent supervisor that watches a heartbeat, can cut the controller's and modem's power, and limits lock pulses in hardware. **Keep code checking and the used-code list in one processor only**; two copies will disagree. If the screen is dropped and the site is solar, the microcontroller wins because it needs about a tenth of the energy.

| Option | Facts | Price |
|---|---|---|
| **Seeed reComputer R1000** (CM4) | 3 isolated RS-485; clock with coin cell; hardware watchdog; optional supercapacitor and TPM; -30 to 70 °C; 9 to 36 V; produced until at least December 2030 [C1, CV] | R1025-10 (4 GB, 32 GB): USD 297; page warns of a further USD 20 to 80 rise [C2, C] |
| Revolution Pi Connect 5 | Isolated RS-485 on most variants, TPM; two watchdogs, **off by default**; +60 °C maximum and not at full load; available until at least 2036 [C3, CV] | From EUR 630 ex VAT [C4, C] |
| Bare Raspberry Pi CM4 | -20 to +85 °C, about 2 W idle, production until at least January 2034 [C5, CV]. Needs a carrier with isolation, clock and watchdog | 1 GB with 8 GB storage USD 66.25; 4 GB with 16 GB USD 115 (July 2026) [C5, C] |
| Raspberry Pi 4 | Rated 0 to 50 °C ambient [C6, CV]: **too low for this cabinet** | Sold out at both Kenyan shops checked [C7, C] |
| ESP32-S3 | Common 8 and 16 MB extra-memory versions are rated only to 65 °C [C8, CV] | About KES 1,400 to 1,650 (S) |

Memory prices drove several Raspberry Pi rises in 2026 [C9, C]. Write the software to fit in 1 or 2 GB.

### 3.2 Device key

Two different keys are involved and they must never be the same value: a **signing key** for the event log and an **HMAC key** for code verifiers.

| Part | Ed25519 | P-256 | HMAC with stored key | Note | Source |
|---|---|---|---|---|---|
| ATECC608B | **No** | Yes | Yes | 2 counters, 400,000 writes | [D1, CV] |
| NXP SE050 / SE051 | **Yes** (SE051 lists the curve family) | Yes | Yes | Up-only counters | [D4][D5, CV] |
| ST STSAFE-A120 | **Yes** | Yes | Yes | One-way counters | [D6, CV] |
| Infineon Trust M | No | Yes | Yes (V3) | P-256 in about 60 to 65 ms, HMAC about 90 ms | [D3, CV] |
| TPM SLB 9672 | No | Yes | Yes | The R1000's optional TPM is the older SLB 9670, whose algorithms were not fully read | [D2, CV] |
| ESP32-S3 | No | No, in hardware | Yes | Signs with RSA only | [D7, CV] |

- **Attacks.** Researchers read secret *data* slots of the ATECC608B with a laser in 2022, taking secrets from three hardware wallets [D8, C]. An HMAC key would sit in such a slot; the P-256 signing key was not shown vulnerable (A on the first point).
- **What a chip does not do** (A): software running on a stolen controller can still ask the chip to sign or compute. At 90 ms each, all million six-digit codes for one grant take about 25 hours. So keep one key per locker, short expiry, and lockout counters.
- **Speed matters at the keypad** (A). Checking two codes for each of 24 grants is 48 operations, over 4 s at 90 ms. The phone-suffix selector cuts it to two. If the HMAC runs in a chip, the suffix must select the grant first.
- Bind one chip counter to a signed log checkpoint, so that restoring an old disk image shows (A). Count checkpoints, not every event: at 2,000 a day, 400,000 writes last about half a year.

### 3.3 Clock

- An uncompensated crystal at 60 to 70 °C loses about 2 to 3 minutes a month (A, from the RV-3028 curve [D10]). A compensated RV-3032 is specified at ±2.5 ppm from -40 to +85 °C [D9, CV], about 6.5 s a month.
- Backup cell: Panasonic's CR2032A is rated to 125 °C [D11, CV]. For its standard CR2032, Panasonic says to consult it at 70 °C and above [D12, CV].
- Time from the mobile network has 1 s precision, is not sent by every operator, and has been spoofed with cheap equipment [D13, C, 2016]. Kenyan operators' behaviour: not found.
- **Rules (A):** take time from our own server over TLS; treat network time as a hint; never go back past the last logged event; if the clock reports it stopped, mark time untrusted. Store boot count and time since boot in every event.

### 3.4 Watchdog

A watchdog fed by the operating system proves only that the operating system is alive. Rules (A):

1. The locker program feeds the external watchdog, and only if the lock bus answered recently, a test write reached storage and the keypad loop ran.
2. **Never make network contact a condition**, or an outage becomes a reboot loop.
3. The watchdog cuts **power**, not just reset; hung modems and storage may need it.
4. After 3 to 5 resets in an hour, start a minimal mode: codes and log only.
5. Log every reset cause.

True windowed parts exist, such as TI TPS3430 [D14, CV]. Raspberry Pi's built-in watchdog reaches about 15 s [D15, C].

### 3.5 Storage that survives power cuts

- 13 of 15 SSDs misbehaved under injected power faults [D16, C, measured]. Equivalent SD or eMMC studies: not found.
- **SQLite** in write-ahead mode is durable only with `synchronous=FULL` [D17, C]. A real corruption bug affects versions up to 3.51.2 when two connections write at once; fixed in 3.51.3, 3.50.7 and 3.44.6 [Z1, C]. Pin the version and use one writer.
- Raspberry Pi modules are moving from MLC to TLC flash [D18, C]. Do not assume next year's board has the storage tested today.
- **Wear is not the problem.** 5,000 events a day at 32 KB each with tenfold amplification is about 6 TB in ten years (A). An industrial 8 GB card states 36 TB for small random writes [D19, CV]. System logs, telemetry and swap are the risk: keep them in memory.
- FRAM suits attempt counters and last state: 10^14 cycles, 10 years at 85 °C [D20, CV]. Keep two copies, each with a sequence number and check.

**Log order (A).** Append and sync "code accepted, opening door N" **before** the pulse, then append the outcome. At start, a damaged last record is a normal power cut: set it aside, truncate, log the recovery. A damaged record in the middle, or a broken hash chain, is corruption or tampering: start a new segment and raise an alarm.

**Acceptance test (A):** at least 1,000 random power cuts per storage part and firmware version, during writes and updates, then check sequence, hashes and database.

### 3.6 Update and rollback

| Tool | Relevant fact | Source |
|---|---|---|
| **RAUC** | Signed bundles, two system slots; with small changes about 10% of the bundle is downloaded (project's own observation) | [D21, C] |
| Mender | Delta updates need the paid Enterprise plan | [D22, C] |
| U-Boot boot counter | Falls back after N failed boots. **If no fallback command is defined it stops at a prompt** | [D23, C] |
| MCUboot, ESP-IDF (microcontrollers) | Test image must confirm itself or it reverts | [D24][D25, C] |

- A 200 MB image is about 20 MB per small update with RAUC (A).
- Raspberry Pi secure boot is permanent once fused; losing the key ends updates. No protection against downgrading our own system image was found in its documents [D26, C].
- **Rollback and anti-rollback conflict.** Keep a separate *security version* and raise it only in a later release, after the fix has proved itself (A).
- **Before committing an update (A):** storage writes and syncs; the old log opens and verifies; the key signs; the clock is sane; every board answers a *status* query, with no door fired; the keypad works. If the network is down, stay provisional and keep serving. Never update with a door open.

## 4. Power

### 4.1 Mains

- A Kenya Power contract document (2014) gives 415/240 V, 50 Hz, with -15% to +10%: 204 to 264 V [P2, C]. The same line also prints ±6%, which conflicts. The binding Distribution Code refused to open.
- **264 V is exactly the top of the input range** of common DIN supplies such as Mean Well DRC-100 (90 to 264 V) [P1, CV]. Fit an over- and under-voltage relay in front. The HLG-100H accepts 90 to 305 V but has no battery function [P3, CV].
- No Kenyan count of sags or swells was found. Log mains voltage at every site from day one.
- The DRC-100A gives 13.8 V with a battery port, and relay contacts for "AC OK" and "battery low" [P1, C]. Its battery-low signal comes below 11 V, when a lithium iron phosphate (LiFePO4) pack is nearly empty. **Measure battery current instead** (A).

### 4.2 Battery size for a stated day

**Lock energy is negligible.** One pulse at 12 V, 2.4 A for 0.5 s is 14.4 J. At **60 door opens a day** (24 parcels in, 24 out, 12 retries and service) that is 0.24 Wh; at 200 it is 0.8 Wh. The standing load decides everything.

Battery needed at 12.8 V, allowing 80% discharge, 80% of capacity left at end of life and 90% conversion (A):

| Average load | Mean outage, 3.23 h | 24 h | 72 h |
|---|---|---|---|
| 14.5 W (research 04 budget, with camera and lit screen) | 6 Ah | **47 Ah** | 142 Ah |
| **8 W (reference design, section 12)** | 4 Ah | **26 Ah** | 78 Ah |
| 5 W (microcontroller-led or mostly asleep) | 2 Ah | 16 Ah | 49 Ah |

A 12 V 100 Ah pack runs the 8 W design for about 92 h at end of life. **It is also the common retail size here**: KES 30,000 in stock at a Nairobi shop [P4, C], KES 24,499 to 35,500 on a marketplace [P5, C], and KES 19,999 in a classified advert [P6, C]. No 50 Ah listing could be opened. The mean outage is from research 06.

**Heat ages it.** Cells stored for about 42 months lost roughly 16% at 40 °C, 33% at 47.5 °C and 50% at 55 °C [P7, C, measured, read from a chart]. Mount the pack low, on the shaded side, away from the supply. Plan to test yearly and replace around year four (A).

### 4.3 Solar

Global Solar Atlas model, best tilt, worst month [P8, C, modelled]: Nairobi 3.1, Mombasa 3.7, Kisumu 4.5 kWh per kWp per day. The 8 W design uses 192 Wh a day, so with 75% system efficiency it needs about 83, 69 and 57 Wp before shade (A). Double it for walls, trees and dust. **Feasible as a supplement at open sites; do not depend on it in the first batch.** Panel theft is reported in several counties (S).

### 4.4 Brown-out

- The Quectel EC25 guide requires a supply of at least 2 A that never dips below 3.3 V, and says not to cut power while the module runs, to avoid damaging its flash [P9, CV]. The supervisor needs early warning and a clean shutdown.
- Supply hold-up of 16 to 50 ms covers a flicker only. Keep the battery permanently on the DC bus so that mains loss is a non-event.
- **Rules (A):** separate the logic supply from the lock supply; never fire a lock below its minimum voltage; hold reset until voltage is good.
- **Shedding order (A):** screen light, scanner, then longer heartbeat, then modem on a schedule. Refuse **new deposits** at about 40% and keep **pickups** running to the end.

### 4.5 Surge and lightning

- Kakamega, Kisii and Kisumu are among the most active areas on a published map; Nairobi is outside its edge. Rough readings run from about 25 to 40 total flashes per km² a year by satellite to 80 to 190 by ground network [P10, C; values read from colours]. These are total flashes, not ground strikes, so do not use them for a formal risk calculation. Kenya Power design data allows for up to 180 thunderstorm days a year [P2, C].
- **Protection (A unless cited):** a Type 2 surge protector with a remote status contact wired to the controller; Type 1+2 where fed by overhead line; its own fuse [P11, C]; total connecting leads under 50 cm [P12, C]; a gas-tube arrestor on the antenna cable; every steel column bonded to one earth bar.
- 10 Ω is the earth resistance required for lightning protection systems under IEC 62305 [P13, C]. Use it as the target, measured and recorded at each site. A Kenyan figure for small customers was not found.

## 5. Connectivity

### 5.1 Bands and modules

| Network | LTE bands seen by a roaming provider [N1, C] |
|---|---|
| Safaricom | B3, B20 |
| Airtel | B20, B1, B3, B41 |
| Telkom | B20 |

- **B20 and B3 are mandatory.** The regulator's own band list could not be downloaded.
- 2G and 3G: no Kenyan switch-off order or date was found; 2G subscriptions fell 27% in a year [N2, C, press]. Use them only as fallback.
- **Do not design on LTE-M or NB-IoT.** The same roaming table lists neither for Kenya. A 2022 article says Safaricom NB-IoT served meters [N3, C]; present coverage is unknown.
- Kilobytes of traffic need only a Cat 1 module.

| Option | Facts | Price |
|---|---|---|
| **Teltonika RUT241 router** | Enclosed, external antennas | KES 30,800 ex VAT in Kenya [N4, C] |
| Teltonika TRB145 (LTE Cat 1 to RS-485) | Enclosed gateway | KES 20,000 ex VAT [N4, C] |
| SIMCom A7670E module | Cat 1, B1/3/5/7/8/20 (S), 2G fallback | USD 9.62 [N5, C] |
| SIMCom SIM7600E-H module | Cat 4, same bands, 2G and 3G | USD 59.47 [N6, C] |
| Quectel EC25-E, EC200A-EU | Cat 4, B3 and B20; -35 to 75 °C, extended to 85 °C [P9][N7, CV] | Not confirmed |

**For the first batch use an enclosed router, not a bare module** (A): it avoids designing a radio board and gives the best chance of an existing CA certificate. Check that certificate number before buying. We did not find either Teltonika model in a CA register.

### 5.2 SIMs

- Local company-registered SIMs from two operators are the cleanest route (A). The 2025 rules cover companies and never mention IoT [N8, C]; separate CA guidelines require IoT SIMs to be registered [N9, C].
- A provider of foreign numbering in Kenya must hold a licence and get prior approval [N10, C]. Roaming IoT SIMs work technically: Onomondo lists Safaricom and Airtel, from EUR 0.003 per MB [N1, CV]. Ask any such provider for its Kenyan approval in writing.
- One modem with two SIMs is enough because doors work offline (A). Allow about 30 s to switch (S) plus detection time.
- **"Registered" does not mean "working".** Only an acknowledgement from our server proves the link (A). Ladder: three missed acknowledgements, reopen the data session, cycle the radio, switch SIM, power-cycle the modem, with growing delays.

### 5.3 Antenna

Steel blocks the signal, so mount the antenna outside: a low roof puck bolted from inside (A). Some need no ground plane [N11, CV]; others must not sit on metal (S). Keep the cable under 2 m. Site test (A): real antenna, real roof, both networks, busy hour; accept at a reference signal power (RSRP) of -100 dBm or better on one network, with a second usable.

### 5.4 Data budget

Model (A): 200-byte heartbeat, about 450 bytes on the wire over a kept-open MQTT connection, about 7.5 KB for a new HTTPS connection each time.

| Item | MB a month |
|---|---|
| Heartbeat every 5 min, MQTT | 4.8 |
| Same, new HTTPS connection each time | 66 |
| 100 signed events a day, 600 bytes, sent singly | 2.6 |
| Linux update, 200 MB image: full, once | 200 |
| Same with small-change delta | about 20 |
| **Plan for** | **under 30 in a normal month, 250 in a full-image month** |

At the regulator's average pay-as-you-go rate of KES 4.65 per MB [N12, C], 30 MB costs about KES 140 and 250 MB about KES 1,160. Data price does not drive the design. An expired consumer bundle is an outage, so buy a business or IoT plan.

## 6. Enclosure and environment

### 6.1 Ratings

| Zone | Target (A) | Why |
|---|---|---|
| Electronics box inside the bay | IP55, with one membrane vent | Rain, dust, ants |
| Compartments | IP43 to IP54, drained and vented | IP65 would conflict with child-safety vents |
| Keypad, scanner window, screen cover | IP65 and IK10 | Direct weather and blows |

Benchmark: KEBA's FS series states control unit IP44, compartments IP33, RC2 burglary class, wind load 0.85 kN/m², -25 to +45 °C [E2, CV]. Rate the zones separately, as it does. RC2 means resisting screwdrivers and wedges for 3 minutes [E3, C, secondary]. No parcel locker with a stated IK rating was found. **Semi-outdoor** (petrol-station canopy, estate gatehouse) is the right first placement: it removes most rain and sun.

### 6.2 Heat in a closed steel cabinet

Our steady-state model of a 25 W bay at the end of a bank, sun on roof, side and front, no wind, no fan. Weather from NASA hourly data 2021 to 2025 [E4, C]; everything else A.

| Finish | Nairobi, 31.8 °C air | Mombasa, 36.8 °C air | Mombasa, 80% shaded |
|---|---|---|---|
| Weathered white | 45 °C | **50 °C** | 42 °C |
| Light grey | 51 °C | 57 °C | 43 °C |
| Dark grey | 67 °C | **72 °C** | 46 °C |

A maker's test on a light grey cabinet found a top shield cut the solar rise by 25%, and top and side shields by 46% [E1, CV]. So: white, a double roof, a ventilated outer panel on the sunny side, brand colour only in shade, electronics rated to 70 °C. No air-conditioning at these loads. **Put a temperature logger in the first prototype before trusting this table.**

### 6.3 Condensation, corrosion, pests

- By our calculation from the same data, on 91% of days in Nairobi and 87% in Mombasa the air comes within 2 °C of its dew point. **Expect a wet inner roof most nights.** Slope the roof, add a drip edge, mesh the drain holes, bring cables in from below, coat the boards.
- Coast: corrosion class C4 to C5 within a few hundred metres of the sea is an assumption from general guidance [E5, C]; no Mombasa measurement was found. Use hot-dip galvanised steel with about 140 µm of powder. One coating maker says electro-galvanised steel is not recommended [E6, CV].
- Steel (A): 1.5 mm body, 2 mm doors with folded edges, 3 mm plinth. Published outdoor lockers use about 1.2 to 1.5 mm [E7][E8, CV].

### 6.4 Anchoring

An empty 450 kg bank 2.0 m wide, 2.1 m high and 0.64 m deep has a restoring moment of about 1,410 Nm; a 33 m/s wind applies about 3,830 Nm (A). **Unanchored, it goes over.** Bolt columns together and fix them to a concrete slab designed by an engineer. Never load or energise doors before anchoring.

### 6.5 Door sizes and mix

Internal size, height × width × depth, cm:

| Maker or operator | S | M | L | XL | Tag |
|---|---|---|---|---|---|
| KEBA FS | 8.5×44×61 | 18×44×61 | 37×44×61 | 75×44×61 | CV [E2] |
| DHL (unofficial measurement) | 7.5×43×63 | 18×43×63 | 38×43×63 | 76×43×63 | C [E9] |
| Omniva | 9×38×64 | 19×38×64 | 39×38×64 | - | C [E10] |
| Pudo, South Africa (third party) | 8×41×60 | 19×41×60 | 41×41×60 | 69×41×60 | C [E11] |

The industry has settled on one grid: about 40 to 44 cm wide, 60 to 64 cm deep, with heights in a 1 : 2 : 4 : 8 ratio, so doors swap within a column. One maker's outdoor units run 65/24/12% to 73/18/9% S/M/L [E12, CV]; research 01 has other mixes.

**24-door proposal (A): 12 S, 8 M, 4 L.** That is 12 + 16 + 16 = 44 height units, in three columns of 19, leaving 13 units for the controller bay. No XL. Log every parcel that did not fit and correct the next batch.

## 7. People-facing parts

- **Primary input: a metal 12-key keypad with raised keys.** Storm's zinc unit is listed as IP65, 20 J impact, -40 to +100 °C, with a raised mark on the 5 (S). Listed at USD 110 for one (S).
- **Touch must never be the only way to collect.** A water drop can look much like a fingertip [U1, CV], and geckos and insects can cause false touches [U2, CV].
- **Screen.** Glass reflecting sunlight cuts a 400 cd/m² screen to about 2:1 contrast [U3, CV]. Use a small screen under a hood. A monochrome LCD is the low-power choice (A). Hobby e-paper is rated only 0 to 40 °C [U4, CV]. An LCD can go dark when the sun heats it past a limit, then recover [U5, C].
- **Cracked or dead screen.** Pickup must complete with keypad, two or three lamps and a buzzer alone, using instructions printed on the door (A). In June 2025 an app login fault trapped parcels in bpost's *screenless* lockers; units with a screen kept working [F3, C]. A path that needs neither phone nor network is the lesson.
- **Scanner: optional, never required.** Hobby modules state no sunlight rating and are measured at 250 lux indoors [U6, CV]. Engines rated to 100,000 lux exist, such as Honeywell S0703 [U7, CV]; price not found.
- **Accessibility.** ADA reach is 380 to 1,220 mm, one hand, no more than 22.2 N [U8, C]. A draft of EN 301 549 puts at least one of each control at 800 to 1,100 mm [U9, C]. Kenyan figures were not found. Put keypad and scanner at 800 to 1,100 mm, and let software assign low-reach customers a door between 380 and 1,220 mm.
- **Gloves** (A): raised metal keys work. Test with real riding gloves and wet hands.
- Swahili and English together, both on the first screen and in print.

## 8. Sensors

| Sensor | How it gives a false reading | Tag |
|---|---|---|
| Door reed switch | A second magnet **outside the door** held it closed in TI's test | CV [Q1] |
| Door microswitch | A common type is only IP40 [Q2, CV]. Dirt, corrosion, bent lever | A |
| Infrared, reflective | Black parcels vanish; shiny walls trigger it; sunlight can blind it | CV [Q3] |
| Infrared beam | Misses parcels outside the beam (A); sees through clear objects | CV [Q3] |
| Time-of-flight | Strong light cuts range from 360 to 73 cm [Q4]; a dirty or badly spaced window creates false targets [Q5] | CV |
| Ultrasonic | Soft parcels absorb it; angled ones reflect it away | CV [Q6] |
| Load cell | Zero shifts 0.2% of full scale per 10 °C: 20 g on a 10 kg cell. An envelope can disappear | CV [Q7], arithmetic A |
| Camera | Darkness, dirt, blind corners; personal data duties | A |

- **No occupancy sensor is safe as sole proof that a parcel is there or gone.** Treat it as a hint that triggers a check. Read it with the door closed, when it is dark.
- **First batch (A):** hook switch and separate sealed door switch on every door. Time-of-flight on two or three doors as a trial, to measure its false readings before paying for 24. Modules cost KES 500 to 700 in Nairobi [Q8, C].
- **Tamper:** closed-circuit switches on the service door and battery bay, working on battery. **Tilt:** a three-axis accelerometer with threshold interrupts, such as LIS3DH [Q9, CV]; slamming doors will trip a naive threshold. **Temperature:** one sensor by the battery, one by the boards.

## 9. Safety and compliance in Kenya

### 9.1 Communications Authority

| Point | Finding | Tag |
|---|---|---|
| Scope | Terminal equipment that connects to the public network needs approval before sale, distribution **or use** | C [K3] |
| Commercial | Equipment used in the course of business counts as commercial, even if never sold | C [K1] |
| Pack | Manufacturer's letter; working sample; specification; English manual; declaration of conformity; RF, EMC, health, safety, IPv6 and RoHS reports from accredited laboratories; non-refundable fee | C [K1] |
| Time | Sample testing "may take up to six months", and may destroy the sample | C [K1] |
| Fee | KES 4,000 for data equipment to be marketed, in a 2012 schedule still linked from CA's site | C [K5]; confirm by invoice |
| Host with an approved modem | **Not answered in any CA text found.** A complete Raspberry Pi 500+ computer holds its own certificate as an "RF module" (no. 9884, 4 December 2025) | C [K2] |
| Changes | The certificate is void if the equipment is altered in function | C [K2] |

**Working plan (A):** use an unmodified, already approved router, and a controller board with its own certificate or with its radios absent. Ask CA in writing whether the assembled locker needs its own approval. Assume yes until answered.

### 9.2 KEBS and import inspection

- New inspection contracts run 2026 to 2029. The fee is 0.5 to 0.6% of value, **minimum USD 300**, maximum USD 3,500, per consignment [K4, C, read once]. Goods from some regions are inspected on arrival instead, with the same floor [K6, C]. One consignment per batch, not five.
- The Import Standardization Mark is still needed on most products before release [K6, C].
- Locally made goods: the Standardization Mark costs KES 10,000 to 40,000, plus KES 15,000 per product for larger firms, for two years [K7, C, secondary]. **Whether it applies to lockers we operate ourselves is unresolved.**
- Safest practice (A): buy a power supply and battery already certified to IEC standards and keep the reports with each unit.

### 9.3 Electricity, site, waste, transport

| Topic | Finding | Tag |
|---|---|---|
| Wiring | Licensed contractor; commencement notice and completion certificate go to the supplier | C [K8] |
| Supply | A metered spur from the host's board avoids a new connection | A |
| Build | Earth-leakage breaker (30 mA), double-pole breaker, bonding of every column, mains behind a tool-locked cover. The licensed contractor confirms against the rules in force | A |
| Planning | Movable structures may count as buildings needing permission (S). No ruling on parcel lockers found. Start on private land; avoid road reserves | A |
| Producer responsibility | Covers electronics and batteries, for makers, importers and brand owners, since November 2024 | C [K9] |
| Its fees | Registration KES 5,000; import KES 150 per item. How a kit is counted is disputed | C [K10], secondary |
| Batteries by air | Lithium iron phosphate counts as lithium-ion. Shipped alone: at most 30% charge and never on passenger aircraft. Packed with equipment: 30% mandatory from 1 January 2026 | C [K11] |
| Batteries, practical | Buy locally from an importer holding the UN 38.3 report. Move lockers with the battery disconnected. Keep a serial-number register and a take-back agreement with a licensed handler | A |

### 9.4 Children in large compartments

| Date | Place | What happened | Tag |
|---|---|---|---|
| Feb 2025 | Redcar, UK | Child trapped, no ventilation, oxygen "dropped dangerously low", given emergency oxygen | C [X3] |
| May 2021 | Mechelen, Belgium | 11-year-old freed by the fire brigade | C [X5] |
| Undated report | Dortmund, Germany | Teenager cut out with a rescue tool | C [X6] |

No parcel-locker standard requiring an inside release was found. The nearest number is the US refrigerator rule: a door must open from inside with **no more than 66.7 N** [X2, C]. It applies to spaces with a smallest side of at least **20.3 cm** and a volume of at least **56.6 litres** [X1, C]. S (8.5 cm) and M (18 cm, 48 litres) fall outside. **L (37 cm, 99 litres) and XL fall inside.**

KEBA keeps risky compartments unlocked when unpowered, locks them only during an active transaction, and vents them [X4, CV].

Requirements for L doors (A unless cited):

1. Mechanical inside release, no electricity, 66.7 N or less, glow-in-the-dark, usable by a small child.
2. Vents high and low that one parcel cannot block. No published area was found: engineer and test.
3. **An empty L door must not stay latched.** An ordinary spring latch catches whenever anyone pushes the door shut, powered or not, so software alone cannot prevent it. Either the latch can be held disengaged, as KEBA's can, or the inside release must be proven to work every time.
4. A closing door wakes the controller, even on battery, and an L door that closes with no session is released at once.
5. Latches are removed or blocked in transport, storage and scrap.
6. A 24-hour phone number on the cabinet and a mechanical release the fire service can use.

A finger can be caught too: hem all edges and stop doors at 90 to 110 degrees.

## 10. Sourcing and local build

### 10.1 Make, buy here, import

| Route | Parts |
|---|---|
| **Fabricate in Kenya** | Cabinet, doors, plinth, canopy, brackets, harness assembly, final test |
| **Buy in Kenya** | Battery, surge protector, breakers, cable, SIMs, router |
| **Import** | Latches, lock boards, controller, keypad, screen, supply, secure element |

A, supported by the duty table. Kenyan hobby shops are not a dependable source for the import list: most items searched were out of stock [C7, C].

### 10.2 Duty, 1 July 2026 to 30 June 2027

| Goods | Kenya rate | Source |
|---|---|---|
| Metal furniture 9403.20 (a finished locker, if so classified) | **45%** | [T1, C] |
| Lithium-ion batteries 8507.60 | **0%** | [T1, C] |
| Control boards 8537.10 | **25%** | [T1, C] |
| Switches 8536.50; insulated cable 8544 | **35%** | [T1, C] |
| Cold-rolled sheet 7209.16 | 35% or USD 150 a tonne, whichever is higher | [T1, C] |
| Galvanised sheet 7210.49 | 35% or USD 300 a tonne, whichever is higher | [T1, C] |
| Locks 8301.30, 8301.40 | 25%, common tariff; no Kenya change seen | [T3, C] |
| Computers, modems, power supplies | 0%, common tariff; no Kenya change seen | [T3, C] |

Plus import declaration fee 2.5%, railway levy 2% and VAT 16% [T2, C]. Landed cost on insurance-and-freight value (A): ×1.21 at 0%, ×1.50 at 25%, ×1.73 at 45%. A tax adviser's note says lithium batteries stay zero-rated for VAT [T4, C, secondary]. Rates lapse on 30 June 2027, before a 50-unit launch may be complete. A customs broker must confirm the classification.

### 10.3 Lead times and minimum orders

- Air freight from China USD 9 to 13 per kg; part-container sea USD 235 to 270 per m³; container sailing 22 to 28 days [T5, C, May 2026].
- The Eboxlock seller states 15 working days and a minimum of one board [B11, CV]. Kerong latches start at two pieces [L9, CV].
- **Plan (A):** 4 to 5 weeks by air, 9 to 12 by sea, 4 to 6 weeks for a first cabinet with one correction round, and up to six months for type approval. **Approval, not parts, sets the date.**

### 10.4 First-batch bill of materials, one 24-door unit, USD

| Line | Low | High | Basis |
|---|---|---|---|
| Steel cabinet, 2.0 × 1.6 × 0.6 m | 1,215 | 2,315 | A, on directory rates [T6]; worst case 4,610 |
| 26 latches (24 doors, 2 service) | 124 | 124 | USD 4.75 each, 2 to 99 pieces [L9, C] |
| 2 lock boards, 24-channel | 56 | 164 | USD 28 to 82 each [B11, C] |
| 24 door switches and input module | 60 | 150 | A |
| Supervisor board, current sensor, lock cut-off | 20 | 60 | A |
| Industrial controller | 297 | 392 | Low C [C2]; high S |
| Cellular router or gateway | 154 | 237 | KES 20,000 to 30,800 [N4, C] |
| Metal keypad | 39 | 110 | S |
| Screen | 6 | 109 | S |
| 100 W supply with battery port | 53 | 53 | [T7, C] |
| 12 V 100 Ah LiFePO4 battery | 154 | 231 | [P6] to [P4, C] |
| Scanner module (bench grade) | 37 | 42 | KES 4,800 to 5,500 [T8, C] |
| Surge protector | 42 | 75 | KES 5,400 to 9,800 [T9, C] |
| Antenna and arrestor | 30 | 80 | A |
| Wiring, fuses, glands | 40 | 120 | A |
| **Parts, before freight and duty** | **2,327** | **4,262** | 6,557 with the worst-case cabinet |
| **Landed, with 15% freight, duty, levies and VAT** | **about 2,760** | **about 5,070** | A; about 7,370 worst case |

**About KES 360,000 to 660,000 landed.** This excludes canopy, plinth, slab, anchoring, assembly labour, site wiring, inspection minimum (USD 60 a unit over a batch of five), type approval, prototype scrap and the motor latches for L doors (price not found). Research 06 assumed KES 450,000 to 600,000 *installed*, which now looks tight.

Cabinet basis (A): 19.1 m² of panels, 24.9 m² with folds and brackets, 11 standard sheets at 80% yield, about 210 bends, 50 m² of powder coat. Rates found: steel plate KES 175 to 260 per kg [T10, C], cutting KES 500 to 1,500 per metre, bending KES 100 to 500, coating KES 500 to 2,000 per m² [T6, C, directory estimate]. Indoor 12- to 15-door lockers retail at KES 19,500 to 38,500 [T11, C], but they are thin indoor goods. **Get three written quotes for a finished cabinet.**

### 10.5 Spares (A)

No operator publishes its holdings. For the first 3 to 10 units: 30 latches, 2 lock boards, 1 each of controller (imaged), router, supply, keypad, screen, battery and surge protector, 6 doors of each size, 1 harness set. Thirty latches cost about USD 143 at list, so over-ordering is cheap insurance. Any latch must come out from the front in under ten minutes, with no rivets.

## 11. What fails in the field

| Finding | Kind of evidence | Tag |
|---|---|---|
| Repair guide order for "door will not open": striker height, door rubbing or cabinet out of level, lock board, cable and connector pins, and **the lock itself last** | Technician's guide, author unknown | C [F2] |
| Doors with trouble "most often need to be adjusted" | Maker's installation manual, 2020 | C [F4] |
| DHL Packstation: software faults cleared remotely in minutes; **hardware about 3 days**, severe cases a week | Consumer site, not DHL | C [F1] |
| Jammed door: do not push it shut, because the system records the parcel as collected | Consumer-site advice | C [F5] |
| Whole unit "temporarily unavailable" for about a week with a parcel inside | One user | C [F6] |
| App-only units trapped parcels after a login fault; units with screens were unaffected | Operator statement in the press | C [F3] |
| 1,200 battery lockers in South Africa: dual SIM, site-specific antennas, front access; break-in attempts "an ongoing reality" | Operator and supplier article, no rates | C [F7] |
| 30 compartments of an empty locker forced with crowbars, Poland, 2026 | Police report in the press | C [F8] |
| 99.995% uptime | Maker's claim, no method | CV [F9] |

**Measured analogues.** In a San Francisco Bay Area field test, 22.7% of 657 public fast-charger connectors did not work, mostly because of payment, charge start and screens or errors [F10, C]. Screen, payment and communications failed more than mechanics.

**Africa:** no report of a parcel locker stolen or burnt was found. That is not evidence of safety. In Kitui a man was jailed for stripping a phone mast of its battery and copper cable [F11, C]. **Hide the battery and copper, and never label them.**

**What operators do, and we should copy (A):** remote restart first; isolate one door and keep serving the rest; two boards so half the bank survives; swap modules on site and repair on the bench; a written trapped-parcel procedure that extends the deadline. One three-day outage per unit per year is 0.8% downtime, so 99% availability is a sensible first target and 99.9% is not credible for a small team.

## 12. Recommended reference design, first batch

All A. Three to five units, semi-outdoor, on private land with mains, in Nairobi.

| Part | Choice | Reason |
|---|---|---|
| Cabinet | Local build: 1.5 mm galvanised steel, 2 mm doors, white, double roof, bolted to a slab | 45% duty on imports; doors re-made in days; heat |
| Doors | 12 S, 8 M, 4 L. **L doors stay out of service until the inside release and vents pass a test** | Section 9.4 |
| Latches, S and M | 12 V solenoid latch with switch and manual release, Kerong type | Cheap, fail secure, available in tens |
| Latches, L | Motor latch rated under load, with separate signals, or one that can be held disengaged | Needs a quote |
| Feedback | Hook switch plus a separate sealed door switch, on different boards | The only way to separate the faults in section 2.6 |
| Lock boards | **Modbus RTU with CRC-16 and a published register map.** Ask first for the map of Eboxlock's 24-channel Modbus board (AL2445, USD 25 to 86 [B11]). Fallback: three Waveshare 8-relay, 8-input boards plus an input module | Public protocol, strong check, board-timed pulse, no guessing |
| Buses | Two isolated RS-485 buses, half the doors on each, 9600 baud, terminated at both ends | One fault leaves half the bank working |
| Supervisor | Small microcontroller: heartbeat, power-cut of controller and modem, lock-supply enable limited to 1 s, pulse current, battery voltage | A hung controller cannot burn a coil or hold a door |
| Controller | Industrial CM4 gateway with isolated RS-485, compensated clock (added if the built-in one is not), 70 °C rating | Isolation, wide input and watchdog already built and tested |
| Keys | TPM or secure element signing P-256; separate per-locker HMAC key; `alg` and `key_id` in every signature | Widest hardware choice, room to change |
| Software base | Two system slots with RAUC; SQLite 3.51.3 or later, one writer; FRAM for counters | Section 3.5 and 3.6 |
| Power | Over- and under-voltage relay, surge protector with status contact, 100 W DIN supply, 12 V 100 Ah LiFePO4 | About 92 h at 8 W at end of life; local stock |
| Radio | Enclosed, already approved LTE router with B3 and B20, two local SIMs, roof antenna | Shortest approval path |
| Front panel | Metal keypad, small hooded screen, lamps, buzzer; **no touch**; scanner as a trial | Works wet, gloved, or with a broken screen |
| Camera | None in this batch | Power, privacy duties, theft |

**12 V rather than 24 V**, because the battery is stocked here at 12 V and wiring runs are short. If bench tests show weak pulses at 11 V and 60 °C, change the locks and their supply to 24 V.

**The 8 W budget:** controller 2.9 W measured idle by its maker, rising with use, so 3.5; router 2; boards and inputs 1.2; keypad, supervisor and sensors 0.6; screen mostly off 0.7. Only the first figure has a source.

**Order of work:**

1. Write to CA and KEBS.
2. Buy two samples each of two latches and two boards.
3. Bench them: record every frame with a door open, closed, coil unplugged and coil shorted; load the door to 150 N; cut power mid-pulse; duplicate an address; inject corrupt frames; run at 11 V and 60 °C.
4. Build one cabinet and log its temperature for two weeks in full sun.
5. Run 1,000 power cuts.
6. Only then order the batch.

## 13. Open questions

| For | Question |
|---|---|
| Communications Authority | Does a locker built around an approved router need its own certificate? Current fee, labelling, sample return? |
| KEBS | Does a self-operated locker need a Standardization Mark, and against which standard? |
| Customs broker | Heading and duty for a flat-pack kit, a lock board, a latch? Is a binding ruling worth getting before 50 units? |
| Environment authority or broker | How is the KES 150 per item counted on a kit? |
| Lock-board supplier | Full protocol document. Does the pulse end on the board if the bus dies? What happens on reset mid-pulse? Does status show hook or door? Can open-all be disabled? |
| Latch supplier | Release force under door load, pulse limit, minimum voltage when hot, salt-spray result, price at 100 and 1,500 |
| Fabricator | Price per finished cabinet in 1.5 mm galvanised, hinge and alignment tolerance, replacement-door time |
| Electrical engineer | Earthing at the site, breaker and surge-protector order, permitted voltage range |
| Structural engineer | Slab and anchors for the wind code; wall-tie option for malls |
| Product safety engineer | L-door release force and vent area; pinch points |
| Mobile operators | IoT price, pooled data, private network, two-operator failover |
| Router supplier | CA certificate number for the exact model |
| Owner | Is the first batch S and M only if the L release is not ready? Who answers the 24-hour number? |
| Security design | P-256 or Ed25519? Where does the HMAC key live, and how is it rotated? |

## 14. What the firmware and simulator must model

Compared with the bench in `prototype/locker-bench/`, which has two 10-door boards, an invented `02 .. 03` sum-checked frame, a single door sensor and a 600 ms pulse. Items marked **new** are not switches on that bench.

**Bus and boards**

1. Request and reply, one at a time per bus, with a timeout of at least 1 s and late replies after 500 ms.
2. Command lost; reply lost; both. **new**
3. Reply that is an echo of the command. **new**
4. Modbus RTU with CRC-16, exception replies, broadcast with no reply. **new**
5. A second, XOR-checked `8A` driver with selectable polarity, to prove the port does not leak one board's meaning. **new**
6. Corrupt frames, including one that passes a weak check and names another door. **new**
7. Unsolicited status frames arriving out of turn. **new**
8. Bus cut at a chosen board; bus shorted; one board silent; two boards sharing an address. **new**
9. Board reset, idle and mid-pulse. **new**
10. State-before-opening replies, so a "closed" reply may precede an open door. **new**
11. Open-all never sent. Broadcast and open-all bytes refused by the driver.

**Lock and door**

12. Pulse with a bounded length and a hardware cap; three attempts, then rest. **new**
13. Separate hook and door switches, each able to stick or invert. **new**
14. Pulse current: normal, none, too high, continuing. **new**
15. Preload jam that clears when the door is pushed; permanent jam.
16. Door released but not pulled; door left open; door pushed shut without latching. **new**
17. Opening with no command: forced, manual release, stray.
18. The full decision table of section 2.6, one test per row, with `OUTCOME_UNKNOWN` as an ending. **new**
19. L door closed with no session: wake, release, alarm. Inside release used. **new**

**Controller**

20. Power cut at every step of a deposit and a pickup; log written before the pulse.
21. Damaged last record recovered; damaged middle record alarmed; restored old disk detected by counter. **new**
22. Signed, numbered, hash-chained events with `alg`, `key_id`, boot count, time since boot and clock trust.
23. Clock drift, stopped clock, clock moved back, false network time. **new**
24. Key chip slow, busy or absent. Grant chosen by phone suffix before any HMAC. **new**
25. Attempt counters and used codes that survive restart.
26. Watchdog reset, reset loop, minimal mode. **new**
27. Update: refused signature, failed health check and rollback, power cut during update, network down during the trial period, refusal while a door is open. **new**

**Power and link**

28. Mains loss and return, battery percentage by current, ageing capacity, load shedding, deposits refused at 40% while pickups continue. Partly **new**
29. Lock supply too low to fire. **new**
30. Surge-protector failed contact, over-temperature, tamper, tilt. **new**
31. Link down; **registered but no data**; SIM switch taking 30 s or more; server silent. **new**
32. Heartbeat whose last message says "mains lost", so silence can be read as power or network. **new**
33. Duplicate and out-of-order upload; full queue.

**People**

34. Pickup completed with a dead screen, a dead scanner and no phone. **new**
35. Occupancy sensor wrong in both directions; no sensor fitted.
36. Door assignment limited to reachable heights. **new**

**A conflict to settle.** The plan forbids any bulk-open command (C41), while child safety and the fire service need a fast way into any compartment. Meet both with per-door release under dual control, and a **mechanical** master release behind a key. Do not add a remote open-all.

## Corrections to earlier reports

| Report | Said | Now |
|---|---|---|
| 04 §1.4 | LockIT status bytes, no polarity warning beyond the switch type | Reply meaning is opposite on another maker's board using the same frames (2.2) |
| 04 §1.4 | 50 Ah battery gives about 35 h | About 25 h at end of life at 14.5 W; little margin. 100 Ah is stocked at a similar price |
| 04 §1.4 | Cabinet USD 553 to 1,500 | USD 1,215 to 2,315, worst case 4,610, still without a quote |
| 04 §1.4 | Duty rates not found | Section 10.2 |
| 04 §1.4 | Raspberry Pi 4 as the base | Rated to 50 °C ambient; not suitable in this cabinet |
| 06 R6.1 | Metal furniture 35%, with 45% reported | 45% confirmed for 2026/27 |
| 06 R6.1 | Local build KES 450,000 installed | Parts alone are about KES 360,000 to 660,000 landed |

## 15. Sources

Read 2026-12-24. The date after each is the document's own; "n.d." means none shown. Working notes with further sources, refused sites and searches that found nothing are in the shared session folder, files `12a` to `12e`.

**Locks**
- L1 Euro-Locks 3792/3793, Apr 2022: https://www.euro-locks.com/wp-content/uploads/2022/09/Electronic-Latch-Lock-3792-and-3793-Datasheet-042022.pdf
- L2 XG-07H, Mar 2025: https://www.rcscomponents.kiev.ua/datasheets/XG07H-inf.pdf
- L3 LY-2454, Mar 2025: https://www.rcscomponents.kiev.ua/datasheets/LY-2454.pdf
- L4 DFRobot FIT0620, n.d.: https://wiki.dfrobot.com/Electric%20Solenoid%20Lock%20SKU:%20FIT0620
- L5 Southco R4-EM-9, 2016: https://www.hw-group.com/files/r4-em-9.en_.pdf
- L6 dormakaba ML100, 2021: https://csd.com.au/ts1714996097/attachments/ProductAttachmentGroup/1/DK-ML100%20Datasheet.pdf
- L7 Seco-Larm E-941SA-600, 2020: https://cdn.shopify.com/s/files/1/0951/0596/files/PI_E-941SA-600_201021.pdf
- L8 TE relay coil suppression, 2020: https://www.te.com/usa-en/products/relays-contactors-switches/relays/intersection/relay-coil-suppression-dc-relays.html
- L9 Kerong listing, n.d.: https://keronglock.en.made-in-china.com/product/XswQltIubhWJ/China-KERONG-Electromagnetic-Remote-Control-Stainless-Steel-Parcel-locker-Lock.html
- L10 US NIH bulletin 101, Jun 2020: https://orf.od.nih.gov/TechnicalResources/Documents/Technical%20Bulletins/20TB/Fail%20Safe%20vs.%20Fail%20Secure%20Electronic%20Locksets%20June%202020%20-%20Technical%20Bulletin%20UPDATED_508.pdf

**Lock boards**
- B1 Kaisheng LCM05-24-396FB (Chinese), Aug 2024: https://atta.szlcsc.com/upload/public/pdf/source/20240805/51A3CBE886B58FDF26EDEBCC812CC8E2.pdf
- B2 LockIT manual, n.d.: https://probots.co.in/technical_data/LockIT%2012V-24V%20Electronic%20Lock%20Controller%20Board%20-%20RS485%20Communication%20Protocol%20Manual%20%20.docx.pdf
- B3 Kaisheng LCM01-24-254, Aug 2024: https://atta.szlcsc.com/upload/public/pdf/source/20240805/BB63A92C72A4A18B7F25C20D1E31DC1C.pdf ; LCM02-24-5557, Oct 2023: https://atta.szlcsc.com/upload/public/pdf/source/20231103/BCA46810E5380C7E065860CCEA1D347B.pdf
- B4 Kerong CU16/CU48, distributor documents (Russian), 2024: https://github.com/AlexeyTsvetaev/kerongDocs
- B5, B6 Dingchang manuals (Chinese), May 2026: https://github.com/likangjie110/lockboard
- B7 Voung specification and tool, Jul 2026: https://github.com/boskowich/locker-config-global
- B8 Winnsen integrator code, Apr 2026: https://github.com/LocQar/winnsen-test
- B9 Kerong TCP code, Sep 2026: https://github.com/AshurkovAV/KerongConsole
- B10 Waveshare relay (D), n.d.: https://www.waveshare.com/wiki/Modbus_RTU_Relay_(D) ; 32-channel: https://www.waveshare.com/wiki/Modbus_RTU_Relay_32CH
- B11 Eboxlock, n.d.: https://eboxlock.en.made-in-china.com/product/NvpEcjgOQMVd/China--RS485-AL2448-.html ; price range of other models: https://m.made-in-china.com//product/16CH-Smart-Parcel-Locker-Control-Board-with-RS485-for-Electronic-Automatic-Locker-System-1945914292.html
- B12 Eletechsup N4D3E16, n.d.: https://www.forum.linuxcnc.org/media/kunena/attachments/19675/N4D3E1616-channelRS485IOinputandoutputcontrollerManual.pdf

The GitHub items are individuals' uploads: leads, not vendor statements.

**Bus**
- M1 Modbus over serial line V1.02, Dec 2006: https://www.modbus.org/file/secure/modbusoverserial.pdf
- M2 TI SLLA272D, 2021: https://www.ti.com/lit/an/slla272d/slla272d.pdf
- M3 TI SNLA049B, 2013: https://www.ti.com/lit/an/snla049b/snla049b.pdf
- M4 TI SLYT514, 2013: https://www.ti.com/lit/an/slyt514/slyt514.pdf
- M5 TI THVD14xx: https://www.ti.com/lit/ds/symlink/thvd1450.pdf
- M6 TI SLLA292A, 2011: https://www.ti.com/lit/an/slla292a/slla292a.pdf

**Controller, keys, storage, updates**
- C1 Seeed R1000, Sep 2025: https://wiki.seeedstudio.com/recomputer_r/
- C2 Price page, n.d.: https://www.seeedstudio.com/reComputer-R1025-10-p-5895.html
- C3 Revolution Pi Connect 5, Oct 2026: https://revolutionpi.com/fileadmin/downloads/datasheets/Datasheet_RevPi-Connect-5.pdf
- C4 Its price, n.d.: https://revolutionpi.com/shop/en/revpi-connect-5
- C5 CM4 brief, Jul 2026: https://pip-assets.raspberrypi.com/categories/634-raspberry-pi-compute-module-4/documents/RP-008169-DS-8-cm4-product-brief.pdf ; idle figure: https://datasheets.raspberrypi.com/cm4/cm4-datasheet.pdf
- C6 Raspberry Pi 4: https://datasheets.raspberrypi.com/rpi4/raspberry-pi-4-datasheet.pdf
- C7 Kenyan shops, n.d.: https://store.nerokas.co.ke/SKU-3876 ; https://pixelelectric.com
- C8 ESP32-S3 v2.2, Mar 2026: https://documentation.espressif.com/esp32-s3_datasheet_en.pdf
- C9 Raspberry Pi prices, 2 Oct 2026: https://www.tomshardware.com/raspberry-pi/component-shortages-drive-raspberry-pi-prices-up-by-up-to-23-percent-escalating-lpddr4-lpddr5-costs-trigger-the-third-price-hike-of-the-year
- D1 ATECC608B summary, Oct 2021: https://ww1.microchip.com/downloads/en/DeviceDoc/ATECC608B-CryptoAuthentication-Device-Summary-Data-Sheet-DS40002239B.pdf
- D2 SLB 9672, Jan 2026: https://www.infineon.com/assets/row/public/documents/30/49/infineon-slb9672-tpm20-spi-fw15xx-ds-rev1-8-2026-01-07-datasheet-en.pdf
- D3 OPTIGA Trust M, Oct 2024: https://www.infineon.com/assets/row/public/documents/30/49/infineon-optiga-trust-m-sls32aia-datasheet-en.pdf
- D4 SE050 AN12413, Mar 2021: https://www.nxp.com/docs/en/application-note/AN12413.pdf
- D5 SE051, Dec 2026: https://www.nxp.com/docs/en/data-sheet/SE051.pdf
- D6 STSAFE-A120: https://www.st.com/resource/ja/datasheet/stsafe-a120.pdf
- D7 ESP32-S3 signing: https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/ds.html
- D8 ATECC608B laser attack, 2022: https://fdtc.deib.polimi.it/FDTC22/slides/FDTC2022-slides-1-2.pdf
- D9 RV-3032-C7, May 2023: https://www.microcrystal.com/fileadmin/Media/Products/RTC/App.Manual/RV-3032-C7_App-Manual.pdf
- D10 RV-3028-C7, 2021: https://www.microcrystal.com/fileadmin/Media/Products/RTC/App.Manual/RV-3028-C7_App-Manual.pdf
- D11, D12 Panasonic CR2032A and CR2032 (Feb 2026): https://energy.panasonic.com/dam/master/pdf/en/datasheet/lithium/CR2032A_Datasheet_EN.pdf ; https://energy.panasonic.com/dam/master/pdf/en/datasheet/lithium/CR2032_Datasheet_EN.pdf
- D13 Network time spoofing, 2016: https://ora.ox.ac.uk/objects/uuid:ec1b3c9e-608e-4cbd-9d7b-7cd708630f70/files/mf8009b6fd4a12e74811c486161162082
- D14 TPS3430: https://www.ti.com/lit/ds/symlink/tps3430.pdf
- D15 Kernel list, Nov 2023: https://lists.infradead.org/pipermail/linux-arm-kernel/2023-November/880681.html
- D16 SSDs under power fault, FAST 2013: https://www.usenix.org/system/files/conference/fast13/fast13-final80.pdf
- D17 SQLite pragmas: https://www.sqlite.org/pragma.html
- Z1 SQLite write-ahead log, bug note: https://www.sqlite.org/wal.html
- D18 Raspberry Pi resilient file system paper, Aug 2026: https://pip-assets.raspberrypi.com/categories/685-app-notes-guides-whitepapers/documents/RP-003610-WP-3-Making%20a%20more%20resilient%20file%20system.pdf
- D19 Swissbit S-56u, Sep 2024: https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/6873/1052_S-56u_data_sheet.pdf
- D20 Infineon FM24V02A: https://www.infineon.com/assets/row/public/documents/10/49/infineon-fm24v02a-256-kbit-32k-8-serial-i2c-f-ram-datasheet-en.pdf
- D21 RAUC: https://rauc.readthedocs.io/en/latest/advanced.html
- D22 Mender: https://docs.mender.io/overview/delta-update
- D23 U-Boot: https://docs.u-boot.org/en/latest/api/bootcount.html
- D24 MCUboot: https://docs.mcuboot.com/design.html
- D25 ESP-IDF: https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/system/ota.html
- D26 Raspberry Pi secure boot: https://github.com/raspberrypi/usbboot/blob/master/docs/secure-boot.md

**Power**
- P1 Mean Well DRC-100, Nov 2026: https://www.meanwell.com/Upload/PDF/DRC-100/DRC-100-spec.pdf
- P2 Kenya Power contract data, Feb 2014: https://kplc.co.ke/storage/01J6SCS2PHKZ02KSN5SQ5ER2AQ.pdf
- P3 Mean Well HLG-100H, Jul 2026: https://www.meanwell.com/Upload/PDF/HLG-100H/HLG-100H-SPEC.PDF
- P4 Battery, Nairobi shop, n.d.: https://store.nerokas.co.ke/SKU-4096
- P5 Battery, marketplace, live: https://www.jumia.co.ke/slp/v-100ah-lifepo4-lithium-battery-weight
- P6 Battery, classified, n.d.: https://jiji.co.ke/nairobi-central/power-equipments/premier-12-8v-100ah-lithium-iron-phosphate-deep-cycle-battery-uAGGdHNaH7CyV1V6Al1CNJXr.html
- P7 LiFePO4 storage ageing, 2021: https://vbn.aau.dk/ws/files/407465140/energies_14_01732.pdf
- P8 Global Solar Atlas, Apr 2026: https://api.globalsolaratlas.info/data/lta?loc=-1.286,36.817
- P9 Quectel EC25 hardware design, 2022: https://quectel.com/content/uploads/2024/02/Quectel_EC25_Series_Hardware_Design_V2.4-4.pdf
- P10 East Africa lightning maps, 2019: https://ntrs.nasa.gov/api/citations/20200000453/downloads/20200000453.pdf
- P11, P12 Surge protector fusing and leads, n.d.: https://www.electrical-installation.org/enwiki/Selection_of_external_Short_Circuit_Protection_Device_(SCPD) ; https://www.electrical-installation.org/enwiki/Connection_of_Surge_Protection_Device
- P13 ABB guide to IEC 62305, n.d.: https://library.e.abb.com/public/ee4d371685e544e09e8d9712fbd716c9/IEC%20BS%20EN%2062305%201%20-%204.pdf

**Connectivity**
- N1 Onomondo, n.d.: https://onomondo.com/iot-sim/the-best-iot-sim-cards-for-kenya
- N2 2G/3G article, 30 Sep 2026: https://techtrendske.co.ke/2026/09/30/kenya-2g-3g-phase-out/
- N3 NB-IoT article, 21 Mar 2022: https://techweez.com/2022/03/21/safaricom-supporting-businesses-kenya/
- N4 Teltonika prices in Kenya, Sep 2026: https://www.tdk.co.ke/?p=20221
- N5, N6 LCSC, live: https://www.lcsc.com/product-detail/C5362211.html ; https://www.lcsc.com/product-detail/C5338795.html
- N7 Quectel EC200A, 2023: https://developer.quectel.com/en/wp-content/uploads/sites/2/2024/11/Quectel_EC200A_Series_LTE_Standard_Specification_V1.4.pdf
- N8 SIM registration regulations, 30 May 2025: https://www.ca.go.ke/sites/default/files/2025-09/The%20Kenya%20Information%20and%20Communications%20%28Registration%20of%20Telecommunications%20Services%20Subscriber%29%20Regulations%202025.pdf
- N9 CA IoT guidelines, n.d.: https://www.ca.go.ke/sites/default/files/2023-06/Guidelines-on-the-use-of-Internet-of-Things-IoT-Devices.pdf
- N10 CA foreign SIM guidelines, 14 Jul 2017: https://www.ca.go.ke/sites/default/files/2023-06/Guidelines-for-Sale-of-Foreign-Sim-Cards-Guidelines-1.pdf
- N11 Poynting puck antenna, n.d.: https://lte.callmc.com/pdf/datasheets/Poynting-A-PUCK-2-V1-01-Datasheet.pdf
- N12 CA statistics Q3 2025/26: https://www.ca.go.ke/sites/default/files/2026-06/Sector%20Statistics%20Report%20Quarter%203%20%20FY%202025-2026.pdf

**Enclosure and doors**
- E1 nVent Hoffman Spec-00488, n.d.: https://www.nvent.com/sites/default/files/acquiadam/assets/Spec-00488.pdf
- E2 KEBA FS datasheet, n.d.: https://a.storyblok.com/f/40131/x/961db54d70/kepol-fs-series-datenblatt-e_web.pdf
- E3 EN 1627 summary, Jul 2022: https://www.thermosash.co.nz/media/srfflvz1/202207_summary-resistance-classes-din-en-1627-1630_vk.pdf
- E4 NASA POWER hourly data: https://power.larc.nasa.gov/
- E5 Zinc corrosion rates, n.d.: https://galvanizeit.org/knowledgebase/article/hdg-corrosion-rates-for-iso-categories-c1-c5-x
- E6 Teknos coating system, May 2019: https://www.teknos.com/contentassets/ab8a5013c412489fa5557d61d31178c5/p229j-c5-medium-infralit-ep-pe-8087-30--pe-8350-15-hot-dip-galvanized-steel-140-m.pdf
- E7, E8 Outdoor locker steel, n.d.: https://info.southwestsolutions.com/hubfs/Brochures/SSG-Brochures/SMI-127/Indoor-Outdoor-Mail-Lockers.pdf ; https://www.parcelpending.com/en-us/locker-solutions/outdoor-lockers/
- E9 DHL door sizes, n.d.: https://www.paketda.de/packstation/fachgroessen.html
- E10 Omniva, n.d.: https://www.omniva.ee/help/
- E11 Pudo sizes, 2024: https://www.wisemove.co.za/post/the-courier-guy-services-and-prices-explained
- E12 Pitney Bowes configurations, n.d.: https://www.pitneybowes.com/uk/smart-lockers/locker-configurations.html

**People-facing parts and sensors**
- U1, U2 TI on water and pests, n.d.: https://ti.com/lit/pdf/ssztak8
- U3 Riverdi on sunlight contrast, n.d.: https://riverdi.com/blog/sunlight-readable-displays-the-most-important-parameters-of-outdoor-lcd-displays-you-need-to-know
- U4 Waveshare e-paper: https://files.waveshare.com/upload/8/8d/3inch_e-Paper_%28G%29_Specification.pdf
- U5 LCD clearing in sun, patent: https://patents.google.com/patent/US6211934B1/en
- U6 Scanner module manual: https://static.chipdip.ru/lib/883/DOC003883960.pdf
- U7 Honeywell S0703, n.d.: https://automation.honeywell.com/gb/en/products/productivity-solutions/barcode-scan-engines-and-modules/2d-barcode-scan-engines/s0703-2d-scan-engine
- U8 ADA operable parts: https://www.access-board.gov/ada/guides/chapter-3-operable-parts/
- U9 EN 301 549 reach ranges, Feb 2025: https://labs.etsi.org/rep/-/project/11/uploads/4cceaa95327747c9ec643e31bba4bba6/Feb_2025_EN_301_549_ReachRanges-ITI.pdf
- Q1 TI SBAA510, Oct 2021: https://www.ti.com/lit/an/sbaa510/sbaa510.pdf
- Q2 Omron SS, 2016: https://omronfs.omron.com/en_US/ecb/products/pdf/en-ss.pdf
- Q3 ifm photoelectric guide, n.d.: https://www.ifm.com/gb/en/shared/technologies/magic-cube/photoelectric-sensors
- Q4 VL53L1X, Aug 2024: https://www.st.com/resource/en/datasheet/vl53l1x.pdf
- Q5 ST AN5231, May 2026: https://www.st.com/resource/en/application_note/an5231-cover-glass-guidelines-for-the-singlezone-timeofflight-sensor-stmicroelectronics.pdf
- Q6 Microchip ultrasonic note, n.d.: https://onlinedocs.microchip.com/oxy/GUID-96D864E8-9F26-4895-9ABC-7ABC158C55B2-en-US-6/GUID-737BF3D3-873E-4759-9CB3-F5D10B4D96F1.html
- Q7 10 kg load cell, Nov 2022: https://cdn.sparkfun.com/assets/5/9/4/3/c/Hanging_load_cell_datasheet_2022.11.30.pdf
- Q8 Sensor prices, Nairobi shop, n.d.: https://pixelelectric.com
- Q9 LIS3DH, 2016: https://www.st.com/resource/en/datasheet/lis3dh.pdf

**Compliance and safety**
- K1 CA type approval form, Apr 2026: https://www.ca.go.ke/sites/default/files/2026-06/Type%20Approval%20Application%20form.pdf
- K2 CA certificate 9884, 4 Dec 2025: https://pip-assets.raspberrypi.com/categories/1273-approvals/documents/RP-009509-CF-1-rpi-500p%20Kenya.pdf
- K3 CA public notice, filed Oct 2024: https://gaa.go.ke/sites/default/files/2024-10/Communications%20Authority%20of%20Kenya%20-%20Public%20Notice%20on%20Radio%20and%20Telecommunications%20Terminal%20Equipment%20.pdf
- K4 SGS on the 2026-2029 inspection contracts, 12 Mar 2026: https://www.sgs.com/en-ke/news/2026/03/pca-2026-q1-three-year-kenyan-pvoc-contract-awarded-for-2026-2029-cycle
- K5 CA fees page and 2012 schedule: https://www.ca.go.ke/license-application-forms-fees
- K6 German trade agency on Kenyan standards, 16 Apr 2026: https://www.gtai.de/de/trade/kenia/zoll/normen-und-qualitaetsstandards-230742
- K7 KEBS fees, checked Oct 2026: https://businessradar.co.ke/kebs-certification-cost/
- K8 Electrical Installation Work Rules 2006: https://epra.go.ke/sites/default/files/Documents/Electrical-Installation-Work-Rules-2006.pdf
- K9 Producer responsibility regulations, Feb 2025: https://www.clydeco.com/en/insights/2025/02/the-extended-producer-responsibility-regulations
- K10 Their fees, 2026: https://businessradar.co.ke/epr-regulations-kenya-guide/
- K11 IATA battery guidance 2026: https://www.iata.org/contentassets/05e6d8742b0047259bf3a700bc9d42b9/lithium-battery-guidance-document.pdf
- X1, X2 US 16 CFR 1750.3 and 1750.5: https://www.law.cornell.edu/cfr/text/16/1750.3 ; https://www.law.cornell.edu/cfr/text/16/1750.5
- X3 Redcar, Feb 2025: https://www.hellorayo.co.uk/hits-radio/teesside/news/child-trapped-locker-redcar
- X4 KEBA child safety, n.d.: https://www.keba.com/en/news/logistics-solutions/kepol-child-safety
- X5 Mechelen, May 2021: https://www.brusselstimes.com/169421/trapped-child-freed-from-bpost-parcel-locker
- X6 Dortmund, n.d.: https://www.bluewin.ch/en/news/international/teenager-trapped-in-parcel-station-fire-department-has-to-be-called-out-li.2329534

**Cost, duty, freight**
- T1 EAC Gazette Vol. AT 1 No. 16, 30 Jun 2026: https://assets.kpmg.com/content/dam/kpmgsites/ke/pdf/thought_leaderships/tax/2026/EAC%20Vol.%20AT%201%20NO.%2016%20JUNE%202026.pdf
- T2 PwC Kenya other taxes, n.d.: https://taxsummaries.pwc.com/kenya/corporate/other-taxes
- T3 EAC common tariff 2022, June 2023 version: https://www.kra.go.ke/images/publications/CET-2022-version-June-2023.pdf
- T4 KPMG on Finance Act 2026: https://assets.kpmg.com/content/dam/kpmgsites/ke/pdf/thought_leaderships/tax/2026/Finance-Act-2026_KPMG-Analysis.pdf
- T5 Freight, 13 May 2026: https://www.tonlexing.com/shipping-cost-from-china-to-kenya/
- T6 Fabrication rates, Sep 2025: https://bestcareservices.co.ke/directory/steel-metal-fabrication.html
- T7 DRC-100A price, n.d.: https://octopart.com/part/mean-well/DRC-100A
- T8 Scanner price, n.d.: https://store.nerokas.co.ke/SKU-4014
- T9 Surge protector price, Jan 2026: https://www.jumia.co.ke/chint-ac-spd-surge-protector-device-2-double-pole-single-phase-4-pole-three-phase-40ka-es-326687527.html
- T10 Steel prices, Nov 2026: https://www.evansengineeringandconstruction.com/post/kenya-steel-price-tracker-2026-market-trends-prices-and-procurement-guide
- T11 Indoor lockers, n.d.: https://jiji.co.ke/nairobi-central/furniture/12-door-steel-locker-cabinet-sADLnT0IIM573gPM3DTtCWru.html ; https://jiji.co.ke/mombasa-road/furniture/office-cabinet-15-compartment-steel-storage-locker-6CgcQtXCDRTPIRSdVroLWrE3.html

**Field failures**
- F1 Packstation faults, Mar 2023: https://www.paketda.de/packstation/stoerung.html
- F2 Locker repair guide (Russian), n.d.: https://docs.google.com/document/d/1M_j9A-ZAVlX2N3dYdUNAJkZHBC6ONJpb/export?format=pdf
- F3 bpost, 26 Jun 2025: https://www.rtbf.be/article/les-colis-bpost-bloques-dans-des-distributeurs-automatiques-pourront-etre-retires-vendredi-11567687
- F4 Luxer One installation manual, May 2020: https://luxerone.s3.amazonaws.com/GEN4%E2%80%93REVC-InstallationManualV2.3MAY2020Step10.pdf
- F5 Packstation questions, n.d.: https://www.paketda.de/packstation/packstation-faq.html
- F6 InPost outage, Oct 2025: https://antyweb.pl/paczka-na-tydzien-utknela-w-paczkomacie-to-nie-zarty
- F7 South African battery lockers, 20 Jul 2026: https://postandparcel.info/?p=162400
- F8 Locker break-in, Feb 2026: https://spidersweb.pl/2026/02/wlamanie-do-pustego-paczkomatu-bobrowko.html
- F9 Bloq.it claims, n.d.: https://bloq.it/products/tests-certifications
- F10 Charger reliability, 2022: https://arxiv.org/pdf/2203.16372
- F11 Mast vandalism, 16 Dec 2026: https://kenyans.co.ke/news/130310-man-sentenced-16-years-prison-vandalising-phone-network-mast-kitui
