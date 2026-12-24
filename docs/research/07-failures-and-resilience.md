# 07. Where parcel and delivery systems fail, and what survives

Written 2026-12-24. Desk research only: public web pages, nobody interviewed, nothing run against a live system. It builds on `docs/BUSINESS_MODEL.md` and does not repeat it. Locker-specific incidents (DHL Packstation, PickPoint, Hive Box face unlock, door break-ins) are in the locker-incident notes (second pass on research 04, section 04g in the shared notes folder). They are cited here as L1 to L6 only where they support a rule.

## 0. How to read the tags

- **VERIFIED**: a page was opened and says it. Pages were read through a fetch helper that returns a model-written summary, so VERIFIED means "the page, as summarised, says this". It does not mean the event was independently confirmed.
- **REPORTED**: a search-result summary or a secondary source only, or the page could not be opened.
- **INFERRED**: my reasoning, with no page behind it. Every "would have contained it" and every lesson is INFERRED unless a source says otherwise.
- Numbers are the source's own. Where sources disagree, both are given. "n/r" means not reported.
- Source URLs are in section 9, keyed by incident ID.

## 1. Summary

1. The catalogue (section 2) has 76 rows. Some rows merge related cases (for example L1-L6 stands for six locker cases), so it covers more than 76 incidents or chronic failures, well over the 40 asked for. 36 rows carry VERIFIED in whole or part; the rest are REPORTED.
2. The outages that stopped parcels were almost never the carrier's own code. They were a cloud region, a security-vendor update, a managed-service provider or a telecom core router (AWS, CrowdStrike, Kaseya, Cloudflare, Rogers, Optus). Concentration is the top culprit (section 3).
3. In Kenya the power grid is part of the network. Safaricom's own figures say grid cuts raised weekly network downtime from 4.1 to 19.3 minutes, and only 1,432 of 19,706 base stations are solar or hybrid (B31, REPORTED/VERIFIED mix). A locker or point that "has a SIM" is not independent of the grid.
4. The commonest fraud is not hacking. It is a person or device asserting a fact the platform accepts: a fake M-Pesa SMS on a handset, a reused delivery photo, a spoofed GPS point, a rider's "delivered" tap. The design rule is the same each time: the fact must come from a system the other party does not control.
5. Delivery companies in Africa and Asia that shut down mostly died of cash, not code, and the people hurt were riders, merchants and agents owed money (Sendy, Copia, Jumia Food, Dunzo, Convoy). That supports the owner's "do not hold sellers' money at launch".
6. "Without failure" cannot be promised. A defensible promise is "no handover or deposit is lost, none is double-counted, and every unknown outcome is resolved within a stated time". Section 6 proposes objectives on that basis. All target numbers there are proposals, not findings.

## 2. Failure catalogue

Columns: ID, date, what failed, cause, blast radius and duration, what would have contained it (INFERRED), tag. Full URLs in section 9.

### 2.1 Outages: carrier, cloud, vendor, telecom, power

| ID | Date | What failed | Cause | Blast radius, duration | Would have contained it | Tag |
|---|---|---|---|---|---|---|
| A1 | 10 Jan to 23 Feb 2023 | Royal Mail international exports halted | LockBit ransomware on export and customs-label systems | About 11,500 Post Office branches could not take international parcels; about 6 weeks severe | Segment export systems; paper or offline customs and label path; rehearsed manual dispatch | VERIFIED |
| A2 | Late Jun 2017 | Maersk whole IT estate wiped | NotPetya via a tax-software update; flat network | $250-300M; 4,000 servers, 45,000 PCs rebuilt in 10 days; weeks degraded | Segmentation; offline copy of identity servers | VERIFIED |
| A3 | 27 Jun 2017 | TNT Express (FedEx) services down | NotPetya on a newly acquired network | About $300M in the quarter, about $400M for the year (REPORTED); restored Q1 2018; some customers never returned | Security baseline before integration; tested restore | REPORTED |
| A5 | 20 Feb 2022 | Expeditors operations systems shut | Cyber attack (ransomware widely reported, company did not say so) | About $40M lost business plus $20M remediation, single outlet; weeks | Segmentation; manual customs fallback | REPORTED |
| A6 | Feb and May 2020 | Toll Group two ransomware attacks | Incomplete clean-up after the first | Portals and support lines hit; data stolen in the second | Full hardening after first incident | REPORTED |
| A7 | 19 Jul 2024 | FedEx and UPS networks disrupted | Vendor content update crashed Windows hosts | US last-mile on-time fell from about 85% to 79%, back at 86% in two days; air cargo backlog lasted days (project44, REPORTED) | Staged rollout; offline scanner fallback | VERIFIED (statements), REPORTED (numbers) |
| B1 | 19 Jul 2024 | The same event at world scale | Faulty channel-file update, out-of-bounds read | About 8.5M devices; 5,078 flights cancelled; Delta 7,000+ cancellations, about $550M; bad file live 78 minutes, manual repair took days | Canary rings; remote fix that needs no hands; unpowered manual release | VERIFIED |
| A8 | 7 Dec 2021 | Amazon Flex and delivery stations | AWS us-east-1 outage | Drivers could not log in; some contractors idle for the day | Offline route cache on the device; second region | VERIFIED |
| A9 | 20 Oct 2025 | Flex and A-to-Z apps | AWS us-east-1 | Drivers and staff could not scan or get routes; some sent home | Offline scanning with queued sync | REPORTED |
| B2 | 19-20 Oct 2025 | AWS us-east-1 | DNS race left the DynamoDB endpoint empty; automation blocked its own repair | About 14.5 hours; EC2 launches, Lambda, IAM sign-in and others hit | Hot path independent of the control plane; static stability | VERIFIED |
| B3 | 18 Nov 2025 | Cloudflare core network | Doubled config file exceeded a proxy limit | About 5.5 hours; CDN, login, Workers KV | Validate internal config like user input; bypass path | VERIFIED |
| A11 | Date not confirmed | DHL Supply Chain UK tracking | Attack on telematics supplier Microlise | Retailer tracking down; DHL core systems unaffected | Vendor failover; contract recovery time | REPORTED |
| A10 | Date not confirmed | Yodel operations degraded | Cyber attack | Detail unread | n/r | REPORTED |
| B4 | 8 Jul 2022 | Rogers (Canada) | Deleted routing filter let all routes through, overloading core routers | 12M+ subscribers; 911 and Interac debit down; about 15 hours | Non-data fallback; second carrier | VERIFIED |
| B5 | 8 Nov 2023 | Optus (Australia) | BGP routing overload; edge routers disconnected as protection | 10M+ people, 400k businesses; EFTPOS down; 12-13 hours | Offline mode; second carrier; test the all-reconnect case | VERIFIED |
| B6 | 2 Jul 2021 | Coop Sweden stores | Kaseya VSA exploited by REvil, pushed via managed-service providers | About 800 stores shut nearly a week; 800-1,500 businesses downstream | Management plane must not be needed to sell; supplier risk | VERIFIED |
| B7 | From 20 Apr 2018 | TSB banking | Big-bang platform migration | About 1M customers locked out; some saw others' accounts; weeks; £48.65M fine | Cohort migration with rollback; tenant-isolation tests | VERIFIED |
| B8 | 1 Jun 2018 | Visa Europe | Partial core-switch failure; backup would not take over | 5.2M of 51.2M transactions failed (REPORTED); about 10 hours | Rehearse partial-failure failover; stand-in mode | VERIFIED (regulator action), REPORTED (numbers) |
| B9 | 25-26 Aug 2023 | Kenya national blackout | Loss of a large wind plant tripped the grid (disputed by the plant) | 20+ hours; third nationwide blackout in three months (REPORTED) | 24h+ battery; unpowered door release | VERIFIED |
| B10 | 24 Feb and 12 May 2024 | East Africa subsea cables | Red Sea and EASSy/Seacom cuts | Kenya impact small (about 1.5 days slightly down) thanks to redundancy; Tanzania, Rwanda, Malawi down a third or more; repair about 3 weeks | Host and cache near users; tolerate seconds of latency | VERIFIED |
| B11 | 2013-2024, chronic | M-Pesa outages | Slow database (one case), maintenance, others undisclosed | 9 Jan 2024 about 2 hours; 22-23 Jan 2024 PayBill and bank transfers; regulator probe and possible fine reported | "Payment pending" state; second collection path; query not callback | REPORTED |
| B12 | Date not shown | STK Push failing while PayBill worked (gateway status page) | Partial degradation | n/r | Per-path health detection | REPORTED |
| B31 | Year to Mar 2024 | Safaricom network downtime | Power cuts | Weekly outage 4.1 to 19.3 minutes; grid outages averaged 10.14 hours a month; customers could not call, text or send money | Offline mode covers "no phone signal" | VERIFIED |
| B20 | 27 Mar 2008 | Heathrow Terminal 5 opening | IT and baggage systems untested end to end | About 42,000 bags separated; 500+ flights cancelled over 10 days | Soft launch by cohort; bag reconciliation tooling | VERIFIED |
| B14 | 8 Aug 2016 | Delta | Power switchgear fire; no clean failover | 2,000-2,300 flights; $100-150M | Rehearse failover and manual operation | REPORTED |
| B15 | 27-29 May 2017 | British Airways | Data-centre power loss, uncontrolled restart | 726 flights, about 75,000 passengers; £58-80M | Staged restart runbook | REPORTED |
| B18 | 11 Jan 2023 | FAA NOTAM | Contractor deleted files while fixing primary-to-backup sync | First national ground stop since 9/11; 10,000+ flights delayed; about 12 hours | Change control on replica sync; tested restore | VERIFIED |
| B19 | 20-21 Mar 2025 | Heathrow substation fire | Transformer fault flagged years earlier, one of three supplies lost | About 1,300 flights; about 270,000 passengers | Map hidden single supplies; test loss of one | REPORTED |
| B21 | 3 Jun 2024 | Synnovis pathology (London) | Ransomware on a shared supplier | About 10% capacity first week; months to full | Paper path; priority rules | REPORTED |

### 2.2 Data and sync faults

| ID | Date | What failed | Cause | Blast radius, duration | Would have contained it | Tag |
|---|---|---|---|---|---|---|
| A12 | 1999-2024 | Post Office Horizon | Software defects; vendor could alter branch data remotely without audit trail | 900+ prosecutions; 13+ suicides linked; compensation above £1bn | Immutable audit trail; disclosure of known bugs | VERIFIED |
| B17 | 28 Aug 2023 | UK flight planning (NATS) | One malformed plan made the system shut down rather than reject it | About 700,000 passengers; 34 review recommendations | Quarantine one bad record, not the pipeline | VERIFIED (impact), REPORTED (cause) |
| A13 | Jul 2023 to 2025 | USPS Richmond sort centre | Consolidation without readiness | 2-day first class 66% on time vs 87% national | Phased cutover; readiness gates | REPORTED |
| A16 | Chronic | India address quality | Wrong or missing pin codes, vague addresses | Return rate about 23% of e-commerce orders; COD failures 40-49% in tier 2/3 (vendor blogs) | Structured address plus geocode confirm; pre-dispatch confirmation | REPORTED |
| A17 | Chronic, peak Dec 2022 | Evri "delivered but not received", mis-scans | Depot failures, pay-per-drop pressure, unvetted staff (whistleblowers) | Over 55,000 complaints in a year (Resolver) | Geofenced proof; quality-linked pay | REPORTED |
| B22 | FY2024/25, chronic since 2016/17 | KEMSA (Kenya) records vs physical stock | System records do not match physical counts; no expiry process | About KES 914M expired; 41% of orders filled vs 90% target | Dwell and expiry alerts; physical audits against the ledger | VERIFIED |
| B23 | Chronic | Vaccine cold-chain data not acted on | Temperature data collected, not reviewed | Kenya: about 20% of storage units abnormal; Tanzania: over half of staff did not review monthly data | Alerts that page a named person | REPORTED |
| L3 | Sep 2025 (research 2025) | DHL Packstation relay via the user's phone | Locker relays server traffic through the phone | Parcel could be recorded as returned | Locker-signed, sequence-numbered messages | VERIFIED (abstract) |

### 2.3 Fraud, theft, collusion

| ID | Date | What failed | Cause | Blast radius, duration | Would have contained it | Tag |
|---|---|---|---|---|---|---|
| C15 | 7 Apr 2023 | Fake M-Pesa confirmation shown at a Kenyan shop | Seller asked to act on the payer's screen | KES 18,000 of goods at risk, averted because the seller waited for her own SMS | Release only on server-side payment event | VERIFIED |
| B13 | Chronic | Fake and "sent by mistake" M-Pesa SMS | Spoofed messages | Gikomba case KES 236,000; DCI arrests 2025 | Same; never accept a handset screenshot | REPORTED |
| C16 | Article 26 Aug 2026 | Kenyan courier scams | Fake "held parcel" SMS; personal-number payments; pay-on-delivery to secluded places, some riders robbed | No totals given | Prepay first orders; hand over at a point | VERIFIED (patterns) |
| C26 | Ruling Jul 2026 | SIM swap at an M-Pesa agent | Weak ID at the counter | KES 4.4M; court split liability Safaricom 60%, bank 40% | Cooling-off limits after a SIM change | REPORTED |
| A21 | Disclosed Aug 2019 | Jumia Nigeria sales-agent fraud | Incentive on orders; weak controls | About $17.5M of order value inflated; share price fell | Pay on delivered-and-paid only | VERIFIED |
| A22 | 2016-2018 | Jumia Kenya COD cash and warehouse theft | Third-party agents not remitting; break-in | Over $800k uncollected; about KES 56M goods stolen late 2018 | Prepay by mobile money; daily cash reconciliation | REPORTED |
| A14 | Sep 2020 | Amazon Flex "phones in trees" | Dispatch trusted client GPS | Fairness; no count | Server-side anti-spoof; random allocation | VERIFIED |
| A15 | 2019-2020 | Flex bots grabbing shifts | Automated tapping | n/r | Rate and behaviour limits | REPORTED |
| A18 | Reported 18 Dec 2026 | Walmart NJ identical proof-of-delivery photos | Photo not bound to place or time | Several households, none delivered; one subcontractor driver | Live capture; geofence; duplicate-image check | VERIFIED |
| A19, C20 | 2026 | AI-generated delivery photo (DoorDash) | Photo accepted as proof | Single cases; driver banned | Photo plus geofence plus timing | REPORTED |
| A20 | Undated | Staged drop-offs (Uber Eats, South Africa) | Driver photographs a fake drop-off, repacks | n/r | Customer-held handover code | REPORTED |
| C18 | 2020-2021, pleas 2023 and 2025 | DoorDash insider phantom deliveries | Employee credentials reassigned orders to controlled accounts | Over $2.5M | Dual control on reassignment; independent proof | REPORTED |
| C19 | 2026 and earlier | Amazon Flex drivers keeping parcels | Little custody check | $58k and about $20k cases | Return-to-station scan deadline | REPORTED |
| C21 | Chronic | Rented courier accounts | Identity checked once at onboarding | UK about £70 a week rental | Liveness check at shift start; device binding | REPORTED |
| C22 | 20 May to 6 Nov, year not stated | Ahmedabad hub: 549 parcels never scanned out | No inbound-vs-dispatched reconciliation | Rs 18.87 lakh; about 6 months | Daily count reconciliation; ageing alert | VERIFIED |
| C23 | 18 Jan 2025 | Malaysia courier staff opened parcels | Unrecorded handling | RM 21,818; 7 arrests | Tamper seals; weight check | REPORTED |
| C24, A23 | 2023-2026 | India agents swap returns, fake robbery of COD cash | Agent alone at handover | Rs 3.75 lakh; Rs 28,000; others | OTP on handover; sealed returns | REPORTED |
| C25 | Apr 2026 | Kolkata fake COD delivery agents | Customer cannot verify the agent | 17 arrests | Order-bound payment code; agent identity in app | REPORTED |
| C27, B24 | 2022 | GPS spoofing by couriers and drivers | Client location trusted | Vendor says 6.5x other apps (Incognia); Uber confirms fake-GPS use | Mock-location detection; geofence plus code at handover | REPORTED |
| L1-L6 | 2016-2026 | Packstation card forgery; PickPoint remote mass opening (about 2,732 lockers, about 1,000 parcels); Hive Box photo face-unlock; 77-door and 90-door break-ins; COD phones taken from a Czech box; client-side payment state forged in Ukraine; courier took 18 parcels home | Various | See 04g | Signed door commands; no face-only release; prepay high value; server-side payment state; scan-out reconciliation | VERIFIED / REPORTED (see 04g) |

### 2.4 Operational collapse and chronic service failure

| ID | Date | What failed | Cause | Blast radius, duration | Would have contained it | Tag |
|---|---|---|---|---|---|---|
| A4 | 23-26 Dec 2013 | UPS and FedEx Christmas | Volume above forecast; flat pricing; shipper-carrier data mismatch | About 2M packages undelivered on Christmas Eve (one estimate); $20 gift cards and refunds | Peak surcharges and caps; shared forecast | REPORTED |
| A26 | Aug-Dec 2022 | Royal Mail strikes and late delivery | Industrial action; capacity | 82% first-class next day vs 93% target; 94.29% of routes completed vs 99.9% | Contingency capacity | REPORTED |
| A27 | Dec 2014; 2020-21 | Yodel backlog; record peak | Sort-centre backlog; volume +37% | 24-48 hour deferral of inbound parcels | Deferral rules; capacity | REPORTED |
| A28 | Sep 2026 | Evri network overhaul | Collection routes rebuilt | Collection backlogs; about 330 sweeper vans | Parallel run; phased migration | REPORTED |
| B16 | 21-30 Dec 2022 | Southwest | Weather overwhelmed crew-reassignment tool | About 16,900 flights; 2M+ passengers; $140M penalty | Degrade by batch; planned manual capacity | REPORTED |
| A29 | Oct 2024 to Mar 2025 | Posta Kenya | Legacy systems, paper process, unreliable schedules (analyst's view) | 161,331 domestic parcels vs 2.76M for private couriers; Posta domestic down 74.8% in a quarter; later rebound reported | Tracking, mobile payment, schedule discipline | VERIFIED |
| A30 | Chronic | China Double 11 sorting overflow | Peak volume | 13.94B parcels in 2025; official line "smooth" | Extended peak window; sorting automation | REPORTED |

### 2.5 Business failures of delivery companies

| ID | Date | Who | Cause | Who lost what | Warning signs | Tag |
|---|---|---|---|---|---|---|
| C1 | Aug 2023 | Sendy (Kenya) | Raised $26.5M vs $100M target; expansion (Nigeria, supply arm) on thin margins | 200+ staff, salaries unpaid 2-3 months | Layoffs in 2022; failed raise | VERIFIED |
| C2 | Apr 2023 (Uganda exit) to administration 24 May 2024 | Copia (Kenya) | $123M raised, no further funding; capital-heavy agent model | 1,000+ jobs, 50,000+ agents at stake; agent balances n/r | Country exit; layoffs | REPORTED |
| C3 | Nov 2024 to Jan 2025 | Kobo360 (Nigeria) | Debt-funded freight; client concentration | 30+ of 50 Nigerian roles; operations largely paused | Layoffs; about N10bn debt | REPORTED |
| C5 | 27 Jan 2020 | Gokada, Max.ng, Oride (Lagos) | Ban on motorbike taxis in 15 areas (a regulatory shock, not a shutdown) | Rider income in core areas | One city, one vehicle class | REPORTED |
| C6 | 14 Dec 2023 | Jumia Food, 7 markets | Never profitable | Drivers had no notice; app balances trapped for months | Subsidy dependence | VERIFIED |
| C7 | Jul 2023 to Jan 2025 | Dunzo (India) | Pivot to dark stores against richer rivals; heavy marketing | Hundreds unpaid; Rs 114M+ owed to vendors and ad platforms; taxes deducted but not remitted | Late salaries; creditor notices | VERIFIED |
| C8 | 18-19 Oct 2023 | Convoy (US freight) | Failed sale search; closed in a day | About 80,000 carriers; examples owed $3.5k to about $157k (via factor) | 45-day carrier payment | VERIFIED |
| C9 | 2024-2026 | Ninja Van retrenchment; Indonesia dissolved Nov 2026 | Losses; parcel volume down about 20% (FY2023) | Staff laid off Sep 2026 unpaid severance, told about 90 days | Repeated layoffs; deferred IPO | VERIFIED (Indonesia), REPORTED (losses) |
| C10 | May 2020 | Hive Box lockers (China) | Couriers pay little; regulator limits recipient fees | Lost 781M yuan in 2019; free storage cut from 24h to 12h, backlash, some estates suspended service | Fee change without consent | VERIFIED |
| C12 | Aug 2025 | Zipline Kaduna (Nigeria) | One government as payer; administration changed | Service paused; 225,000+ items delivered before | Single payer | VERIFIED (Kaduna), REPORTED (Ghana) |
| C4 | Apr 2025 | Lori Systems | Valuation fell from $120M to $5M (reported) | Still operating | Valuation collapse | REPORTED |
| C13, C14 | n/a | Amazon locker removals (local); Pick-Up Mtaani | No closure found | n/a | n/a | REPORTED |

Not closures, despite the brief: Jumia Pay stayed open, Lori, Kasha and Pick-Up Mtaani show no closure on record, and Gokada and Max.ng were hit by a ban, not shut.

Count: 76 rows, 36 of them VERIFIED in whole or part (counted mechanically by tag text).

## 3. Culprits, ranked

Ranking = number of independent incidents above, multiplied by how wide the blast radius was, then my judgement. It is not a measured frequency. Fraud rankings are skewed to what gets prosecuted or reported.

| Rank | Root cause | Evidence | Design rule that removes or contains it |
|---|---|---|---|
| 1 | **One dependency everything waits for**: one cloud region, one security-vendor push, one management plane, one carrier, one MSP | A8, A9, B1, B2, B3, A7, A11, B4, B5, B6, B21 | Door release, code check and handover must not need the cloud. Keep the hot path on cached or locally signed data (static stability). Two independent carriers or SIMs at each site. Fleet updates go in rings with a halt switch |
| 2 | **Unsafe change**: big-bang migration, untested config, untested failover | B1, B3, B7, B8, B14, B15, B18, B20, A13, A28 | Cohort rollouts with rollback. Validate generated config like user input. Rehearse the fallback on a schedule; unused fallbacks rot |
| 3 | **A claim the platform believes without checking the source**: payer's SMS, rider's tap, photo, GPS, client-side payment flag | C15, B13, C16, A14, A18, A19, A20, C25, C27, L1, L4 (Ukraine) | Every fact that moves goods or money comes from the system that owns it: payment from the provider's server event or query, handover from a code held by the recipient, location only as a hint |
| 4 | **Custody gaps with no reconciliation**: parcel received but never scanned out; cash not remitted; records drift from stock | C22, C23, A22, C18, C19, A23, B22, L6 | Every custody step is a scan. Daily inbound-versus-outbound count per hub and per courier. Ageing alerts. Dual control on reassignment |
| 5 | **Power and telecom as one failure**: grid cut takes the mobile network; M-Pesa itself goes down | B9, B31, B11, B12, B10 | Battery for 24 hours or more; unpowered mechanical or keypad release; "payment pending" as a real state; second collection path |
| 6 | **Cash and customer money mixed with operating cash** | C1, C2, C6, C7, C8, A22 | Do not hold others' money at launch (already the position). If ever needed: trust account, daily payout, wind-down refund path |
| 7 | **Peak load and backlog with no shed plan** | A4, A26, A27, B16, A30 | Decide in advance what is shed first (reports before handovers). Cap bookings per site and per day; surcharge at peak; defer rather than collapse |
| 8 | **One bad record halts everything (poison input)** | B17, B3, B16 | Quarantine the item, keep the queue moving |
| 9 | **Unknown outcome treated as failure or retried blindly** (duplicate charge, lost deposit) | Stripe and Square offline rules (section 4); A12; B7 | "Unknown" is a state. Resolve by query. Idempotency key on every write |
| 10 | **Address and contact data quality** | A16, A17 | Structured address plus geocode confirmation; confirm by SMS before dispatch; pickup points instead of doorsteps |
| 11 | **Physical and code attacks on lockers** | L1-L6 | Signed door commands, door-open-without-command alarm, no printed codes, prepay high value |

## 4. Architectures that keep working

### 4.1 What real systems do when a dependency is lost

| System | What it does offline or when degraded | Limit or failure mode | Tag | Transferable rule |
|---|---|---|---|---|
| Stripe Terminal offline | Collects card at sale, forwards later; app can read count and total of unsent payments | Merchant bears declines; no recovery after issuer declines; unsent payments lost if app storage cleared; timeout gives unknown outcome; offline cap $10,000 per payment; reader must have been online within 30 days | VERIFIED | Cap per item and cumulative; client-generated reconcile id; protect the queue from deletion |
| Square offline | 24h (some readers) or 72h window; pending payments expire after | No decline alerts; expired payments cannot be retrieved; logout or factory reset can destroy them | VERIFIED | Hard TTL on a queue; name the party that bears the loss |
| Toast offline | Encrypts card on device, authorises later; per-transaction limit needs manager approval above it | Gift cards, loyalty and house accounts unavailable offline (REPORTED) | VERIFIED | Degrade per feature: keep local-only features, switch off ones needing remote state |
| Shopify POS offline | Order shows "Payment pending", then paid or declined; daily and per-transaction limits | Contact customer later if declined | VERIFIED | Collect a contact at the moment of sale |
| Card-network stand-in | Network approves or declines for the issuer within issuer limits, lower caps (example 5,000 down to 1,000) | Cannot check balance; issuer absorbs loss | REPORTED | Your own degraded mode should be tighter than normal |
| EMV offline | Chip compares risk flags; floor limit decides online or offline | Stale keys break offline checks; floor limit zero means always online | REPORTED | The limit is the risk dial |
| TOTP (RFC 6238) | Time-based code verified without the server | Needs stated drift window; used code must be rejected; offline verifiers cannot share a used-code list live | VERIFIED | Signed tokens with issue and expiry; skew tolerance; local used-code set |
| M-Pesa Express (STK Push) | Prompt on handset; result returns by callback; Transaction Status query is the fallback | Callback can be lost; prompt timeout 60-90s (third-party); customer can pay after your timeout; official Daraja pages unreadable | REPORTED | Callback is a hint, query is the truth; no new prompt before the old one is resolved |
| M-Pesa agents | Work only through USSD on Safaricom's network (Safaricom agent terms, via search summary) | In a major outage most agent shops stayed shut and agents reported heavy losses (Standard, REPORTED). No source found for any manual or paper procedure | REPORTED, gap | Do not assume agents are a fallback when M-Pesa or the grid is down |
| USSD session | About 180s session, 60s response (Africa's Talking snippet) | Drop mid-flow leaves the user unsure | REPORTED | Short flows; commit once at the end; SMS confirmation |
| SMS delivery reports | States include Buffered, Success, Failed (Africa's Talking) | "Sent" means handed to carrier, not delivered; failover is the sender's job | REPORTED | Idempotent report handling; fail over on report, not on HTTP |
| ODK Collect | Forms stay draft or finalized on device, "nothing is lost"; finalized forms are immutable | Bulk finalise is irreversible | VERIFIED | Explicit immutable step simplifies dedupe |
| CommCare | Queue of forms; a corrupt form is quarantined on device, not blocking the rest | Clean restore after reinstall can be slow | REPORTED | Quarantine, do not block |
| DHIS2 Android Capture | Data entry, validation and rules work offline; sync when connected; admin sets how much syncs | No current conflict policy found; older guides say deleting the app can lose unsynced data | REPORTED | Show per-record sync state; block logout while unsynced |
| Replicache | Local apply, queued mutations with sequential ids; server is canonical; replay can give a different result | Conflict policy must be coded per mutation | VERIFIED | Say what the user sees when a replay differs |
| CouchDB replication | Both conflicting edits kept; a deterministic winner chosen | Loser looks lost until app merges | VERIFIED | Never rely on the default winner for money or stock |
| CRDTs | Merge automatically without a server | No invariants (stock, balance) | VERIFIED | Use for notes and counters; use an event ledger for custody |
| Transactional outbox | Write message with the business change; relay later | At-least-once, duplicates | VERIFIED | Idempotent consumers; applies to the SMS outbox |
| Stripe idempotency keys | Same key replays the first result, including errors; keys kept at least 24h | Only after execution begins | VERIFIED | Create the key when the intent is created and store it with the pending record |
| AWS timeouts, retries, jitter | Capped backoff with jitter; retries at one layer only | Retrying at 5 layers can multiply load 243 times | VERIFIED | One retry point and a retry budget |
| AWS static stability | System keeps doing what it was doing when a dependency fails | Needs pre-provisioned data | VERIFIED | Cache what the hot path needs |
| AWS "avoiding fallback" | Prefers a failover that runs all the time over a rarely used fallback | Fallbacks hide latent bugs | VERIFIED | Run the offline path routinely; keep it small |
| Cell-based architecture | Independent cells, thin router | Cell count trades cost | VERIFIED | Partition by site or region; ring rollouts |
| Google SRE | Shed load; degrade; per-server retry budget; error budgets; percentiles | n/a | VERIFIED | Write down what is shed first |
| Airlines on 19 Jul 2024 | Handwritten boarding passes and bag tags; manual check-in | Reduced throughput; reconcile afterwards | REPORTED | A rehearsed paper procedure keeps flow moving |
| Chaos and game days | Amazon, Netflix, Google DiRT | No outcome data found | REPORTED | Inject faults on the offline path itself |

### 4.2 Patterns, and the Kenyan conditions they must fit

1. **Store and forward with an event log.** Each device appends signed, numbered events (deposit, pickup, door open, payment seen) and uploads when it can. The server applies them idempotently. This is the shape the outbox, ODK and Replicache all share.
2. **Money stays online, goods can go offline.** Offline acceptance of money is a risk decision (Stripe, Square, Toast all push the loss to the merchant). Offline release of a prepaid parcel is not. This matches the pickup position already in the business model: pickup offline, payment and revocation online.
3. **Unknown is a state.** Payment unknown, deposit unknown, door state unknown. Each has an owner, a query that resolves it, and a deadline.
4. **Channels in order of reach.** USSD and SMS work on feature phones and voice-grade coverage. App or web needs a smartphone and data. GSMA figures (REPORTED, PDF unreadable): about 99% 3G and 98% 4G population coverage but 33.5% mobile-internet use. Handset and data cost, not signal, is the constraint. No source found for feature-phone share, Android Go share or USSD reach.
5. **Paper.** Printed manifest with a code per parcel, a pickup slip with a code, and a carbon-copy handover list let a point work with no screen. Evidence is the airline manual check-in during the July 2024 outage (REPORTED, see sources) and the inference from GS1-style pre-printed codes (no source opened). Paper must carry a reconcile step or it becomes the Ahmedabad problem (C22).
6. **Multi-provider SMS and payment failover.** INFERRED, no primary source: fail over on a missing or failed delivery report, send the same code via both, deduplicate by message id, register sender IDs with each provider and carrier. For collection, offer STK Push plus a manual PayBill or Till path and detect partial degradation per path (B12).
7. **Edge device that works alone.** A locker controller or point tablet holds: the signed credential verifier, the current manifest, its own event log, a clock with a stated drift limit, and a battery. Static stability says it should keep doing what it was already doing.

## 5. What "without failure" can honestly mean

Not "never down". Cloud regions, carriers and M-Pesa all went down in the catalogue, and Kenya's grid fell nationally in 2023. An honest promise has three parts:

1. **No loss and no duplication.** A parcel deposited or handed over leaves one durable record, even if it reaches the server hours later.
2. **Bounded unknowns.** Every unknown outcome is resolved within a stated time or escalated to a person.
3. **A declared degraded mode for each dependency**, with its own objective, so staff and customers know what still works.

Arithmetic grounding: Safaricom's own figure of 19.3 minutes of weekly network outage (year to March 2024) is about 99.8% average availability before any site-level cause (B31). A function that needs the mobile network at that moment therefore cannot honestly promise more than about 99.8% from the carrier alone at an average site, and less at a site on grid-only power. Functions that must be better than that cannot depend on the network at the moment of use.

## 6. Proposed service objectives

All targets are proposals to be tested in a pilot. None comes from a source; the evidence column says why the target is plausible. "Online" means server reachable.

| Function | Objective (proposed) | Measured as | Degraded mode by lost dependency | Evidence |
|---|---|---|---|---|
| Accept parcel (deposit or staffed drop-off) | 99.9% of arrivals recorded durably on the device before the sender leaves; 99% reach the server within 15 minutes of connectivity returning | Device event stamped vs server receipt | No network: record locally, print or show a receipt code, notify by SMS later. No power: staffed point uses paper manifest. Cloud down: device keeps accepting, queue capped by size and age. SMS provider down: second provider, then in-app | B1, B2, A8, A9, B31 |
| Hand over (pickup) | 99% of valid codes open the door or release the parcel on the first attempt, with or without network; 100% of releases leave an event | First-attempt success; releases without event | No network: local check of a signed code. Cloud down: same. Power down: battery 24h, then mechanical or staff-assisted release with identity check. Customer phone dead or feature phone: code by SMS and printed slip. Revoked code while offline: accepted window noted and accepted as known risk | B9, B31, L1, C25 |
| Prove delivery | Every handover has a proof bound to a code held by the recipient plus a place and time; none rests on a rider tap or photo alone | Share of deliveries with code-bound proof | No network: proof stored locally and synced. Recipient has no phone: staffed point records ID check and signature. GPS unavailable: code alone | A14, A18, A19, A20, C27 |
| Collect payment | Prepaid at launch. For the operator fee: 99.5% of STK prompts resolved (paid, cancelled or timed out) within 5 minutes; every unknown resolved by query within 24 hours; zero releases on an unverified payment | Prompts with final state; releases without provider-confirmed event | M-Pesa down: "payment pending", no release of paid-on-pickup items; offer PayBill or Till; staffed point can wait. Callback lost: query. Provider up but slow: do not re-prompt before resolution | B11, B12, C15, B13 |
| Track | 95% of status changes visible to the customer within 2 minutes of the event reaching the server; last-known status always shown with its age | Event-to-visible latency; staleness shown | No network: status shows "as of" time. SMS provider down: switch provider; show on web | A17, B17 |
| Whole-platform | Recovery from loss of cloud region within 4 hours with no loss of events; documented fallback exercised every quarter | Drill result | Second region or cold standby; devices carry on alone meanwhile | B2, AWS fallback guidance |

Error budgets (Google SRE): count "unknown outcome" and "released without event" as failures, not only HTTP errors. Stop shipping to devices when a budget is spent.

## 7. Twenty resilience requirements, ranked

Rank = strength of evidence times the damage if absent, weighted toward the owner's stated needs (offline pickup, mobile-money payment, no sellers' funds). Each requirement is a design obligation, not a claim that it is already designed.

| # | Requirement | Evidence |
|---|---|---|
| 1 | Pickup works with no network and no cloud: a signed, expiring code verified on the device | B2, B9, B31, A8, L1, L2 |
| 2 | A door or point can always be released by a person when power or software fails: mechanical key under dual control, or staff override with identity check and event | B1, B9, B31, L5 |
| 3 | Never release goods or accept payment on a claim from the other party: payment only from a provider event or query | C15, B13, C16, L4 |
| 4 | Every write carries a client-generated idempotency key stored with the pending record; retries reuse it | Stripe, Daraja guidance, B7 |
| 5 | "Unknown outcome" is a first-class state with an owner, a query and a deadline | Stripe unknown outcome, M-Pesa callback loss, B11 |
| 6 | Append-only, signed, device-numbered event log is the unit of sync; the server applies it idempotently | Outbox, ODK, Replicache, A12 |
| 7 | Battery for at least 24 hours on every device that holds goods or opens doors | B9, B31, B10 |
| 8 | Every custody step is a scan; daily inbound-versus-outbound reconciliation per site and per courier with ageing alerts | C22, C23, L6, B22 |
| 9 | Proof of delivery is bound to a recipient-held code plus place and time; photos and GPS are supporting evidence only | A14, A18, A19, A20, C27 |
| 10 | Device fleet updates go in rings, with a halt switch and a remote fix that does not need hands | B1, B3, B6 |
| 11 | Door and release commands are signed, verified on the device, rate-capped, and alarm on mass opening | L2, L5 (PickPoint) |
| 12 | Two independent SMS providers, failover on delivery report, same code valid across both | B13 notes on SMS reports; INFERRED |
| 13 | Two payment collection paths (STK Push and PayBill or Till), with health tracked per path | B11, B12 |
| 14 | Prepaid goods only at unattended points; staff-attended points for pay-on-delivery; never hold seller or rider funds in operating cash | C1, C2, C6, C7, C8, A22, L4 |
| 15 | Offline queues are protected: block logout, reinstall or clear while unsynced; hard age and size caps; alert on stale queues | Stripe, Square, DHIS2 |
| 16 | Quarantine poison records so one bad message never halts a queue | B17, B3, CommCare |
| 17 | Partition by site or region (cells); a failure or bad release hits a fraction | B1, B3, AWS cells |
| 18 | Priority order for shedding load is written down: reports and tracking before handover and payment | A4, B16, Google SRE |
| 19 | Fallbacks are exercised on a schedule (offline day, SMS provider kill, M-Pesa pending drill) | B8, B14, B15, B18, AWS "avoiding fallback" |
| 20 | No cross-customer exposure under failure: tenant isolation tests in every migration and failover | B7, C10-style fee and data surprises, 04g F10 |

## 8. Things that sound resilient and add risk

| Idea | Why it adds risk | Evidence |
|---|---|---|
| "Multi-cloud" as a checkbox | Doubles the surface and the config that can break; the hot path is what matters. Control-plane dependency stays | B3 (config), AWS static stability |
| A rarely used fallback path | Latent bugs; fallback can overload the primary | AWS "avoiding fallback"; B8, B14 |
| Retries at every layer | Multiplies load (243x in the AWS example) and duplicates writes | AWS; SRE |
| Large offline code windows | A wider clock window or long validity means more time for a leaked or revoked code to work | RFC 6238 |
| Offline payment acceptance | Merchant takes decline and tamper risk, and unsent payments can be lost | Stripe, Square |
| Last-writer-wins sync for custody or stock | Silent loss; the loser looks lost | CouchDB |
| CRDTs for parcel counts or balances | No invariants | crdt.tech |
| Remote "unlock all" for recovery | PickPoint-type mass opening becomes a feature | L5 |
| Photo or GPS as proof | Reused, AI-generated and spoofed | A14, A18, A19, C27 |
| Printing the code on a missed-delivery slip | Slips stolen from mailboxes and used | L (Fukuoka case in 04g) |
| Auto-shutdown protections | The protection can be the outage | B5 |
| Big-bang cutover to the "resilient" platform | Migration is itself the biggest outage risk | B7, B20, A13, A28 |
| A single vendor for fleet management | One compromised or faulty push reaches every device | B1, B6 |
| Agent or "staffed point" as the offline answer for payment | In a major outage most M-Pesa agent shops stayed closed | B11 notes |
| Chaos testing treated as proven value | No outcome data found | Section 4.1 |

## 9. Access note: what could not be read

Pages that refused access or were not opened were skipped, not worked around.

- 403 or blocked: transportation.gov (Southwest), faa.gov NOTAM statement, techcabal.com (M-Pesa downtime 2023, Copia, Kobo360), safaricom.co.ke fraud page, BusinessWire (Expeditors), SecurityWeek (Yodel), Axios Richmond, Africa's Talking help and developer pages, The Star (a tool block), the Register (redirect to a paywall host; not followed).
- 404: developer.safaricom.co.ke (M-Pesa Express), uber.com reliability page, docs.dhis2.org synchronisation page, docs.getodk.org offline page, ca.go.ke statistics PDF, several guessed Wikipedia pages.
- Timeout or error: NPR 2013, NESO Heathrow review, allafrica, justice.gov DoorDash release, citizen.digital (502).
- PDFs that did not parse: GSMA Kenya smartphone adoption, Visa Smarter STIP.
- Pages not opened, known only from search summaries: most REPORTED rows above.
- Daraja official documentation was never read, so all M-Pesa API behaviour is from third-party guides.

## 10. Source list

Keyed by ID. Tags are in section 2.

**Logistics outages (A):**
A1 https://techcrunch.com/2023/02/23/royal-mail-restores-global-shipping-weeks-after-lockbit-ransomware-attack/
A2 https://www.supplychaindive.com/news/maersk-reconstructed-entire-it-infrastructure-in-10-days-following-nyetya/515776/
A3 https://www.sec.gov/Archives/edgar/data/0001048911/000156459018016877/fdx-10k_20180531.htm ; https://www.theregister.com/2017/09/20/fedex_notpetya_damages/
A4 https://www.npr.org/sections/thetwo-way/2013/12/26/257271366/apologies-promises-from-ups-and-fedex-about-delivery-delays
A5 https://investor.expeditors.com/press-releases/2022/02-21-2022-032617120 ; https://thestack.technology/expeditors-ransomware-costs-freight-forwarding/
A6 https://www.itnews.com.au/news/toll-group-suffers-second-ransomware-attack-this-year-547757
A7 https://www.cbsnews.com/news/microsoft-crowdstrike-outage-fedex-ups-delivery-delays
A8 https://fortune.com/2021/12/07/amazon-packages-aws-outage-delivery-delays/
A9 https://www.engadget.com/big-tech/amazons-aws-outage-has-knocked-services-like-alexa-snapchat-fortnite-venmo-and-more-offline-142935812.html
A10 https://www.securityweek.com/delivery-firm-yodel-scrambling-restore-operations-following-cyberattack/
A11 https://www.teiss.co.uk/news/dhl-operations-impacted-by-a-major-cyber-attack-on-tech-software-provider-microlise-14915
A12 https://en.wikipedia.org/wiki/British_Post_Office_scandal
A13 https://www.uspsoig.gov/sites/default/files/reports/2024-04/23-161-r24.pdf
A14 https://www.engadget.com/amazon-stops-smartphone-in-trees-delivery-route-scheme-184108170.html
A15 https://www.cnbc.com/2020/02/09/amazon-flex-drivers-use-bots-to-get-more-work.html
A16 https://www.shiprocket.in/blog/why-1-in-3-pincodes-fail-deliveries/
A17 https://news.resolver.co.uk/resolver-stories-evri-courier-chaos/
A18 https://abc7news.com/story/new-jersey-walmart-delivery-driver-removed-customers-south-report-missing-packages-identical-photos/20175225/
A19 https://www.dailydot.com/news/doordash-ai-generated-image-driver/
A20 https://citizen.co.za/news/uber-eats-scam-stolen-deliveries-drivers/amp
A21 https://itweb.africa/content/mYZRXv9a8D5vOgA8
A22 https://nation.africa/kenya/business/jumia-gets-a-taste-of-online-fraud-147934 ; https://qz.com/africa/951834/jumia-murder-nigerian-e-commerce-businesses-rethinking-payment-on-delivery-for-customers
A23 https://www.tribuneindia.com/news/jalandhar/agent-held-for-staging-fake-robbery
A26 https://www.ofcom.org.uk/__data/assets/pdf_file/0033/248586/annual-monitoring-update-postal-market-2021-22.pdf
A27 https://www.parcelandpostaltechnologyinternational.com/news/delivery/yodel-delivers-record-peak-period-as-demand-for-food-and-wine-soars.html
A28 https://www.retailgazette.co.uk/blog/2026/09/evri-parcel-disruption-hits-retailers-nationwide-amid-network-shake-up/
A29 https://tech-ish.com/2025/06/30/private-courier-firms-handle-over-17x-more-domestic-parcels-than-posta-ca-reveals/
A30 https://news.cgtn.com/news/2020-11-11/Double-11-deliveries-Intense-price-wars-and-the-impact-on-couriers-VkAN3UWAO4/index.html

**Adjacent sectors (B):**
B1 https://en.wikipedia.org/wiki/2024_CrowdStrike-related_IT_outages
B2 https://aws.amazon.com/message/101925/
B3 https://blog.cloudflare.com/18-november-2025-outage/
B4 https://en.wikipedia.org/wiki/2022_Rogers_Communications_outage
B5 https://en.wikipedia.org/wiki/2023_Optus_outage
B6 https://en.wikipedia.org/wiki/Kaseya_VSA_ransomware_attack
B7 https://en.wikipedia.org/wiki/TSB_Bank_plc
B8 https://www.bankofengland.co.uk/news/2019/march/boe-announces-supervisory-action-over-visa-europes-june-2018-partial-outage-incident
B9 https://www.powermag.com/dispute-brews-about-wind-farms-role-in-kenyas-nationwide-blackout/ ; https://www.standardmedia.co.ke/national/article/2001487074/kenya-suffers-third-nationwide-power-blackout-in-3-months
B10 https://blog.cloudflare.com/east-african-internet-connectivity-again-impacted-by-submarine-cable-cuts
B11 https://techcabal.com/2023/07/27/m-pesa-downtime-in-kenya/ ; https://citizen.digital/article/m-pesa-services-down-delays-reported-countrywide-n334447 ; https://www.standardmedia.co.ke/business/amp/business/article/2001488653/stiff-fines-probe-now-hit-safaricom-following-mpesa-system-failure ; https://techpoint.africa/2024/01/23/mpesa-another-outage-january/ ; https://www.standardmedia.co.ke/sports/amp/business/article/2001488658/how-customers-were-left-stranded-in-mpesa-glitch
B12 https://status.paystack.com/cmj2pvk4t02fmozamo6y0fctk
B13 https://eastleighvoice.co.ke/sim%20swap/219937/father-son-arrested-over-sh236-000-gikomba-m-pesa-fraud-syndicate ; https://safaricom.co.ke/PartnerNewsletter/highlights/emerging-m-pesa-fraud-tactics
B14 https://fortune.com/2016/09/02/heres-how-much-delta-lost-on-its-massive-flight-outage/
B15 https://fortune.com/2017/05/31/british-airways-it-collapse-servers-power-surge/
B16 https://www.npr.org/2023/12/18/1219906471/southwest-airlines-2022-meltdown-fined-faa
B17 https://www.caa.co.uk/newsroom/news/aviation-regulator-publishes-independent-review-into-august-2023-nats-flight-planning-system-failure/
B18 https://en.wikipedia.org/wiki/2023_FAA_system_outage
B19 https://www.neso.energy/news/final-report-review-north-hyde-substation-outage
B20 https://en.wikipedia.org/wiki/Heathrow_Terminal_5
B21 https://www.england.nhs.uk/synnovis-cyber-incident/
B22 https://www.businessdailyafrica.com/bd/corporate/health/essential-drugs-worth-sh1bn-expire-at-kemsa-stores-11026502
B23 https://pmc.ncbi.nlm.nih.gov/articles/PMC6927831 ; https://pmc.ncbi.nlm.nih.gov/articles/PMC9713142
B24 https://www.wcpo.com/longform/phantom-uber-drivers-not-where-they-appear-to-be
B31 https://www.businessdailyafrica.com/bd/corporate/companies/safaricom-network-outages-up-on-power-blackouts-4801560

**Business failures and fraud (C):**
C1 https://techcrunch.com/2023/08/08/kenyan-logistics-startup-sendy-shuts-down-embarks-on-asset-sale/
C2 https://techcabal.com/2024/05/24/copia-enters-into-administration-after-failing-to-secure-funding/ ; https://citizen.digital/article/troubled-e-commerce-start-up-copia-suspends-operations-in-six-kenyan-towns-n343433
C3 https://techcabal.com/2025/01/20/kobo360-layoff/
C5 https://techcabal.com/2020/01/27/oride-maxng-gokada-banned-in-lagos/
C6 https://group.jumia.com/news/jumia-discontinues-food-delivery-across-seven-markets-shifts-focus-to-expanding-physical-goods-business ; https://techpoint.africa/news/jumia-foods-exit-former-drivers-africa/
C7 https://restofworld.org/2025/dunzo-shutdown-india-quick-commerce/
C8 https://www.freightwaves.com/news/some-convoy-carriers-say-collapsed-startup-owes-them-thousands-of-dollars
C9 https://www.dealstreetasia.com/?p=502845
C10 https://www.caixinglobal.com/2020-05-13/money-losing-hive-box-faces-consumer-backlash-for-cutting-back-on-free-package-storage-101553648.html
C12 https://dronexl.co/2025/08/26/ziplines-drone-vaccine-deliveries-in-kaduna-face-political-pause-exposing-fragility-in-health-supply-chains
C15 https://www.kenyans.co.ke/news/87882-businesswoman-exposes-mobile-money-trick-classy-kenyans-use-new-scam
C16 https://africa.com/business/when-the-parcel-is-real-but-the-sms-is-not-the-evolution-of-the-courier-scam-in-kenya
C18 https://www.aljazeera.com/economy/2025/5/14/delivery-driver-pleads-guilty-to-stealing-2-5m-from-doordash
C19 https://www.ktnv.com/news/amazon-flex-driver-fired-over-missing-packages
C20 https://www.entrepreneur.com/business-news/doordash-driver-fired-for-using-ai-to-fake-delivery/501624
C21 https://money.com/delivery-apps-unauthorized-account-sharing
C22 https://english.gujaratsamachar.com/news/gujarat/delivery-hub-employee-suspected-in-theft-of-549-parcels-worth-18-87-lakh-in-ahmedabad-fir-lodged-22312331829.html
C23 https://www.freemalaysiatoday.com/category/nation/2025/01/18/7-courier-company-staff-arrested-for-alleged-theft-of-delivery-items
C24 https://www.tribuneindia.com/news/delhi/delivery-boy-held-for-defrauding-e-commerce-firms-with-fake-returns
C25 https://www.lokmattimes.com/national/kolkata-police-arrests-17-people-for-cyber-fraud-exploiting-cash-on-delivery-mode/
C26 https://nation.africa/kenya/business/dtb-safaricom-liable-for-sh4-4m-sim-swap-fraud-loss-court-rules-5526734
C27 https://www.incognia.com/blog/food-delivery-app-fraud-location-spoofing

**Lockers (L), details in 04g:** L1 https://www.heise.de/ct/artikel/Hintergruende-des-Packstation-Hacks-3248029.html ; L2 PickPoint https://www.rbc.ru/rbcfreenews/600693689a794707a2f10d42 ; L3 https://troopers.de/troopers25/talks/s99jks/ ; L4 Hive Box face https://www.thepaper.cn/newsDetail_forward_4730847 and Ukraine payment bypass https://dev.ua/en/news/16-richnyi-khaker-iz-kryvoho-rohu-vyhadav-iak-otrymuvaty-posylky-v-poshtomati-bez-oplaty-1775746547 ; L5 break-ins https://www.policja.pl/pol/aktualnosci/268237,Slubiccy-policjanci-zatrzymali-podejrzanego-o-wlamanie-do-77-skrytek-w-paczkomac.html ; L6 courier taking parcels https://tvn24.pl/tvnwarszawa/najnowsze/piaseczno-lesznowola-zginely-paczki-zatrzymano-kuriera-st7753476

**Architecture sources:**
Stripe Terminal offline https://docs.stripe.com/terminal/features/operate-offline/collect-card-payments ; Square https://squareup.com/help/us/en/article/8106-offline-payments-time-limits ; Toast https://doc.toasttab.com/doc/platformguide/adminOfflineCCPayments.html ; Shopify https://help.shopify.com/en/manual/sell-in-person/shopify-pos/selling-offline/offline-payments ; STIP https://developer.paymentology.com/docs/stip-rules ; EMV https://usa.visa.com/dam/VCOM/download/merchants/visa-minimum-us-online-only-terminal-configuration.pdf ; RFC 6238 https://datatracker.ietf.org/doc/html/rfc6238 ; STK Push guides https://dev.to/msnmongare/m-pesa-express-stk-push-api-guide-40a2 and https://www.mctaba.com/kb/stk-push-explained ; Daraja mirror https://glama.ai/mcp/servers/@JacksCodeVault/mpesa-daraja-mcp/blob/e875f3b350a0119c928c623c4e0cdd8999a5d329/daraja_docs_v3/docs/TransactionStatus.md ; Africa's Talking https://help.africastalking.com/en/articles/1284071-what-is-the-duration-of-a-ussd-session-for-kenyan-telcos and https://help.africastalking.com:443/en/articles/742491-why-did-my-messages-fail ; DHIS2 https://docs.dhis2.org/en/implement/android-implementation/android-capture-overview.html ; CommCare https://forum.dimagi.com/t/soumitra-dutta-how-do-i-recover-unsynced-forms/12429 ; ODK https://docs.getodk.org/collect-forms/ ; AWS retries https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter ; static stability https://builder.aws.com/content/3K9SiqiJ369TGkkGzqPM95BuYWI/static-stability-using-availability-zones ; avoiding fallback https://builder.aws.com/content/3EuS9Sakq7L3VLQIF3qzfMfke1Y/avoiding-fallback-in-distributed-systems ; cells https://docs.aws.amazon.com/wellarchitected/latest/reducing-scope-of-impact-with-cell-based-architecture/what-is-a-cell-based-architecture.html ; SRE cascading failures https://sre.google/sre-book/addressing-cascading-failures/ ; SRE SLOs https://sre.google/sre-book/service-level-objectives/ ; Stripe idempotency https://docs.stripe.com/api/idempotent_requests ; outbox https://microservices.io/patterns/data/transactional-outbox.html ; Replicache https://doc.replicache.dev/concepts/how-it-works ; CouchDB https://docs.couchdb.org/en/stable/replication/conflicts.html ; CRDTs https://crdt.tech/ ; GSMA Kenya https://www.gsma.com/about-us/regions/sub-saharan-africa/wp-content/uploads/2024/10/SmartphoneAdoption_Kenya_v2.pdf ; airline manual fallback https://www.malaymail.com/news/malaysia/2024/07/20/airasia-says-online-check-ins-back-up-after-crowdstrike-it-outage-chaos/144442 ; chaos https://spectrum.ieee.org/chaos-engineering-saved-your-netflix ; agent shops during outage https://www.standardmedia.co.ke/article/2000069458/n-a ; Safaricom agent terms (search summary) https://www.safaricom.co.ke/images/Downloads/TERMS-AND-CONDITIONS-FOR-THE-OPENING-AND-USE-OF-THE-FLOAT-SASA-SERVICE.pdf

## 11. Solid, weak, not found

**Solid:** the cloud, vendor and telecom outage cases (primary postmortems for AWS, Cloudflare, CrowdStrike); the offline-payment rules from Stripe, Square, Toast and Shopify; the idempotency, retry and static-stability guidance; Kenyan power and Safaricom downtime figures; the failure story of Sendy, Jumia Food, Dunzo and Convoy; the fake-confirmation pattern in Kenya.

**Weak:** all "would have contained it" text is my inference. Fraud cases are skewed to what is prosecuted and reported, with few Kenyan court or police sources. Many logistics rows are search-summary level. The M-Pesa outage rows rest on news summaries because the technical pages refused access. Daraja behaviour is third-party only. VERIFIED means a summary of the opened page, not a verbatim read. The SLO targets have no empirical base.

**Not found:** what M-Pesa agents do during an outage (no manual procedure documented); DHIS2 current conflict policy; CommCare official offline page; Kenyan feature-phone and Android Go shares; Communications Authority figures; a Daraja idempotency key; Lightspeed offline; SITA baggage failures; any Kenyan locker or courier postmortem; a fake-delivery-attempt-keeping-COD-cash case in India; fake M-Pesa SMS aimed at riders specifically; outcome data for chaos engineering. Hive Box and PickPoint technical root causes were not published.
