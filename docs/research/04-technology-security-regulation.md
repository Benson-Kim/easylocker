# Research 04: technology, security and regulation of smart parcel lockers

## Revision 2 (2026-12-24)

After review. Changes:
1. **Offline keypad pickup is now designed** (section 2.3). Recommendation changed: v1 pickup should be offline-capable, not online-only.
2. **Gateway list re-checked** against about a dozen public interfaces; each command and event is marked common, vendor-specific or invented (section 3.3). Correction: Harbor does document door events and a heartbeat.
3. **Low-cost RS-485 build added** with a bill of materials (section 1.4).
4. **Threat catalogue re-audited.** The first pass said no public locker-product research existed. That was wrong. Entries now carry an evidence class, and 11 were added (section 4).
5. **Kenya checklist rebuilt** from official sources where they could be read (section 7.2). Correction: a locker operator is already on the Communications Authority courier register.
6. **eIDAS, IP/IK, Romanian consumer and siting rules added** (sections 7.1, 7.5). Correction: Romania's Law 50/1991 was repealed by Law 169/2026, which treats parcel lockers explicitly.
7. **Reliability proxies** (section 8.1) and **inspect-before-pay** (section 6.5) added.

**Later correction (2026-12-24):** the M-Pesa facts in sections 6.2, 7.2 and 8 were corrected from Safaricom's own documentation, read for [research 11](11-provider-integration-dossier.md), which has the detail and sources.

Compiled 2026-12-24. Web research only, for defensive design. No live system was tested or probed. This is not legal advice; items marked [COUNSEL] need a lawyer or the regulator.

**Status key.** VERIFIED = the page or PDF was fetched and read. REPORTED = vendor marketing, press, search-result summary, or a page that blocked the fetch. INFERRED = reasoning, no source found. "not found" = searched, nothing located. "n/s" = the page showed no date.

**Read this first: what the evidence can and cannot carry.**
- No locker operator publishes field uptime, MTBF, MTTR, unlock latency, offline frequency or uncollected-parcel rates. Section 8.1 gives proxies from other unattended equipment and says how far to trust them.
- Public research and incidents on parcel lockers do exist (DHL Packstation, Hive Box face unlock, PickPoint, lock picking and forced entry). No CVE or vendor advisory for locker hardware or firmware was found.
- EUR-Lex refused every fetch, so most EU primary texts are REPORTED. Safaricom's API documentation is publicly readable (it sometimes answers HTTP 408) and was read for [research 11](11-provider-integration-dossier.md). Its tariff pages returned 403, so M-Pesa fees are still unconfirmed.
- Working notes with every row sit in the shared notes folder: `04a` to `04d` (first pass), `04e-offline-boards.md`, `04f-apis.md`, `04g-incidents.md`, `04h-kenya.md`, `04i-proxies-inspect-eu.md`.

---

## 1. Hardware landscape

### 1.1 Comparison table (20 vendors and lines)

"ns" = not stated on the pages read. Prices are vendor or blog figures, never quotes.

| # | Vendor / product | Modular vs fixed | Screen vs app-only | Power | Outdoor / IP / temp | Fridge | Lock, sensors, camera, payment | Price | API | Source (date), status |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | KEBA loxmate | Modular, up to 26 double-column modules | 7" touch (solar), 12" touch (grid); pay-by-link or terminal | Solar with integrated battery, up to 10 days in darkness; or grid | Weatherproof; IP ns | ns | New compartment lock (type ns); proximity wake sensor, barcode scanner, tamper alarm; camera not mentioned | not found | SDKs offered (KePol SDK, REPORTED); no public docs | keba.com loxmate page (n/s) VERIFIED |
| 1b | KEBA KePol Flex / FS (also built DHL Packstation, REPORTED) | Modular, sizes S to XL | Screen | LTE modem on Flex SL (REPORTED) | Control unit IP44, compartments IP33 | not mentioned | ns | not found | "FLIP" simple locker API in one project (REPORTED) | KEBA datasheet snippets (n/s) REPORTED; PDF returned 403 |
| 2 | Cleveron 302 / 355 | Modular, 15 to 402 parcels (302); oversized variant (355) | 18.5" touch | ~30 kWh/month (302) | 302 indoor only; 355 outdoor offered, no IP | ns | Camera on 352/355 only; 355 has a mechanical safety release and can be opened by software | not found | "Integration API", "public API" claimed; no docs found | cleveron.com product pages (n/s) VERIFIED as marketing |
| 3 | SwipBox Infinity | Standalone; "Connect" variant for modular retrofit | App-only (Bluetooth); other variants have PIN pad or screen | Battery, "10-year battery lifetime" claimed | Outdoor (REPORTED); IP ns | ns | Key held on the user's phone; no Wi-Fi needed | not found | "APIs and SDKs" claimed; no docs | swipbox.com (n/s) VERIFIED |
| 4 | Bloq.it NEXT | Modular, min 1 module (2265 x 958 x 697 mm, 290 kg) | 10" touch; app via Bluetooth | Swappable 2.56 kWh LiFePO4 battery (">1 year between charges" claimed) or mains; solar optional | IP33-IP44; -20 to 70 C test; burglary classes RC2/RC4 (a second page says RC2/RC3) | not mentioned | QR/barcode reader, optional CCTV, optional label printer, GSM SIM + Bluetooth | not found | Bloq.OS; docs host did not resolve; search snippet only | bloq.it/next, /products/tests-certifications (n/s) VERIFIED |
| 5 | Quadient / Parcel Pending | Configurable, custom sizes | Industrial touch + app + barcode | Fridge tower needs one dedicated outlet; solar "X Series" announced 2025-10 (REPORTED) | -25 to +50 C with heating and A/C; IP ns | Yes: 35-46 F, 8-locker tower | Electric lock per compartment; photo capture; optional cloud video | custom, no figures | "Open API" claimed; no docs | parcelpending.com (n/s) VERIFIED |
| 6 | Luxer One (multifamily) | 15-door main unit + 4-door add-ons | Touch; battery backup, surge protection | ns | Outdoor tower; IP ns; UL listed claimed | 1-door "Luxer Fridge" | ns | not found | Property-management integrations (Yardi, Entrata, RealPage; REPORTED); no public API | wash.com sales PDF + ButterflyMX review, 2023 REPORTED |
| 6b | Harbor Lockers (Luxer One division) | Towers in banks | Phone over Bluetooth; towers have no own internet | via phone | ns | ns | Control board per tower; door sensor per compartment | not found | Public cloud + local API (section 3.2) | docs.harborlockers.com (n/s) VERIFIED |
| 7 | InPost Paczkomat | Modular columns; battery/solar "autonomous" models (2024) | Screen + app | Grid unit 120-600 W, ~90 kWh/month; solar variants | Outdoor; IP ns | Cool-parcel points advertise 4 C and/or 20 C | Payment flag per locker in Points API | not found | Points API, ShipX, developer portal (section 3.2) | inpost.pl, Atlassian docs (n/s) VERIFIED / REPORTED |
| 8 | DHL Packstation | Built by KEBA (REPORTED) | Screen | ns | ns | ns | Closed to other carriers; opening to non-registered recipients planned spring 2027 (REPORTED) | n/a | Location Finder API (REPORTED) | dhl.de 2026 REPORTED |
| 9 | Amazon Hub Locker | ns | ns | ns | ns | ns | Installed by an Amazon vendor in 60-90 min (REPORTED) | n/a | No public locker API found | search results 2025-26 REPORTED |
| 10 | TZ Limited | Cabinet/asset lockers | ns | ns | ns | ns | RFID, keypad or digital lock | not found | not found | tz.net, reseller listing (n/s) REPORTED |
| 11 | Smiota | Smart lockers | ns | ns | ns | ns | ns | not found | REST API, 50+ integrations, sFTP; partner sends locker id + tracking to open; door-open and delivery events pushed; no public docs (only dev/staging pages found) | n/s REPORTED, low confidence |
| 12 | Parcel Hive / "Cyber Hive" | Custom sizes | ns | ns | ns | ns | ns | not found | Hardware-agnostic management software | search snippets REPORTED |
| 13 | Hive Box (China) | Smart Parcel Locker, Twin Face, Bluetooth locker lines | ns | ns | ns | ns | ns | not found | SaaS page exists, unread | hive-box.com, KrAsia (n/s) REPORTED |
| 14 | Chinese OEM listings (e.g. uboxlocker; Zhilai not confirmed) | Many | ns | ns | ns | Some units refrigerated | ns | USD 1,080-2,000 FOB per piece outdoor, MOQ 10; other listings USD 500-1,500; home-style USD 395 | ns | made-in-china.com (n/s) REPORTED |
| 15 | Direct4.me Direct4Smart | Modular touch locker | Touch | Exchangeable battery, optional solar | ns | ns | ns | not found | ns | direct4.me REPORTED |
| 16 | Pitney Bowes outdoor lockers | ns | ns | ns | IP54, -20 to 60 C (REPORTED) | ns | ns | USD 6,000-21,000 lockers only | Locker APIs in Shipping360 docs (REPORTED) | pitneybowes.com blog 2021-07-16, modified 2026-10 VERIFIED |
| 17 | Smartbox (India); QikPod (India) | ns | ns | ns | ns | ns | ns | not found | ns | PPTI, PR Newswire India REPORTED |
| 18 | The Courier Guy locker network, PUDO (~1,100 lockers), Pargo (South Africa) | Pickup-point networks; Pargo mostly retail points | ns | ns | ns | ns | ns | not found | Pargo REST + webhooks (VERIFIED); The Courier Guy locker API PDF returned 403 | helpdesk.pargo.co.za, itweb.co.za REPORTED |
| 19 | BOX NOW (Greece/EU) | Locker network | ns | ns | ns | ns | ns | n/a | Partner API v1.65 with webhooks (section 3.2) | BOX NOW PDF (date n/s) VERIFIED |
| 20 | eLocker, Panasonic Smart Locker, Groundfloor | Fridge-capable options | Screenless variant exists (eLocker) | eLocker pitches no-screen units as solar-capable | ns | Groundfloor 1-6 C, 8 doors | ns | not found | ns | elocker.com, architectureanddesign.com.au REPORTED |

Not found or unconfirmed: Zhilai, Cacheco, Mobile Industry/Ecos, Ubuntu lockers, Cogos, ParcelBox India. A Cleveron price, a KEBA price and any IK rating for any vendor were not found.

### 1.2 Price ranges (all vendor or blog level)

| Figure | What it covers | Source (date) | Status |
|---|---|---|---|
| USD 6,000-21,000 per system | Lockers only; extras on top | Pitney Bowes blog (2021-07-16, modified 2026-10) | VERIFIED |
| USD 3,000-12,000 per "unit" | Probably charging lockers, a different product class | forwardpass.io (2026-07-19) | VERIFIED, scope INFERRED |
| USD 1,000-2,000 FOB, MOQ 10 | Chinese OEM outdoor smart locker | made-in-china.com (n/s) | REPORTED |
| EUR 4,295 net for a 12-compartment click-and-collect locker | Basic European retail unit, no network software described | olssen.nl (n/s) | REPORTED |
| USD 15,000 / 32,000 / 60,000 (low / average / high) plus USD 3,000-25,000 install | 2026 buyer's guide, not opened | search summary | REPORTED |

INFERRED: a certified outdoor European unit lands far above FOB prices once freight, certification, install, SIM and software are added. Treat 10x the FOB figure as a planning range, to be replaced by real quotes.

### 1.3 Design patterns that matter for software

- **Screen vs screenless.** SwipBox Infinity and Harbor towers are phone-only over Bluetooth. They avoid a screen, a payment terminal and mains power, but put the whole trust model on the recipient's phone and push payment to the app. Others (KEBA, Bloq.it, Quadient, Cleveron, InPost) keep a touchscreen plus app, which supports a keypad fallback for recipients without a smartphone. (VERIFIED for the listed vendors.)
- **Power.** Battery and solar units exist from KEBA (up to 10 days in darkness claimed), Bloq.it (swappable battery), SwipBox (10-year battery claim) and InPost autonomous models. Their status reporting is sparse by design: KEBA sends status every 5 minutes in standby and wakes remotely (VERIFIED). INFERRED: heartbeat gaps on a battery unit are normal, so a fixed "missed heartbeat means fault" rule will raise false alarms.
- **Fridge.** Only Quadient, Luxer, Groundfloor and InPost "cool parcel" points are documented. INFERRED: a temperature reading and a compressor-fault event are needed for the software to own a cold-chain promise.
- **Hardware-agnostic software exists already.** Bloq.OS, Parcel Hive, Smiota and Harbor sell management software over several hardware kinds (REPORTED). EasyLocker's `LockerGateway` is the same pattern.

### 1.4 The low-cost route: generic lock boards over RS-485

**Boards and protocols**

| Board | Protocol as published | Source, status |
|---|---|---|
| LockIT 24-channel (Indian seller, full manual) | 9600 8N1, half duplex; unlock `8A addr lock 11 BCC`; status `80 addr lock 33 BCC` (lock `00` = all, reply is a bitmask); unsolicited `82` change frame; BCC is XOR of preceding bytes; DIP addressing; 12-24 V, pulse outputs for fail-secure locks, designed for 1-2 A, stagger about 100 ms. Board count per bus conflicts (11 in manual, 32 on shop page) | probots.co.in manual and product page (n/s), VERIFIED |
| Similar board, integrator notes | Replies can exceed 500 ms, no transaction id, a timed-out unlock may still have fired | github.com/Open-Locker/Open-Locker issue 307, VERIFIED |
| Kerong CU family (KR-CU16, CU24; KR-NCU has TCP to RS-485) | One third-party project: 9600 8N1, open `02 addr 4F lock chk 03`, rotary address, 24 locks per board | Third-party page VERIFIED as written; **no official Kerong or CU48 protocol document found** |
| Winnsen | Protocol not found | not found |

Command bytes differ by maker. Get the protocol document and test a sample board before ordering.

**Wiring.** Each lock has two power wires to a board output and two feedback wires (microswitch) to a board input. Whether "closed" reads as 0 or 1 depends on the lock type, so the adapter normalises it (LockIT manual, VERIFIED). **Compatibility trap:** the Kerong latch draws 2.4 A at 12 V, above LockIT's stated 1-2 A; use the 24 V (1.2 A) variant on a 24 V rail or a matching board. The latch has an emergency release lever, so route the releases to a keyed service compartment.

**Gateway.** A Raspberry Pi with an isolated USB-RS485 adapter (screen, camera, local database) or an ESP32 with a transceiver (keypad-only, low power). Terminate both bus ends, send one request at a time, poll door state, dedupe commands and never read a timeout as "did not open" (INFERRED from the pages above).

**Security of the bus.** The frames have no authentication, encryption, sequence or replay protection (INFERRED from the published frames; no advisory found). Anyone who reaches the two wires can send "open all". Keep the bus, boards and gateway inside the locked steel compartment, run no RS-485 outside it, expose no serial-to-TCP bridge, and alarm on any door opening the gateway did not command.

**24 h power budget** (INFERRED arithmetic; several loads are assumptions): Pi 3.5 W, 7 inch screen 2.15 W, keypad 0.5 W, USB adapter 0.25 W on the 5 V rail at 85% efficiency = 7.53 W; 4G router 1.5 W, one board 0.72 W, camera 4.75 W = 6.97 W; total 14.50 W x 24 h = 348 Wh, plus about 0.4 Wh for 100 lock pulses. With 80% depth of discharge and 20% ageing margin that is 523 Wh, so a **12.8 V 50 Ah LiFePO4** (640 Wh, about 35 h when new). Blanking the screen cuts this.

**Bill of materials, 24 doors (USD; KSh 130.2/USD)**

| Item | Low | High | Basis (all accessed 2026-12-24) |
|---|---|---|---|
| Steel cabinet | 553.00 | 1,500.00 | Low: extrapolated from a Kenyan indoor 9-door listing (furahafinds.com), REPORTED, not outdoor grade. High: **assumption**, no fabrication quote found |
| 26 locks (2 spares) | 123.50 | 732.11 | Kerong USD 4.75 (made-in-china.com) / LockIT INR 2,599 (probots.co.in), VERIFIED |
| Control board (high: plus spare) | 32.20 | 314.17 | Generic board listing, REPORTED, protocol unknown / LockIT INR 14,499 x2, VERIFIED |
| Raspberry Pi 4, SD, case | 115.61 | 135.61 | jumia.co.ke, REPORTED, plus assumption |
| 4G router | 38.39 | 229.00 | jiji.co.ke consumer unit / Teltonika RUT241 (5gstore.com), REPORTED |
| IP65 metal keypad | 38.50 | 65.00 | alibaba.com, ebay.com, REPORTED |
| Screen | 5.81 | 43.99 | 16x2 LCD, REPORTED / 7 inch Waveshare, VERIFIED |
| Power supply | 19.80 | 22.01 | Mean Well LRS-150-12, REPORTED |
| Charger / DC-UPS / converter | 30.00 | 80.00 | assumption |
| LiFePO4 battery | 115.20 | 195.85 | jumia.co.ke 50 Ah / jiji.co.ke 100 Ah, REPORTED |
| Camera | 38.40 | 72.96 | Kenyan listings, consumer grade, REPORTED |
| Wiring, fuses, adapter, glands | 40.00 | 120.00 | assumption |
| **Total** | **1,150.41** | **3,510.70** | about KSh 149,800 to 457,100 |
| Optional 150 W solar, controller, mount | 64.94 | 175.27 | jiji.co.ke, tdk.co.ke, REPORTED; mount assumed |
| **Total with solar** | **1,215.35** | **3,685.97** | |

The sum **excludes** shipping, import duty and VAT, assembly labour, canopy, anchoring, SIM and data, software and certification. Kenya adds IDF 2.5%, RDL 2% and VAT 16% to imports (PwC tax summary, reviewed 2026-07-17, VERIFIED). The duty rate and HS code for lockers, boards and locks were not found; a clearing agent should rule, since metal furniture attracts high EAC rates (INFERRED). The low figure is a bench prototype, not a durable street unit.

**Against imported units:** Chinese turnkey outdoor lockers list at USD 900-1,800 per piece FOB for 14-18 door models (Winnsen on made-in-china.com, VERIFIED) and USD 380-2,700 per set (Upus, door counts mostly unstated); Western hardware is USD 6,000-21,000 (section 1.2). A local build does not clearly beat a Chinese turnkey unit on hardware price. Its advantage is that EasyLocker controls the offline code logic, the protocol and the spares.

## 2. Controller and connectivity

### 2.1 What was found

| Topic | Finding | Source (date), status |
|---|---|---|
| Local controller API | Harbor Gateway runs a LAN service found over mDNS, one control board per tower, door-open attempts with sensor feedback, a local transaction store. Local open is 4 s per attempt, up to 2 attempts, ~9 s worst case; retries only on communication errors, never on hardware faults; one open per compartment at a time. The intro page quotes 20 s x 3 for door operations, so the two pages disagree. | docs.gateway.harborlockers.com (n/s) VERIFIED, inconsistent |
| Lock bus protocols | RS-485, CAN, MQTT, HTTP are not named by any shipping locker vendor page read. Harbor exposes `lockControllerId` and `lockPort`, which suggests addressable controllers with ports. | INFERRED. The only documented bus weakness is on a safe-deposit locker controller: RS-485 with no crypto (Wertheim, SEC Consult, 2026-06-15, VERIFIED) |
| Cellular | GSM SIM (Bloq.it), LTE modem (KEBA Flex SL, REPORTED). eSIM: not found. | VERIFIED / REPORTED |
| Bluetooth towers | Harbor: phone talks to the tower over BLE and to the internet itself; backend issues an SDK token plus a per-compartment open token. This is an online, token-gated model. | docs.harborlockers.com (n/s) VERIFIED |
| Offline validation, vendor | Quadient patent US 11,657,365 (granted 2023-05-23): each lock holds a per-cluster secret key, decrypts an authenticator, then checks signature, cluster id, expiry, a used-ID blacklist, a privilege bitmask and the compartment index. No authorisation is sent to the lock at open time. | Google Patents VERIFIED (first ~100k of 234k characters read) |
| Offline validation, other | CA 3018452 and US 10,424,143: locks hold a validation code and can validate enabling messages locally (REPORTED). KEBA's client app "runs on- and offline"; mechanism not described (VERIFIED). No vendor whitepaper names a scheme. | REPORTED |
| Offline clocks | IETF draft draft-rigopoulos-totp-offline-audit-01 (2026-11-30, experimental): a 20 ppm clock drifts a 30 s TOTP step in about 17.4 days; set the clock from a trusted source. | datatracker VERIFIED; not locker-specific |
| Firmware updates | KEBA: remote transfer of functions and texts (VERIFIED). OpenParcelBox plans OTA (VERIFIED). Others not found. | VERIFIED |
| Open-source stacks | OpenParcelBox specs repo (2026, "early planning"; MQTT, webhooks, Home Assistant, LoRaWAN; offline verification not described; licence not stated). Hobby projects exist (ha-esp-locker, DelBox). No production-grade open-source multi-compartment parcel locker stack found. "Open Locker Network": not found. | GitHub VERIFIED (OpenParcelBox); others REPORTED |
| Standards | CEN/TS 17457 covers home parcel receptacles only (digital opening rights issued by trust services; published 2020; status in 2026 unclear). CEN/TC 331 merging into CEN/TC 320 (2026-03-31). An ISO/TC 344 draft on locker hardware/software/data interfaces is in development (REPORTED, ISO page 403). "EN 17421": not found. No locker-specific UPU standard found. | cencenelec.eu VERIFIED; others REPORTED |
| Labels and IDs | GS1 SSCC is the only mandatory element of the GS1 logistics label, carried in GS1-128, with 2D codes allowed alongside; the CEN parcel label endorses SSCC. UPU S10 is a 13-character item identifier. GS1 Digital Link has pilots, no mandate found. | gs1.org (2019-2021) REPORTED |
| Open networks in practice | DeinFach with Bloq.it (2025-02), GLS+DPD "inboxx" (2026-03), Quadient Italy open network (2025-10) (REPORTED). A June 2024 ERGP report on access to parcel infrastructure exists, unread. | REPORTED |

### 2.2 What real products do offline

| Product or scheme | Offline behaviour | Source, status |
|---|---|---|
| igloohome algoPIN | Time-derived PINs (hourly 1-672 h, daily 29-367 days, one-time 24 h). Longer codes must first be used within 24 h. Deleting one needs Bluetooth at the lock | seam.co igloohome guide, VERIFIED |
| TTLock-family offline codes | 6-9 digits, timed, one-time or recurring; change or delete needs Bluetooth; an "erase" code wipes all | help.33lock.com, VERIFIED (reseller page) |
| dormakaba Oracode | Codes match pre-programmed time slots; cannot be deleted, valid until expiry | docs.seam.co, REPORTED |
| Master Lock temporary codes | 4-hour blocks; resyncing the lock invalidates earlier and future codes; clocks drift | sdkdocs.masterlockvault.com, REPORTED |
| Delivery one-time codes patent US 8358195 | Look-ahead window; using a later code can reject an earlier unused one | USPTO, REPORTED (claims and status not checked) |
| Quadient patent US 11,657,365 | Per-cluster key, signed authenticator checked on the lock with expiry and used-id list | Google Patents, VERIFIED (partial) |
| Bloq.it | A webhook name for offline drop-off awaiting sync appears in a search snippet | REPORTED, docs host did not resolve |
| KEBA, SwipBox, gym keypad locks | How a pickup code is checked offline was **not found** | not found |

Offline codes in the lock industry share one weakness: **they cannot be revoked until something reaches the lock.** The Sciener flaws in section 4 are Bluetooth and gateway flaws, not attacks on the offline PIN maths. Several patents cover time-window PINs, so counsel should check freedom to operate before using one.

Standards: HOTP requires server throttling and a look-ahead window (RFC 4226, 2005-12, VERIFIED); a used TOTP must not be accepted twice (RFC 6238, VERIFIED); NIST SP 800-63B-4 caps consecutive failures at 100 and at 10 for local activation secrets (VERIFIED).

### 2.3 Offline short-code design for a keypad and feature phone

A signed token cannot be typed on a keypad. It stays useful for smartphone QR; keypad pickup needs the lock to already know something about each code.

**Options**

| Option | How it works | Revocable | Expiry | Stolen controller yields | Verdict |
|---|---|---|---|---|---|
| A. Pre-synced random codes | Server makes a random code per parcel and syncs a keyed verifier to the locker before the parcel travels | At next contact | Exact, per parcel | Live codes of one locker, and only if the device key is extracted | **Recommended** |
| B. HOTP counter per compartment | Code = HOTP(compartment key, counter); locker accepts a look-ahead window | Only by advancing the counter | None without a clock | Every future code of that locker | Rejected |
| C. Time-window HMAC (algoPIN style) | Code encodes a window; no sync needed | No | Coarse | Every future code of that locker | Rejected for recipients |
| D. Code plus phone suffix | Not a separate scheme: the suffix selects the grant so guesses do not multiply across doors | As the underlying scheme | As underlying | Suffixes only | **Add to A** |

**Recommended design (INFERRED; our own, to be threat-modelled and tested)**

1. **Reservation.** The server creates a 6-digit random code and a spare for the parcel. It sends the locker a batch signed with the server's private key: grant id, compartment, hash of the last 4 phone digits, HMAC of each code under a per-locker key, not-before, expiry. **No parcel is dispatched to a locker that has not acknowledged its grant.**
2. **Deposit.** Courier or locker reports the deposit (the courier's phone can carry the signed event if the locker link is down). Only then does the server SMS the code. For pay-on-delivery, **the code is sent only after payment is confirmed**. The locker needs no payment connectivity, because the secret is withheld until paid. This matches InPost's release-after-payment rule.
3. **Pickup.** Recipient types phone last 4 + code. The locker checks the signature of its batch, expiry, attempt count and the HMAC, opens, and marks the grant used in durable storage.
4. **Resend and re-issue.** USSD or SMS "resend" reaches the server, not the locker, so it works while the locker is offline. It sends the spare code; first use of the spare voids the primary on the locker. A third code needs the locker to sync.

**Code length and attempt limits**

| Limit | Value | Effect |
|---|---|---|
| Per grant | 5 failures then 15 min pause; 15 failures in total locks the grant until re-issue or attendant | An attacker who knows the suffix has at most 15 guesses against 2 live codes: 15 x 2 / 1,000,000 = **3 in 100,000** |
| Per keypad | 10 failures in 10 min pauses the keypad, with growing delay; counter survives power loss | A blind attacker must hit suffix and code: with 24 live parcels, about 5 in a billion per guess |
| Without the suffix selector (not recommended) | 24 doors x 2 codes | About 1 in 21,000 per guess, which adds up over days |

Guessing risk does not grow with offline hours, because limits are stored on the device. Offline duration only affects revocation lag.

**Lifetime.** Grant expiry = pickup deadline (default 72 h), hard cap 7 days. After 24 h without contact the server stops assigning new parcels to that locker; existing pickups continue until each grant expires.

**Stolen controller.** Holds no names, full phone numbers or payment data. With the per-locker key in a secure element, the thief learns nothing usable offline. If the key is extracted, the live codes of that locker can be brute-forced, but a thief inside the cabinet can already drive the locks directly. It holds only the server's public key, so it cannot forge grants for any locker. Respond by revoking the device credential and re-issuing that locker's codes.

**Revocation.** Delivered on the next sync, or carried as a signed update by a courier or technician phone; signed SMS to the modem is a possible third path (not verified). Until one arrives, a revoked code still opens the door. For an urgent case, send the custodian.

**Clock.** Battery-backed clock set on every sync. The device never accepts time moving backwards past its last stored value; a large jump raises an alarm.

**Reconciliation.** The device keeps a signed, sequence-numbered, append-only log. On reconnect the server applies each event once.

| Conflict found on reconnect | Server action |
|---|---|
| Door opened with a grant the server had revoked | Record as collected after revocation, alert, investigate |
| Deadline passed while the locker was unsynced | Do not expire or raise a return task until sync or a site visit |
| Door opened with no grant | Tamper alarm |
| Gap in sequence numbers | Alert; treat the log as incomplete |

**Residual risk.** A forwarded or shoulder-surfed SMS works (bearer code); SIM swap; revocation lag while offline; an attacker who knows a phone suffix can lock a grant on purpose; a corrupt insider with server access can issue codes.

**v1 recommendation: offline-capable for keypad pickup, online-only for everything else** (creating, reserving, paying, re-routing, overrides). Option A is a small addition on the server (a grant batch and an event upload) and most of the work sits in the gateway software, which the low-cost build lets EasyLocker own. An imported locker can only do this if its vendor exposes it; no public vendor interface for offline grants was found, so declare it as an adapter capability. This changes plan D4 and H02: the server must keep each code encrypted until it is sent and the spare until collection, rather than storing only a hash.

---

## 3. Reference architecture and the `LockerGateway` recommendation

### 3.1 Three designs compared

| Property | A. Online-only | B. Offline-capable | C. BLE app-only |
|---|---|---|---|
| Who validates a code | Server, per open | Server normally; lock verifies signed token when offline | Server issues a short-lived open token; phone relays it to the lock over BLE |
| Dependency on locker uplink | Total. Uplink down means no pickups | Degraded. Pickups continue within grant lifetime | Locker needs none; the phone needs internet (Harbor model) |
| Hardware needed | Any networked controller | Controller with secure key store, battery-backed RTC, used-id store | Controller with BLE, battery; no screen or terminal |
| Unlock latency | Network round trip + hardware | Local verification, near-instant offline | BLE connect + server round trip on the phone |
| Security weak points | Replay of commands, uplink spoofing | Key extraction from a lock, offline revocation lag, clock drift | BLE relay and replay (section 4, entries 1-3), phone loss, revocation, no recipient without a smartphone |
| Fits plan decisions | Current D4 text | Recommended for v1 keypad pickup (section 2.3); changes D4 | Cheapest hardware; conflicts with H22 (QR presence proof) unless the token is bound to a rotating on-site value |
| Real examples | Harbor cloud API; typical networked lockers | Quadient patent design; KEBA offline client (mechanism unknown) | SwipBox Infinity, Harbor towers |

### 3.2 Recommendation

Keep one hardware-agnostic `LockerGateway` port with the simulator first, but make v1 offline-capable for keypad pickup (section 2.3) instead of online-only. Design the port for **all three** modes, because it is the grant and event model that differs, not the commands. Specifically:

- The platform issues an **access grant** and the gateway turns it into whatever the hardware needs: an online unlock command (A), a signed offline authenticator provisioned to the lock (B), or an open token handed to the phone (C). For keypad pickup the offline artefact is the pre-synced grant of section 2.3; a signed token is only for QR.
- The platform treats every open as **outcome-unknown until a door event confirms it**. Harbor's cloud API returns an explicit "outcome unknown" error (`gateway_stalled`) for exactly this reason (VERIFIED).
- Adapters declare **capabilities** (offline_grants, door_sensor, occupancy_sensor, camera, temperature, payment_terminal, ble_open, battery_status) so plan rules such as H29 ("door-open and door-closed events plus photo") degrade explicitly, not silently, on hardware that lacks them.

### 3.3 Commands and events, checked against public interfaces

**Read for this check:** Harbor Gateway and Harbor SDK/apps docs (counted as one vendor), Pitney Bowes Locker API and webhooks, GLS/NXT webhooks, BOX NOW Partner API, Aituo and Bestwond (Chinese OEM clouds), KioskForce, superRoute, Yopoint, Unisend, The Courier Guy (PUDO), DPD Baltics, InPost FAQ and tracking events, and the LockIT board manual. **Not obtainable:** Bloq.it (docs host does not resolve), Cleveron, SwipBox, Quadient, TZ, Parcel Hive, Smiota, Luxer property product (no public endpoint docs); DHL's portal refused; no official SF/Hive Box docs. KEBA publishes SDK names without a function list.

**Verdict:** COMMON = three or more independent vendors read; VENDOR-SPECIFIC = one or two; INVENTED = no public interface found, our own design.

**Commands**

| Command | Verdict (count) | Seen in |
|---|---|---|
| `ReserveCompartment` | COMMON (6) | Harbor, Pitney Bowes, Aituo, Bestwond, KioskForce, GLS (state) |
| `OpenForTransaction` | COMMON (5) | Harbor, Pitney Bowes, Aituo, Bestwond, KioskForce |
| `ReleaseTransaction` | COMMON (5) | same five |
| `OpenCompartmentById` | COMMON (6) | Harbor, Pitney Bowes, Aituo, Bestwond, KioskForce, LockIT |
| `GetCompartmentState` | COMMON (5) | Harbor, Pitney Bowes, Aituo, Bestwond, LockIT |
| `GetDeviceInfo` | COMMON (6) | Harbor, Pitney Bowes, Aituo, Bestwond, KioskForce, Yopoint |
| `ListCompartmentTypes` | COMMON (5) | Harbor, Pitney Bowes, Aituo, GLS, Bestwond |
| `IssueOrRotateAccessCode` | COMMON (5) | Harbor apps, Aituo, BOX NOW, GLS, superRoute |
| `GetOrListReservations` | COMMON (3) | Harbor, Pitney Bowes, KioskForce |
| `CancelParcel` | COMMON (9) | Pitney Bowes, Aituo, Bestwond, KioskForce, GLS, BOX NOW, PUDO, Unisend, InPost |
| `ConfirmDeposit` | COMMON (4) | Pitney Bowes, Bestwond, KioskForce, BOX NOW |
| `DeclareReturn` | COMMON (6) | Pitney Bowes, Aituo, GLS, BOX NOW, PUDO, Unisend |
| `SearchPoints` (platform query, not a device command) | COMMON (6) | Pitney Bowes, KioskForce, BOX NOW, PUDO, Unisend, DPD |
| `RegisterWebhook` | COMMON (3) | Pitney Bowes, Bestwond, Unisend |
| `OpenAllCompartments` | VENDOR-SPECIFIC (2) | Harbor, LockIT |
| `SetOrClearOutOfService` | VENDOR-SPECIFIC (2) | Harbor, KioskForce |
| `GetDeviceLogs` | VENDOR-SPECIFIC (2) | Harbor, Bestwond |
| `PollRequest` | VENDOR-SPECIFIC (2) | Harbor, Unisend |
| `RevokeGrant` | VENDOR-SPECIFIC (1) | Harbor apps (disable code); offline revocation not stated |
| `ProvisionOfflineGrant` | **INVENTED** | Only a patent, no public interface |

**Events**

| Event | Verdict (count) | Seen in |
|---|---|---|
| `ParcelStateChanged` | COMMON (11) | Harbor, Pitney Bowes, Aituo, Bestwond, KioskForce, GLS, BOX NOW, superRoute, DPD, InPost, Unisend |
| `ParcelDeposited` / `ParcelCollected` | COMMON (5) | Pitney Bowes, Aituo, Bestwond, KioskForce, superRoute |
| `CompartmentDoorChanged` | COMMON (4) | Harbor, Bestwond, LockIT, superRoute (opened only) |
| `ReservationExpired` | COMMON (3) | Pitney Bowes, GLS, superRoute |
| `OpenAttemptFailed` (asynchronous) | VENDOR-SPECIFIC (1) | KioskForce |
| `ServiceStateChanged` | VENDOR-SPECIFIC (2) | Harbor, GLS (locker level; none per compartment) |
| `DeviceHeartbeat` | VENDOR-SPECIFIC (1) | Harbor (`POST /heartbeat`, offline after 5 min by default) |
| `UncommandedOpen` / `TamperAlarm` | VENDOR-SPECIFIC (1) | Harbor `commanded=false` |
| `PointStatusChanged` | VENDOR-SPECIFIC (1) | GLS |
| `OfflineOpenReported` / event-log upload | **INVENTED** | Only an unread Bloq.it search snippet |

**What this means**
- The reserve, open, release, open-by-id and state core is safe to make mandatory for every adapter.
- Out-of-service control, open-all, heartbeat, tamper and async polling rest mainly on Harbor. Make them optional capabilities.
- The two offline items are ours. Give them their own tests and threat model and do not call them industry practice.
- Copy from Harbor: door events with a strictly increasing cursor, a `commanded` flag and a snapshot for resync. Copy from its cloud API: idempotency keys, 202 plus poll, an explicit outcome-unknown error and per-key rate limits.
- Retry communication errors only, never hardware faults. Order events by sequence or event time. Sign webhooks. Harbor's local API page describes no authentication; ours must authenticate each device and sign each command.

---

## 4. Threat catalogue (53 entries)

Columns: threat, real-world example (source, date, status), root cause, control, evidence class. **LOCKER** = evidence from parcel or delivery lockers or their operators. **ANALOGY** = another device class, or general parcel and courier work. **NONE** = inferred only. VERIFIED means the fetched page says it, not that the event was independently confirmed. Entries 1 to 15 concern devices, 16 to 25 data and phishing, 26 to 42 physical, fraud and process, 43 to 53 were added in Revision 2.

| # | Threat | Real-world example (source, date, status) | Root cause | Control | Evidence class |
|---|---|---|---|---|---|
| 1 | BLE proximity relay unlocks | NCC Group relayed BLE traffic with ~8 ms added latency and unlocked a car from ~25 m. nccgroup.com research blog, 2022-05-15, VERIFIED | Proximity inferred from signal, link encryption does not detect relays | No passive unlock; explicit user action plus server-checked token; UWB ranging if proximity is needed | ANALOGY |
| 2 | Unlock key derived from public identifier | Tapplock keys were MD5 of the broadcast MAC. pentestpartners.com, 2018-06-13, VERIFIED | Secret derived from non-secret data | Random per-device keys from a CSPRNG | ANALOGY |
| 3 | Static or replayable unlock message | Master Lock D1000 replay unlocks. USENIX WOOT '25, 2025-08, VERIFIED. Ultraloq CVE-2022-46480, NVD page did not render, REPORTED | No nonce, no freshness | Challenge-response with nonce and counter; single-use signed tokens with expiry | ANALOGY |
| 4 | Revoked access still opens the lock | Sciener virtual keys deleted in app still work (CVE-2023-6960), CERT/CC VU#949046, 2024-03-07, VERIFIED. Same at Master Lock (WOOT '25) | Revocation enforced only in app or cloud | Device-enforced revocation: short token life, deny list, key rotation | ANALOGY |
| 5 | Unauthenticated firmware update | Sciener BLE firmware update unauthenticated (CVE-2023-7017), VU#949046, VERIFIED | No signature check | Signed firmware, verified boot, anti-rollback | ANALOGY |
| 6 | Protocol downgrade or plaintext accepted | Sciener plaintext commands accepted (CVE-2023-7005, -7009), VU#949046, VERIFIED | Negotiable security level | One mandatory secure protocol, reject plaintext | ANALOGY |
| 7 | Key reuse across devices | Sciener shared AES key (CVE-2023-7003); Wertheim SafeController hard-coded keys, sec-consult.com, 2026-06-15, both VERIFIED. Locker: DHL Packstation app keys identical for all users (heise, 2016-06-24, VERIFIED) | Fleet-wide or hard-coded secrets | Unique per-device credentials, secure element, standard AEAD | LOCKER |
| 8 | Brute-forceable unlock key, no throttle | Sciener unlimited challenge requests (CVE-2023-7006), VERIFIED | No attempt limit on device | Device-side counters, back-off, lockout | ANALOGY |
| 9 | Gateway or server impersonation | Sciener gateway connections not validated (CVE-2023-7007, -7004), VERIFIED. Locker: Packstation Bluetooth design lets an attacker sit between locker and server (Troopers 2025 abstract, VERIFIED) | No mutual authentication | mTLS or signed device identity; pinning in apps | LOCKER |
| 10 | Unprotected controller-to-lock bus | Wertheim: no crypto on RS-485 (CVE-2026-34021), insufficient transport encryption (CVE-2026-34022), 2026-06-15, VERIFIED. A safe-deposit locker controller, not a parcel locker | Trust in a physically reachable bus | Authenticate and encrypt the internal bus; tamper switches; treat the cabinet interior as hostile | ANALOGY |
| 11 | End-of-life hardware that cannot be fixed | Wertheim vendor said the fix is impossible for missing hardware support; Sciener vendors silent since 2023-11-02, both VERIFIED | No update path or support commitment | Require OTA capability and a stated support period (UK PSTI, EU CRA) | ANALOGY |
| 12 | Credential forging via broken RFID key derivation | Unsaflok, MIFARE Classic, ~3M hotel locks, Kaspersky/BleepingComputer, 2024-03, REPORTED. Locker: forged Packstation customer card plus app code (heise 2016, VERIFIED; magstripe, not RFID) | Legacy crypto plus derivable keys | Modern credential technology with per-card diversified keys, online revocation | LOCKER |
| 13 | Hard-coded secrets, default broker credentials | Hickory Smart deadbolt, CVE-2019-5632/-5633/-5634, Threatpost, 2019-08, REPORTED. Locker: static keys extractable from the Packstation app (heise 2016, VERIFIED) | Secrets in app storage, shared defaults | No default or shared credentials; platform keystores; TLS to brokers | LOCKER |
| 14 | Kiosk escape on the touchscreen | Samsung One UI Home CVE-2025-21032 escapes kiosk mode on Android 14/15, 2025, REPORTED. No locker-specific escape found. Locker: Australia Post kiosk exposed Windows menu; a Chinese terminal reached the desktop (REPORTED) | OS shell reachable through launcher, notifications, hardware keys | Dedicated-device mode, locked task, disabled system UI/USB/IME, OS patch policy | LOCKER |
| 15 | Exported service on kiosk app | Bluebird kiosk app CVE-2025-5344, rapid7.com, 2025, REPORTED | Exported component without permission check | Signature-level permissions, minimal exported surface, static analysis in CI | ANALOGY |
| 16 | Tracking-number enumeration | UPS tracking numbers iterable, sender location and recipient name exposed without login. insinuator.net, 2024-04-10, VERIFIED | Predictable identifiers, PII before auth | Random 128-bit parcel ids, data minimisation on public pages, per-id rate limits (plan H30) | ANALOGY |
| 17 | Public API leaks recipient address | DPD unauthenticated endpoint returned a map highlighting the recipient address, disclosed 2022-02-07, pentestpartners.com, VERIFIED. Locker operator: InPost sender portal briefly showed other accounts' parcels, 2019-03 (REPORTED) | Missing object-level authorisation | Authorisation on every object (OWASP API1/API3:2023) | LOCKER |
| 18 | Mass harvesting through tracking pages | Korean carriers: 4.4M names, 2.5M phone numbers harvested by enumeration (academic paper, 2020), REPORTED | Structured numbers plus open tracking | As 16, plus bot management and bulk-access alerts | ANALOGY |
| 19 | Proof-of-delivery photos retrievable | Amazon delivery photos accessible for months (CBC, date n/s; fetch 403), REPORTED | Guessable image URLs | Signed expiring URLs, authorisation check (plan H42) | ANALOGY |
| 20 | SMS phishing imitating the locker operator | InPost warned of SMS impersonation, 2019-11-01, VERIFIED; CERT Polska forwarding number 8080, REPORTED | Recipients cannot authenticate sender; lookalike domains | Publish a "we never ask for X" rule; fixed link domain; in-app status; takedown pipeline | LOCKER |
| 21 | Packstation phishing | Verbraucherzentrale: fake "incomplete address" SMS, DHL says it never asks for payment by SMS, date n/s, REPORTED | Same as 20; PIN solicited off-channel | Code only ever entered at the locker; never request it via link | LOCKER |
| 22 | Scale of delivery-scam impersonation | Evri took down 12,000 malicious pages in 12 months, scam reports +235%, 2024-10-14, VERIFIED (vendor figures) | Cheap lookalike domains, bulk SMS | Brand monitoring and fast takedown; report channels | ANALOGY |
| 23 | Social-engineered code theft | CERT Orange variant asks a code to "authorise" locker choice, date n/s, REPORTED. Locker: CERT Orange, fake InPost SMS ending in WhatsApp device linking, 2026-06-17, VERIFIED | OTP not bound to purpose | Purpose-bound messages with "never share"; no OTP flows that resemble third-party logins | LOCKER |
| 24 | Fake QR stickers on public pay-by-scan machines | Mississauga: ~80 stickers on parking machines, 2026-04-24, VERIFIED. No parcel-locker case found | Static printed QR cannot be authenticated | No static public QR for payment or pickup; short-lived on-screen codes; tamper-evident labels; inspection rounds | ANALOGY |
| 25 | Fake QR on collection notices | Swiss NCSC weekly review, 2026-06, REPORTED | QR hides destination | Notices carry no QR or pay links; domain allow-list | ANALOGY |
| 26 | Forced entry and theft | InPost locker in Blackley, Manchester ransacked (inkl, fetch 403, date n/s); Australia Post forced lockers; Amazon Hub screen broken, all REPORTED. Locker: 77 compartments opened with a pick (Polish police, 2025-10-17, VERIFIED); about 20 doors pried (Czech Republic, 2026-12, VERIFIED) | Door and hinge strength at unattended sites | Hardened doors, per-door tamper sensors, alarm to ops, CCTV, anchoring, lit sites | LOCKER |
| 27 | "Empty locker" disputes | Which?: GBP 179 item shown collected was found empty, 2026-11-20, VERIFIED | No evidence of who opened or what was inside | Door events with credential id, camera snapshot or weight at load and unload, retained for disputes (plan H29) | LOCKER |
| 28 | Delivery-side fraud | Which? same article: emptied parcels, drive-by photos; police parcel-theft reports 6,851 to 12,802, VERIFIED. Courier collusion at lockers: not found. Locker: courier kept 18 parcels instead of loading the locker (tvn24, 2024-02-02, VERIFIED) | Weak proof of deposit | Locker-side proof (door event + parcel scan + photo or weight), courier identity per deposit, anomaly detection per courier | LOCKER |
| 29 | Code plus phone number is enough to collect | InPost help page: anyone with the phone number and code can collect, n/s, VERIFIED; scambusters.org, REPORTED | Bearer-token model | Single-use, short TTL, rate limits, notify on collection, app or second factor for high-value parcels | LOCKER |
| 30 | SIM-swap code interception | UK NCSC blog, 2026, REPORTED; FBI IC3 PSA 2022-02, REPORTED. No locker case found (INFERRED applicability) | SMS as only channel | In-app authenticated codes, passkeys for high-value parcels | ANALOGY |
| 31 | Radio jamming | LAPD and Edina MN warnings about Wi-Fi jammers in burglaries, 2024-03, REPORTED (suspected, not proven); Black Hat 2015 Zigbee jam-and-rejoin sent keys in clear, 2015-08, REPORTED | Single wireless uplink, keys sent in clear on rejoin | Wired plus cellular backup, jam detection, fail-secure doors, local log buffer | ANALOGY |
| 32 | White-label supply chain | Sciener firmware sold under other brands, eight CVEs unpatched at 2024-03-07, VERIFIED; Zbtlink router backdoor, CSA 2026-08, REPORTED (vendor disputes) | Opaque OEM chain | Supplier security terms, SBOM (CRA 2027-12-11), firmware provenance, right to audit | ANALOGY |
| 33 | Cleartext transport to cloud | Tapplock app used HTTP, 2018-06-13, VERIFIED | No TLS | TLS 1.2+, pinning, mTLS for devices | ANALOGY |
| 34 | Malformed-input DoS or corruption on BLE stack | Master Lock D1000, WOOT '25, 2025-08, VERIFIED | Unsafe parsing | Fuzzing in CI, memory-safe parsers, watchdog | ANALOGY |
| 35 | Audit-log forgery and suppression | Master Lock forged or blocked audit events, WOOT '25, VERIFIED. Insider misuse of manual override at lockers: not found (INFERRED). Locker: research says a false 'returned' status could be injected (it4sec summary, 2025-09-04, VERIFIED as summary) | Unauthenticated telemetry | Signed, sequence-numbered, append-only device logs; override needs a second approver and an alert (plan H23) | LOCKER |
| 36 | Temporary-access abuse | Master Lock: a guest can extend access and lock others out, WOOT '25, VERIFIED | Validity held in modifiable client data | Server- and device-signed validity windows | ANALOGY |
| 37 | Most BLE locks remotely openable | DEF CON 2016: 12 of 16 BLE locks unlockable, Tom's Guide, year inferred from URL, REPORTED | Systemic weak BLE auth | Independent pentest before launch; test against ETSI EN 303 645 | ANALOGY |
| 38 | Locker address data errors | Amazon Hub locker addresses wrongly added to some address books (PolitiFact 2023-12-12), REPORTED | Operator data error | Change control and validation on address-book updates | LOCKER |
| 39 | Locker hoarding and expired-code reuse | No incident found (INFERRED) | Unbounded reservations, codes not invalidated | Per-account quotas, auto-expiry, single-use codes invalidated on first open | NONE |
| 40 | Cash-on-delivery or payment fraud at the locker | No incident found (INFERRED). Related: M-Pesa fake-reversal scam documented by Safaricom, 2025-03, REPORTED. Locker: phones ordered pay-on-delivery then pried out (Czech, 2026-12, VERIFIED); payment skipped by a lookalike app (Ukraine, 2026-04, REPORTED) | Payment decoupled from release | Release only on a server-verified payment callback; never trust SMS or screenshot proof | LOCKER |
| 41 | Recipient account takeover | Not found for lockers (INFERRED). Locker: Packstation deliveries under false identities and phished credentials (heise VERIFIED; channelpartner.de REPORTED) | Weak auth, credential stuffing | Passkeys or MFA, new-device alerts, rate limits (OWASP API2:2023) | LOCKER |
| 42 | Vendor with no disclosure channel | Sciener, Wertheim and Tapplock slow or dismissive, CERT/CC, SEC Consult, Pen Test Partners, VERIFIED. Locker: DHL first dismissed the 2016 report, then disabled the function (VERIFIED) | No PSIRT or VDP | Published VDP and acknowledgement timeline (UK PSTI, ETSI EN 303 645, CRA reporting from 2026-09-11) | LOCKER |

**Added in Revision 2**

| # | Threat | Real-world example (source, date, status) | Root cause | Control | Evidence class |
|---|---|---|---|---|---|
| 43 | Biometric spoofing at the kiosk | Hive Box face pickup opened with a printed photo; a media retest opened 4 of 5 times; feature withdrawn. thepaper.cn, 2019-10-20, VERIFIED | Face match without liveness | No face-only release; liveness plus a second factor; spoof test before rollout | LOCKER |
| 44 | Network-side compromise of a locker fleet | PickPoint: attack through the lockers' internet providers affected about 2,732 lockers (about 25%), December 2020. rbc.ru, 2021-01-19, VERIFIED. Press reports say doors opened and about 1,000 parcels were taken (oborot.ru); the company said most lockers were cut off and their orders not opened, with 198 orders compensated. Accounts conflict | Method not published | Device-verified signed commands, cap and alarm on mass opening, fail closed on link anomalies | LOCKER |
| 45 | Payment-state bypass by the client | Lookalike app made locker parcels show as paid, about UAH 500,000. dev.ua, 2026-04, REPORTED | Payment state settable by the client | Release only on server-verified provider confirmation | LOCKER |
| 46 | Lock picking with no visible damage | 77 compartments, Polish police, 2025-10-17, VERIFIED | Pickable mechanical path | Pick-resistant latch, uncommanded-open alarm | LOCKER |
| 47 | Lockers as drop points for identity and card fraud | Police Victoria, 2026-04-28; heise 2016, both VERIFIED | Accounts obtainable with stolen identities | Identity checks, velocity rules per device and payment | LOCKER |
| 48 | Contraband moved through lockers | Police Victoria VERIFIED; Nantong e-cigarette liquid through Hive Box, 2022, REPORTED | No acceptance inspection | Declared contents, traceable sender, inspection duty | LOCKER |
| 49 | Universal mechanical key theft or insider sale | USPS arrow keys open parcel lockers and cluster boxes (USPS OIG, justice.gov, 2024-2026, REPORTED) | One key for many cabinets | No universal keys; audited electronic override; key register | LOCKER |
| 50 | Release code exposed on paper | Japan: PINs taken from missed-delivery slips (2025-08, REPORTED) | Code left in an insecure mailbox | Never print the code | LOCKER |
| 51 | Operator back-office breach | InPost internal system dumped with plaintext passwords and physical-security notes, 2017-08-24, VERIFIED | Plaintext credentials | Hashing, segmentation, minimisation | LOCKER |
| 52 | Flaw in a carrier's shop plugin | CVE-2026-142509, stored XSS in an InPost WordPress plugin (aggregator page, 2026-12-05, VERIFIED; not checked on NVD) | Unescaped input | Dependency inventory, output escaping | LOCKER |
| 53 | Person shut in a large compartment | 15-year-old in a Nova Poshta locker, 2026-07, REPORTED | No internal release | Internal release or occupancy sensing on large doors | LOCKER |

**Evidence split**

| Set | LOCKER | ANALOGY | NONE | Total |
|---|---|---|---|---|
| Original 1-42 | 18 | 23 | 1 | 42 |
| Added 43-53 | 11 | 0 | 0 | 11 |
| **All** | **29** | **23** | **1** | **53** |

Weaker LOCKER entries resting only on REPORTED locker evidence: 14, 17, 21, 38, 45, 49, 50, 53. Searched and not found: locker arson or explosions, criminal fake lockers, exposed operator dashboards, delivery drivers misusing locker access codes, API flaws at Pargo, BOX NOW or Amazon Hub.

### 4.1 Controls that appear most often

1. Anti-phishing posture: operator "never asks for X", no static public QR, in-app codes only, fast takedown (entries 20-25, 30), about 7.
2. Unique per-device secrets, no derived, default or hard-coded keys (2, 3, 7, 8, 13), about 6.
3. Short-lived, single-use, server-signed unlock tokens with freshness (1, 3, 4, 29, 36, 39), about 6.
4. Device-enforced revocation, expiry and attempt throttling (4, 8, 29, 36, 39), about 5.
5. Object-level authorisation, random ids, data minimisation on public APIs (16-19, 41), about 5.
6. Signed firmware, update path, published support period (5, 11, 32, 42), about 4.
7. Tamper-evident logs plus door-event evidence at load and unload (26-28, 35), about 4.

### 4.2 Standards that map to controls

| Standard | Relevant content | Source, status |
|---|---|---|
| UK PSTI Security Requirements Regulations 2023, Sch. 1 | No default or counter-derived passwords; published security contact with acknowledgement timeline; published minimum update period | legislation.gov.uk/uksi/2023/1007/schedule/1/made, VERIFIED |
| EU Cyber Resilience Act (Reg. 2024/2847) | Reporting duties from 2026-09-11; main obligations from 2027-12-11 | commission.europa.eu, 2026-09-11, VERIFIED. Fines (EUR 15M / 2.5%) REPORTED (law-firm commentary) |
| OWASP API Security Top 10 2023 | API1 object-level authorisation through API10 | api-security.owasp.org, VERIFIED |
| ETSI EN 303 645 | No default passwords, VDP, updates, secure storage and communication | PDF unreadable; provision list INFERRED from general knowledge |
| NIST IR 8259 | Withdrawn 2026-04-20, replaced by Rev. 1 (not read) | csrc.nist.gov, VERIFIED |
| OWASP IoT Top 10 | Edition 2018 only confirmed | VERIFIED edition |

---

## 5. Operations reality

| Topic | Finding | Source (date), status |
|---|---|---|
| Fault classes | Door/lock (jammed latch, actuator, misalignment), control electronics (frozen controller, screen, scanner), connectivity, power, cold-chain compressor or sensor, vandalism or weather ingress, software configuration (wrong sizes, duplicate codes) | oxmaint.com (n/s), a maintenance-software vendor blog; VERIFIED that it says this; not independent data |
| Maintenance cadence | Daily remote review, weekly site check, monthly test of every compartment, quarterly electrical and backup check, annual full inspection | same, VERIFIED (vendor guidance) |
| Repair priorities | P1 bank offline, P2 trapped parcel or cold fault, P3 compartments unavailable, P4 cosmetic | same, VERIFIED |
| Remote diagnostics | Parcel Pending warranty includes remote system monitoring; Bloq.it Vitals.OS monitors units 24/7 and runs a 15-day burn-in per locker before full rollout | parcelpending.com, bloq.it (n/s), VERIFIED (vendor claims) |
| Power and connectivity failure handling | Battery backup, manual key override, offline behaviour: not stated on any vendor page read | not found |
| Cold and heat | Bloq.it tested -20 to 70 C; Parcel Pending outdoor kiosk -25 to +50 C with heating and A/C; Peaktech retail locker -20 to 40 C (REPORTED) | VERIFIED / REPORTED |
| Stuck or abandoned parcels | Practice is a collection window, reminders and scheduled removal; no operator procedure document found | oxmaint.com, ship24.com, VERIFIED as practice description |
| Remote open of a stuck door | Harbor local API: open by id for maintenance, ignores transaction and out-of-service checks | VERIFIED |

INFERRED consequences for the plan: a stuck-door procedure needs a physical key or an out-of-band service code that works without the platform, a trapped-parcel ticket class (P2), and a cleaning/inspection checklist as a recurring maintenance ticket.

---

## 6. Payments at lockers

### 6.1 Options compared

| Option | How it works | Strength | Weakness |
|---|---|---|---|
| Card terminal on the locker | Locker holds a PTS-approved terminal | Works without a phone | PCI scope, skimmer risk, no PSD2 unattended-terminal exemption for vending-type payments (6.3); terminal cost and maintenance |
| Pay-by-link / hosted checkout | Link or app opens a PSP-hosted page; locker opens after payment confirms | Card data never touches you (SAQ A is the usual fit, REPORTED), SCA handled by PSP | Needs recipient's phone and data |
| Mobile money (M-Pesa STK push) | Server asks Daraja to prompt the phone; customer enters PIN; callback reports result | Dominant method in Kenya; no card hardware | Callback timing, fake-reversal social engineering |

InPost's rule is the clearest published precedent: no cash at the locker; the recipient pays in the app, by pay-by-link or BLIK, and the code releases after payment confirms (bliskociebie.inpost.pl, n/s, VERIFIED).

### 6.2 M-Pesa Daraja STK push (third-party guides, corrected from Safaricom's documentation; see research 11, section 1)

| Item | Value | Source (date), status |
|---|---|---|
| Flow | Server posts shortcode, password, phone, amount, callback URL; Daraja returns a CheckoutRequestID; phone prompts for PIN; result is posted to the callback; server replies HTTP 200 | mctaba.com/kb/stk-push-explained, 2026-08, VERIFIED (third-party) |
| Prompt timeout | **No official figure found.** Guides say 30, 60 or 90 s, or up to 3 minutes; typical success 10-30 s. Query status by CheckoutRequestID if no callback in ~90 s | same; REPORTED conflict |
| Result codes | 0 success, 1 insufficient balance, 1032 cancelled, 1037 phone unreachable, 2001 wrong PIN. Fifteen codes in all: research 11, section 1.4 | 0 and 1032 VERIFIED (Safaricom); the rest from a third-party copy of Safaricom's page |
| Callback payload | MerchantRequestID, CheckoutRequestID, ResultCode, ResultDesc; on success CallbackMetadata with Amount, MpesaReceiptNumber, TransactionDate, PhoneNumber | same, VERIFIED (third-party) |
| Go-live | Sandbox test, then an online go-live form (shortcode, organisation name, administrator username, one-time code); production credentials by email. One guide's signed letter is not in the current steps | developer.safaricom.co.ke, read 2026-12-24, VERIFIED |
| IP allow-list | We allow-list Safaricom's callback addresses. Safaricom publishes 12: research 11, section 1.7 | developer.safaricom.co.ke, read 2026-12-24, VERIFIED |
| Rate limits | No per-app limit found. Platform peaks 6,000 TPS (TechCabal 2025-11; page 403) | REPORTED |
| C2B, B2C, reversal, Airtel Money, MTN MoMo | not researched in depth | not found |

INFERRED design: use CheckoutRequestID as the idempotency key, treat the callback as eventually consistent, poll status at ~90 s, and keep the locker session timeout configurable, because the prompt's real lifetime is not published. A payment may still succeed after the session ends.

### 6.3 Cards, SCA and PCI

| Item | Finding | Source (date), status |
|---|---|---|
| PSD2 RTS Art. 12 | The unattended-terminal SCA exemption covers only transport fares and parking fees; EBA says vending-type payments for other goods are not covered | EBA Q&A 2018_4057, answered 2019-08, VERIFIED |
| Fallbacks | Art. 11 contactless exemption, or remote SCA. The EUR 50 / EUR 150 / 5-payment limits are my recollection, not verified in sources read | INFERRED |
| Contactless limits | UK GBP 100 per payment, GBP 300 cumulative (since 2021-10), REPORTED. Kenya KES 3,500 (2021), REPORTED, possibly stale. US issuer-set, REPORTED, weak | REPORTED |
| PCI | A PTS-approved terminal alone does not reduce scope; a listed P2PE solution can. Whether unattended terminals qualify for SAQ P2PE was not resolved. SAQ SPoC is stated not to apply to unattended card-present (REPORTED) | pcisecuritystandards.org FAQ, VERIFIED; others REPORTED |
| Skimming | EAST reports attacks on unattended terminals (fuel, ticketing), 2013-2021, REPORTED | securityweek.com, bankinfosecurity.com |
| Card testing, refund abuse, chargebacks at lockers | not found | not found |

### 6.4 Cash on delivery

- Published locker practice avoids cash: InPost (VERIFIED), Nova Poshta requires payment before opening with no inspection (REPORTED).
- COD remittance cycles and fees (InPost, Pargo, Jumia, Poczta): **not found** (InPost's COD explainer returned 403).
- Jumia history is the nearest African evidence: 95% of Kenya orders were COD in 2016 and over USD 800,000 of cash was uncollected by early 2018 (qz.com, 2019, REPORTED, old).
- INFERRED: with prepay or pay-before-open, "COD" at a locker becomes "collect from recipient digitally, then remit to sender". The remittance liability is then the platform's money-handling problem, which touches CBK and state money-transmitter rules (section 7).

### 6.5 Inspect before pay

Kenyan buyers use pay-on-delivery partly to check goods first (research 06). Pay-before-open removes that.

| Operator | What the buyer can do | Source, status |
|---|---|---|
| Nova Poshta locker | Pays before the door opens; no inspection or refusal at the locker (allowed at branches and with couriers) | novaposhta.ua, VERIFIED; branch rule REPORTED |
| InPost Paczkomat | Pays first. After opening, may start a complaint, put the parcel back, and file within 14 days or it returns to the sender; money reaches the sender within 5 working days | InPost Paczkomat terms in force 2026-11-10, VERIFIED |
| Ozon | Pickup points allow refusal for many orders; lockers do not; sealed goods open only after payment | docs.ozon.ru, REPORTED |
| Wildberries | Inspect on camera at the pickup point; refusals may carry fees; rules change often | blog and t-j.ru, 2026, REPORTED, conflicting |
| Vinted | 2 days to raise an issue before funds release | vinted.co.uk help, REPORTED |
| OLX Poland / Jiji Safe Deal | Payment held, released about 24 h after receipt unless a problem is reported | spidersweb.pl 2024-07; jiji.ng (403), REPORTED |
| Jumia Kenya | 7-day returns, taken at pickup stations; open-before-pay rule not found | jumia.co.ke, REPORTED |

**Fraud that follows.** Return swap: a buyer refunded automatically after "returning" worthless items by locker (Warsaw, 2026-09-23, VERIFIED news). Account-takeover collection: an indictment alleging 268 cases (Poland, 2026-11, REPORTED, charges only). Empty or unordered pay-on-delivery parcels (police warning, 2026-05, REPORTED). Cameras do not always show what was inside the box (REPORTED). Rates for false refusals and swaps at lockers: not found.

**Recommendation (INFERRED).** Do not offer "open, inspect, then pay" at an unattended door: the goods can leave without payment, as in threat 40.
- **Unattended lockers:** pay, open, then a short dispute option: put the item back, close the door, file with photos. Record weight if a scale exists, door events and camera at both openings. The compartment stays held as evidence until a person rules.
- **Attended sites:** a custodian can let the buyer inspect before paying (research 06, requirement D10). Offer this as a site capability and show it to the sender and buyer at checkout.
- **Money:** holding funds during a dispute window needs a licensed payment partner (section 7.2). Without one, the payment goes to the seller and a refund is the seller's Reversal, with no guarantee to the buyer. Say so plainly to buyers.
- **Abuse control:** count disputes per buyer and per seller; require prepayment for buyers or sellers above a threshold.

## 7. Regulation: what must be built into the software

All items are checklists of requirement to software feature. Rows marked [COUNSEL] depend on facts or texts not verified.

### 7.1 EU and Romania

| Requirement | Software feature | Source (date), status |
|---|---|---|
| Regulation (EU) 2018/644: parcel delivery providers report to the national authority, publish tariffs for listed items | Operator reporting module (parcel volumes, revenue, staff, subcontractors, per-lane exports) and tariff publication page with versions. Whether a locker host counts as a provider is [COUNSEL] | arcep.fr, single-market-economy.ec.europa.eu (n/s), REPORTED |
| Postal Services Directive 97/67/EC, Romanian OUG 13/2013: general authorisation by notification to ANCOM | Operator record with ANCOM notification number; block locker activation in Romania without it | ancom.ro (fetch failed TLS), REPORTED |
| ANCOM data reporting (Decision 336/2013) | Scheduled postal statistics export including the locker network | ancom.ro, REPORTED, not read |
| ANCOM locker rules (reported as Decision 925/2023): at least 36 hours to collect from notification, extended if the locker is out of service; uncollected parcels go to a contact point; redirection to another locker needs consent; each locker shows provider name and phone | Configurable per-country minimum hold, automatic extension on outage, redirect consent, provider label in the site checklist | go4it.ro reporting an ANCOM notice, 2026-04-26, VERIFIED news; decision text refused (403). An earlier 31.5 kg weight-limit report is unconfirmed |
| EU Delivery Act (to merge the Directive and Regulation), proposal reported for Q1 2027; no locker interoperability content found | Carrier-adapter interface and standard event model so mandated openness is configuration | eunews.it, 2026-08, REPORTED |
| GDPR CCTV: store only as long as needed; EDPB says ideally erase after a few days, beyond 72 hours needs stronger justification | Per-site retention default 72 h, auto-delete, legal-hold flag on incident export, audit log of every footage view or export | EDPB Guidelines 3/2019 v2.0, 2020-01-29, paras 120-121, VERIFIED |
| DPIA for systematic monitoring of a publicly accessible area; layered signage; access request within one month | DPIA register per site type, signage generator with QR to full notice, DSAR workflow with 1-month timer and footage redaction | EDPB Guidelines 3/2019, VERIFIED (paragraph numbers not captured) |
| Access logs are personal data | Pseudonymised recipient ids, retention schedule per log class, role-based access with logged reads | INFERRED from GDPR principles [COUNSEL for figures] |
| Transactional codes vs marketing; Romanian Law 506/2004 art. 12 needs prior consent for automated commercial messages | Separate transactional and marketing notification classes; consent ledger with timestamp, channel and text shown; one-click STOP | avocatnet.ro (n/s), REPORTED; official text not read |
| CNP: Law 190/2018 art. 4 adds safeguards for national ID numbers (paragraphs 2-3 not verified) | Do not collect CNP for pickup. Where needed, encrypt, keep a blind index, restrict, log access, set retention. Matches plan H41 | legislatie.just.ro; partial, REPORTED [COUNSEL] |
| GDPR Art. 33: breach notification in 72 h to ANSPDCP | Incident module with 72 h timer and breach register | INFERRED from GDPR, not re-verified |
| PSD2 RTS Art. 12 does not cover vending-type payments | Card payments only through a certified PSP flow that performs SCA | EBA Q&A, VERIFIED (section 6.3) |
| PCI DSS v4.0.1, future-dated requirements mandatory after 2025-03-31 | Keep PAN out of scope: hosted checkout or P2PE terminal, PSP tokens only, no PAN in logs | pcisecuritystandards.org blog (n/s), REPORTED |
| eIDAS and Romanian Law 214/2024 (see paragraph below) | Signature level per contract type; click-wrap for parcel terms; qualified signature for site leases and operator contracts | see below |
| Romanian e-Factura: B2B mandatory; B2C reporting from 2025-01-01, widened 2026-01-01 then partly rolled back by Law 88/2026; sources conflict on dates | e-Factura connector (ANAF) with queue, retry, 5-working-day timer, per-customer category flag; keep mandate rules data-driven | EC page (n/s); KPMG 2026-07; Comarch, REPORTED [COUNSEL] |
| European Accessibility Act (Dir. 2019/882), applies from 2025-06-28: covers payment terminals and, when dedicated to a covered service, ATMs, ticketing, check-in and information terminals. The text read does not name parcel lockers or postal; e-commerce services are covered | Treat as in scope for any integrated payment terminal and for the ordering and tracking web/app UI; build to EN 301 549 / WCAG 2.2 AA: labels, contrast, large targets, audio or tactile alternative, no unextendable timeouts. Locker-body scope undecided [COUNSEL]; Romanian transposition not checked | legislation.gov.uk copy, VERIFIED (date n/s) |
| RED delegated act 2022/30 (network protection, privacy, fraud) applies from 2025-08-01 with EN 18031-1/-2/-3; a Commission draft would repeal it from 2027-12-11 | Firmware: authenticated updates, secure boot, unique credentials, access control on all interfaces, rate limiting on code entry, secure logging, data erasure | gov.uk factsheet (n/s); Council doc ST-6429-2026 (2026-02, unread), REPORTED |
| CRA 2024/2847: reporting from 2026-09-11, most obligations 2027-12-11 | PSIRT process, SBOM per build, 24 h early-warning workflow, update channel with support period, disclosure page | EC page 2026-09-11, VERIFIED |
| CE, EMC, LVD, IP/IK | Device registry records declaration of conformity, test reports, ratings; block activation without a DoC | not researched; INFERRED |
| Romanian siting: Law 169/2026 (urbanism code) replaces Law 50/1991 from about 2026-08-25 (see paragraph below) | Per-site record: land type, footprint, foundations, aviz or notice, land-occupation agreement, fee, renewal; block activation without them | MO 661 of 2026-08-10, VERIFIED on a copy of the gazette |

**Electronic signatures.** eIDAS has simple, advanced and qualified levels; only qualified is equivalent to a handwritten signature, and no signature is refused effect merely for being electronic (UK-retained copy of the 2014 text, VERIFIED; the 2024/1183 amendments were not read). Romania's Law 214/2024 repeals Law 455/2001: where writing is a condition of validity, a qualified signature, or an advanced one given handwritten effect, is needed; where writing is only proof, a simple one can do in listed cases, such as small-value acts or professionals who agreed so separately; acts needing notarial form still need it (legislatie.info mirror, VERIFIED, last part unread). Leases must be registered with ANAF within 30 days (form C168; renzi.ro, 2026, REPORTED); which signature ANAF accepts was not found. Kenya recognises advanced electronic signatures under KICA s.83O, extended in 2020 to contract and land statutes, excluding wills and negotiable instruments (Kaplan and Stratton note, 2022-02, VERIFIED). [COUNSEL] on site leases.

**Romanian consumer rules.** OUG 34/2014 gives 14 days to withdraw (for goods, from physical possession), delivery within 30 days unless agreed otherwise, and risk passes only when the consumer or their designee, not the carrier, takes the goods (legeaz.net mirror, VERIFIED; later amendments not checked). So a parcel waiting in a locker is still at the trader's risk and the 14 days start at collection (INFERRED). ANPC locker-specific guidance: not found.

**Romanian siting.** Under Law 169/2026, automatic postal and courier lockers placed directly on the ground without foundations or platforms, up to 12 sqm, not congesting pavement pedestrians, with no utility connection except electricity, need only an "aviz de amplasare", not a building permit (art. 300). On private land, a footprint up to 6 sqm, with or without excavated foundations and electricity only, needs only the owner's declaration to the authority (art. 299). Protected and monument areas have extra rules. The aviz does not by itself give a right to occupy public land (INFERRED); fees are local, for example a 2025 draft of 166 lei per sqm per month in one commune (REPORTED, adoption unconfirmed). [COUNSEL] to confirm article references.

### 7.2 Kenya

| Requirement | Software feature | Source (date), status |
|---|---|---|
| **Courier licence.** Categories and KES fees (application / initial / annual): Public Postal 5,000 / 1,500,000 / 500,000; International 5,000 / 100,000 / 100,000 or 0.4% of turnover; National 5,000 / 30,000 / 30,000 or 0.4%; Courier Hailing 5,000 / 100,000 / 100,000 or 0.4%. All pay a 0.5% service levy | Operator licence record (category, number, expiry), turnover report | CA market structure, 2026-05, VERIFIED. Effective date and new regulations REPORTED |
| **Which licence a locker network needs.** Pick-Up Mtaani Kenya Ltd and Speedy Chui Africa Ltd are listed as National Postal/Courier Operators. No category names lockers. A licensee may contract a "courier agent" | Plan on a National licence (International if cross-border), or act as agent of a licensee: model that relationship. A platform that brokers couriers may fall under Courier Hailing | CA register, 2026-10, VERIFIED; the conclusion is INFERRED. No Beba Beggie, Fez or Pargo name matched. [COUNSEL] |
| **National licence conditions:** register customers, verify sender and recipient, content declaration, real-time tracking, complaint filing and tracking; complaint procedure filed before operations; compensation policy published and paid within 90 days; prohibited-items list displayed | Sender KYC, declaration step, event log, complaint module with 90-day timer, policy and prohibited list on screen and web | CA National Courier Operator licence template, VERIFIED |
| **Undeliverable items:** defined procedure with minimum contact attempts and retention; valuables and saleable items kept and recorded 6 months, then disposed of under Cap 38; perishables need a filed policy | Expiry moves the parcel to custody or return, never to disposal; unclaimed register; disposal blocked before 6 months and without the Cap 38 steps | licence template, VERIFIED |
| **Opening parcels** only in listed cases, two staff present, confidential register | "Parcel opened" record with two witnesses, reason, contents | licence template, VERIFIED |
| **Cap 38:** notice to collect with at least 30 days, then a notice of intention to sell; account to the owner | Staged notice workflow with stored proofs and a sale ledger | kenyalaw.org (blocked), REPORTED. Later periods not found [COUNSEL] |
| **Consumer Protection Act 2012:** buyer may cancel if delivery is over 30 days late; delivery counts if refused or nobody is available on the notified day; no obligation for unsolicited goods. Whether a locker deposit is delivery: not found | Store promised date, flag at +30 days, keep deposit and notification evidence, charge storage to the sender not a recipient who never agreed | parliament.go.ke copy, VERIFIED. [COUNSEL] |
| **KICA consumer regulations 2010:** complaints within 6 months, acknowledged, free | Complaint receipt, age limit, export | ca.go.ke, VERIFIED; whether they bind courier licensees not found |
| **ODPC registration:** small-firm exemption (under KES 5m and under 10 staff) does **not** apply to security CCTV or transport service firms. Fees per controller or processor: 4,000 (micro/small), 16,000 (medium), 40,000 (large); renewal every 2 years at 2,000 / 9,000 / 25,000 | Register before launch regardless of size; certificate expiry alert | Registration Regulations LN 265/2021, VERIFIED; that a locker network with cameras falls in the listed purposes is INFERRED |
| **CCTV:** defined retention, automatic deletion with deletion logs, access protection, signage, documented legitimate interest; no fixed number of days found | Per-site retention setting, auto-purge with log, legal hold, signage checklist, field-of-view record, assessment review date | ODPC recorded-media guidance, 2025-11, VERIFIED (examples) |
| Data protection breach notification and cross-border transfer | 72 h workflow, transfer register, region choice | REPORTED, as in Revision 1 [COUNSEL] |
| **eTIMS:** all persons in business, VAT-registered or not, issue electronic tax invoices; where a supplier's turnover is up to KES 5m, the purchaser may issue on its behalf | eTIMS invoice for every fee, buyer-initiated invoices for small site hosts, reconciliation export | kra.go.ke, VERIFIED; return validation from 2026 REPORTED (KPMG) |
| **Persons with Disabilities Act 2025** (repeals the 2003 Act): ICT and information accessibility duties, adjustment orders, penalties reported up to KES 5m and/or 5 years | Accessible web and app; large text, contrast and audio on the kiosk; reachable doors; SMS, USSD or attendant alternative. KS 2952-1:2022 as a test baseline | kenyalaw.org (blocked), law-firm notes, REPORTED. [COUNSEL] |
| **Customer funds:** payment service providers must be authorised and hold customer money in trust. Whether collecting pay-on-delivery for merchants needs authorisation: **not found** | Customer pays the merchant's own till or paybill; the platform never holds funds; keep payments behind an adapter (a 2026 payments bill is pending) | NPS Act 2011 and 2014 Regulations, REPORTED (official PDFs 404 or blocked). [COUNSEL] required |
| **M-Pesa (Daraja):** API documents are public; only the simulator and Postman collection need a login. Acknowledgement is not payment; the outcome arrives by callback, and Safaricom **discards the result if our server is unavailable**; no callback signature is documented; reversal by API covers C2B, not B2C | Pending state until callback or status query; scheduled reconciliation; dedupe on receipt and CheckoutRequestID; source allow-list; reversing a B2C payout is a manual case; adapter facts are in research 11 | developer.safaricom.co.ke, read 2026-12-24, VERIFIED |
| **Charges and limits:** Buy Goods reportedly free to the customer; since 7 Aug 2026 the merchant reportedly pays 0.55% (cap KES 200, free up to KES 500); Paybill charge depends on the tariff chosen; limits are KES 250,000 per payment and 500,000 per day | Prefer a till for small locker fees; tariff and limits are per-tenant configuration; show any customer charge before the STK prompt | Limits VERIFIED (developer.safaricom.co.ke, 2026-12-24). Fees third-party, REPORTED: Safaricom tariff pages returned 403. Confirm with Safaricom |
| CA type approval of radio equipment | Approval number per modem model in the device registry | REPORTED |
| County permits (Nairobi business and signage permits; structure approval not found) | Per-site permit record with renewal | REPORTED |
| Not researched: Computer Misuse and Cybercrimes Act, KEBS, SIM registration, courier VAT treatment | | not found |

### 7.3 United Kingdom

| Requirement | Software feature | Source (date), status |
|---|---|---|
| Postal Services Act 2011: general authorisation; s.48 lets the Secretary of State require notification and Ofcom to keep a register. No parcel registration regime verified; Ofcom's current notification condition is for letters. Ofcom's 2022 review added parcel consumer-protection duties and Ofcom wrote to parcel operators in 2026-01 (letter unread) | Complaints module (log, SLA timers, escalation, ADR referral), consumer-protection policy evidence export | legislation.gov.uk s.48, VERIFIED; Ofcom 2022 statement REPORTED [COUNSEL] |
| UK GDPR and Data Protection Act 2018; ICO video guidance sets no fixed retention, ties it to purpose, requires a DPIA for high-risk surveillance and signage | Same retention, signage and DPIA features as 7.1. Do not use a "30 days standard" claim | ico.org.uk (n/s), REPORTED |
| PSTI regime in force 2024-04-29: no default passwords, published vulnerability contact, published support period. Whether a fixed commercial locker counts as a consumer connectable product: INFERRED likely out of scope | Unique credentials, security.txt, published support period; cheap and overlaps CRA | gov.uk guidance, VERIFIED |
| Planning: England lists click-and-collect lockers under prior approval; a government release reportedly said lockers are allowed without planning permission from a stated 15 April (year unknown), conflicting; Fife Council (Scotland) says permission is needed; advertisement consent is separate | Per-site record: permission or prior-approval reference, advertisement consent; screen content and brightness limits tied to conditions | planningportal.co.uk, VERIFIED; Fife (403), gov.uk news, REPORTED [COUNSEL] |
| FCA SCA, Equality Act 2010, BS 8300, Approved Document M, UKCA/CE, Radio Equipment Regulations 2017, VAT | Not researched | not found |

### 7.4 United States

| Requirement | Software feature | Source (date), status |
|---|---|---|
| ADA 2010 Standards: reach range 15 to 48 in (308.2.1, 308.3.1); operable parts one-handed, no pinching, 5 lbf max (309.4); 228.2 requires at least 5% (minimum one) of interior mail boxes to comply with 309. Whether parcel lockers are "mail boxes" or "depositories": no Access Board or DOJ statement found; INFERRED likely for interior apartment locker banks | Allocation engine assigns doors within 15-48 in to recipients who need them and reserves a minimum share; touch and keypad UI with a non-touch fallback | ada.gov 2010 Standards PDF (effective 2012-03-15 per DOJ, REPORTED), VERIFIED [COUNSEL] |
| TCPA for SMS: the Eleventh Circuit vacated the FCC one-to-one consent rule (2025-01); FCC removed it (reported 2025-09). Marketing texts need express written consent; treatment of transactional texts not verified | Consent capture (time, wording, IP), STOP handling, separate transactional and marketing sender classes, quiet hours | mofo.com 2025-01, goodwinlaw.com 2025-09, REPORTED [COUNSEL] |
| USPS: apartment installations use USPS-approved 4C equipment with one parcel locker per five compartments (POM 632.622, as reported); unapproved systems cannot be approved by a postmaster; whether a private locker may be added: not found | Keep carrier-agnostic private lockers separate; do not market as USPS-approved; per-carrier access credentials | about.usps.com handbook, govinfo.gov 2004, REPORTED |
| Section 508, CCPA/CPRA, FTC, state money-transmitter law for COD, UL 62368-1 / UL 2900, FCC Part 15/22/24, PTCRB, zoning | Names only; not researched | not found |

### 7.5 Ratings and standards

**Outdoor ratings actually stated.** Outdoor locker sheets cluster at IP54: Omnic states IP54 and -25 to +45 C with no IK figure (omnic.net, VERIFIED); two other makers reportedly state IP54, and one IP65 (REPORTED). Bloq.it states IP33-IP44, KEBA KePol IP44 control unit and IP33 compartments, Pitney Bowes IP54 (section 1.1). IK10 with IP65 appears on outdoor kiosk pages, **not on any locker sheet found**. Cleveron, KEBA loxmate and Quadient ratings: not found. INFERRED specification: IP54 at least (IP55 or better if unsheltered), IK08 to IK10, with IEC 60529 and IEC 62262 test reports for the whole unit including screen and seals.

| Standard | Covers (from general knowledge, not opened) | Use |
|---|---|---|
| IEC 60529 (IP), IEC 62262 (IK) | Ingress; impact | Ratings per hardware model in the device registry |
| CE marking; UL 62368-1 | EU conformity; US equipment safety | Declarations per model |
| EN 301 549 | ICT accessibility | Accessibility test plan |
| ETSI EN 303 645, EN 18031 | IoT and radio cybersecurity | Firmware checklist |

---

## 8. Numbers for simulation

### 8.1 Reliability proxies

| Proxy | Value | What it measures | Trust for a locker | Source, status |
|---|---|---|---|---|
| Kenya grid interruption time (SAIDI), year to June 2026 | 13.16 h per customer **per month** (9.42 the year before); months from 7.18 to 27.33 | National utility average | High for mains loss on average; a site can be far worse | EPRA statistics report, 2026-09, VERIFIED (monthly reading checked against the monthly chart) |
| Kenya grid interruption count (SAIFI) | 3.91 per customer per month (3.67 before), range 2.82-4.98; about 3.4 h each on average (derived) | same | High, same caveat. About 47 outages and 158 h a year | EPRA, VERIFIED |
| Kenya 4G coverage | 97.3% of population | Coverage, not availability at a site or indoors | Upper bound only | CA, 2025-10-06, VERIFIED |
| Kenya mobile data service availability, FY2024/25 | Safaricom 98.50%, Airtel 95.24%, Telkom 73% | Operator network statistic | Medium-low: the same report says its statistics system was unavailable | CA QoS report, 2026-03, VERIFIED |
| EV DC fast chargers, field test | 72.5% of 657 connectors worked; operators reported 95-98% uptime | Snapshot functional test | Strong warning that self-reported uptime overstates | arXiv 2203.16372, 2022-03, VERIFIED (abstract) |
| London Underground ticket machines | 98.4-98.9% per 4-week period | Availability, method not defined | Upper end for staffed, mains-powered sites | TfL, 2025-10, VERIFIED |
| ATMs, Jamaica | 91.5% national uptime, worst cell 57.1% | Bank-attested uptime | Useful for site-to-site spread in weaker infrastructure | Jamaica Observer, 2025-09, VERIFIED |
| ATMs, Ireland | 25% of accessible time unavailable, mostly cash; 15% of stated causes were repairs | Operator returns | Low: cash-outs dominate | Central Bank of Ireland CP164, 2025-12, VERIFIED |
| US public EV charger rule | Over 97% annual uptime per port, excluding power, vandalism and maintenance | Regulatory definition | Copy the gross-versus-excluded split | 23 CFR 680.116, VERIFIED |
| UK rapid chargepoint rule | 99% network average; 57% of operators met it in 2025 | Self-reported | Spread across operators | SI 2023/1168; DfT report, 2026, VERIFIED |
| Vending machine and bike-dock fault rates | No credible field rate | | Do not use | not found |

**Use (INFERRED).** Model mains loss, cellular loss, component faults and excluded causes as separate processes. Mains: about 4 outages a month, mean 3.4 h, with a long tail; a 24 h battery covers typical outages, and May-like months (27 h in total) argue for alarms at low battery. Cellular: 1.5% and 5% unavailable as two scenarios. No proxy gives a locker lock, sensor or controller failure rate, so those stay declared assumptions with sensitivity runs.

### 8.2 Locker-specific and vendor figures

Few operator numbers exist. Parameters marked **assumption** have no source and should be tuned, then replaced by pilot data. Every sourced value is a vendor claim unless noted.

| Parameter | Value | Source (date), status |
|---|---|---|
| Vendor-claimed service uptime | 99.995% over 10,000+ units (2024 figure 99.996%, snippet only); definition not given | bloq.it/products/tests-certifications (n/s) VERIFIED claim; treat as upper bound |
| Operator-published uptime | not found for InPost, DHL, Amazon, Cleveron, KEBA, Pitney Bowes, Luxer, Parcel Pending, Hive Box, Pargo | not found |
| MTBF, MTTR, door failure rate | not found | not found |
| Lock cycle test | over 50,000 high-stress cycles on a rig (a test, not an MTBF). 100k or 500k ratings not found for any vendor | bloq.it (n/s) VERIFIED |
| Operating temperature envelope | -20 to 70 C (Bloq.it test); -25 to +50 C (Parcel Pending outdoor, with heating and A/C) | VERIFIED vendor claims |
| Heartbeat interval | 5 minutes in standby (KEBA loxmate) | keba.com (n/s) VERIFIED |
| Battery autonomy | Up to 10 days in darkness (KEBA solar variant); one KEBA article says 30 days and is internally inconsistent | keba.com, 2025-06-03 VERIFIED vendor claim |
| Local unlock time | 4 s per attempt, up to 2 attempts, 1 s between: ~9 s worst case on the local API | docs.gateway.harborlockers.com (n/s) VERIFIED; the same site's intro page quotes 20 s x 3 |
| Cloud unlock async timing | Server waits 5 s for reads, 10 s for writes, 15 s for hardware, then returns 202 and a poll URL; rate limit 120 requests/min/key | HG-C (n/s) VERIFIED |
| STK push prompt window | No official figure found; guides say 30 s to 3 minutes; typical success 10-30 s; poll at ~90 s | mctaba.com, 2026-08, and other guides, REPORTED conflict; research 11, section 1.6 |
| M-Pesa platform capacity | 6,000 TPS peak, new platform up to 12,000 TPS | techcabal.com, 2025-11, REPORTED |
| Failed first home deliveries | "Up to 15%" cited in a locker-vendor summary of a University of Washington study; the study PDF was unreadable | parcelpending.com, n/s, REPORTED |
| Locker effect on truck time | 78% less parking time (same study, via vendor) | REPORTED |
| Jumia failed deliveries including cancellations | About 40% across 14 countries, old | techcentral.co.za, likely 2019, REPORTED, dated |
| Scale reference | InPost about 1.09 billion parcels in 2024, 82,000+ locations, lockers 57% of volume | inpost.pl, 2025-03, REPORTED |
| Uncollected and return rate | not found | not found |
| Offline-mode frequency, battery-backup time, first-pickup success | not found | not found |
| Fault mix by class | Not published. Suggested classes for the model: lock actuator, controller hang, cellular loss, power loss, sensor fault, vandalism | classes from oxmaint.com VERIFIED; rates **assumption** |
| Connectivity loss | Scenarios of 1.5% and 5% of time offline (from the carrier figures in 8.1), with a heavy-tailed duration | INFERRED |
| Door-fault rate | **Assumption:** start at 1% of compartments out of service at any time, tune from pilot telemetry | INFERRED |
| Offline code guessing | At most 3 in 100,000 per grant for an attacker who knows the phone suffix (section 2.3) | arithmetic on our own design |

---

## 9. Changes this implies for `docs/IMPLEMENTATION_PLAN.md`

Research 06 section 12 proposes overlapping changes (Kenya default, offline pickup, M-Pesa). The two agree on offline pickup; this file supplies the design.

### Section 1, decisions
- **D4 (hardware).** Replace "online-only pickup in v1" with **offline-capable keypad pickup using pre-synced grants** (section 2.3); everything else online. One port, capability flags, simulator first. Name the low-cost RS-485 build (section 1.4) as a candidate first adapter, because it is the only route found where EasyLocker controls offline behaviour.
- **D5 (payments).** M-Pesa as a first-class adapter beside hosted checkout; the platform does not hold customer funds.
- **D1.** Compliance rules as per-country data. If research 06's Kenya default is accepted, the Kenya checklist (7.2) is the starting content.
- **D3.** Pay-before-open at unattended doors, with the put-back dispute of section 6.5; inspect-before-pay only at attended sites.
- **D9.** Signature level depends on contract type (7.1); "upload a signed PDF" is not enough for site leases if a qualified signature is required.
- **New D11.** Operator and site compliance records that gate activation (courier licence or agent relationship, ODPC or ANCOM registration, siting aviz or permit, type approval).

### Section 2, holes
- **H02.** A hash alone no longer suffices: keep each code encrypted until sent and the spare until collection; the locker holds HMACs under a per-locker key.
- **H22.** No static printed QR for pickup or payment (threat 24).
- **H23.** Second approver above a threshold, device-side log, a keyed or service-code path when the platform is down.
- **H24.** Release only on server-verified payment; for offline lockers, send the code only after payment.
- **H29.** Evidence depends on hardware capability; add camera or weight at pickup for empty-locker disputes.
- **H30.** No sensitive data on public pages, random ids, bulk-access alerts.
- **H41.** CCTV retention job, access-request workflow, no national ID for pickup.
- **New H46** offline revocation lag. **New H47** reachable compartments and non-screen alternative. **New H48** dispute and put-back flow. **New H49** unclaimed-goods custody and disposal (6 months and Cap 38 in Kenya).

### Section 3, target design
- **3.2.** `access_grant` gains delivery mode, phone-suffix hash, primary and spare verifier, encrypted code, locker acknowledgement time, expiry cap, attempt counters and revocation-pushed time. Add `locker_grant_batch`, `device_event` (locker, sequence, signature), `dispute`, `custody_record`, `site_compliance_record`, `operator_licence`, `consent_record`, `camera_footage_ref`. `locker_device` gains capabilities, firmware, support end, approval numbers, battery, last contact.
- **3.3.** Unlock command gains `OUTCOME_UNKNOWN`. Locker gains `OFFLINE` (pickups continue, no new parcels), distinct from `FAULT`. Parcel gains `DISPUTED` and `IN_CUSTODY`.
- **3.4.** No parcel is dispatched to a locker that has not acknowledged its grant; a device event is applied once per (locker, sequence); no offline grant outlives its cap; a payment callback applies once.

### Section 4, chaos register
- **C03, C04:** retry communication errors only. **C05:** replay, downgrade and shared-key tests. **C06:** offline is not fault; thresholds per device class; do not expire parcels on unsynced lockers. **C16:** attempt limits enforced on the device, surviving power loss.
- **New:** C29 payment callback never arrives; C30 forged payment message shown to a custodian; C31 provider or network compromise sends mass open commands (threat 44); C32 smishing wave using our name; C33 revoked code used while offline; C34 clock reset or jump on a locker; C35 locker offline 24 h during an outage; C36 uncommanded door opening.

### Section 5, prompts
- **P13** device fields and site compliance record. **P16** evidence by capability; courier phone carries signed events. **P17** the whole of section 2.3. **P18** gateway contract of section 3.3, signed batch and event upload, RS-485 adapter behind the port, simulator switches for offline, outcome-unknown, duplicate and uncommanded opens. **P19** override rules. **P20** link-free templates, consent ledger, resend sends the spare. **P24-P26** M-Pesa adapter, code withheld until paid. **P27** disputes and custody. **P34** use section 4 as the test list. **P35** C29-C36.
- **New P37** compliance rule tables, retention job, access requests, licence gating, eTIMS and e-Factura hooks.
- **Out of scope list:** remove "offline code validation on the locker".

---

## 10. Open questions for the owner

1. Will the first lockers be built locally (RS-485 boards) or bought? Only the first guarantees offline pickup.
2. Indoor or outdoor, and what power is on site?
3. Will EasyLocker hold a National courier licence or work as a licensee's agent?
4. Will it ever hold customer money? If so, payment licensing needs counsel first.
5. Are first sites attended? This decides whether inspect-before-pay can be offered.

---

## 11. Source list

Dates are the source's date where shown; "n/s" otherwise. V = VERIFIED, R = REPORTED.

**Hardware and connectivity**
- KEBA loxmate: https://www.keba.com/en/logistics-solutions/parcel-locker-portfolio/loxmate (n/s, V). KEBA solar article: https://www.keba.com/en/news/logistics-solutions/5-urban-legends-about-solar-powered-lockers (2025-06-03, V). KEBA KePol Flex datasheet: https://a.storyblok.com/f/40131/x/971ee35932/kepol-flex-series-datenblatt-en_web.pdf (n/s, R, fetch 403).
- Cleveron: https://cleveron.com/kontakt/cleveron-302, https://cleveron.com/parcel-locker-for-oversized-delivery (n/s, V).
- SwipBox Infinity: https://www.swipbox.com/en/swipbox-infinity (n/s, V).
- Bloq.it: https://bloq.it/next, https://bloq.it/products/tests-certifications (n/s, V).
- Parcel Pending / Quadient: https://www.parcelpending.com/en-us/locker-solutions/outdoor/ (n/s, V).
- Harbor Lockers and Gateway: https://docs.gateway.harborlockers.com/how-to-use-harbor-gateway-cloud-api-2110574m0, https://docs.harborlockers.com/how_harbor_works.html (n/s, V); Harbor press release 2023-09-19 (V).
- BOX NOW partner API v1.65 PDF (date n/s, V).
- InPost Points API: https://dokumentacja-inpost.atlassian.net (n/s, V); developer portal https://developers.inpost-group.com (V).
- Pargo: https://helpdesk.pargo.co.za (n/s, V).
- Pitney Bowes locker price blog: https://pitneybowes.com/us/blog/parcel-locker-price-how-much-will-it-cost-your-organization.html (2021-07-16, modified 2026-10, V).
- Quadient patent US 11,657,365: https://patents.google.com/patent/US11657365B2 (granted 2023-05-23, V).
- IETF draft on offline TOTP: draft-rigopoulos-totp-offline-audit-01 (2026-11-30, V).
- OpenParcelBox specs repository on GitHub (2026, V).
- CEN/TC 331 merger: https://www.cencenelec.eu (2026-03-31, V). CEN/TS 17457 listings (R).
- Chinese OEM listings: made-in-china.com (n/s, R).

**Security**
- NCC Group Tesla BLE relay: https://nccgroup.com/us/research-blog/technical-advisory-tesla-ble-phone-as-a-key-passive-entry-vulnerable-to-relay-attacks (2022-05-15, V).
- Tapplock: https://pentestpartners.com/security-blog/totally-pwning-the-tapplock-smart-lock (2018-06-13, V).
- Master Lock D1000, USENIX WOOT '25: https://www.usenix.org/conference/woot25/presentation/diao (2025-08, V).
- Sciener / TTLock: https://www.kb.cert.org/vuls/id/949046 (2024-03-07, V).
- Wertheim SafeController: https://sec-consult.com/vulnerability-lab/advisory/multiple-vulnerabilities-in-wertheim-safecontroller-hardware-for-vault-rooms-safe-deposit-locker-system-microcontroller/ (2026-06-15, V).
- UPS tracking enumeration: https://insinuator.net/2024/04/breaking-ups-parcel-tracking (2024-04-10, V).
- DPD address leak: https://www.pentestpartners.com/security-blog/dpd-package-sniffing/ (2022-02-07, V).
- InPost phishing warning: https://bliskociebie.inpost.pl/en/news-attention-cyber-threat-0 (2019-11-01, V). InPost collection rules: https://bliskociebie.inpost.pl/en/help-who-can-collect-my-shipment-parcel-locker (n/s, V).
- Evri scam takedowns: https://www.evri.com/press/spike-in-delivery-scams-as-12000-malicious-sites-taken-down-by-evri (2024-10-14, V).
- Mississauga QR stickers: https://www.mississauga.ca/city-of-mississauga-news/news/city-warns-about-fraudulent-qr-codes-on-parking-machines/ (2026-04-24, V).
- Which? delivery fraud: https://www.which.co.uk/news/article/delivery-fraud-what-can-you-do-if-your-parcel-is-missing-or-stolen-aEO2M7X60MhQ (2026-11-20, V).
- Reported only: Unsaflok (Kaspersky, 2024-03), Hickory Smart (Threatpost, 2019-08), Samsung CVE-2025-21032 (SentinelOne), Bluebird CVE-2025-5344 (Rapid7), Korean carrier harvesting (skku.edu, 2020), Swiss NCSC (2026-06), UK NCSC SIM-swap blog (2026), CSA Zbtlink (2026-08), Tom's Guide DEF CON 2016, PolitiFact (2023-12-12), CERT Polska and CERT Orange via benchmark.pl and telepolis.pl (n/s).
- Standards: https://www.legislation.gov.uk/uksi/2023/1007/schedule/1/made (V); https://commission.europa.eu/news-and-media/news/safer-and-more-secure-digital-products-2026-09-11_en (2026-09-11, V); https://api-security.owasp.org/editions/2023/en/0x11-t10 (V); https://csrc.nist.gov/pubs/ir/8259/final (V); ETSI EN 303 645 PDF (unreadable).

**Operations and payments**
- Oxmaint maintenance guide: https://oxmaint.com/industries/delivery-operations-management/delivery-locker-parcel-locker-network-maintenance (n/s, V as vendor blog).
- Mobile money: https://www.mctaba.com/kb/stk-push-explained (2026-08, V third-party); https://dev.to/msnmongare/how-to-go-live-with-m-pesa-daraja-api-production-environment-4h96 (2025-06, V third-party); TechCabal 2025-11-25 (R, 403).
- Safaricom fraud pages (R, 403) and The Star explainer (2025-03-27, R).
- InPost COD: https://bliskociebie.inpost.pl/en/help-how-collect-cash-delivery-shipment-parcel-lockerpudo-point (n/s, V).
- EBA Q&A on Art. 12: https://eba.europa.eu/single-rule-book-qa/qna/view/publicId/2018_4057 (2019-08, V).
- PCI SSC FAQ on terminals: https://www.pcisecuritystandards.org/faq/articles/Frequently_Asked_Question/How-should-payment-terminals-be-considered-during-a-PCI-DSS-assessment (n/s, V).
- Jumia: https://qz.com/africa/1572162/jumia-ipo-filing-offer-african-ecommerce-insight (2019, R); https://techcentral.co.za/jumia-shows-e-commerce-in-africa-is-hard-work/180086/ (R, dated).
- InPost scale: https://inpost.pl/en/news-record-year-inpost-group-2024-we-delivered-more-one-billion-parcels (2025-03, R).

**Regulation**
- EDPB Guidelines 3/2019: https://www.edpb.europa.eu/sites/default/files/files/file1/edpb_guidelines_201903_video_devices_en_0.pdf (2020-01-29, V).
- EAA copy: https://www.legislation.gov.uk/eudr/2019/882/chapter/I/data.html (n/s, V).
- ADA 2010 Standards: https://www.ada.gov/assets/pdfs/2010-design-standards.pdf (V).
- Postal Services Act 2011 s.48: https://www.legislation.gov.uk/ukpga/2011/5/section/48/data.htm?view=plain (V). Planning Portal: https://www.planningportal.co.uk/info/200126/applications/60/consent_types/10 (V). PSTI guidance: https://www.gov.uk/guidance/regulations-consumer-connectable-product-security (V).
- Reported only: ANCOM pages (TLS failure) and avocatnet.ro; Law 190/2018 (legislatie.just.ro); Law 506/2004; e-Factura (EC page, KPMG 2026-07, Comarch); EU Delivery Act (eunews.it 2026-08); RED and CRA pages (gov.uk factsheet, digital-strategy.ec.europa.eu, Jones Day 2026-07, Freshfields); Kenya: ca.go.ke 2026-05 market structure, kenyans.co.ke, odpc.go.ke, insideprivacy.com 2026-09, kra.go.ke eTIMS pages, centralbank.go.ke NPS Regulations 2014 and 2026 Bill, kenyalaw.org LN 57/2010, nairobi.go.ke signage policy; UK: Ofcom 2022 statement, ICO video guidance, Fife Council (403); US: mofo.com 2025-01, goodwinlaw.com 2025-09, about.usps.com POM 632, govinfo.gov 2004.

### Added in Revision 2 (accessed 2026-12-24)

**Offline codes and hardware**
- https://www.seam.co/docs/device-and-system-integration-guides/igloohome-locks/creating-igloohome-offline-access-codes.md (V); https://help.33lock.com/passcode-types (V)
- https://docs.seam.co/device-and-system-integration-guides/dormakaba-oracode-locks/programming-offline-access-codes-on-dormakaba-oracode-locks (R); https://sdkdocs.masterlockvault.com/docs/CoreConcepts/TemporaryCode (R); USPTO US 8358195 (R)
- https://www.rfc-editor.org/rfc/rfc4226 (2005-12, V); https://www.rfc-editor.org/rfc/rfc6238 (2011-05, V); https://pages.nist.gov/800-63-4/sp800-63b.html (V)
- https://probots.co.in/technical_data/LockIT%2012V-24V%20Electronic%20Lock%20Controller%20Board%20-%20RS485%20Communication%20Protocol%20Manual%20%20.docx.pdf (V); https://github.com/Open-Locker/Open-Locker/issues/307 (V); https://ashrafmohammedsalih.github.io/portfolio/projects/smart-lockers (V, third party); https://www.kerongtech.com/electric-lockers-solutions/locker-system-solution/locker-control-board (V)
- Parts: keronglock.en.made-in-china.com, probots.co.in, jumia.co.ke, jiji.co.ke, furahafinds.com, winnsen.en.made-in-china.com, szupus.en.made-in-china.com (listings, V or R as in the table); https://taxsummaries.pwc.com/kenya/corporate/other-taxes (2026-07, V)

**Locker interfaces**
- https://docs.gateway.harborlockers.com/llms.txt (events, heartbeat pages); https://docs.apps.harborlockers.com/llms.txt; https://docs.shipping360.pitneybowes.com/openapi/lockers; https://docs.glsnxt.com/webhooks-api/parcel-events; https://smartlocker-api-aituoiot.apifox.cn/llms.txt; https://bestwond.apifox.cn/llms.txt; https://kioskforce.com/delivery-lockers/; https://api.superroute.ca/api/webhooks-guide?lang=en; https://yopointapi.apifox.cn/api-140674480.md; https://post.lt/savitarna/api_doc.html (partly read); https://api-pudo.co.za/; DPD Baltics API v1.2.1 (2023-03); https://developers.inpost-group.com/tracking-events (all V, undated unless shown)

**Incidents**
- https://www.heise.de/ct/artikel/Hintergruende-des-Packstation-Hacks-3248029.html (2016-06-24, V); https://troopers.de/troopers25/talks/s99jks/ (2025, V); https://it4sec.substack.com/p/finding-security-flaws-in-dhl-packstation (2025-09-04, V)
- https://www.thepaper.cn/newsDetail_forward_4730847 (2019-10-20, V); https://www.rbc.ru/rbcfreenews/600693689a794707a2f10d42 (2021-01-19, V); https://oborot.ru/news/iz-postamatov-pickpoint-bylo-ukradeno-okolo-tysyachi-posylok-i124614.html (V)
- https://www.policja.pl/pol/aktualnosci/268237,Slubiccy-policjanci-zatrzymali-podejrzanego-o-wlamanie-do-77-skrytek-w-paczkomac.html (2025-10-17, V); https://stabruntalsko.cz/ve-svobodnych-hermanicich-vypacili-dvacet-prihradek-z-boxu/ (2026-12, V); https://tvn24.pl/tvnwarszawa/najnowsze/piaseczno-lesznowola-zginely-paczki-zatrzymano-kuriera-st7753476 (2024-02-02, V)
- https://cert.orange.pl/ostrzezenia/oszusci-podszywaja-sie-pod-inpost-i-kradna-dostep-do-whatsapp-sprawdz-jak-nie-dac-sie-oszukac/ (2026-06-17, V); https://china.cnr.cn/gdgg/20250509/t20250509_527163883.shtml (2025-05-09, V)
- https://www.police.vic.gov.au/true-crime-drug-convictions-package-deal (2026-04-28, V); https://zaufanatrzeciastrona.pl/post/powazny-wyciek-informacji-z-firmy-inpost-dane-ponad-50-tysiecy-osob/ (2017-08-24, V); https://forendi.com/cve/CVE-2026-142509 (2026-12-05, V); further REPORTED links are in `04g-incidents.md`

**Kenya**
- https://www.ca.go.ke/sites/default/files/2026-10/Licensed%20Postal%20and%20Courier%20Operators%20October%202026.pdf (2026-10, V); https://www.ca.go.ke/sites/default/files/2026-05/Revised%20Postal%20and%20Courier%20Market%20Structure%5B22%5D.pdf (2026-05, V); https://www.ca.go.ke/sites/default/files/2026-07/NATIONAL%20COURIER%20OPERATOR%20LICENCE.pdf (V); https://www.ca.go.ke/sites/default/files/2023-06/Consumer-Protection-Regulations-2010-1.pdf (V)
- https://www.odpc.go.ke/wp-content/uploads/2024/03/THE-DATA-PROTECTION-REGISTRATION-OF-DATA-CONTROLLERS-AND-DATA-PROCESSORS-REGULATIONS-2021.pdf (V); https://www.odpc.go.ke/wp-content/uploads/2025/11/ODPC-%E2%80%93-GUIDANCE-NOTES-for-Processing-on-Publications-of-Recorded-Media.pdf (2025-11, V)
- https://www.kra.go.ke/business/etims-electronic-tax-invoice-management-system/learn-about-etims/what-is-etims (V); https://www.parliament.go.ke/sites/default/files/2017-05/ConsumerProtectionActNo46of2012.pdf (V); https://developer.safaricom.co.ke/apis (landing only, V)

**Reliability, inspection, EU and Romania**
- https://www.epra.go.ke/sites/default/files/2026-09/Energy%20&%20Petroleum%20Statistics%20Report%202026.pdf (V); https://www.ca.go.ke/sites/default/files/2026-03/Quality%20of%20Service%20(QoS)%20Performance%20by%20Mobile%20Network%20Operators%20%20Report%20FY%202024-2025.pdf (V); https://arxiv.org/abs/2203.16372 (V); https://content.tfl.gov.uk/tfl-ticket-system-performance-2025-26-periods-1-2-3.pdf (V); https://www.law.cornell.edu/cfr/text/23/680.116 (V); https://www.centralbank.ie/docs/default-source/publications/consultation-papers/cp164/cp164---consultation-on-requirements-for-atm-operators.pdf (V); https://www.jamaicaobserver.com/2025/09/07/jamaicas-rural-cash-crunch/ (V)
- https://novaposhta.ua/en/international-delivery/pay-on-delivery/ (V); https://inpost.pl/sites/default/files/docs/regulaminy/regulamin-uslugi-inpost-paczkomatr-247-obowiazujacy-od-10112026-2417206.pdf (V); https://www.eursynow.pl/oszust-z-warszawy-wpadl-na-goracym-uczynku-podczas-zwrotu-skradzionych-przesylek/ (2026-09-23, V)
- https://www.legislation.gov.uk/eur/2014/910/chapter/III/section/4/data.html (V); https://legislatie.info/acte/285178/lege-214-2024-privind-utilizarea-semnaturii-electronice-a-marcii-temporale-si-prestarea-serviciilor-de-incredere-bazate-pe-acestea (V); https://www.kaplanstratton.com/wp-content/uploads/2022/03/Legal-Recognition-of-Electronic-Signatures-in-Kenya.pdf (V)
- https://verificatori.ro/legislatie/legea-169-2026-cod-urbanism-monitorul-oficial-661.pdf (V); https://legeaz.net/monitorul-oficial-427-2014/oug-34-2014-drepturile (V); https://www.go4it.ro/content/business/ce-drepturi-si-beneficii-au-utilizatorii-de-locker-e-de-tip-easybox-ancom-19271778 (V); https://omnic.net/parcel-lockers/omnipost-ultra-outdoor (V)

**Refused or unreachable, not bypassed:** EUR-Lex; Safaricom API documentation (login) and tariff pages; new.kenyalaw.org and several centralbank.go.ke PDFs; legislatie.just.ro; anpc.ro; jiji.ng; Bloq.it API host; DHL developer portal; several news sites (details in the notes files).

