# Research 15: Addressing and dispatch dossier

Compiled 2026-12-24 for the authors of the jobs and rider unit (P22) and the addressing and learned places unit (P23). Desk research on public pages, plus two small measurements described where they are used (§3.1 and §5.3). No provider was contacted, no account was created and nothing was tested in the field. Not legal advice.

Research 06, 09 and 10 are cited, not repeated. Source ids such as A1 resolve in §13. Every source was read on 2026-12-24 unless its row says otherwise.

| Label | Meaning |
|---|---|
| **Primary** | Read on the page of the body that owns the fact: law, regulator, court or parliament record, product documentation, or the authors of a study |
| **Secondary** | Press, law-firm commentary, or a company's claim reported by others |
| **(snippet)** | Added to either label: only a search result summary was read, because the page refused or failed. Treat as a lead |
| **Measured** | Counted or computed for this document, method stated |
| **Inferred** | Our reasoning from the sources named; no source says it |
| **Not found** | Searched for and not found. This does not prove it does not exist |

## 0. What changes the build

1. **There is no usable national address to depend on.** The National Addressing Bill was still at second reading on 25 November 2026 (A1). Build on landmark, pin and a call.
2. **No Kenyan failure rate, call rate or pin error has been published.** Every threshold here is a starting value, and P22 and P23 must record the data that replaces it (§10).
3. **A basic phone cannot send its position to us.** SMS and USSD give words, not coordinates. The rider's first code-verified handover is the best source of a pin for these recipients (§2).
4. **A learned place is personal data that the recipient did not type in.** It needs notice, a retention period, a way to see and erase it, and a DPIA filed 60 days before launch (§2.3). This sits on the critical path of P23.
5. **`delivery_place` can hold only one place per phone and area.** Home and work in the same area would overwrite each other. The table also has no radius, status or expiry (§8.2).
6. **Distance can raise a question but cannot prove a lie.** Cheap-phone error in dense streets reaches tens of metres. Use 100 m to ask and 300 m to review, after allowing for reported accuracy, and never block (§4.4).
7. **Offers need their own table.** `job` keeps only the final rider, so fairness, declines and expired offers cannot be audited (§8.3).
8. **An acceptance-rate threshold is a legal and fairness risk.** Kenyan commentary lists control over acceptance among the signs of employment (R8), and unexplained deactivation is before the court (R9). Do not penalise a decline.
9. **For 10 to 40 stops no solver is needed at first.** Nearest-next plus local improvement came within about 1.5% of the best route found, in under 0.1 s (§5.3).
10. **Never store Google coordinates as our own.** Its terms limit caching to 30 days (M14). OpenStreetMap-derived results may be stored with attribution (M10).
11. **The courier-hailing licence reaches into this design.** It asks for rider identity the customer can check, real-time tracking, a stated minimum number of contact attempts, and records for at least five years (R10).
12. **An eight-hour driving limit may apply to delivery motorcycles.** Section 66A of the Traffic Act covers commercial vehicles (R1). Count riding time from the first release and ask a lawyer.

## 1. Addressing in Kenya

### 1.1 National system and postcodes

| Fact | Source | Grade |
|---|---|---|
| Second reading of the National Addressing Bill (National Assembly Bill No. 31 of 2025) was moved on 25 November 2026. Members said the country still has no working framework. The vote was not seen, and no enactment was found | A1 | Primary |
| Digital grid codes were described in the debate as the approach for arid and semi-arid areas | A1 | Primary |
| The Communications Authority says every dwelling should get an address tied to a location. It and the ministry oppose a separate council, and policy was still being drafted in June 2026 | A2, A3 | Primary |
| The effort has stalled for almost a decade under three administrations, and neighbourhood postcodes are not fully in use | A4 | Secondary |
| A private addressing scheme for Mombasa businesses was announced in June 2026 | A5 | Secondary (snippet) |
| The regulator's 2022 survey names lack of addressing as a key barrier. Turnaround grows while riders look for buildings, and doorstep delivery is hard in informal settlements | A6 | Primary |
| The same survey reached 33% of its sample, partly because some couriers were not at their officially recorded address | A6 | Primary |

**Build consequence (Inferred).** Keep postcode optional and never use it for routing. Leave room for an official address code later, as a typed external reference and not a new mandatory field.

### 1.2 How people give directions

| Fact | Source | Grade |
|---|---|---|
| The Bill's mover described finding a house through a kiosk whose keeper points it out | A1 | Primary |
| Nairobi fieldwork found that addresses may lack a map position or house number. Riders' knowledge of the city fills the gap, and customers without an address are served through hubs | A7 | Primary |
| Guidance for the 922 ambulance line asks callers for county, town and the nearest landmark or stage | A8 | Secondary (snippet) |
| House numbers are almost absent from the open map: 761 within 5 km of central Nairobi, 13 in Kisumu, 5 in Mombasa and 4 in Kakamega | §3.1 | Measured |

No source was found that counts how often Kenyans use each kind of direction. The order below is **Inferred** and should be tested:

1. Town and area or estate, chosen from a list.
2. Nearest landmark or stage, typed or spoken in the person's own words.
3. Building or court name, then gate, floor and door.
4. "Call me when you reach …".

### 1.3 Open location codes

Cell sizes, licences and the confusability problem of word-based codes are in research 09. New here:

| Fact | Source | Grade |
|---|---|---|
| A vendor page says drivers often have to call for directions | A9 | Secondary (snippet) |
| Measured use of Plus Codes by the Kenyan public | — | **Not found** |

**Build consequence (Inferred).** Compute the plus code from the pin, show it to riders and support, and accept one if pasted. Do not ask the public for it.

### 1.4 What delivery and ride-hailing companies do

| Practice | Source | Grade |
|---|---|---|
| Kenyan couriers relied on online maps and phone calls, and riders lost up to an hour (2016) | A10 | Secondary (snippet) |
| In a Kampala field note (2021), 68% of surveyed app drivers said calling the customer is easier than following the map | A11 | Secondary (snippet) |
| Glovo Kenya has a "customer absent" button. On-screen steps log the attempt, then support takes over by chat | A12 | Secondary (snippet) |
| Uber Eats UK tells couriers to arrive, call and wait 7 minutes for full pay. Its UAE page asks for two contacts and a 5-minute wait | A13, A14 | Primary (snippet) |
| South African press reports drivers starting the wait timer before they arrive | A15 | Secondary (snippet) |
| OkHi claimed 300,000 verified Kenyan addresses and savings for KFC, Uber and Jumia. It later moved its focus to address verification in Nigeria | A16, A17 | Secondary (snippet), company claims |
| Published attempt or wait rules for Jumia, Bolt, Pickup Mtaani or Fargo in Kenya | — | **Not found** |
| Named East African companies that reuse a pin from past deliveries | — | **Not found**. Research 10 has Asian and US evidence for learned points |

**Build consequence (Inferred).** Calling is normal behaviour here and not an exception. Put the masked call on the first screen of a stop. Start the wait timer only after an arrival record that carries a position.

### 1.5 Failed first attempts

| Fact | Source | Grade |
|---|---|---|
| Failure rate, call rate or pin error for Kenya or East Africa | — | **Not found** |
| DHL Kenya marketing says 58% of misdeliveries are delayed while waiting for details | A18 | Secondary (snippet), marketing |
| Nearest published comparisons: 6.68% failures in Canadian data, and Indian return rates | Research 10 | See there |

**Safe default.** Quote no failure rate in a business case. Measure the first 1,000 door stops (§10).

## 2. Getting a pin from the recipient

### 2.1 What works on which phone

| Channel | What it can do | Source | Grade |
|---|---|---|---|
| SMS link to a light web page | Can read the phone's position, but only over HTTPS and only after the person allows it | B1 | Primary |
| Same page, permission refused or no fix | The person can move a pin on a map, or type a landmark | — | Inferred |
| Plain SMS reply | Words only. A pasted map link or plus code can be parsed | — | Inferred |
| USSD | Short menus and short text: area, landmark, floor, "call me". No position | — | Inferred |
| Phone call by rider or support | Works on every phone and for people who do not read. Costs airtime and time | A11; research 10 on literacy | Secondary |
| Position from the mobile network | Standard interfaces are offered to Africa through an aggregator. No launch by a Kenyan operator was found | B2 | Secondary (snippet) |
| A study of how Kenyans on basic phones give a location | — | — | **Not found** |

USSD completion figures and the literacy findings are in research 10.

### 2.2 Suggested order (Inferred)

1. **At booking:** the seller gives phone, area and landmark. A pin from the seller is allowed but marked as the seller's.
2. **SMS to the recipient** with one link and a USSD code. The link asks for position, then shows the pin to confirm, then landmark, floor and door. Each step can be skipped.
3. **No answer by dispatch time:** the parcel still moves. The rider sees "no pin, call first".
4. **Rider calls** through the masked line and can place the pin while speaking. Source is recorded as the rider.
5. **Code-verified handover at the door** teaches the place.

Do not put a parcel, name or phone number in the link. Use a random, expiring, single-purpose token, and rate-limit it (Inferred, from the usual link-sharing risk).

### 2.3 Data Protection Act duties for a learned place

| Duty | Source | Grade |
|---|---|---|
| Location data is one of the identifiers in the definition of an identifiable person | L1, s.2 | Primary |
| Collect from the person directly. Indirect collection is allowed only in listed cases | L1, s.28 | Primary |
| Tell the person what is collected and why | L1, s.29 | Primary |
| When collected indirectly, tell the person within 14 days | L2, reg. 6(3) | Primary |
| A new purpose that does not fit the first one needs fresh consent | L2, reg. 6(4)–(5) | Primary |
| Lawful bases include consent, a contract the person is party to, and legitimate interests balanced against harm | L1, s.30 | Primary |
| Keep only as long as reasonably necessary, then delete, anonymise or pseudonymise | L1, s.39 | Primary |
| Hold a retention schedule: purpose, period, audit, action afterwards | L2, reg. 19 | Primary |
| Honour objection, correction and erasure | L1, ss.36, 40 | Primary |
| DPIA for high-risk processing. Triggers include large scale, combining datasets, innovative use and a changed purpose | L1, s.31; L2, reg. 49 | Primary |
| Submit the DPIA report to the Data Commissioner 60 days before the processing starts | L1, s.31(5) | Primary |
| No significant decision by automated means alone, without notice and a route to human reconsideration. This matters for riders | L1, s.35; L2, reg. 22 | Primary |

**ODPC Guidance Note for the Transport Sector, July 2026** (L3, Primary). Its scope includes logistics. It asks for minimal app permissions, openness about ratings and automated deactivation, access requests answered in 7 days, and corrections in 14 days. It repeats the 60-day DPIA rule. Its worked examples of retention are:

| Data | Example period |
|---|---|
| Fleet location | 90 days |
| Passenger bookings | 12 months |
| CCTV | 30 days |
| Driver records | 5 years |
| Payments | 7 years |

It also treats public-transport systems as strategic, with a data centre or serving copy in Kenya. Whether that reaches a parcel courier is a question for the lawyer.

**Trip-data ruling.** In a judgment reported on 3 September 2026, the High Court found unconstitutional a rule making ride-hailing companies keep pickup and drop-off data for three years, on privacy grounds. The effect is suspended for 12 months (L4, Secondary). This argues against keeping precise coordinates merely because they may be useful.

**The tension.** The courier-hailing licence template asks for records for at least five years (R10, Primary). **Inferred resolution, to be confirmed:** keep the delivery record for the licence period, but coarsen its coordinates and delete rider tracks much earlier.

**Consent or not?** Using a pin to deliver the current parcel fits the service being provided. Remembering it for future parcels from other sellers is a further purpose. The recipient is often not our contracting party, so the contract basis is weak (Inferred from s.30). **Safe default:** ask for a separate, revocable yes to "remember this place", keep it off otherwise, and get the wording reviewed. No ODPC decision on delivery location data was found.

**Leaks to design out (Inferred).**

- Never show a seller that a learned place exists for a phone number. That would let anyone test numbers.
- Show it only to the assigned rider, only while the job is open.
- Kenyan phone numbers are few enough to try them all, so a plain hash does not hide them. Use a keyed hash, with the key outside the database.
- Numbers are recycled. Expire a place after disuse and drop its confidence when a code fails or the name differs.

## 3. Maps and geocoding without lock-in

### 3.1 OpenStreetMap coverage

**Measured** on 2026-12-24 with the public Overpass service (M1), for circles of 5 km radius. These are counts and not completeness, because there is no ground truth to compare with.

| Centre | Buildings | Named buildings | House numbers | Main and residential roads | Of which named | Named shops, offices, amenities | Gates |
|---|---:|---:|---:|---:|---:|---:|---:|
| Nairobi | 73,619 | 1,977 | 761 | 4,208 | 2,258 (54%) | 6,402 | 631 |
| Mombasa | 22,296 | 191 | 5 | 2,468 | 506 (21%) | 684 | 70 |
| Kisumu | 65,078 | 174 | 13 | 2,213 | 224 (10%) | 1,682 | 269 |
| Kakamega | 35,379 | 45 | 4 | 1,257 | 31 (2.5%) | 147 | 5 |
| Eldoret | 6,222 | 50 | 1 | 2,276 | 103 (4.5%) | 298 | 42 |
| Nakuru, Ruiru | Not measured: the server was at capacity on every try | | | | | | |

Centres used: Nairobi -1.2864, 36.8172; Mombasa -4.0435, 39.6682; Kisumu -0.0917, 34.7680; Kakamega 0.2827, 34.7519; Eldoret 0.5143, 35.2698. The Mombasa circle includes sea.

| Fact | Source | Grade |
|---|---|---|
| A 2024 workshop compared Nairobi buildings: 535,583 in OpenStreetMap and 782,270 from other sources, a 41% share | M2 | Primary |
| A 2021 study of slums, including two Nairobi sites, found remote mapping of buildings ranged from 84% complete to none in the hardest place | M3 | Primary |
| Completeness studies for Mombasa, Kisumu or smaller towns | — | **Not found** |

**Build consequence (Inferred).** Roads are good enough to try routing. Names and house numbers are not good enough for address search. Search a curated list of areas, estates, stages and landmarks, then use a pin. A street geocoder helps support staff and nothing depends on it.

### 3.2 Self-hosted geocoders and routers

| Tool | Licence | Published size | Source | Grade |
|---|---|---|---|---|
| Kenya extract | ODbL | 336 MB, updated daily | M4 | Primary |
| Nominatim (geocoder) | GPLv3 | At least 2 GB RAM. The planet needs 64 GB or more and about 1 TB. Country extracts work | M5 | Primary |
| Photon (search as you type) | Apache-2.0 | Planet about 95 GB disk, 64 GB RAM advised. Java 21 or later | M6 | Primary |
| OSRM (router) | BSD-2 | For a 61 GiB planet file: 415 GiB RAM to extract, about 123 GiB to run | M7 | Primary |
| GraphHopper (router) | Apache-2.0 | Planet in 64 GB RAM without the fastest mode | M8 | Primary |
| Valhalla (router) | MIT | No memory figure read. Its motorcycle profile was **not verified** | M9 | Primary for licence |

**Inferred sizes for Kenya**, scaled in proportion to file size and never tested: OSRM about 2.1 GiB RAM to build a car profile and about 0.6 GiB to serve; Nominatim under about 10 GB disk; Photon about 0.5 GB disk. A small server should therefore be enough. Build it once before relying on this. Fixed overheads do not scale down, so allow at least double.

The public Nominatim server allows one request per second and forbids autocomplete and bulk use (M11, Primary). Use it for neither production nor tests.

### 3.3 Licence terms

| Term | Source | Grade |
|---|---|---|
| Stored geocoding results do not trigger share-alike unless they amount to a substantial, systematic extract, such as compiling a whole city. Attribution is required | M10, M12 | Primary |
| The public tile server forbids offline use and bulk download | M13 | Primary |

**Build consequence (Inferred).** Show "© OpenStreetMap contributors" on maps and near search results. Record the source of every pin, so that open-map, provider and our own coordinates never mix.

### 3.4 Offline maps on Android

| Fact | Source | Grade |
|---|---|---|
| MapLibre React Native is MIT licensed and has an offline manager for downloaded regions | M15 | Primary |
| Its version 11 needs React Native's new architecture | M15 | Primary (snippet) |
| MapLibre Android 11.7.0 and later reads PMTiles, including from a local file. Such sources cannot be used with offline-pack download or caching | M16 | Primary |
| The Protomaps tool cuts a chosen area out of a daily planet build | M17 | Primary |

**Suggested shape (Inferred).** Ship one map file per city from our own storage, downloaded on Wi-Fi with a checksum and resumable, and opened as a local file. Text directions, landmark and call must work with no map at all. The size of a Nairobi or Kenya file was not measured. Handing off to an installed navigation app was not researched.

### 3.5 Paid alternatives

Prices are US dollars per 1,000 requests at the first paid tier. Kenyan tax and discounts are not included.

| Service | Price | Storage rule | Source | Grade |
|---|---|---|---|---|
| Google Geocoding | $5, first 10,000 a month free | Coordinates at most 30 days; place IDs indefinitely | M14, M18 | Primary |
| Google Compute Routes | $5, $10 or $15 by feature tier | Same service terms | M14, M18 | Primary |
| Google Route Optimization | $10 single vehicle, $30 fleet | Same service terms | M14, M18 | Primary |
| Google Maps SDK on mobile | Free, unlimited | Google content is subject to display limits, including no navigation content on another map | M14, M18 | Primary |
| Mapbox temporary geocoding | $0.75 after 100,000 free | Must not be stored | M19 | Primary |
| Mapbox permanent geocoding | $5, no free tier | May be stored | M19 | Primary |
| Mapbox Matrix or Optimization | $2 after 100,000 free | — | M19 | Primary |
| HERE | Page gave no readable prices | — | M20 | **Not found** |

Google allows longer caching only when it is isolated to one end user, and not as a replacement for calls (M14). That cannot feed a shared learned place. Its terms also bar using Navigation Connect data for adverse employment action (M14), so provider data must stay out of rider scoring.

## 4. Position on cheap Android phones

### 4.1 Accuracy

| Finding | Source | Grade |
|---|---|---|
| iPhone 6 on an urban campus: average error 7 to 13 m, worst case 99.7 m (2019) | G1 | Primary |
| Samsung S22 and S24 in the US: median reported accuracy 10.3 m downtown against 4.2 m uptown, 8.4 m beside a building against 4.1 m away from it, and 10 to 16 m indoors (2026) | G2 | Primary |
| A Hong Kong laboratory puts smartphones at about 32 m on average in deep urban streets, up to 100 m | G3 | Primary (snippet) |
| Phones under €120 in open sky held steady within about 1.5 m, except one model at 8.5 m. This is steadiness and not true error, but it shows that the model matters | G4 | Primary |
| Any test on the cheap brands common in Kenya, or in an African city | — | **Not found** |

Dense walk-up estates resemble the "beside a building" and "deep urban" cases more than open sky (Inferred). No position distinguishes floor or door.

### 4.2 Time to first fix, and battery

| Finding | Source | Grade |
|---|---|---|
| A start with no stored satellite data can take minutes. With recent data it takes about 30 s. Satellite orbit data repeats every 30 s and the full almanac takes 12.5 minutes | G5 | Primary |
| A low-cost receiver using one constellation averaged 51 s in clear conditions and 234 s with a 12 dB weaker signal | G6 | Primary |
| Continuous GPS drained four older phones at 9 to 13 times the idle rate | G7 | Primary |
| Dual-frequency positioning used 37% more receiver power on one phone | G5 | Primary |
| Android limits background apps to a few location updates an hour. Higher accuracy and shorter intervals cost more battery | G8, G9 | Primary |

**Build consequence (Inferred).** Start the receiver when the rider taps "go to stop", not at the door. Accept the handover without a fix and attach a late one with its age. During an active job use a visible foreground service, sample slowly while far away and faster near the stop, and stop when the job closes.

### 4.3 False positions

| Fact | Source | Grade |
|---|---|---|
| Android's accuracy value is the radius of 68% confidence | G10 | Primary |
| `isMock()` exists from Android 12. The documentation advises rejecting mock positions only when essential | G10 | Primary |
| A failed Play Integrity device check can point to rooting or interception | G11 | Primary |
| Rates of spoofing among Kenyan riders | — | **Not found**. Vendor claims are in research 10 |

Play Integrity needs a connection, so check at sign-in and at sync and never at the door (Inferred). A mock flag is a reason for a person to look. It is not proof: developer settings, a repair shop or a faulty phone can set it.

### 4.4 A defensible distance threshold

| Published setting | Source | Grade |
|---|---|---|
| Dispatch Science: 200 m by default, extended to 500 m with a warning | G12 | Primary (vendor) |
| Track-POD: example of 100 m, which blocks | G13 | Primary (vendor) |
| eLogii: example of 100 m to mark arrival | G14 | Primary (vendor) |

None gives evidence for its number. **Suggested rule (Inferred):**

```
allowance          = 1.6 × reported accuracy + radius of the place
effective distance = max(0, measured distance − allowance)
```

The factor 1.6 turns Android's 68% radius into roughly a 95% radius, if errors are circular and normal. Street reflections break that assumption, so check it in the field.

| Effective distance | App | Record |
|---|---|---|
| 0–100 m | Nothing | Position, accuracy, age |
| 100–300 m | One-tap reason: met elsewhere, pin is wrong, gate, public point | Reason; offer to correct the pin |
| Over 300 m | Same reason | Sampled review by a person |
| No fix, old fix, accuracy worse than 100 m, or mock | Nothing at the door | "Position not usable", never a distance |

**Example.** Pin radius 30 m, reported accuracy 40 m, measured 180 m. The allowance is 64 + 30 = 94 m and the effective distance is 86 m, so nothing is asked. A plain 100 m rule would have accused the rider.

A distance never blocks a handover and never alone counts against a rider. If the pin came from the seller, suspect the pin first.

## 5. Dispatch

### 5.1 Offers

| Finding | Source | Grade |
|---|---|---|
| Bolt asks couriers to accept within 1 minute and applies a 40% acceptance threshold. Missed and declined offers both count | D1 | Primary |
| Meituan lets couriers reject, and models the chance of it. No rate is published | D2 | Primary |
| In about 2 million US crowdshipping tasks, more pay sped up acceptance with diminishing effect. Dense routes responded more, and order information mattered | D3 | Secondary (university review of the study) |
| Longer pickup time lowers a ride-hailing driver's willingness to accept. The paper cites about 40% of requests unanswered on Didi | D4 | Primary for the first, secondary for the second |
| Rejection or cancellation rates for Kenya or Africa | — | **Not found** |

**Build consequence (Inferred).** Research 06 and ADR 0010 already require pay before acceptance. Add pickup and drop areas, distance, size and weight, time limit and the number of stops. Hide the recipient's name, phone and exact pin until acceptance.

### 5.2 Fairness

| Finding | Source | Grade |
|---|---|---|
| In six days of food delivery data from three Indian cities, the top 10% of riders earned about half the money and the bottom 60% about 10%. Working area explained this better than hours | D5 | Primary |
| Algorithms reduced the gap in simulation. No field trial was found | D5 | Primary |
| Simulation: riders who reject often get more peak orders but lower pay, and long trips go to those likely to accept | D6 | Primary (snippet) |

**Suggested rule (Inferred), simple enough to explain to a rider:**

1. Keep only riders who are active, compliant, available, able to carry the parcel, and within riding-time limits.
2. Keep those whose added travel is within a set margin of the closest.
3. Among them, offer to the rider with the lowest recent earnings per available hour. Break ties by longest wait.
4. Store the rule version, the candidate list and the reason for the order.

An offer that was never delivered to the phone is recorded as undelivered. It is not a decline. Review earnings spread by area every week, because area drives the gap.

### 5.3 Batching and route order

| Finding | Source | Grade |
|---|---|---|
| Classic test on random points, excess over a lower bound: nearest neighbour about 25%, savings method 9–12%, 2-opt about 5%, 3-opt about 3% | D7 | Primary |
| Couriers followed an optimiser's order 47% of the time | Research 10 | See there |

**Measured** for this document in plain Python on a 4-core laptop: random points in a square, straight-line distance, fixed start, open end.

| Stops | Runs | Nearest-next, above best | With 2-opt and or-opt, above best | Time |
|---:|---:|---:|---:|---:|
| 10 | 200 | +10.0% (90th percentile 23.9%) | +0.8% (4.0%) | 7 ms |
| 20 | 60 | +12.3% (26.9%) | +1.3% (4.6%) | 12 ms |
| 40 | 14 | +14.1% (20.8%) | +1.5% (2.8%) | 61 ms |

"Best" is exact for 10 stops. For 20 and 40 it is the best of several restarts, so the true gap may be larger. There were no roads, one-way streets, traffic or time windows, and only 14 runs at 40 stops.

**Batching (Inferred).** Batch only parcels already at the same location, with drops in the same or neighbouring areas. Cap by vehicle size, value and promised time. Show the whole batch and its total pay in one offer.

### 5.4 Solvers

| Solver | Licence | Fit | Source | Grade |
|---|---|---|---|---|
| VROOM | BSD-2 | Capacity, time windows, pickup and delivery, breaks, skills, priorities. Works with OSRM, Valhalla and Openrouteservice | D8 | Primary |
| OR-Tools | Apache-2.0 | Pickup and delivery, time windows, penalties for dropped stops. More code to write and tune | D9 | Primary |
| PyVRP | Licence file not found at the address tried | Not assessed | — | **Not found** |

**Choice (Inferred).** Improve the naive adapter first. Add VROOM over a self-hosted router when time windows, van capacity or planning for several riders at once appear. Both sit behind the existing `RoutePlanner` port, which matches ADR 0011.

### 5.5 When a stop fails (Inferred)

1. Record the attempt and its next action.
2. Keep completed stops and the stop being ridden to.
3. Re-solve only the remaining stops from the current position, on the phone if offline.
4. Store a new suggestion that names the one it replaces and the reason.
5. Show what changed and let the rider keep their own order.

Never reshuffle silently. If a retry the same day fits, place it last or at the recipient's stated time.

### 5.6 What riders complain about

| Finding | Source | Grade |
|---|---|---|
| Survey of food couriers in Accra, Johannesburg and Nairobi: at least 10 hours a day on average, usually six days a week | D10 | Primary |
| Problems named: police harassment 22% (Nairobi 41%), unfair clients 20%, stress 19%, accidents 15%, illness 12%, crime 11% | D10 | Primary |
| Fairwork Kenya 2022: about 60 hours a week on average, and some work 18–24 hours across several apps | D11 | Primary |
| Fairwork 2023 scores out of 10: Glovo, Little Ride and Yego 3, Little Delivery 2, Bolt 1 | D12 | Secondary (snippet) |
| Drivers staged a two-week go-slow, rejecting rides, during a commission dispute | D11 | Primary |

## 6. Rider safety and regulation

| Topic | Finding | Source | Grade |
|---|---|---|---|
| Driving hours | Not more than 8 hours in any 24 for a PSV or commercial vehicle | R1, s.66A | Primary, 2012 text |
| Is a delivery motorcycle a commercial vehicle? | The definition covers a motor vehicle built or adapted to carry goods for trade. A motorcycle with a box may fit. The Authority can exempt a class by Gazette notice, and no such notice was looked up | R1, s.2 | Inferred; lawyer |
| Motorcycle duties | Helmet and reflective jacket, third-party insurance, valid licence. The owner must make sure the rider is licensed | R1, s.103B | Primary, 2012 text |
| Phone use | While the vehicle moves, a driver may not use a mobile phone, or other equipment not permanently fixed to it, in a way that distracts or is likely to. A phone in a mount may still be caught | R1, Traffic Rules r.59A | Primary, 2012 text |
| Instant fines | KES 2,000 for phone use and KES 3,000 for a missing licence class | R2 | Secondary |
| NTSA motorcycle regulations 2015, amended 2022 | Text not read: the law site refused automated access | R3 | **Not verified** |
| New registration rules, November 2026 | Management system rollout, membership of a SACCO or company, correct licence class, insurance, reflective gear. Areas and hours may be set with counties | R4 | Secondary |
| September 2025 re-registration | Certificate of good conduct and two helmets | R5 | Secondary (snippet) |
| Motorcycle Regulation Bill | The Assembly refused its withdrawal in April 2025. Present status unknown | R6 | Secondary |
| Minimum pay per trip | Draft 2026 rules would cover motorcycle riders. Gazettement not confirmed | R7 | Secondary |
| Commission cap | The 18% cap was found unconstitutional, suspended for 12 months | L4 | Secondary |
| Working status | No Kenyan court has ruled on platform riders. Courts look at substance: who sets the fare, deactivates, and controls acceptance, routes and ratings | R8 | Secondary |
| Deactivation case | 37 riders sued Uber Kenya over deactivation without reasons. The company stays in the case, with no finding on the merits | R9 | Secondary |
| Crime | A Nairobi rider was murdered in November 2025 while delivering a phone, in a case linked to a fraud group | R11 | Secondary |
| Insurance | An association says many riders are uninsured. No percentage given | R12 | Secondary |

**Courier Hailing Service Provider Licence template, July 2026** (R10, Primary):

| Condition | Asks for |
|---|---|
| 4 | The licensee is responsible for its agents' compliance |
| 2.2 | Verified sender and recipient, a rider identity the customer can check, real-time tracking, complaints |
| 10.1 | A procedure for undeliverable items that states the minimum number of attempts to contact sender and addressee |
| 13.4 | Compensation within 90 days |
| 13.5 | The item's condition checked at acceptance and delivery |
| 13.6 | Compensation may be refused if the addressee signed or the item was wrongly addressed |
| 21.2 | Records for at least five years |

The licence type took effect on 29 July 2026 and its regulations on 20 September 2026 (R13, Secondary).

**Design rules that follow (Inferred).**

- No taps needed while moving, even with a mounted phone. Clear audio prompts, and offers held or read aloud until the rider stops.
- Warn before the riding limit and stop new offers at it. Never strand a parcel already carried.
- Allow a refusal for safety with one tap and no penalty. Offer a public handover point after dark and for high-value parcels.
- Record the reason, a named human reviewer and an appeal for every suspension.

## 7. Proof of delivery at a door

### 7.1 What disputes accept

| Finding | Source | Grade |
|---|---|---|
| PayPal looks for a tracking number, delivery date, delivered status and the recipient's address to at least city level. For transactions after 26 January 2026 a signature is no longer mandatory above $750 | V1, V2 | Primary |
| Visa's rules on delivery evidence | — | **Not found** |
| Kenyan courts have required a certificate for electronic records under section 106B of the Evidence Act. Case law conflicts, and photographs without one have been excluded | V3, V4 | Secondary (snippet) |
| The licence template lets compensation be refused if the addressee signed | R10 | Primary |
| A Kenyan decision accepting a one-time code as proof of delivery | — | **Not found** |

| Evidence | Shows | Does not show | Use |
|---|---|---|---|
| Recipient's code | Someone with the code took part | That the code was not read out by phone beforehand | Main proof |
| Position, accuracy, time | The phone was probably near | Which floor or door, or who | Support only |
| Photo | The parcel at some place | That it is the right door | Exceptions, proxy, damage |
| Connected call record | An attempt to reach the person | That the rider was at the door | Failed attempts |

The table is Inferred. Codes should be the last step and be entered at the door. The message carrying the code should say never to read it out before seeing the parcel.

### 7.2 Fraud patterns

| Pattern | Source | Grade |
|---|---|---|
| UK survey: 10% had a "you were out" note while at home, and 9% a false delivered notice | V5 | Primary (survey owner) |
| A photo of a neighbour's door used to support an attempt | V6 | Secondary (snippet) |
| Nigerian press describes couriers recording attempts that did not happen | V7 | Secondary (snippet) |
| Wait timer started before arrival | A15 | Secondary (snippet) |
| Riders lured to be robbed | R11, R14 | Secondary |
| Rate of false delivery or false attempts in Kenya | — | **Not found** |

**Strongest cheap control (Inferred).** After each failed attempt, ask the recipient "Did the rider come or call?" with a one-key answer. Compare it with the call record and position. Look at repeated patterns across many jobs and not at one event.

## 8. Recommendations

Everything in this section is **Inferred** from the sections above. Table names are those of `docs/domain/model.md`.

### 8.1 First release

| Recommendation | Table |
|---|---|
| Area from a controlled list, landmark, pin and "call first". No street address required | `address` |
| Pin by SMS link; USSD for words; rider's call as the fallback | `address`, `notification` |
| Teach a place only from a code-verified handover at the door | `delivery_place`, `custody_event` |
| Remember a place only after a separate yes. Let the person see, correct and erase it by link or USSD | `consent_record`, `delivery_place` |
| Offers one rider at a time, with full terms shown, and declines free of penalty | `job`, new `job_offer` |
| Explainable order: near enough first, then lowest recent earnings | new `job_offer` |
| Nearest-next plus 2-opt and or-opt on the phone or server | `route_suggestion` |
| Structured attempt with arrival, wait, calls and a question to the recipient | `delivery_attempt` |
| Riding-time count, warning, then no new offers | new availability session |
| Distance as a question and never a block | `custody_event` |

### 8.2 Fields missing for addressing

| Table | Missing | Why |
|---|---|---|
| `address` | `building`, `floor`, `door`, `access_note` | A pin stops at the gate |
| `address` | `call_first` | Common and cheap to honour |
| `address` | `pin_source`: recipient_link, seller, rider, support, learned, map_provider | Trust and licence differ by source |
| `address` | `pin_accuracy_m`, `pin_confirmed_at` | Needed for the distance rule |
| `address` | `rider` and `support` in `pin_confirmed_by` | Today only recipient, seller, none |
| `address` | Reference to a controlled area | `area` is part of a learned place's key, so free text would split one place into many |
| `delivery_place` | A place number or label within phone and area | The unique key allows one place only |
| `delivery_place` | `radius_m`, `status` (active, disputed, forgotten), `first_learned_at`, `expires_at` | Distance rule, disputes, retention |
| `delivery_place` | Link to the handovers that taught it | Audit, and undoing a bad lesson |
| `consent_record` | Kind `saved_place` | Kinds today are messaging, redirect and proxy pickup |
| — | Record that the learned-place notice was sent, and when | 14-day duty for indirect collection |

**Learning rule.** Use a handover only if it was code-verified, at the door, to the recipient, with a fresh, non-mock position of acceptable accuracy. Exclude proxy, gate and public-point handovers. Take the median of positions and not the last one. Start a second place when a new handover falls outside the learning radius. Reuse the pin after one good handover as a suggestion, and as trusted after two.

### 8.3 Fields missing for jobs and riders

| Table | Missing | Why |
|---|---|---|
| **`job_offer`** (new, append-only) | `job_id`, `rider_profile_id`, `round`, `offered_at`, `delivered_at?`, `expires_at`, `responded_at?`, `response` (accepted, declined, expired, withdrawn, undelivered), `decline_reason?`, `pay`, `currency`, `distance_m`, `rule_version`, `rank_reason` | Fairness, audit, disputes |
| `job` | `handover_spot` (door, gate, public_point, proxy) | Learning and proof depend on it |
| `job` | Batch reference | One offer for several parcels |
| `delivery_attempt` | `attempt_no`, `arrived_at`, `waited_seconds`, `next_action`, `photo_object_key?` | Paid wait and retry |
| `delivery_attempt` | `position_accuracy_m`, `position_age_s`, `position_mock` | A bare position misleads |
| `delivery_attempt` | Call evidence from the telephony port, not only `calls_made` typed by the app | Fraud control |
| `delivery_attempt` | `recipient_response?` (came, called, neither) | Strongest cheap check |
| `delivery_attempt` | Reasons `access_denied`, `wrong_address`, `rescheduled`, `rider_safety` | Causes that need different action |
| `custody_event` | `position_accuracy_m`, `position_age_s`, `position_mock`, `distance_reason` | Distance rule. Changes the signed device record, so agree it with the custody owners |
| `route_suggestion` | `created_at`, `replaces_id?`, `reason`, `start_position`, `estimated_distance_m` | Several plans a day |
| **`rider_session`** (new) | `rider_profile_id`, `online_at`, `offline_at`, `riding_seconds` | `shift` covers only employed riders |
| `compliance_record` | Kinds `driving_licence`, `good_conduct`, `sacco_membership`, `accident_cover` | Not in today's list |

The accept command must stay a conditional update, so that two riders can never win the same job. Close the losing offer as `withdrawn`.

### 8.4 Later

1. VROOM over a self-hosted router, once windows or several riders are planned together.
2. Photon or Nominatim for support staff.
3. City map files for offline use, after size and speed tests on a cheap phone.
4. Network-based location, only if a Kenyan operator offers it, with consent.
5. Travel times learned from completed jobs, by area and hour.
6. An official address code, if the Bill becomes law.

## 9. Settings that should be tunable

All defaults are **Inferred** starting values. Names follow the dotted style of `custody.pending_window_hours`.

| Setting | Default | Basis |
|---|---:|---|
| `address.pin_link_expiry_hours` | 72 | Judgement |
| `address.pin_max_accuracy_m` | 50 | §4.1 |
| `place.learn_max_accuracy_m` | 30 | §4.1 |
| `place.learn_max_fix_age_seconds` | 60 | Judgement |
| `place.learn_radius_m` | 75 | Judgement; above typical urban error |
| `place.trusted_after_handovers` | 2 | Judgement |
| `place.retention_days_since_last_use` | 365 | Judgement, near the 12-month booking example in L3 |
| `handover.distance_reason_m` | 100 | §4.4 |
| `handover.distance_review_m` | 300 | §4.4, between vendor values |
| `handover.max_usable_accuracy_m` | 100 | §4.1 |
| `job.offer_timeout_seconds` | 60 | Bolt's 1 minute (D1); try 90–120 on weak networks |
| `job.max_offer_rounds` | 5 | Judgement; then `UNFILLED` and a person |
| `job.near_margin_m` | 1000 | Judgement |
| `job.fairness_window_days` | 7 | Judgement |
| `attempt.min_calls` | 2 | A14 |
| `attempt.min_wait_minutes` | 7 | 5 to 7 published (A13, A14) |
| `attempt.max_door_attempts` | 2 | Judgement; must match the licence procedure |
| `rider.max_riding_hours_24h` | 8 | R1 |
| `rider.riding_warning_hours` | 7 | Judgement |
| `rider.track_retention_days` | 90 | Example in L3 |
| `rider.max_batch_stops` | 12 | Plan's own 8–12 parcel runs |
| `route.local_solver_max_stops` | 40 | §5.3 |
| `route.replan_on_failure` | true | §5.5 |

Put legal values such as riding hours and retention in `country_rule`, so that operators cannot loosen them by accident.

## 10. Tests and field measurements

### 10.1 Automated tests

- Two riders accept one job at once: one wins and the other sees a clear message.
- An offer that expires while the phone is offline is `undelivered` and never a decline.
- A proxy, gate, public-point, mock, stale or inaccurate handover never teaches a place.
- Home and work in one area stay separate.
- A seller gets the same answer whether or not a learned place exists.
- Erasing a place removes it from suggestions, caches and phones at the next sync.
- Withdrawing consent stops learning at once.
- The distance rule at its exact limits, with missing accuracy and with no fix.
- No route is worse than the naive order. A failed stop leaves completed stops alone.
- Riding hours across midnight and across two sessions.
- A Google-sourced coordinate cannot be written to `delivery_place` and expires after 30 days.

### 10.2 Field measurements

| Measure | How | Decides |
|---|---|---|
| Position error | 3–5 cheap phones, at least 30 surveyed doors in each setting: dense walk-up estate, CBD towers, low-rise estate, one Mombasa and one Kisumu area | Every distance setting |
| Time to first fix | Same phones, no data, after 1 hour and after 1 day idle | When to start the receiver |
| Battery | A full shift with the real app | Sampling interval |
| Pin error by source | Pin against the code-verified position | Trust in seller and link pins |
| Pin completion | Share finishing by link, by USSD and by call | Which channel to improve |
| Calls and minutes to find the door | First against repeat delivery | Value of learned places |
| Failure reasons | First 1,000 door stops | Attempt rules and price |
| Offers | Delivered, accepted, declined, expired, with reasons and earnings spread by area | Offer settings |
| Self-hosting | Build OSRM and Nominatim on the Kenya extract, record memory, disk and time | Server size |
| Routing quality | Routed distance against ridden distance; motorcycle paths missing from the map | When to add a solver |

Tell riders and recipients in a trial what is recorded, and get their agreement.

## 11. Questions

### 11.1 For the owner

1. How many door attempts are in the price, and who pays for another?
2. Is a rider paid for waiting and for a failed attempt that is not their fault?
3. Is it acceptable to have no acceptance-rate threshold, and only a review of repeated cancellations after acceptance?
4. After what hour, in which areas and above what value does door delivery become a public handover point?
5. Who pays for accident cover, and is it required before the first job?
6. May a pin given for one seller's parcel help another seller's delivery, if the recipient agrees?
7. Where will personal data be hosted?

### 11.2 For a lawyer

1. Is a motorcycle that carries parcels a commercial vehicle under section 66A, or has a Gazette notice exempted it? Who answers for hours worked across several apps? Does a mounted phone satisfy rule 59A?
2. Which lawful basis covers a learned place, and is the proposed separate consent right? Please review the notice.
3. Does section 31(5) mean we cannot start learning places until 60 days after filing the DPIA, and may a small trial start sooner? Does the transport guidance on local hosting reach a parcel courier?
4. Do five-year licence records have to include exact coordinates?
5. Which parts of offers, routes, ratings and suspension point towards employment for each of our four rider types?
6. What certificate and process make our electronic records, codes and photos usable in court?
7. Can compensation be refused on a code alone, where the template speaks of a signature?
8. What is the current text and status of the motorcycle regulations, the Motorcycle Regulation Bill, the draft minimum trip pay, the Data Protection (Amendment) Bill and the National Addressing Bill?

## 12. What the build must treat as unverified

| # | Fact | Status | Safe default | How to settle |
|---|---|---|---|---|
| 1 | Kenyan failure, call and pin-error rates | Not found | Record from day one, quote nothing | §10.2 |
| 2 | Accuracy and first fix on cheap phones in Kenya | Not found | §4.4 with allowance, never block | §10.2 |
| 3 | Current Traffic Act text | Read in a 2012 copy; amendments not checked | Apply the stricter reading | Lawyer |
| 4 | NTSA motorcycle regulations | Site refused automated access | Collect licence, insurance and good conduct | A person reads the official text |
| 5 | November 2026 registration rules | One press report | Keep the checklist configurable | NTSA |
| 6 | High Court ruling on trip data | One press report | Keep less, for less time | Lawyer reads the judgment |
| 7 | Memory and disk for Kenya | Scaled from planet figures | Allow double | Build once |
| 8 | Offline map size | Not measured | Do not promise it in the first release | Cut a Nairobi file |
| 9 | Valhalla's motorcycle profile | Documentation page did not load | Do not choose it for that reason | Try it |
| 10 | Nakuru and Ruiru map coverage | Not measured | Assume it is like Eldoret or worse | Repeat the query |
| 11 | Competitors' attempt and wait rules in Kenya | Snippets or not found | Our own published rule | Ask riders |
| 12 | A one-time code as legal proof | Not found | Keep position, time, call and photo where needed | Lawyer |
| 13 | Everything marked (snippet) | Page not opened | Do not quote outside this project | Open the page by hand |

## 13. Sources

**Addressing**

- A1 Hansard, 25 November 2026: https://mzalendo.com/democracy-tools/hansard/document/3411/
- A2 Communications Authority, 17 June 2026: https://www.ca.go.ke/kenya-moves-towards-national-addressing-system-stakeholders-support-bill
- A3 Parliament of Kenya: https://www.parliament.go.ke/node/25958
- A4 The Star, 12 June 2026: https://www.the-star.co.ke/news/2026-06-12-parliament-advances-bill-to-fix-kenyas-fragmented-addressing-system
- A5 Dawan Africa, June 2026: https://www.dawan.africa/news/kncci-nextrail-launch-digital-addressing-platform-for-mombasa-businesses
- A6 Communications Authority baseline survey, 2022: https://www.ca.go.ke/sites/default/files/2023-06/Baseline%20urvey%20for%20Postal%20and%20Courier%20Services%20in%20Kenya%20Report%202022.pdf
- A7 Pollio, Cirolia and Odeo, 2023: https://www.africancentreforcities.net/wp-content/uploads/2023/08/Int-J-Urban-Regional-Res-2023-Pollio-ALGORITHMIC-SUTURING-Platforms-Motorcycles-and-the-Last-Mile-in-Urban-Africa.pdf
- A8 Streamline Feed on the 922 line: https://streamlinefeed.co.ke/news/ruto-launches-922-lifeline-how-kenyans-request-free-ambulances
- A9 what3words partner page: https://what3words.com/partner/runex
- A10 China Daily, February 2016: https://europe.chinadaily.com.cn/world/2016-02/25/content_23646703.htm
- A11 Lubyanza field note, 2021: https://medium.com/lubyanza/field-notes-2-on-digital-maps-f9c227438b74
- A12 Glovo Kenya rider help: https://riderhub.glovoapp.com/ke/wiki/problems/
- A13 Uber Eats UK: https://www.uber.com/gb/en/deliver/basics/tips-for-success/delivering-orders
- A14 Uber Eats UAE: https://www.uber.com/en-AE/blog/cancellations-when-you-cannot-complete-the-delivery-ae
- A15 TopAuto, South Africa: https://topauto.co.za/?p=110657
- A16 TechCabal on OkHi, December 2015: https://techcabal.com/2015/12/17/kenyan-address-creation-startup-okhi-raises-750k-funding-in-seed-round/
- A17 TechCrunch on OkHi, March 2022: https://techcrunch.com/2022/03/09/okhi-gets-1-5m-seed-extension-to-scale-its-smart-address-verification-service-across-africa
- A18 DHL Kenya marketing, seen only in a search summary; no stable address recorded

**Basic phones**

- B1 MDN, Geolocation API: https://developer.mozilla.org/en-US/docs/Web/API/Geolocation_API
- B2 GSMA Open Gateway, Africa channel partner: https://www.gsma.com/solutions-and-impact/gsma-open-gateway/netapi-telecom-gsma-open-gateway-channel-partner-africa/

**Data protection**

- L1 Data Protection Act 2019: https://www.odpc.go.ke/wp-content/uploads/2024/02/TheDataProtectionAct__No24of2019.pdf
- L2 General Regulations 2021: https://www.odpc.go.ke/wp-content/uploads/2024/03/THE-DATA-PROTECTION-GENERAL-REGULATIONS-2021-1.pdf
- L3 ODPC transport guidance, July 2026: https://www.odpc.go.ke/wp-content/uploads/2026/07/ODPC-%E2%80%93-Guidance-Note-for-THE-TRANSPORT-SECTOR.pdf
- L4 TechTrends Kenya, 3 September 2026: https://techtrendske.co.ke/2026/09/03/kenya-ride-hailing-commission-cap-court/

**Maps**

- M1 Overpass service: https://overpass-api.de/api/interpreter
- M2 ohsome workshop, 2024: https://giscience.github.io/sotm-2024-ohsome-data-insights-workshop/book/06_Completeness_of_OSM_building_data.html
- M3 IJGI, 2021: https://mdpi.com/2220-9964/10/4/265
- M4 Geofabrik, Kenya: https://download.geofabrik.de/africa/kenya.html
- M5 Nominatim installation: https://nominatim.org/release-docs/latest/admin/Installation/ and import: https://nominatim.org/release-docs/latest/admin/Import/
- M6 Photon: https://github.com/komoot/photon
- M7 OSRM requirements, November 2021 figures: https://github.com/Project-OSRM/osrm-backend/wiki/Disk-and-Memory-Requirements
- M8 GraphHopper deployment: https://github.com/graphhopper/graphhopper/blob/master/docs/core/deploy.md
- M9 Valhalla: https://github.com/valhalla/valhalla
- M10 OSMF geocoding guideline: https://osmfoundation.org/wiki/Licence/Community_Guidelines/Geocoding_-_Guideline
- M11 Nominatim usage policy: https://operations.osmfoundation.org/policies/nominatim/
- M12 OpenStreetMap copyright: https://www.openstreetmap.org/copyright
- M13 Tile usage policy: https://operations.osmfoundation.org/policies/tiles/
- M14 Google Maps service terms: https://cloud.google.com/maps-platform/terms/maps-service-terms and geocoding policies: https://developers.google.com/maps/documentation/geocoding/policies
- M15 MapLibre React Native offline manager: https://maplibre.org/maplibre-react-native/docs/modules/offline-manager
- M16 MapLibre Android and PMTiles: https://maplibre.org/maplibre-native/android/examples/data/PMTiles/
- M17 Protomaps: https://docs.protomaps.com/guide/getting-started
- M18 Google Maps price list: https://developers.google.com/maps/billing-and-pricing/pricing
- M19 Mapbox pricing: https://www.mapbox.com/pricing
- M20 HERE pricing page: opened, no readable prices; address not recorded

**Position**

- G1 Merry and Bettinger, PLOS ONE, 2019: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0219890
- G2 arXiv 2603.26706, 2026: https://arxiv.org/pdf/2603.26706
- G3 Hong Kong Polytechnic University: https://www.polyu.edu.hk/aae/ipn-lab/us/en/why-gps-fails-in-cities/
- G4 University of Burdwan, slides hosted by EUSPA: https://www.euspa.europa.eu/sites/default/files/expo/4.3_anindya_bose_-_uni_of_burdwan.pdf
- G5 arXiv 1910.13041, 2019: https://arxiv.org/pdf/1910.13041
- G6 Low-cost receiver study: https://pmc.ncbi.nlm.nih.gov/articles/PMC11902767/
- G7 arXiv 1908.10725, 2019: https://arxiv.org/pdf/1908.10725
- G8 Android, location and battery: https://developer.android.com/develop/sensors-and-location/location/battery
- G9 Android, background location: https://developer.android.com/develop/sensors-and-location/location/background
- G10 Android `Location`: https://developer.android.com/reference/android/location/Location
- G11 Play Integrity verdicts: https://developer.android.com/google/play/integrity/verdicts
- G12 Dispatch Science: https://dispatchscience.freshdesk.com/support/solutions/articles/36000582372-geofencing-setup-pickup-delivery-radiuses
- G13 Track-POD: https://track-pod.freshdesk.com/support/solutions/articles/103000049761-what-is-geofencing-and-how-do-i-set-up-it-
- G14 eLogii: https://help.elogii.com/en/articles/5643330-geofence

**Dispatch**

- D1 Bolt courier support: https://bolt.eu/en/support/articles/84970/
- D2 Meituan, 2025: https://optimization-online.org/wp-content/uploads/2025/10/Meituan_INFORMS_TSL_OO.pdf
- D3 UCLA Anderson Review: https://anderson-review.ucla.edu/grocery-delivery-beyond-a-gratuity-what-motivates-a-gig-driver/
- D4 Ashkrof and others, 2021: https://arxiv.org/pdf/2107.07864
- D5 FairFoody, 2022: https://arxiv.org/pdf/2203.08849
- D6 Learning study on rejection, 2025: https://www.sciencedirect.com/science/article/abs/pii/S1366554525006751
- D7 Johnson and McGeoch, 1997: https://www.cs.ubc.ca/~hutter/previous-earg/EmpAlgReadingGroup/TSP-JohMcg97.pdf
- D8 VROOM: https://github.com/VROOM-Project/vroom
- D9 OR-Tools routing: https://developers.google.com/optimization/routing
- D10 University of the Witwatersrand: https://www.wits.ac.za/news/sources/scis-news-and-opinion-pieces/riding-to-survive-food-couriers-in-three-african-cities.html
- D11 Fairwork Kenya 2022: https://fairwork.oii.ox.ac.uk/wp-content/uploads/sites/17/2023/02/230202_fairwork_kenya-report-2022_RZ_small.pdf
- D12 Fairwork Kenya 2023 scores: search summary only; the report address returned 404

**Regulation and safety**

- R1 Traffic Act, Cap 403, 2012 revision copy: https://kta.co.ke/wp-content/uploads/2024/10/TRAFFIC-ACT_CAP-403.pdf
- R2 Kenyans.co.ke, instant fines: https://www.kenyans.co.ke/news/121525-ntsa-unveils-list-35-traffic-offences-respective-instant-fines
- R3 NTSA (Operation of Motorcycles) Regulations, Legal Notice 19 of 2015, amended by 121 of 2022: new.kenyalaw.org, refused
- R4 Pulse Kenya, November 2026: https://www.pulse.co.ke/story/ntsa-introduces-new-boda-boda-registration-rules-in-kenya-2026110514240331454
- R5 The Star, September 2025: https://www.the-star.co.ke/news/2025-09-12-riders-must-register-wear-uniforms-under-new-rules
- R6 Eastleigh Voice, April 2025: https://eastleighvoice.co.ke/headlines/156759/national-assembly-rejects-withdrawal-of-boda-boda-regulation-bill
- R7 Kahawa Tungu, 2026: https://kahawatungu.com/government-proposes-minimum-pay-per-ride-for-taxi-and-motorcycle-drivers/
- R8 Clay Law on classification: https://clay-law.com/ride-hailing-drivers-employees-or-contractors-kenya/
- R9 TechTrends Kenya, 26 October 2026: https://techtrendske.co.ke/2026/10/26/uber-kenya-rider-deactivations/
- R10 Courier Hailing Service Provider Licence template, July 2026: http://www.ca.go.ke/sites/default/files/2026-07/COURIER%20HAILING%20SERVICE%20PROVIDER%20LICENCE.pdf
- R11 Citizen Digital, November 2025: https://www.citizen.digital/news/south-b-boda-boda-riders-murder-linked-to-online-fraud-syndicate-n373416
- R12 The Standard on rider insurance: https://www.standardmedia.co.ke/counties/article/2001539711/how-boda-boda-insurance-fails-riders-when-accidents-happen
- R13 TechTrends Kenya, 27 August 2026: https://techtrendske.co.ke/2026/08/27/kenya-app-based-courier-rules-uber-bolt/
- R14 The Star, June 2025 (snippet): https://www.the-star.co.ke/counties/nairobi/2025-06-13-inside-police-crackdown-on-notorious-kayole-robbers-preying-on-boda-riders

**Proof of delivery**

- V1 PayPal seller protection: https://www.paypal.com/us/webapps/mpp/ua/seller-protection
- V2 PayPal help on proof of delivery: https://www.paypal.com/rs/cshelp/article/how-do-i-prove-that-ive-sent-an-item-or-digital-goods-to-the-buyer-help177
- V3 Digital Evidence and Electronic Signature Law Review: https://journals.sas.ac.uk/deeslr/article/view/5280
- V4 Bowmans, 2026: https://bowmanslaw.com/insights/kenya-high-court-quashes-steel-cartel-penalty-over-electronic-evidence-and-corporate-group-liability/
- V5 Which?: https://www.which.co.uk/policy-and-insight/article/lost-and-hound-which-reveals-the-most-bizarre-delivery-disasters-this-christmas-and-the-courier-with-the-lowest-satisfaction-aFojU5j7sZbp
- V6 Citizens Advice: https://www.citizensadvice.org.uk/policy/publications/parcel-companies-are-letting-people-down-for-the-third-year-running/
- V7 Nigerian Tribune: https://tribuneonlineng.com/why-parcel-couriers-fake-attempted-delivery-status-updates/

**Refused or unreachable, not worked around.** new.kenyalaw.org (automated-access challenge); medium.com/lubyanza, topauto.co.za, riderhub.glovoapp.com, tribuneonlineng.com, citizensadvice.org.uk and eudl.eu (403); uber.com (406) and help.uber.com (404); europe.chinadaily.com.cn article, Fairwork 2023 report and the gps.gov accuracy page (404); libraryir.parliament.go.ke (timeout); DHL Kenya (connection failed); interior.go.ke copy of the Evidence Act (no text); HERE pricing (no readable content); Overpass for Nakuru and Ruiru (at capacity).
