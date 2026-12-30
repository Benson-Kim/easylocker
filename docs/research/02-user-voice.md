# 02. User voice: what people say about parcel lockers

Desk research done 2026-12-24 for EasyLocker. Public pages only: no logins, accounts, posts or messages. No usernames or personal details are recorded; everything is paraphrased.

## Read this first

- 115 findings: 103 verified, 9 reported, 3 inferred. 64 sources.
- **This is not social-media sentiment.** Reddit refused the search tool, X and Facebook returned no posts, and Instagram showed no comments. The voice here comes from review sites, one Mumsnet thread, blogs, trade and news coverage.
- Review sites over-represent bad experiences. Nothing here measures how often a failure happens. "Frequency" means how many sources in this set mention it.
- Biggest signals: full lockers and redirection, empty or wrong compartments, codes and doors that fail with no working route to a human, and cash on delivery that cannot be paid at the locker.
- Weakest personas: operator support staff, merchant operations, couriers' own words, people without a phone or card, and Kenya.

## Legend

- **Label** (strongest source for the finding): *verified* = the page was opened and read in this session (by a fetch helper that reported its contents; verified means the page says it, not that it is true); *reported* = seen only in a search-result summary; *inferred* = my deduction from cited evidence. Each source link shows its own date and label. "n.d." = no date visible.
- **Freq**: H = 3+ sources, M = 2, L = 1. **Sev**: S1 = parcel or money lost, shut out, or safety; S2 = wasted trip, delay or repeated work; S3 = friction, or praise and workarounds.
- **Region**: ISO-style codes; PT/ES Portugal and Spain, EU Europe.
- Sources marked as old (2019 to 2022) are kept only where they describe a failure that still shapes design.

## Per-persona summary

### Recipient (42 findings)
- **Pains:** A full or faulty locker moves or returns the parcel without consent; empty or wrong compartments; codes that do not arrive or do not work; support that is bots and hand-offs.
- **Workarounds:** Call from the locker for a remote open, open from the app, photograph the compartment, chargeback.
- **Praise:** Convenience, safety against doorstep theft, tracking messages, remote help.
- **Asks:** A choice of locker that sticks, a report button before the door closes, control of notifications.

### Sender (individual and small online seller) (19 findings)
- **Pains:** No proof of drop-off, late status updates, lockers that refuse parcels, unbookable or full lockers, refunds and claims refused.
- **Workarounds:** Photograph the confirmation screen, track in the carrier app, move to a shop or rival.
- **Praise:** A support agent who finds a misplaced parcel.
- **Asks:** A drop-off receipt and a specific locker again (a bigger compartment on the spot exists at easybox).

### Courier / driver (11 findings)
- **Pains:** Full lockers and backlogs, high volume on flat pay, fines for faults outside their control, short-notice route changes, no legal parking.
- **Workarounds:** Overflow to shops or building staff; diversion to pickup points.
- **Praise:** Little locker-specific praise found (one flat-rate praise was for home delivery).
- **Asks:** Notice and pay when work is added (from reporting; drivers' own channels were not read).

### Merchant operations (8 findings)
- **Pains:** COD that cannot be paid at the locker, uncollected orders, stale or wrong locker lists, plugin faults.
- **Workarounds:** Hide COD per point, refresh point data, add fees.
- **Praise:** No direct merchant praise found.
- **Asks:** Reliable per-locker capability data (inferred). This persona is thin.

### Property or site manager (12 findings)
- **Pains:** Overflow lands on staff, capacity too small, couriers skip lockers, outages, fees after move-out, planning and neighbour objections.
- **Workarounds:** Hold limits, reminders, log checks.
- **Praise:** Fewer parcels handled by staff and automatic notifications (trade and vendor sources).
- **Asks:** Doors and messages that work, a suitable size mix. US and UK heavy.

### Operator support staff (6 findings)
- **Pains:** No single trustworthy view of what happened; carrier confirmation does not prove receipt. Almost all of this is seen from the customer side.
- **Workarounds:** Remote open for a caller.
- **Praise:** Customers praise agents who stay on the line.
- **Asks:** A case view with door events, scans, photo and payment (inferred).

### People with disabilities and older users (10 findings)
- **Pains:** Height, unreadable screens, access obstacles, cold, app-only accessibility options, ignored delivery instructions.
- **Workarounds:** Remote opening from the app.
- **Praise:** Audited networks with lowered keypads, tactile marks, screen readers.
- **Asks:** Audio cues, co-design with disabled users.

### People without smartphones or bank cards (7 findings)
- **Pains:** App-only hardware and codes, foreign numbers refused, single language, card-only payment.
- **Workarounds:** Choose a staffed point or a locker with a terminal.
- **Praise:** None found.
- **Asks:** No explicit public requests found. The evidence for people with no phone or card is weak.

## Top 25 unmet needs

Ranked by distinct sources × severity weight (S1=3, S2=2, S3=1). The count is breadth within this set, not prevalence. Need wording and severity are my synthesis.

| # | Need | Persona | Evidence (sources; findings) | Sev | Current workaround |
|---|---|---|---|---|---|
| 1 | Prove what happened at the door: sensor, scan, courier photo and timestamps, and do not treat "door opened" as proof of receipt | Recipient, support | 6; R06, R07, O02, O06 | S1 | Film the compartment, chargeback |
| 2 | Code delivery over more than one channel, visible in a web page, with resend | Recipient, no-smartphone | 6; R12, R11, N01, N04, N02 | S1 | Check spam, contact seller, parcel goes back |
| 3 | Payment at pickup that always has a route: show per-locker methods before choice, fallback link, no dead end | Merchant, recipient, no-card | 5; M01, M02, N05, M08 | S1 | Pick a terminal locker, pay online |
| 4 | Never move or return a parcel silently: ask first, offer nearby options with distance and hours, keep the deadline fair | Recipient | 7; R01, R02, R03, R04, R05 | S2 | Call support, redirect before dispatch, collect anyway |
| 5 | Door and code failures recoverable on the spot: retry, remote open, assisted open with identity check | Recipient, support | 7; R13, R14, R15, R17, R33, O05 | S2 | Hotline, push the door, regenerate QR |
| 6 | Reach a human within one step, with a written case number and status | Recipient, sender | 7; R20, R21, O04, R22 | S2 | Repeat calls, persist past bot |
| 7 | In-the-moment "wrong / empty / damaged compartment" report that holds the compartment and opens a case | Recipient | 4; R09, R08, R19, R42, R10 | S1 | Phone hotline while standing there |
| 8 | Drop-off receipt at the moment the door closes, with the parcel registered before the screen says done | Sender | 4; S02, S01, S18, S13, S08 | S1 | Photograph the screen |
| 9 | Works when offline or the cloud is down: local code check, queued events | Recipient | 4; R25, S04, P05 | S1 | Wait |
| 10 | Physical access: low compartments on request without an app, readable and audible interface, level approach | Disabled, older | 4; D01, D02, D03, D04, D10 | S1 | Ask someone, remote open, skip lockers |
| 11 | Protect against theft and tampering: tamper sensors, camera, incident and claim process | Recipient, sender | 4; R28, R29 | S1 | Police, chargeback |
| 12 | Anti-phishing by design: no payment links in code messages, a stated sender, verify-in-app | Recipient | 4; R30, R31 | S1 | Ignore texts |
| 13 | Accurate, timely status, including drop-off and refusals (never invent "refused") | Recipient, sender | 4; R23, R24, S01 | S1 | Track in another app |
| 14 | Capacity-aware booking: reserve a compartment before the courier leaves, never dispatch to a full locker | Courier, recipient | 5; C01, P02, P03, P01 | S2 | Divert to shop or office |
| 15 | Return and refund clock that starts at drop-off, not at courier collection | Sender, recipient | 5; S10, S11, S07 | S2 | Chase support |
| 16 | Legal, safe siting: permissions, parking, lighting, neighbour notice | Site manager, courier | 5; P08, P09, C05 | S2 | Removal after complaint |
| 17 | Fair, visible, extendable pickup window that matches what the app shows | Recipient | 4; R26, R27 | S2 | Pay to extend, ask support |
| 18 | Hardware and UX for frost and sun; remote open that does not need the screen | Recipient, older | 3; R18, D05, R34 | S2 | Open from app |
| 19 | Right size at the door: offer a larger compartment, allow for packaging | Sender | 3; S19, S12 | S2 | Go elsewhere |
| 20 | Building-owner controls: fair fees, stop billing on move-out, overflow process, courier use | Site manager | 3; P04, P06, P07, P12 | S2 | Staff handle by hand |
| 21 | Honest refunds when a booking fails or is cancelled | Sender | 3; S06, S07 | S2 | Repeat emails |
| 22 | Choose and keep a specific locker | Recipient, sender | 2; R41, S05 | S2 | Drive around, switch provider |
| 23 | Courier rules that do not punish faults: fault code instead of fine, notice for route changes | Courier | 2; C04, C06, C02, C03, C10 | S2 | Quit, strike, divert |
| 24 | Accurate locker map and checkout data | Merchant | 2; M04, M05 | S2 | Search by name |
| 25 | Language and foreign-number support | Recipient, visitor | 1; N02, N03 | S2 | Ask someone local |

## Failure stories to design against

Composites built from the findings cited. The "system should" column is my recommendation.

| # | Story | Evidence | The system should |
|---|---|---|---|
| 1 | Booked locker is full when the courier arrives; parcel goes 4 km away. | R01, R02 | Reserve capacity at dispatch; if it fails, ask the recipient to choose; never move without notice; restart the pickup clock at the new site. |
| 2 | Substitute is a shop that is shut for the holiday. | R03 | Filter fallbacks by opening hours; extend deadline by closed time. |
| 3 | Door opens on an empty compartment; system says collected. | R06, R07 | Record door events as facts, not receipt; offer "empty" before close; hold the case open; no auto-refusal of refund. |
| 4 | Someone else's parcel is inside. | R09 | "Not mine" action keeps the door record, locks the compartment, dispatches collection, notifies both parties without exposing either. |
| 5 | Courier puts the parcel in the wrong locker or compartment. | R10 | Require scan of parcel and locker at deposit; reject mismatches; allow courier to correct before leaving. |
| 6 | Recipient closes the door or the screen before taking everything. | R42 | Time-limited reopen for the same grant, audited (InPost already describes reopening). |
| 7 | Code never arrives; parcel returns after a week. | R12 | Track delivery receipts per channel; fall back SMS to email to web page; alert support before expiry. |
| 8 | Valid code rejected by a faulty locker. | R13 | Locker self-diagnoses, flags itself out of service, offers remote open after identity check. |
| 9 | App says open; the door is physically jammed. | R15, R14 | Read the door sensor; do not mark collected until it opens; create a maintenance ticket automatically. |
| 10 | Bluetooth hangs on "connecting". | R16 | Always offer keypad or QR entry that does not depend on the phone radio. |
| 11 | Screen freezes at minus ten. | R18, D05 | Specify operating temperature; keypad fallback; remote open. |
| 12 | Power or cloud outage stops all pickup. | R25 | Verify codes locally, buffer events, auto-extend deadlines by outage duration. |
| 13 | Deadline passes while the app showed more time. | R27 | One server-side deadline shown everywhere; never expire early. |
| 14 | Cash-on-delivery order arrives at a locker with no terminal. | M01, M02 | Block that combination at checkout, or show the prepayment link before dispatch and again on arrival. |
| 15 | Card authorisation left hanging after a failed payment at the locker. | R15 | Idempotent payment keyed to parcel; void on failure; tell the user the hold status (from the troubleshooting guide in the cited source). |
| 16 | Seller drops off; locker confirms; nothing is registered. | S02, S01 | Write the deposit event before showing success; send a receipt with time, locker, compartment. |
| 17 | Locker will not accept drop-offs for a month. | S03, S04 | Health checks remove broken lockers from booking and publish status. |
| 18 | Parcel too large for the offered compartment. | S19 | "Does not fit" button offers next size, else a nearby locker with reservation. |
| 19 | Recipient gets a fake release-fee SMS. | R30 | Never send payment links in code messages; say so in every message; verify inside the app or site. |
| 20 | Lockers are forced open overnight. | R28 | Tamper and forced-door alarms, camera, freeze affected parcels, notify owners, claims workflow. |
| 21 | Wheelchair user is given the top compartment. | D01, D04 | Accessibility flag stored on recipient, set by phone or web, honoured at reservation; fail to a low door elsewhere rather than a high one. |
| 22 | Driver is fined because a software fault left parcels behind. | C04 | Record fault reasons per compartment; exclude system faults from performance. |
| 23 | Courier marks refused; recipient refused nothing. | R24 | Refusal needs evidence and a recipient notification with a dispute window. |
| 24 | Locker removed after neighbours complain. | P08, P09 | Site record holds permission status; block activation without it; plan evacuation of parcels on removal. |
| 25 | Former resident keeps being billed. | P06 | Self-service cancellation; stop on contract end. |

## Findings by persona

### Recipient

| ID | Type | Finding | Freq | Sev | Region | Label | Sources (date, label) |
|---|---|---|---|---|---|---|---|
| R01 | Pain | Chosen locker is full, so the parcel goes to another locker, shop or depot without the recipient agreeing. | H | S2 | RO PL UK | verified | [tp_ro · 2026-01/06 · verified](https://www.trustpilot.com/review/sameday.ro?page=2); [bez · 2026-05-20 · verified](https://bezprawnik.pl/przekierowanie-przesylki/); [cc_sun · 2026-04-23 · verified](https://courierchecker.com/inpost-scraps-230-sunday-routes/); [alg · n.d. · reported](https://spolecznosc.allegro.pl/t5/allegro-delivery/zape%C5%82niony-paczkomat/m-p/1197412) |
| R02 | Pain | Substitute point is far away: one review reports 15 km (bad weather); forum summaries report 4 km with a nearer option. | M | S2 | RO PL | verified | [tp_ro · 2026-01/06 · verified](https://www.trustpilot.com/review/sameday.ro?page=2); [alg · n.d. · reported](https://spolecznosc.allegro.pl/t5/allegro-delivery/zape%C5%82niony-paczkomat/m-p/1197412) |
| R03 | Pain | Substitute point is a shop with short hours or closed on a holiday, although a 24/7 locker was chosen. | M | S2 | RO PL | verified | [tp_ro · 2026-01/06 · verified](https://www.trustpilot.com/review/sameday.ro?page=2); [ios_pl · 2024-2025 · verified](https://apps.apple.com/pl/app/inpost-mobile/id1437787639) |
| R04 | Pain | Parcel is loaded at a pickup point although home delivery was paid for. | H | S2 | NL RO ZA | verified | [nl · 2026-05-26 · verified](https://nltimes.nl/2026/05/26/delivery-drivers-skip-home-deliveries-leaving-packages-unexpected-pickup-points); [tp_ro · 2026-01/06 · verified](https://www.trustpilot.com/review/sameday.ro?page=2); [tcg · 2026-11/12 · verified](https://www.trustpilot.com/review/thecourierguy.co.za) |
| R05 | Pain | Parcel was in the locker for under a day, or was taken back to the depot the same day. | L | S2 | RO | verified | [tp_ro · 2026-01/06 · verified](https://www.trustpilot.com/review/sameday.ro?page=2) |
| R06 | Pain | Compartment opens empty while the system says delivered or collected. | H | S1 | PL UK ZA | verified | [spw · 2026-06-03 · verified](https://spidersweb.pl/2026/06/pusty-paczkomat-zgubiona-przesylka-jak-odzyska-paczke-reklamacja.html); [which_f · 2026-11-20 · verified](https://www.which.co.uk/news/article/delivery-fraud-what-can-you-do-if-your-parcel-is-missing-or-stolen-aEO2M7X60MhQ); [pudo · 2024-2026 · verified](https://www.trustpilot.com/review/pudo.co.za); [alg_e · n.d. · reported](https://spolecznosc.allegro.pl/t5/dyskusje-kupuj%C4%85cych/brak-paczki-w-paczkomacie/m-p/131785) |
| R07 | Pain | Operator or retailer treats the locker-open event as proof of collection and refuses a refund. | H | S1 | UK PL | verified | [which_f · 2026-11-20 · verified](https://www.which.co.uk/news/article/delivery-fraud-what-can-you-do-if-your-parcel-is-missing-or-stolen-aEO2M7X60MhQ); [yeep · 2026-11/12 · verified](https://uk.trustpilot.com/review/yeeplockers.com); [spw · 2026-06-03 · verified](https://spidersweb.pl/2026/06/pusty-paczkomat-zgubiona-przesylka-jak-odzyska-paczke-reklamacja.html) |
| R08 | Pain | Code or PIN arrives but no parcel is in the locker. | H | S1 | ZA | verified | [pudo · 2024-2026 · verified](https://www.trustpilot.com/review/pudo.co.za); [tcg · 2026-11/12 · verified](https://www.trustpilot.com/review/thecourierguy.co.za); [mbb · 2026 · reported](https://mybroadband.co.za/forum/threads/the-courier-guy-pudo-a-broken-system-and-frustrating-experience.1230607/) |
| R09 | Pain | Compartment holds someone else's parcel, or the wrong item. | M | S1 | ZA | verified | [tcg · 2026-11/12 · verified](https://www.trustpilot.com/review/thecourierguy.co.za); [mbb · 2026 · reported](https://mybroadband.co.za/forum/threads/the-courier-guy-pudo-a-broken-system-and-frustrating-experience.1230607/) |
| R10 | Pain | Parcel was put in a different locker from the one chosen, so the code fails where the recipient goes. | M | S2 | ZA | verified | [pudo · 2024-2026 · verified](https://www.trustpilot.com/review/pudo.co.za); [tcg · 2026-11/12 · verified](https://www.trustpilot.com/review/thecourierguy.co.za) |
| R11 | Pain | Delivered to the locker with no pickup code, then returned as a locker fault. | L | S2 | UK | verified | [yeep · 2026-11/12 · verified](https://uk.trustpilot.com/review/yeeplockers.com) |
| R12 | Pain | Pickup code never arrives (email, spam, app or account problem) and the parcel is returned after about 7 days. | H | S1 | DE ZA | verified | [joyn · 2026-01-19 · verified](https://newstime.joyn.de/themen/panorama/vinted-kunden-aergern-sich-faecher-an-dhl-packstationen-lassen-sich-nicht-oeffnen-54292); [winf · 2021-10-21 · verified](https://winfuture.de/news,125924.html); [mbb · 2026 · reported](https://mybroadband.co.za/forum/threads/the-courier-guy-pudo-a-broken-system-and-frustrating-experience.1230607/) |
| R13 | Pain | Valid code rejected at a faulty locker; only a phone agent can confirm the fault. | H | S2 | UK PL RO | verified | [tp_uk5 · 2026-12 · verified](https://uk.trustpilot.com/review/inpost.co.uk?page=5); [alg_c · n.d. · reported](https://spolecznosc.allegro.pl/t5/dyskusje-kupuj%C4%85cych/paczkomat-b%C5%82%C4%99dny-kod/m-p/45392); [info · 2026-04-09 · verified](https://www.infocontact.ro/probleme-easybox-fanbox-erori-cod-invalid-usi-blocate/) |
| R14 | Pain | Door does not open while the parcel shows delivered; a support case is needed. | H | S2 | PL RO UK | verified | [tp_pl · 2026-01/05 · verified](https://www.trustpilot.com/review/inpost.pl?page=3); [info · 2026-04-09 · verified](https://www.infocontact.ro/probleme-easybox-fanbox-erori-cod-invalid-usi-blocate/); [yeep · 2026-11/12 · verified](https://uk.trustpilot.com/review/yeeplockers.com) |
| R15 | Pain | Door stays shut after the app says open, typically a parcel pressing against it. | L | S2 | RO | verified | [info · 2026-04-09 · verified](https://www.infocontact.ro/probleme-easybox-fanbox-erori-cod-invalid-usi-blocate/) |
| R16 | Pain | Phone to locker Bluetooth link fails or hangs on "connecting". | L | S2 | UK | verified | [yeep · 2026-11/12 · verified](https://uk.trustpilot.com/review/yeeplockers.com) |
| R17 | Pain | QR code not recognised at the locker. | L | S3 | PL | verified | [tp_pl · 2026-01/05 · verified](https://www.trustpilot.com/review/inpost.pl?page=3) |
| R18 | Pain | Screen is slow or dead in frost or strong sun. | M | S2 | PL RO | verified | [se · 2026-03-03 · verified](https://www.se.pl/styl-zycia/silversi/problem-z-paczkomatem-na-mrozie-zdalne-otwieranie-skrytki-moze-uchronic-przed-groznym-upadkiem-aa-vA1q-1zKN-oKiA.html); [info · 2026-04-09 · verified](https://www.infocontact.ro/probleme-easybox-fanbox-erori-cod-invalid-usi-blocate/) |
| R19 | Pain | App cannot report an empty or wrong compartment; closing the screen records collection. | L | S1 | PL | verified | [spw · 2026-06-03 · verified](https://spidersweb.pl/2026/06/pusty-paczkomat-zgubiona-przesylka-jak-odzyska-paczke-reklamacja.html) |
| R20 | Pain | Bot hotline or AI chat blocks access to a person. | H | S2 | PL UK RO | verified | [spw · 2026-06-03 · verified](https://spidersweb.pl/2026/06/pusty-paczkomat-zgubiona-przesylka-jak-odzyska-paczke-reklamacja.html); [tp_uk1 · 2026-12-23 · verified](https://www.trustpilot.com/review/inpost.co.uk?stars=1); [tp_ro · 2026-01/06 · verified](https://www.trustpilot.com/review/sameday.ro?page=2) |
| R21 | Pain | No written confirmation that a complaint was logged; repeat calls needed to make progress. | L | S2 | PL | verified | [spw · 2026-06-03 · verified](https://spidersweb.pl/2026/06/pusty-paczkomat-zgubiona-przesylka-jak-odzyska-paczke-reklamacja.html) |
| R22 | Pain | Operator, carrier and retailer pass the complaint between them. | H | S2 | PL UK DE | verified | [alg_e · n.d. · reported](https://spolecznosc.allegro.pl/t5/dyskusje-kupuj%C4%85cych/brak-paczki-w-paczkomacie/m-p/131785); [yeep · 2026-11/12 · verified](https://uk.trustpilot.com/review/yeeplockers.com); [joyn · 2026-01-19 · verified](https://newstime.joyn.de/themen/panorama/vinted-kunden-aergern-sich-faecher-an-dhl-packstationen-lassen-sich-nicht-oeffnen-54292) |
| R23 | Pain | Tracking status is wrong for days (shown in depot after marked delivered). | M | S3 | PL | verified | [spw · 2026-06-03 · verified](https://spidersweb.pl/2026/06/pusty-paczkomat-zgubiona-przesylka-jak-odzyska-paczke-reklamacja.html); [tp_pl · 2026-01/05 · verified](https://www.trustpilot.com/review/inpost.pl?page=3) |
| R24 | Pain | Parcel marked refused by recipient although nothing was offered, then returned. | M | S1 | PL | verified | [ios_pl · 2024-2025 · verified](https://apps.apple.com/pl/app/inpost-mobile/id1437787639); [tp_pl · 2026-01/05 · verified](https://www.trustpilot.com/review/inpost.pl?page=3) |
| R25 | Pain | Locker offline or app and website down, so nobody can collect. | H | S1 | PL ES PT US | verified | [ic · n.d. · reported](https://datacenterdynamics.com/en/news/polish-parcel-lockers-lock-up-due-to-t-mobile-data-center-outage); [sendc · 2025-04-28 · reported](https://support.sendcloud.com/hc/en-us/articles/34792167732369-Blackout-in-Spain-28-04-2025-Potential-Impact-on-Your-Operations); [cpb · 2023 (partial) · verified](https://www.complaintsboard.com/parcel-pending-b134265) |
| R26 | Pain | Pickup window is short (about 36 to 72 h) and missing it means return to sender. | H | S2 | PL RO | verified | [bez · 2026-05-20 · verified](https://bezprawnik.pl/przekierowanie-przesylki/); [info · 2026-04-09 · verified](https://www.infocontact.ro/probleme-easybox-fanbox-erori-cod-invalid-usi-blocate/); [emag · n.d. · reported](https://www.emag.ro/help/ridicarea-comenzilor-din-easybox/) |
| R27 | Pain | Locker expired earlier than the time the app showed, and the user paid again. | L | S2 | ZA | verified | [pudo · 2024-2026 · verified](https://www.trustpilot.com/review/pudo.co.za) |
| R28 | Pain | Compartments forced open and contents taken. | M | S1 | AU ZA | verified | [ozb · 2019-04-04 · verified](https://ozbargain.com.au/node/448831); [mbb · 2026 · reported](https://mybroadband.co.za/forum/threads/the-courier-guy-pudo-a-broken-system-and-frustrating-experience.1230607/) |
| R29 | Pain | Parcel missing or contents removed from a locker parcel. | M | S1 | ZA | verified | [pudo · 2024-2026 · verified](https://www.trustpilot.com/review/pudo.co.za); [tcg · 2026-11/12 · verified](https://www.trustpilot.com/review/thecourierguy.co.za) |
| R30 | Pain | Fake delivery SMS or release-fee link imitates a courier and steals payment details. | M | S1 | KE Global | verified | [bizna · 2026-08-06 · verified](https://biznakenya.com/evolution-of-the-courier-scam-in-kenya/); [slf · 2026-08-06 · verified](https://streamlinefeed.co.ke/news/kenya-courier-scam-sms-mobile-money-fraud-delivery-riders); [gib · 2025-2026 · reported](https://www.group-ib.com/blog/mea-shipment-tracking-scam/) |
| R31 | Pain | Unsolicited parcels carry QR codes that lead to fraud sites. | L | S2 | US | reported | [ic3 · 2025-07-31 · reported](https://www.ic3.gov/PSA/2025/PSA250731) |
| R32 | Workaround | Photographs or films the empty compartment, then escalates or files a card chargeback. | L | S2 | UK | verified | [which_f · 2026-11-20 · verified](https://www.which.co.uk/news/article/delivery-fraud-what-can-you-do-if-your-parcel-is-missing-or-stolen-aEO2M7X60MhQ) |
| R33 | Workaround | Calls while standing at the locker so an agent can open it remotely. | M | S2 | US PL | verified | [cpb · 2023 (partial) · verified](https://www.complaintsboard.com/parcel-pending-b134265); [ippl_brk · n.d. · reported](https://bliskociebie.inpost.pl/en/help-parcel-locker-broken-and-does-not-work-what-should-i-do-collect-my-parcel) |
| R34 | Workaround | Opens remotely from the app to avoid touching a frozen screen or to get round a QR failure. | H | S3 | PL RO | verified | [se · 2026-03-03 · verified](https://www.se.pl/styl-zycia/silversi/problem-z-paczkomatem-na-mrozie-zdalne-otwieranie-skrytki-moze-uchronic-przed-groznym-upadkiem-aa-vA1q-1zKN-oKiA.html); [info · 2026-04-09 · verified](https://www.infocontact.ro/probleme-easybox-fanbox-erori-cod-invalid-usi-blocate/); [tp_pl · 2026-01/05 · verified](https://www.trustpilot.com/review/inpost.pl?page=3) |
| R35 | Workaround | Persists past the bot to a human and asks for an expedited re-send. | L | S2 | PL | verified | [spw · 2026-06-03 · verified](https://spidersweb.pl/2026/06/pusty-paczkomat-zgubiona-przesylka-jak-odzyska-paczke-reklamacja.html) |
| R36 | Praise | Lockers are praised as easy and safer than the doorstep. | M | S3 | UK US | verified | [tp_uk5 · 2026-12 · verified](https://uk.trustpilot.com/review/inpost.co.uk?page=5); [ios_us · 2019-2026 · verified](https://apps.apple.com/us/app/inpost-mobile/id1437787639) |
| R37 | Praise | Live tracking and timely messages are praised. | M | S3 | UK PL | verified | [tp_uk5 · 2026-12 · verified](https://uk.trustpilot.com/review/inpost.co.uk?page=5); [tp_pl · 2026-01/05 · verified](https://www.trustpilot.com/review/inpost.pl?page=3) |
| R38 | Praise | Agents who open the door remotely while on the line are praised. | L | S3 | US | verified | [cpb · 2023 (partial) · verified](https://www.complaintsboard.com/parcel-pending-b134265) |
| R39 | Praise | Lockers take larger parcels than some shops and have parking outside. | L | S3 | UK | verified | [yeep · 2026-11/12 · verified](https://uk.trustpilot.com/review/yeeplockers.com) |
| R40 | Ask | Lets the recipient choose which notifications to get (arrival only, no promotions). | L | S3 | PL | verified | [ios_pl · 2024-2025 · verified](https://apps.apple.com/pl/app/inpost-mobile/id1437787639) |
| R41 | Ask | Lets the recipient choose or change the exact locker, and keep that choice. | M | S2 | ZA PL | verified | [pudo · 2024-2026 · verified](https://www.trustpilot.com/review/pudo.co.za); [bez · 2026-05-20 · verified](https://bezprawnik.pl/przekierowanie-przesylki/) |
| R42 | Ask | Offers a simple in-app or on-screen "problem with this compartment" report before closing it. | L | S1 | PL | verified | [spw · 2026-06-03 · verified](https://spidersweb.pl/2026/06/pusty-paczkomat-zgubiona-przesylka-jak-odzyska-paczke-reklamacja.html) |

### Sender (individual and small online seller)

| ID | Type | Finding | Freq | Sev | Region | Label | Sources (date, label) |
|---|---|---|---|---|---|---|---|
| S01 | Pain | Locker drop-off is not reflected in the marketplace for hours or days, risking a buyer refund. | L | S2 | UK | verified | [mum · 2026-04-24/29 · verified](https://www.mumsnet.com/talk/_chat/5521039-vinted-locker-dropped-off-parcel-but-no-updates) |
| S02 | Pain | Drop-off is accepted by the door but no receipt is issued and the parcel is never registered. | M | S1 | UK | verified | [mum · 2026-04-24/29 · verified](https://www.mumsnet.com/talk/_chat/5521039-vinted-locker-dropped-off-parcel-but-no-updates); [yeep · 2026-11/12 · verified](https://uk.trustpilot.com/review/yeeplockers.com) |
| S03 | Pain | Locker will not accept a drop-off at all (scanner, code or door fault); repair takes weeks and sales are lost. | L | S2 | UK | verified | [yeep · 2026-11/12 · verified](https://uk.trustpilot.com/review/yeeplockers.com) |
| S04 | Pain | Locker is offline and cannot accept parcels, repeatedly. | L | S2 | ZA | verified | [pudo · 2024-2026 · verified](https://www.trustpilot.com/review/pudo.co.za) |
| S05 | Pain | App removed booking a specific locker, so senders drive around looking for one with space. | L | S2 | ZA | verified | [pudo · 2024-2026 · verified](https://www.trustpilot.com/review/pudo.co.za) |
| S06 | Pain | Booking points at the wrong kind of destination and a new fee is charged. | M | S2 | ZA | verified | [pudo · 2024-2026 · verified](https://www.trustpilot.com/review/pudo.co.za); [tcg · 2026-11/12 · verified](https://www.trustpilot.com/review/thecourierguy.co.za) |
| S07 | Pain | Refunds for cancelled or unused locker bookings stay unpaid. | M | S2 | ZA | verified | [pudo · 2024-2026 · verified](https://www.trustpilot.com/review/pudo.co.za); [hp · n.d. · reported](https://www.hellopeter.com/the-courier-guy) |
| S08 | Pain | Claims for loss or damage are refused for lack of proof of drop-off or on packing grounds. | H | S2 | RO ZA UK | verified | [tp_ro · 2026-01/06 · verified](https://www.trustpilot.com/review/sameday.ro?page=2); [tcg · 2026-11/12 · verified](https://www.trustpilot.com/review/thecourierguy.co.za); [mum · 2026-04-24/29 · verified](https://www.mumsnet.com/talk/_chat/5521039-vinted-locker-dropped-off-parcel-but-no-updates) |
| S09 | Pain | Return or drop-off via label QR fails when the QR has no typed backup number. | L | S2 | UK | reported | [mse · n.d. · reported](https://forums.moneysavingexpert.com/discussion/6677210/inpost-vinted-parcel-mix-up) |
| S10 | Pain | Return left in a locker produces no refund until the customer chases it. | M | S2 | UK | verified | [msea · n.d. · reported](https://forums.moneysavingexpert.com/discussion/6321901/amazon-returns-how-do-you-actually-contact-amazon-for-a-bit-of-sense/p2); [mum · 2026-04-24/29 · verified](https://www.mumsnet.com/talk/_chat/5521039-vinted-locker-dropped-off-parcel-but-no-updates) |
| S11 | Pain | Refund clock on returns starts only when the courier scans the parcel out, so backlogs delay money. | L | S2 | UK | verified | [cc_sun · 2026-04-23 · verified](https://courierchecker.com/inpost-scraps-230-sunday-routes/) |
| S12 | Pain | Sizes offered when booking give no room for protective packaging, and fragile items get damaged. | M | S2 | ZA | verified | [tcg · 2026-11/12 · verified](https://www.trustpilot.com/review/thecourierguy.co.za); [hp · n.d. · reported](https://www.hellopeter.com/the-courier-guy) |
| S13 | Workaround | Photographs the locker confirmation screen or QR as their own receipt. | L | S3 | UK | verified | [mum · 2026-04-24/29 · verified](https://www.mumsnet.com/talk/_chat/5521039-vinted-locker-dropped-off-parcel-but-no-updates) |
| S14 | Workaround | Tracks in the carrier app instead of trusting the marketplace status. | L | S3 | UK | verified | [mum · 2026-04-24/29 · verified](https://www.mumsnet.com/talk/_chat/5521039-vinted-locker-dropped-off-parcel-but-no-updates) |
| S15 | Workaround | Switches to a staffed shop or a rival network when lockers keep failing. | M | S3 | ZA UK | verified | [pudo · 2024-2026 · verified](https://www.trustpilot.com/review/pudo.co.za); [yeep · 2026-11/12 · verified](https://uk.trustpilot.com/review/yeeplockers.com) |
| S16 | Praise | Carrier support that traced a parcel left in the wrong locker from rough details is praised. | L | S3 | UK | verified | [mum · 2026-04-24/29 · verified](https://www.mumsnet.com/talk/_chat/5521039-vinted-locker-dropped-off-parcel-but-no-updates) |
| S17 | Workaround | Existing feature: sender and recipient choose separately how to hand over and where to deliver. | L | S3 | RO | verified | [nws · 2026-12-11 · verified](https://newsweek.ro/timp-liber/cum-trimiti-un-colet-prin-easybox-si-ce-faci-daca-pachetul-nu-incape) |
| S18 | Ask | Asks for a clear drop-off receipt from the locker. | M | S2 | UK | verified | [mum · 2026-04-24/29 · verified](https://www.mumsnet.com/talk/_chat/5521039-vinted-locker-dropped-off-parcel-but-no-updates); [yeep · 2026-11/12 · verified](https://uk.trustpilot.com/review/yeeplockers.com) |
| S19 | Workaround | When a parcel does not fit the open compartment, an on-screen option asks for a larger one. | L | S2 | RO | verified | [nws · 2026-12-11 · verified](https://newsweek.ro/timp-liber/cum-trimiti-un-colet-prin-easybox-si-ce-faci-daca-pachetul-nu-incape) |

### Courier / driver

| ID | Type | Finding | Freq | Sev | Region | Label | Sources (date, label) |
|---|---|---|---|---|---|---|---|
| C01 | Pain | Lockers are physically full, so loads cannot be delivered and backlogs grow. | M | S2 | UK PL | verified | [cc_sun · 2026-04-23 · verified](https://courierchecker.com/inpost-scraps-230-sunday-routes/); [alg · n.d. · reported](https://spolecznosc.allegro.pl/t5/allegro-delivery/zape%C5%82niony-paczkomat/m-p/1197412) |
| C02 | Pain | Cutting routes doubles the next day's delivery and collection volume. | L | S2 | UK | verified | [cc_sun · 2026-04-23 · verified](https://courierchecker.com/inpost-scraps-230-sunday-routes/) |
| C03 | Pain | Very high daily volume (reported 600-700 drops, 800-1,000 collections) on a flat rate. | L | S2 | UK | verified | [cc_yod · 2026-04-16 · verified](https://courierchecker.com/inpost-first-year-running-yodel/) |
| C04 | Pain | Fines for not emptying a locker fully, even when software caused it. | L | S2 | UK | verified | [cc_sun · 2026-04-23 · verified](https://courierchecker.com/inpost-scraps-230-sunday-routes/) |
| C05 | Pain | Locker sites without legal stopping space; parking fines up to 5,000 PLN reported. | L | S2 | PL | reported | [sbz · 2026 · reported](https://superbiz.se.pl/wiadomosci/inpost-karze-kurierow-nawet-5-tys-zl-poszlo-o-obsluge-paczkomatow-aa-nPdL-nMrr-4eDy.html) |
| C06 | Pain | Routes and extra lockers change at under 24 hours' notice, especially at peak. | L | S2 | UK | verified | [cc_yod · 2026-04-16 · verified](https://courierchecker.com/inpost-first-year-running-yodel/) |
| C07 | Pain | Subcontracted couriers report worsening terms; some quit, and a 2025 strike is reported. | M | S3 | PL UK | verified | [bank · 2025-05 · reported](https://www.bankier.pl/wiadomosc/Afera-w-InPoscie-Kurierzy-oburzeni-nowymi-zasadami-wspolpracy-8949137.html); [cc_yod · 2026-04-16 · verified](https://courierchecker.com/inpost-first-year-running-yodel/) |
| C08 | Pain | Time pressure per parcel pushes drivers to divert parcels to pickup points. | M | S2 | NL UK | verified | [nl · 2026-05-26 · verified](https://nltimes.nl/2026/05/26/delivery-drivers-skip-home-deliveries-leaving-packages-unexpected-pickup-points); [cit · 2026-09-30 · verified](https://www.citizensadvice.org.uk/policy/publications/deliver-at-all-costs-how-insecure-pay-and-conditions-for-delivery-drivers-are-failing-parcel-consumers/) |
| C09 | Pain | Delivery riders are lured by fake orders and robbed (home pay-on-delivery, not lockers). | L | S1 | KE | verified | [bizna · 2026-08-06 · verified](https://biznakenya.com/evolution-of-the-courier-scam-in-kenya/); [slf · 2026-08-06 · verified](https://streamlinefeed.co.ke/news/kenya-courier-scam-sms-mobile-money-fraud-delivery-riders) |
| C10 | Ask | Fair notice and pay when lockers or routes are added. | L | S3 | UK | verified | [cc_yod · 2026-04-16 · verified](https://courierchecker.com/inpost-first-year-running-yodel/) |
| C11 | Workaround | Sends the recipient to a nearby shop or leaves overflow with building staff. | M | S3 | US PL | verified | [mfd · 2026-12-14 · verified](https://www.multifamilydive.com/news/manage-holiday-packages-tips-apartment-operators/877228/); [bez · 2026-05-20 · verified](https://bezprawnik.pl/przekierowanie-przesylki/) |

### Merchant operations

| ID | Type | Finding | Freq | Sev | Region | Label | Sources (date, label) |
|---|---|---|---|---|---|---|---|
| M01 | Pain | Cash on delivery cannot be paid at many lockers (no terminal, or app or web prepayment required). | H | S1 | CZ RO | verified | [ap_cod · 2026-08-25 · verified](https://aroundprague.cz/en/news/ordered-cash-on-delivery-but-couldn-t-pay-at-the-parcel-locker-czechs-complain-a); [maxd · 2026-10-06 · verified](https://maxdev.ro/en/blog/locker-delivery-checkout-online-store/); [ap_unc · 2026-08-12 · verified](https://aroundprague.cz/en/news/economy/czech-online-stores-sound-the-alarm-customers-increasingly-fail-to-collect-cash) |
| M02 | Pain | Disputes turn on whether the buyer was told the locker payment terms before choosing it. | L | S2 | CZ | verified | [ap_cod · 2026-08-25 · verified](https://aroundprague.cz/en/news/ordered-cash-on-delivery-but-couldn-t-pay-at-the-parcel-locker-czechs-complain-a) |
| M03 | Pain | COD orders are left uncollected; some buyers order from several shops and take only the first to arrive. | L | S2 | CZ | verified | [ap_unc · 2026-08-12 · verified](https://aroundprague.cz/en/news/economy/czech-online-stores-sound-the-alarm-customers-increasingly-fail-to-collect-cash) |
| M04 | Pain | A working locker is missing from checkout lists and maps, or plotted about 10 km off. | L | S2 | RO | verified | [nwr · 2025-10-17 · verified](https://www.nwradu.ro/2025/10/sameday-lipsa-easybox-harta/) |
| M05 | Pain | Shop plugin fails to show or save the chosen locker. | L | S2 | RO | reported | [shop · 2023-2025 · reported](https://apps.shopify.com/samedayapp/reviews) |
| M06 | Workaround | Hides COD for points that cannot take it, stores the point ID and refreshes the point list weekly. | L | S3 | RO | verified | [maxd · 2026-10-06 · verified](https://maxdev.ro/en/blog/locker-delivery-checkout-online-store/) |
| M07 | Workaround | Raises COD fees or fines uncollected orders. | L | S3 | CZ | verified | [ap_unc · 2026-08-12 · verified](https://aroundprague.cz/en/news/economy/czech-online-stores-sound-the-alarm-customers-increasingly-fail-to-collect-cash) |
| M08 | Ask | Point data that says for each locker whether it takes payment, its hours and sizes (inferred from the above). | H | S2 | CZ RO | inferred | [maxd · 2026-10-06 · verified](https://maxdev.ro/en/blog/locker-delivery-checkout-online-store/); [ap_cod · 2026-08-25 · verified](https://aroundprague.cz/en/news/ordered-cash-on-delivery-but-couldn-t-pay-at-the-parcel-locker-czechs-complain-a); [nwr · 2025-10-17 · verified](https://www.nwradu.ro/2025/10/sameday-lipsa-easybox-harta/) |

### Property or site manager

| ID | Type | Finding | Freq | Sev | Region | Label | Sources (date, label) |
|---|---|---|---|---|---|---|---|
| P01 | Pain | When lockers are full, couriers bring parcels to the office and staff handle them by hand. | M | S2 | US | verified | [mfd · 2026-12-14 · verified](https://www.multifamilydive.com/news/manage-holiday-packages-tips-apartment-operators/877228/); [happy · n.d. · reported](https://happy.co/blog/multifamily-resident-package-management-solutions) |
| P02 | Pain | Residents who do not collect block compartments, worst at holidays. | M | S2 | US | verified | [happy · n.d. · reported](https://happy.co/blog/multifamily-resident-package-management-solutions); [mfd · 2026-12-14 · verified](https://www.multifamilydive.com/news/manage-holiday-packages-tips-apartment-operators/877228/) |
| P03 | Pain | Capacity sized by rule of thumb is far too small. | L | S2 | US | reported | [mfe · n.d. · reported](https://www.multifamilyexecutive.com/property-management/apartment-trends/multifamily-properties-face-flood-of-packages_o) |
| P04 | Pain | Couriers ignore the lockers and leave parcels on the floor, while residents still pay the fee. | M | S2 | US | verified | [cpb · 2023 (partial) · verified](https://www.complaintsboard.com/parcel-pending-b134265); [dist · 2020-08-26 · verified](https://www.distractify.com/p/parcel-pending-scam) |
| P05 | Pain | Lockers offline for weeks; most of a building's bays unusable. | L | S1 | US | verified | [cpb · 2023 (partial) · verified](https://www.complaintsboard.com/parcel-pending-b134265) |
| P06 | Pain | Fees keep billing after move-out and cannot be cancelled online. | L | S2 | US | verified | [cpb · 2023 (partial) · verified](https://www.complaintsboard.com/parcel-pending-b134265) |
| P07 | Pain | Residents forced to register and pay a fee to receive their own parcels. | M | S3 | US | verified | [dist · 2020-08-26 · verified](https://www.distractify.com/p/parcel-pending-scam); [cpb · 2023 (partial) · verified](https://www.complaintsboard.com/parcel-pending-b134265) |
| P08 | Pain | Lockers installed without permission are refused or removed after complaints. | H | S2 | UK | verified | [gnn · 2026-05-10 · verified](https://goodnewsnetwork.org/garish-parcel-locker-plunked-in-cul-de-sac-removed-after-complaints); [trent · n.d. · reported](https://www.asiantrader.biz/store-told-to-remove-parcel-locker-over-traffic-worries); [fife · n.d. · reported](https://www.fife.gov.uk/planning/built-heritage-and-planning/planning-guidance/other-planning-guidance/self-service-parcel-lockers) |
| P09 | Pain | Neighbours object to traffic, child safety, night lighting, noise and lost privacy. | M | S3 | UK | verified | [gnn · 2026-05-10 · verified](https://goodnewsnetwork.org/garish-parcel-locker-plunked-in-cul-de-sac-removed-after-complaints); [ned · 2025 · reported](https://democracy.ne-derbyshire.gov.uk/documents/s24176/25-00415%20Committee%20Report.pdf) |
| P10 | Workaround | Holds parcels about 5-7 days, contacts the resident, then returns them. | L | S3 | US | verified | [mfd · 2026-12-14 · verified](https://www.multifamilydive.com/news/manage-holiday-packages-tips-apartment-operators/877228/) |
| P11 | Workaround | Checks package logs and locker notifications when a resident reports a loss. | L | S3 | US | verified | [mfd · 2026-12-14 · verified](https://www.multifamilydive.com/news/manage-holiday-packages-tips-apartment-operators/877228/) |
| P12 | Ask | Reliable doors and notifications, and compartment mixes that fit residents (vendor case study). | L | S2 | US | reported | [ppcase · n.d. · reported](https://www.parcelpending.com/en-us/case-studies/ag-living/) |

### Operator support staff

| ID | Type | Finding | Freq | Sev | Region | Label | Sources (date, label) |
|---|---|---|---|---|---|---|---|
| O01 | Pain | Agents cannot confirm where a parcel is on first contact. | L | S2 | PL | verified | [spw · 2026-06-03 · verified](https://spidersweb.pl/2026/06/pusty-paczkomat-zgubiona-przesylka-jak-odzyska-paczke-reklamacja.html) |
| O02 | Pain | Carrier confirmation does not show the resident received the item, so disputes are hard to settle. | M | S2 | US UK | verified | [mfd · 2026-12-14 · verified](https://www.multifamilydive.com/news/manage-holiday-packages-tips-apartment-operators/877228/); [which_f · 2026-11-20 · verified](https://www.which.co.uk/news/article/delivery-fraud-what-can-you-do-if-your-parcel-is-missing-or-stolen-aEO2M7X60MhQ) |
| O03 | Pain | One support-agent review calls pay low for the workload. | L | S3 | PL | reported | [glass · n.d. · reported](https://www.glassdoor.com/Reviews/InPost-Reviews-E470246.htm) |
| O04 | Pain | Public replies are generic and push customers to a web form. | M | S3 | PL UK | verified | [tp_pl · 2026-01/05 · verified](https://www.trustpilot.com/review/inpost.pl?page=3); [yeep · 2026-11/12 · verified](https://uk.trustpilot.com/review/yeeplockers.com) |
| O05 | Workaround | Opens the door remotely for a caller at the locker. | M | S2 | US PL | verified | [cpb · 2023 (partial) · verified](https://www.complaintsboard.com/parcel-pending-b134265); [ippl_brk · n.d. · reported](https://bliskociebie.inpost.pl/en/help-parcel-locker-broken-and-does-not-work-what-should-i-do-collect-my-parcel) |
| O06 | Ask | One screen showing door events, scans, courier photo and payment per parcel (inferred from dispute reports). | H | S1 | PL UK US | inferred | [spw · 2026-06-03 · verified](https://spidersweb.pl/2026/06/pusty-paczkomat-zgubiona-przesylka-jak-odzyska-paczke-reklamacja.html); [which_f · 2026-11-20 · verified](https://www.which.co.uk/news/article/delivery-fraud-what-can-you-do-if-your-parcel-is-missing-or-stolen-aEO2M7X60MhQ); [mfd · 2026-12-14 · verified](https://www.multifamilydive.com/news/manage-holiday-packages-tips-apartment-operators/877228/) |

### People with disabilities and older users

| ID | Type | Finding | Freq | Sev | Region | Label | Sources (date, label) |
|---|---|---|---|---|---|---|---|
| D01 | Pain | Screens mounted too high for wheelchair users; top and bottom compartments out of reach. | H | S1 | CZ BE US | verified | [alfa · 2026-04-09 · verified](https://www.alfa3.eu/magazine/what-a-truly-accessible-delivery-box-should-look-like); [dday · n.d. · reported](https://dailydot.com/?p=1744537); [bpost · 2025-04 · reported](https://www.bpost.be/en/lean-locker/accessibility) |
| D02 | Pain | Displays are hard or impossible for blind and low-vision users. | L | S1 | CZ | verified | [alfa · 2026-04-09 · verified](https://www.alfa3.eu/magazine/what-a-truly-accessible-delivery-box-should-look-like) |
| D03 | Pain | Kerbs, steps and tight space stop people reaching the locker. | L | S1 | CZ | verified | [alfa · 2026-04-09 · verified](https://www.alfa3.eu/magazine/what-a-truly-accessible-delivery-box-should-look-like) |
| D04 | Pain | Low compartments are opt-in in an app and must be set before the courier arrives. | L | S2 | PL | verified | [anty · 2021-09-30 · verified](https://antyweb.pl/paczkomaty-osoby-niepelnosprawne) |
| D05 | Pain | Cold weather makes touchscreens unusable and raises fall and cold risk for older users. | L | S2 | PL | verified | [se · 2026-03-03 · verified](https://www.se.pl/styl-zycia/silversi/problem-z-paczkomatem-na-mrozie-zdalne-otwieranie-skrytki-moze-uchronic-przed-groznym-upadkiem-aa-vA1q-1zKN-oKiA.html) |
| D06 | Pain | An older person was left to carry a very heavy parcel upstairs after a failed delivery. | L | S2 | RO | verified | [tp_ro · 2026-01/06 · verified](https://www.trustpilot.com/review/sameday.ro?page=2) |
| D07 | Pain | Disabled customers' delivery instructions are ignored (doorstep delivery). | M | S2 | UK | verified | [tp_uk1 · 2026-12-23 · verified](https://www.trustpilot.com/review/inpost.co.uk?stars=1); [which_d · 2022-02-15 · verified](https://www.which.co.uk/news/article/major-retailers-and-delivery-firms-are-failing-disabled-customers-aueq52m1N7Pc) |
| D08 | Workaround | Uses remote opening in the app instead of the screen. | L | S3 | PL | verified | [se · 2026-03-03 · verified](https://www.se.pl/styl-zycia/silversi/problem-z-paczkomatem-na-mrozie-zdalne-otwieranie-skrytki-moze-uchronic-przed-groznym-upadkiem-aa-vA1q-1zKN-oKiA.html) |
| D09 | Praise | Networks that lower keypads, add tactile marks, screen-reader support and 80-130 cm compartments are reported well. | L | S3 | PL | verified | [dpdpl · 2026-06-15 · verified](https://spidersweb.pl/2026/06/dpd-polska-automaty-dostepnosc.html) |
| D10 | Ask | Asks for audio signals when a compartment opens and design tested with disabled users. | L | S2 | CZ | verified | [alfa · 2026-04-09 · verified](https://www.alfa3.eu/magazine/what-a-truly-accessible-delivery-box-should-look-like) |

### People without smartphones or bank cards

| ID | Type | Finding | Freq | Sev | Region | Label | Sources (date, label) |
|---|---|---|---|---|---|---|---|
| N01 | Pain | Screenless lockers can only be worked from a smartphone app. | L | S1 | PL | reported | [appk · n.d. · reported](https://inpost.pl/en/paczkomat-appkomat) |
| N02 | Pain | App registration refuses foreign phone numbers, so visitors cannot see or open their parcel. | L | S2 | PL UK | verified | [ios_us · 2019-2026 · verified](https://apps.apple.com/us/app/inpost-mobile/id1437787639) |
| N03 | Pain | App is or was single-language, blocking non-speakers. | L | S2 | PL | verified | [ios_us · 2019-2026 · verified](https://apps.apple.com/us/app/inpost-mobile/id1437787639) |
| N04 | Pain | Moving pickup codes to app only caused login and activation failures and returned parcels. | L | S1 | DE | verified | [winf · 2021-10-21 · verified](https://winfuture.de/news,125924.html) |
| N05 | Pain | People without a usable bank card cannot pay COD at card-only lockers (inferred). | H | S1 | RO CZ | inferred | [emag · n.d. · reported](https://www.emag.ro/help/ridicarea-comenzilor-din-easybox/); [maxd · 2026-10-06 · verified](https://maxdev.ro/en/blog/locker-delivery-checkout-online-store/); [ap_cod · 2026-08-25 · verified](https://aroundprague.cz/en/news/ordered-cash-on-delivery-but-couldn-t-pay-at-the-parcel-locker-czechs-complain-a) |
| N06 | Pain | Older counter users are sent to a distant locker and find it unfriendly. | L | S2 | AU | reported | [senr · 2026 · reported](https://www.thesenior.com.au/story/9383253/parcel-sent-to-a-locker-how-to-keep-deliveries-at-the-counter/) |
| N07 | Workaround | Picks a locker with a card terminal, or a staffed point or home delivery. | L | S3 | CZ | verified | [ap_cod · 2026-08-25 · verified](https://aroundprague.cz/en/news/ordered-cash-on-delivery-but-couldn-t-pay-at-the-parcel-locker-czechs-complain-a) |

## Looked for and not found, or not locker-specific

- **Language problems:** only the InPost app items (N02, N03).
- **Personal safety at locker sites:** neighbour and child-traffic worries (P09) and lighting; no first-hand report of a user feeling unsafe while collecting.
- **Top-row reach:** disability-council, operator and short-clip evidence; no large set of user complaints.
- **Kenya:** only courier SMS scams and rider robbery, neither about lockers. No Kenyan locker complaint found. See also `06-kenya-africa-emerging-markets.md`.
- **Doorstep and courier complaints** (InPost UK, Sameday, Evri reviews) were mostly left out unless they bear on lockers or pickup points.

## What could not be read, and what that does to confidence

| Source | What happened | Effect |
|---|---|---|
| Reddit | Search tool refuses the domain | No Reddit evidence, including property, delivery-driver and country subreddits |
| X (InPost UK, Sameday) | Refused (HTTP 402) | No support-account posts |
| Facebook (InPost UK) | Redirect to another host, not followed | No page comments |
| Instagram (InPost UK) | Logged-out grid loaded; comments not shown | No comments |
| HelloPeter | HTTP 403 | South African items rest on Trustpilot and search summaries |
| Allegro Community | HTTP 403 (6 pages) | Polish forum voice is search-summary only |
| MoneySavingExpert, MyBroadband, MacRumors, Overclockers | HTTP 403 | Seller and SA forum detail missing or summary only |
| BBB (Parcel Pending, Luxer One) | HTTP 403 | US property complaints rest on ComplaintsBoard and an old article |
| InPost UK accessibility and help pages | HTTP 403 | Operator claims are summary only |
| eBay Community | One login wall, one 404 | Little eBay seller voice |
| Parcel and Postal Technology, DCD, The Senior, inkl, Kenyan Wall Street, Multifamily Insiders | HTTP 403 | Planning, outage, older-user and theft detail thin |
| WSB-TV | Unavailable from this location (451) | Not used |
| Google Play (InPost, Sameday) | No review text; one listing 404 | **No Google Play evidence** |
| App Store | Only a few featured reviews visible | Small, unrepresentative sample |
| Amazon, DHL, Parcel Pending, Pargo, Pudo app reviews | Not reached beyond the above | Gap |

Refused sites were not retried by other routes.

Confidence: **medium** that the failure types listed happen (many appear across operators and countries); **low** on their relative frequency and on anything about Kenya, merchants, support staff or non-smartphone users. To close the gap: interview couriers, a few site managers and support agents, and test the app and locker with disabled and older users. A person with their own accounts could also sample Reddit and the operators' social pages.

## Source list

- `alfa` (2026-04-09, verified): Interview with Czech disability council (locker maker magazine). <https://www.alfa3.eu/magazine/what-a-truly-accessible-delivery-box-should-look-like>
- `anty` (2021-09-30, verified): Antyweb, InPost low-compartment option (old). <https://antyweb.pl/paczkomaty-osoby-niepelnosprawne>
- `ap_cod` (2026-08-25, verified): Around Prague, COD not payable at locker. <https://aroundprague.cz/en/news/ordered-cash-on-delivery-but-couldn-t-pay-at-the-parcel-locker-czechs-complain-a>
- `ap_unc` (2026-08-12, verified): Around Prague, uncollected COD. <https://aroundprague.cz/en/news/economy/czech-online-stores-sound-the-alarm-customers-increasingly-fail-to-collect-cash>
- `bez` (2026-05-20, verified): Bezprawnik on redirects from full lockers. <https://bezprawnik.pl/przekierowanie-przesylki/>
- `bizna` (2026-08-06, verified): Bizna Kenya, courier SMS scams. <https://biznakenya.com/evolution-of-the-courier-scam-in-kenya/>
- `cc_sun` (2026-04-23, verified): Courier Checker (trade site, anonymous drivers). <https://courierchecker.com/inpost-scraps-230-sunday-routes/>
- `cc_yod` (2026-04-16, verified): Courier Checker on InPost/Yodel. <https://courierchecker.com/inpost-first-year-running-yodel/>
- `cit` (2026-09-30, verified): Citizens Advice on parcel drivers (partly read, page truncated). <https://www.citizensadvice.org.uk/policy/publications/deliver-at-all-costs-how-insecure-pay-and-conditions-for-delivery-drivers-are-failing-parcel-consumers/>
- `cpb` (2023 (partial), verified): ComplaintsBoard, Parcel Pending (partly read). <https://www.complaintsboard.com/parcel-pending-b134265>
- `dist` (2020-08-26, verified): Distractify on Parcel Pending complaints (old). <https://www.distractify.com/p/parcel-pending-scam>
- `dpdpl` (2026-06-15, verified): Spider's Web, DPD Polska accessibility audit. <https://spidersweb.pl/2026/06/dpd-polska-automaty-dostepnosc.html>
- `gnn` (2026-05-10, verified): Good News Network, Coventry locker removal. <https://goodnewsnetwork.org/garish-parcel-locker-plunked-in-cul-de-sac-removed-after-complaints>
- `info` (2026-04-09, verified): Romanian locker troubleshooting guide. <https://www.infocontact.ro/probleme-easybox-fanbox-erori-cod-invalid-usi-blocate/>
- `ios_pl` (2024-2025, verified): App Store PL, InPost Mobile reviews. <https://apps.apple.com/pl/app/inpost-mobile/id1437787639>
- `ios_us` (2019-2026, verified): App Store US, InPost Mobile reviews. <https://apps.apple.com/us/app/inpost-mobile/id1437787639>
- `joyn` (2026-01-19, verified): German TV news, Vinted codes for Packstation. <https://newstime.joyn.de/themen/panorama/vinted-kunden-aergern-sich-faecher-an-dhl-packstationen-lassen-sich-nicht-oeffnen-54292>
- `maxd` (2026-10-06, verified): Romanian integrator (vendor) article. <https://maxdev.ro/en/blog/locker-delivery-checkout-online-store/>
- `mfd` (2026-12-14, verified): Multifamily Dive, apartment operators. <https://www.multifamilydive.com/news/manage-holiday-packages-tips-apartment-operators/877228/>
- `mum` (2026-04-24/29, verified): Mumsnet thread, locker drop-off not updating. <https://www.mumsnet.com/talk/_chat/5521039-vinted-locker-dropped-off-parcel-but-no-updates>
- `nl` (2026-05-26, verified): NL Times on pickup-point diversion. <https://nltimes.nl/2026/05/26/delivery-drivers-skip-home-deliveries-leaving-packages-unexpected-pickup-points>
- `nwr` (2025-10-17, verified): Romanian blog, easybox missing from map and checkout. <https://www.nwradu.ro/2025/10/sameday-lipsa-easybox-harta/>
- `nws` (2026-12-11, verified): Newsweek Romania how-to for easybox sending. <https://newsweek.ro/timp-liber/cum-trimiti-un-colet-prin-easybox-si-ce-faci-daca-pachetul-nu-incape>
- `ozb` (2019-04-04, verified): OzBargain thread, forced lockers (old). <https://ozbargain.com.au/node/448831>
- `pudo` (2024-2026, verified): Trustpilot, Pudo. <https://www.trustpilot.com/review/pudo.co.za>
- `se` (2026-03-03, verified): Super Express 50+ section, lockers in frost. <https://www.se.pl/styl-zycia/silversi/problem-z-paczkomatem-na-mrozie-zdalne-otwieranie-skrytki-moze-uchronic-przed-groznym-upadkiem-aa-vA1q-1zKN-oKiA.html>
- `slf` (2026-08-06, verified): Streamline, same scam story (not independent of Bizna). <https://streamlinefeed.co.ke/news/kenya-courier-scam-sms-mobile-money-fraud-delivery-riders>
- `spw` (2026-06-03, verified): Spider's Web first-person account, empty Paczkomat. <https://spidersweb.pl/2026/06/pusty-paczkomat-zgubiona-przesylka-jak-odzyska-paczke-reklamacja.html>
- `tcg` (2026-11/12, verified): Trustpilot, The Courier Guy. <https://www.trustpilot.com/review/thecourierguy.co.za>
- `tp_pl` (2026-01/05, verified): Trustpilot, InPost Poland, page 3. <https://www.trustpilot.com/review/inpost.pl?page=3>
- `tp_ro` (2026-01/06, verified): Trustpilot, Sameday, page 2 (whole courier). <https://www.trustpilot.com/review/sameday.ro?page=2>
- `tp_uk1` (2026-12-23, verified): Trustpilot, InPost UK, 1-star filter. <https://www.trustpilot.com/review/inpost.co.uk?stars=1>
- `tp_uk5` (2026-12, verified): Trustpilot, InPost UK, page 5. <https://uk.trustpilot.com/review/inpost.co.uk?page=5>
- `which_d` (2022-02-15, verified): Which? survey of disabled consumers (doorstep focus). <https://www.which.co.uk/news/article/major-retailers-and-delivery-firms-are-failing-disabled-customers-aueq52m1N7Pc>
- `which_f` (2026-11-20, verified): Which? on delivery fraud. <https://www.which.co.uk/news/article/delivery-fraud-what-can-you-do-if-your-parcel-is-missing-or-stolen-aEO2M7X60MhQ>
- `winf` (2021-10-21, verified): WinFuture, DHL app requirement (old). <https://winfuture.de/news,125924.html>
- `yeep` (2026-11/12, verified): Trustpilot, Yeep! lockers. <https://uk.trustpilot.com/review/yeeplockers.com>
- `alg` (n.d., reported): Allegro community threads on full lockers (page refused the reader). <https://spolecznosc.allegro.pl/t5/allegro-delivery/zape%C5%82niony-paczkomat/m-p/1197412>
- `alg_c` (n.d., reported): Allegro community, code rejected (refused). <https://spolecznosc.allegro.pl/t5/dyskusje-kupuj%C4%85cych/paczkomat-b%C5%82%C4%99dny-kod/m-p/45392>
- `alg_e` (n.d., reported): Allegro community, empty compartment (refused). <https://spolecznosc.allegro.pl/t5/dyskusje-kupuj%C4%85cych/brak-paczki-w-paczkomacie/m-p/131785>
- `appk` (n.d., reported): InPost, screenless Appkomat. <https://inpost.pl/en/paczkomat-appkomat>
- `bank` (2025-05, reported): Bankier on courier dispute. <https://www.bankier.pl/wiadomosc/Afera-w-InPoscie-Kurierzy-oburzeni-nowymi-zasadami-wspolpracy-8949137.html>
- `bpost` (2025-04, reported): bpost accessibility statement. <https://www.bpost.be/en/lean-locker/accessibility>
- `dday` (n.d., reported): Daily Dot wheelchair clip (page did not show the article). <https://dailydot.com/?p=1744537>
- `emag` (n.d., reported): eMAG help, easybox pickup. <https://www.emag.ro/help/ridicarea-comenzilor-din-easybox/>
- `fife` (n.d., reported): Fife Council planning guidance. <https://www.fife.gov.uk/planning/built-heritage-and-planning/planning-guidance/other-planning-guidance/self-service-parcel-lockers>
- `gib` (2025-2026, reported): Group-IB, fake tracking scams. <https://www.group-ib.com/blog/mea-shipment-tracking-scam/>
- `glass` (n.d., reported): Glassdoor, one InPost support-agent review. <https://www.glassdoor.com/Reviews/InPost-Reviews-E470246.htm>
- `happy` (n.d., reported): Happy.co guide (vendor). <https://happy.co/blog/multifamily-resident-package-management-solutions>
- `hp` (n.d., reported): HelloPeter (refused). <https://www.hellopeter.com/the-courier-guy>
- `ic` (n.d., reported): DCD, lockers down in data-centre outage (refused). <https://datacenterdynamics.com/en/news/polish-parcel-lockers-lock-up-due-to-t-mobile-data-center-outage>
- `ic3` (2025-07-31, reported): FBI IC3 alert, QR codes on packages. <https://www.ic3.gov/PSA/2025/PSA250731>
- `ippl_brk` (n.d., reported): InPost PL help, broken locker. <https://bliskociebie.inpost.pl/en/help-parcel-locker-broken-and-does-not-work-what-should-i-do-collect-my-parcel>
- `mbb` (2026, reported): MyBroadband thread on Pudo (refused). <https://mybroadband.co.za/forum/threads/the-courier-guy-pudo-a-broken-system-and-frustrating-experience.1230607/>
- `mfe` (n.d., reported): Multifamily Executive. <https://www.multifamilyexecutive.com/property-management/apartment-trends/multifamily-properties-face-flood-of-packages_o>
- `mse` (n.d., reported): MoneySavingExpert thread (refused). <https://forums.moneysavingexpert.com/discussion/6677210/inpost-vinted-parcel-mix-up>
- `msea` (n.d., reported): MoneySavingExpert, locker returns not refunded. <https://forums.moneysavingexpert.com/discussion/6321901/amazon-returns-how-do-you-actually-contact-amazon-for-a-bit-of-sense/p2>
- `ned` (2025, reported): NE Derbyshire committee report. <https://democracy.ne-derbyshire.gov.uk/documents/s24176/25-00415%20Committee%20Report.pdf>
- `ppcase` (n.d., reported): Parcel Pending case studies (vendor). <https://www.parcelpending.com/en-us/case-studies/ag-living/>
- `sbz` (2026, reported): SE Superbiz on courier parking fines. <https://superbiz.se.pl/wiadomosci/inpost-karze-kurierow-nawet-5-tys-zl-poszlo-o-obsluge-paczkomatow-aa-nPdL-nMrr-4eDy.html>
- `sendc` (2025-04-28, reported): Sendcloud, Iberian blackout. <https://support.sendcloud.com/hc/en-us/articles/34792167732369-Blackout-in-Spain-28-04-2025-Potential-Impact-on-Your-Operations>
- `senr` (2026, reported): The Senior (AU), counter customers sent to lockers (refused). <https://www.thesenior.com.au/story/9383253/parcel-sent-to-a-locker-how-to-keep-deliveries-at-the-counter/>
- `shop` (2023-2025, reported): Shopify reviews, Sameday plugin. <https://apps.shopify.com/samedayapp/reviews>
- `trent` (n.d., reported): Asian Trader, locker refused on traffic grounds. <https://www.asiantrader.biz/store-told-to-remove-parcel-locker-over-traffic-worries>
