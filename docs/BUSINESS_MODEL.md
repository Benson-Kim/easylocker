# Business model: parcel management and delivery platform

Revision 2, 2026-12-24. Scope widened from parcel lockers to the whole parcel journey. Built from research files 01 to 10 in `docs/research/` and the simulation in `sim/`.

**How far to trust this.** All of it is desk research. Much was read through summarising tools; Safaricom's own pages, TikTok, Reddit, X, Facebook, Instagram and most review sites could not be read, so user voice comes from review sites, press and video titles. Nobody was interviewed. No Kenyan measurement exists for parcels per door, rider stops per hour, pay-on-delivery refusal, or willingness to pay. Positions below are recommendations to test in the first 90 days, not findings.

## 0. Decisions taken on 2026-12-24

The owner's decisions are recorded in `docs/adr/`. Four differ from what this document recommends, and where they conflict the decisions win:

| Decision | Recommended here | Decided | What it adds |
|---|---|---|---|
| Business lines | Shipping layer first | Shipping layer, courier software and an operated locker and point network, launched together | Three sales motions; capital for lockers; production locker firmware |
| Riders | Sellers' own and partner couriers only | Also freelance riders and employed riders | Wages, vehicles, vetting and insurance; a courier licence before they carry |
| Licence | Through licensed carriers | Through carriers and our own licence in parallel | Licence fees and conditions |
| Scale | 500 parcels a day | 5,000 parcels a day, 200 points, 50 lockers | Roughly KES 22 to 30 million for 50 locally built lockers at research 06's estimates |

Unchanged: Kenya first, and the platform never touches what buyers pay for goods. Sellers pay the price of the delivery to us (ADR 0024, proposed). Each differing decision carries a tripwire in its record: a measured result that should pause that line.

## 1. The business in one paragraph

A shipping layer for small sellers and the couriers, riders, shops, bus desks and lockers that already move their parcels. A seller books a parcel from a phone, picks how it travels, and gets one tracking link, one proof of handover and one reconciliation. The platform owns no fleet and holds nobody's money. Every hand-off is recorded on whatever device is present, online or not. Lockers and staffed pickup points are destinations inside it, added where an anchor commits volume.

## 2. Why this and not the earlier ideas

| Idea | Verdict | Evidence |
|---|---|---|
| Own a locker fleet in Nairobi | Does not pay alone. A 24-door unit needs about 9 parcels a day at KES 100; a new network can expect 7 to 12 | 06 R6 |
| Sell locker software to couriers | Weak. Operators built their own or got it with the hardware | 05 |
| Neutral pickup-point network | Depends on volume nobody has measured; Chui (134 sites), Jumia (300+ stations) and Pick Up Mtaani are there already | 06, 09 |
| Software for small couriers and bus desks | A feature set of the shipping layer, sold later to the supply side. No Kenyan buyer with a reference price was found | 09 |
| **Merchant shipping layer** | Least capital, widest observed gap (booking, tracking, proof, reconciliation across fragmented channels), and it reuses the locker and point design | 09 s5 |

African delivery failures (Sendy, Copia, Twiga, Lori, Kobo360) were capital and working-capital failures, not demand failures. They fronted cash or carried fixed cost they could not refinance. Survivors run software without a fleet, or have a second income line, or carry no venture debt (09 s4.6). The model here is chosen to need neither a fleet nor float.

## 3. Take their strengths, be strong where they fail

| Function | Strength to copy | Where they fail | What we do |
|---|---|---|---|
| Booking | Chui's flat price and one-screen booking | Bus desks quote at the counter; published tables conflict | Public rate cards per carrier and point; booking by phone number alone |
| Addressing | Drop to a known shop (Pick Up Mtaani) | About 80% of Kenyans lack a usable address; riders phone around | Point first. Door address is landmark, pin and phone, and the platform learns the real handover point from each delivery |
| Tracking | Live tracking won Sendy its trust | Bus desks have a waybill and a phone call | Scan at every hand-off, SMS and a public link |
| Proof of handover | Photo, signature, code in the paid tiers of dispatch software | Offline is their documented weakness; "marked delivered" is the top complaint worldwide | A code the recipient holds, checked on the device with no network. Photo and location are supporting evidence only |
| Payment | Prepaid by M-Pesa to a PayBill | Fake payment messages; riders carrying cash; unpaid sellers when operators fold | Payment is true only when the provider's server says so. Riders never carry cash. Sellers' money never passes through us |
| Lockers | Dense networks cut courier cost per drop | Full lockers, silent redirects, dead when the cloud is down | Reserve at dispatch, ask before redirecting, pickup works offline |
| Riders | Platforms already hold the riders | Low pay, unexplained fines, fake orders luring riders | Use sellers' own riders and existing couriers; show pay per job before acceptance; verified recipient and code at handover |
| Support | Call centres at the large operators | No single view; "carrier says delivered" ends the conversation | One case view: scans, codes, door events, payment |
| Resilience | Offline card rules at point-of-sale vendors; field data tools that never lose a form | One cloud region, one vendor push, one carrier stops everything | Section 6 |

## 4. Who pays, and the arithmetic

| Payer | For what | State of evidence |
|---|---|---|
| Seller | A markup per parcel on the carrier, rider or point price | Assumed 6 to 10% of KES 150 to 300, so KES 9 to 30 a parcel. No East African take rate was found |
| Seller | Optional monthly plan for the portal, bulk upload and reconciliation | Dispatch tools list at about KES 3,800 to 12,900 a month; secondary income |
| Courier, desk or point | Later: software per desk or per rider | Unproven in Kenya; free tools exist |
| Institution or estate | Later: monthly fee per locker unit | UK and US procurement records only |
| Recipient | Nothing for standard collection | Recipient charges caused backlash elsewhere |

Covering an assumed overhead of KES 650,000 a month needs roughly 700 to 2,400 parcels a day at that margin, about 1 to 4% of the mid estimate for Nairobi. Both the overhead and the margin are assumptions.

What would not work: competing on cost. Jumia's fulfilment cost is about KES 261 an order and Chui sells locker-to-locker at KES 249 including transport.

## 5. What people want, fear and complain about

From reports 02 and 08. Counts reflect how many sources mention a thing, not how often it happens.

| They complain | They fear | They praise | Design answer |
|---|---|---|---|
| "Delivered" but not received; empty or wrong compartment | Losing the parcel with no recourse | A support agent who stays on the line | Code-bound handover, held-compartment dispute, one case view |
| Fake payment messages shown to shops and riders | Being robbed or lured by a fake order | Tracking messages | Provider-confirmed payment only; rider sees a verified order |
| Refused or fake pay-on-delivery | Paying for goods never seen | Opening the parcel before paying (where a rule allows it) | Prepaid by default; inspection only at staffed points; deposits for repeat refusers |
| Addresses nobody can find; endless phone calls | Impostor couriers | Convenience of a known pickup shop | Point first; rider identity shown to the recipient |
| Full lockers, silent redirects, codes that never arrive | Parcel returned without warning | Safety from doorstep theft | Reserve at dispatch; ask before moving; code by more than one channel |
| Low rider pay, unexplained fines | Carrying cash | Flat, visible rates | Pay shown before acceptance; system faults never count against a rider |
| Shopkeepers: low commission, parcels piling up | Blame when collections slip | Extra footfall | Commission and space limit written into the point's terms and enforced by the system |

No Kenyan voice was found for bus and matatu parcels, pickup-point shopkeepers, estate gates, or lockers.

## 6. Resilience: where everyone else fails

"Without failure" cannot be promised by anyone: cloud regions, carriers and M-Pesa all went down in the failure catalogue, and Kenya's grid and mobile network fail together. What can be built and measured:

1. **No loss and no duplication.** A parcel accepted or handed over leaves one durable record on the device, even if it reaches the server hours later.
2. **Bounded unknowns.** "Unknown" is a real state for a payment, a deposit and a door. Each has an owner, a query that settles it and a deadline.
3. **A declared fallback for each dependency lost**, exercised on a schedule so it does not rot.

| Function | Target to test in the pilot | When the network or cloud is gone |
|---|---|---|
| Accept a parcel | 99.9% recorded on the device before the sender leaves | Record locally, show a receipt code, sync later; paper manifest if the device is dead |
| Hand over | 99% of valid codes release on the first try, online or not | Code checked on the device; staff release with identity check as last resort |
| Prove handover | Every handover bound to a recipient-held code, place and time | Stored locally and synced |
| Collect our fee | Every prompt settled within 5 minutes; no release on an unconfirmed payment | "Payment pending"; second payment path; nothing released |
| Track | Last known status always shown with its age | Status marked "as of" |

The ranked culprits these answer (07 s3): one dependency everything waits for; unsafe change pushed to every device at once; believing a claim the other party controls; custody gaps nobody reconciles; power and telecom failing together; customer money mixed with operating cash.

Things that sound resilient and are avoided: accepting payment offline, last-writer-wins sync for custody, a remote "open all doors", long-lived offline codes, photo or location as proof, a fallback path that is never exercised.

## 7. Any device

| Fact (Kenya) | Consequence |
|---|---|
| 36% of devices are feature phones | Core recipient and rider flows work by SMS and USSD, with no app |
| 54% of individuals own a phone; 11% of users borrow one | Identity is not a handset. A named person can collect with a code |
| 35% of individuals use the internet | The web link is a convenience, never the only route |
| One operator measured USSD sessions at about 92% success | USSD flows are short, resumable and commit once |
| Non-literate users completed 0% of text tasks, 72% by voice | A call-an-operator route exists for every critical step |
| Data availability 73 to 98.5% by operator | The rider and shop app is offline first; a locker carries two SIMs |

## 8. Positions

| Question | Position | Confidence |
|---|---|---|
| First market | Kenya, with country rules held as data | Owner's call |
| Model | Shipping layer with no fleet and no float | Medium; margin unmeasured |
| First destination type | Staffed points and sellers' own riders; lockers at anchored sites only | High |
| Money | Prepaid default. We collect only our fee, by M-Pesa. Pay-on-delivery is recorded and reconciled, paid to the seller's own till, never to us or to a rider | Medium; needs a lawyer |
| Proof | Recipient-held one-time code, verified offline | High on the direction; the offline code design is untested |
| Sync | One signed, numbered event log per device; the server is the judge; conflicts go to a person, never to "last write wins" | High |
| Locker reservation | At dispatch, with overflow by consent | Medium; simulation uses Norwegian pickup times |
| Pickup window at lockers | 72 hours to start, then set from pilot data. On measured public-locker pickup times a 48-hour window returns about a quarter of parcels | Medium |
| Routing | Suggest, never force. Integrate an engine; do not build one | High |
| Tenancy | One operator; sellers, carriers and point hosts are parties, each with an `organisation_id` | High |
| AI agents | A good point-search, booking and event API. No separate agent surface | High |

## 9. First 90 days: what would prove this wrong

| Test | Pass | Fail means |
|---|---|---|
| 50 sellers contacted through two or three seller groups | 20 ship five or more paid parcels in four weeks | Sellers will not pay a markup; rethink who pays |
| Rate cards from carriers, rider groups and shops | Five sources publish a usable card and accept scans or codes | No supply; fall back to software for one courier |
| Margin after support and payment cost | KES 10 or more a parcel | The layer is too thin; needs a second income line |
| Ten host shops as pickup points | One parcel or more per point per day for four weeks | Points are not the default destination |
| One week with mobile data off on rider and shop phones | Zero lost handovers, all events synced | The offline design is not ready |
| Lawyer's view on fee-only collection and on booking without carrying | Written advice | Licence or partner needed before launch |
| 15 to 20 seller interviews with the script in 06 R8 | Refusal rate and reasons for pay-on-delivery recorded | Still guessing on inspection |

## 10. Decisions only the owner can make

1. Who can you reach first: seller groups, a courier, a rider group, a bus company, an estate, a campus?
2. Is Kenya the first market?
3. Will you ever hold customers' money? If so, a licensed partner or licence comes first.
4. Will the company hold a courier licence, or work through licensed carriers?
5. Are you willing to run a pilot with no lockers at all, if the points and riders prove the model first?

## 11. Still unknown

Parcels per door or per point in Kenya. Motorcycle stops per hour and minutes lost finding a recipient. Pay-on-delivery refusal and cash shortfall rates. Why Kenyan buyers choose pay-on-delivery. M-Pesa prompt timing, tariffs and reversal behaviour from Safaricom itself. Whether a platform that books but does not carry needs a courier licence. What M-Pesa agents do in an outage. Failure rates of locks and controllers. Each has a measurement or a question assigned in the implementation plan's pilot section.
