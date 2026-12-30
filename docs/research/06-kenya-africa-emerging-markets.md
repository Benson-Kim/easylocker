# 06 - Kenya, Africa and comparable emerging markets

Research date: 2026-12-24. Web research only; nothing here was tested on hardware or with users.

## Revision 2 (2026-12-24)

After review. New work is in sections **R1-R11** (before the source list). Where they disagree with sections 1-13, they win.

**What Revision 1 got wrong or overstated**
- Chui is not a small new entrant with "200 machines, FoxPost hardware": its locator lists 134 sites, it charges KES 249 flat including transport, and the FoxPost supply link is unverified (R5).
- ParcelPoint exists (R5). Posta has no deployed lockers, but its 2023-2027 plan targets 2,000 (R5).
- The 3.9m quarterly figure is Oct-Dec 2025, not a conflict. On comparable quarters the official market is **flat**, not growing about 10% a quarter (R1).
- Pay-before-open is **not** a safe default on its own: it removes inspection (R3).
- The platform should not collect or remit sellers' money at launch: Safaricom's terms reportedly bar it without consent, and it probably needs Central Bank authorisation (R4). Requirements D14-D15 are deferred.
- The demand arithmetic now ends in a verdict: **owning a Nairobi locker fleet does not pay on present evidence** (R6).

**Later correction (2026-12-24):** the M-Pesa facts in 7.4, section 13, R4 and R6, and the licence note in R1, were corrected from [research 11](11-provider-integration-dossier.md), which read Safaricom's own documentation.

**Added:** regulator series (R1), informal-market estimate (R2), inspect-before-pay (R3), payment costs (R4), competitor profiles (R5), unit economics (R6), offline versus online (R7), field kit (R8), public review themes (R9), Africa update (R10), new sources (R11).

## 0. How to read this file

**Evidence tags** (every claim carries one):

- **[V] verified**: a page was opened and read in full or in the relevant part by me or a fetch sub-agent, and the claim is on it.
- **[R] reported**: appears in a search-engine summary of a source, or in a secondary source, and I did not open the original page. Treat as "probably right, check before quoting".
- **[I] inferred**: my own arithmetic, judgement or analogy. Not a fact about the world.

`S##` points to the source list in section 14, which gives URL and the source's date (`n.d.` = no date visible).

**Access limits, stated plainly**

- X, Facebook groups, Instagram comments, TikTok and Reddit (r/Kenya, r/Nairobi) could not be reached. Searches returned **no** thread from any of them. Section 3 therefore draws on Kenyan news sites, blogs, a forum and company/industry pages. It is **not** a sample of social-media sentiment and must not be presented as one. Before launch, someone should read those threads by hand.
- TechCabal and Kenyan Wall Street returned HTTP 403 to the fetcher; the Standard courier article is paywalled after its first paragraph. Where I cite them, the claim comes from a search summary and is tagged [R].
- No source found for: Super Metro, 2NK or Mololine parcel prices; TikTok Shop Kenya terms; any deployed Posta smart locker (R5.3).
- Currency: KES unless stated. R6 uses KES 130 per US$ (CBK, December 2026).

**Headline findings (read these if nothing else)**

1. **Owning lockers in Nairobi does not pay on present evidence.** At a believable 0.3-0.5 parcels per door a day and a KES 100 locker fee, a unit loses money or takes 4.5 years or more to repay. It needs an anchor customer, a fee of KES 150 or more, and cheap hosting (R6).
2. **Chui already sells locker delivery at KES 249, transport included, from about 100-130 Nairobi sites** (R5).
3. The official market is about **4.3 million domestic parcels a quarter** (about 47,000 a day nationally), flat over two comparable years; the implementation plan's 50,000 a day for one operator equals all of it (R1).
4. **Lockers that take payment first remove inspection.** Launch with prepaid parcels in lockers and pay-on-delivery at staffed points; do not hold sellers' money (R3, R4).
5. **Offline keypad pickup is cheap insurance:** an estimated 1-2% of pickups would fail at first try under online-only (R7).

---

## 1. Kenya: how parcels move today

### 1.1 Volumes and structure

| Fact | Tag | Source |
|---|---|---|
| Private couriers handled 3,718,961 domestic parcels in Jul-Sep 2026 and Posta 592,565. Quarter-on-quarter moves are noisy; on comparable quarters the market is flat over two years (R1.1). | V | S14, T1 |
| Private couriers delivered 3.01m parcels in Q2 2025, +9% on the prior quarter (implies about 2.76m in Q1 2025). Another outlet gives 3.06m for the same quarter. | V (3.01m) / R (3.06m) | S12, S13 |
| Full-year 2025 domestic private-courier parcels about 14.4m; courier revenue KES 6.70bn in 2025 vs 6.28bn in 2024. | R | S12 and search summary |
| Employment in the courier/postal sector 6,736 at end June 2025, up from 6,387. | V | S12 |
| The Standard's July 2026 "3.9m, up 14.1%" is the Oct-Dec 2025 quarter (see R1.1). | V | S15, T1 |
| Private couriers handle about 17x more domestic parcels than Posta (CA data, mid-2025 report). | R | S16 |
| The official counts cover licensed couriers and Posta. Matatu-sacco parcels, informal riders and agent networks that are not licensed couriers are probably **not** in them. | I | S12, S91 |
| CA raided unlicensed courier operators in Aug 2025 and arrested nine, showing a large informal segment. | R | S91 |

### 1.2 Competitor and substitute table (Kenya)

Prices are what I could find. Most are third-party blogs; none is a confirmed current rate card. Weight bases are often unstated, so do not compare rows directly.

| Player / substitute | Model | Price found | Scale found | Notes and gaps | Tag | Source |
|---|---|---|---|---|---|---|
| **Easy Coach** parcel service | Bus company parcels, counter to counter, collect at destination office | Small envelope 300; large document envelope 350; 3D envelope 450; 26 kg+ priced separately (VAT included except heavy rate). A second comparison says none of Easy Coach, Mololine, Super Metro, 2NK publishes a rate card, and prices are set at the counter by weight, size, destination. The two claims conflict. | Not found | Parcels go on the same buses as passengers. | R | S24, S25 |
| **Mololine, Super Metro, 2NK** | Matatu/bus sacco parcels | No published rates found | Not found | Parcels dropped at any Mololine office; phone for rates. Super Metro and 2NK: nothing found. | R | S25 |
| **G4S Kenya** parcel | Courier, branch network | Example row: Nairobi to Athi River total KES 368 (base 288 plus fuel surcharge plus VAT); weight basis not stated. | Not found | Page dated Sep 2024. | R | S26 |
| **Fargo Courier (Wells Fargo)** | Courier, 141+ branches claimed | Example: Nairobi to Olkalau KES 480 total incl. VAT; weight basis not stated. | 141+ branches (claim) | Page dated Apr 2025. | R | S27 |
| **Posta Kenya** | State post; parcels, EMS, PO boxes, Mpost virtual address | Mpost individual price raised about 400% in Jul 2024 (to about KES 2,000/yr per one report); corporate from 400 to 9,450/yr. Reports on the individual figure differ. | 592,565 domestic parcels in Jul-Sep 2026 | Complaints of late and lost parcels and no formal recourse [R S89]. **No evidence of Posta smart lockers found.** Mpost reported 300,000 registered / 80,000 active (undated). | R | S14, S21, S22, S23, S89 |
| **Pick Up Mtaani** | Neighbourhood agent shops (kiosks, salons, phone shops); seller drops at an agent, buyer collects with an SMS code; pay on delivery added 2023; "Pochi" seller payout | Unofficial blog: KES 100-200 agent-to-agent in Nairobi; 200-400 Nairobi to other towns. No official price list found. | 150+ agents (app-store text); earlier 80+ points (2021). In 2023 only in Nairobi County and surrounds. | Founded 2020 by two Kenyatta University graduates. Commission per parcel, amount not given. | V (model) / R (prices, count) | S8, S9, S10, S11 |
| **Jumia Kenya pickup stations** | Marketplace-owned network, mostly third-party-run stations | Average rural delivery cost about KES 300 (company statement) | 300+ stations in 100+ towns, all 47 counties; 80%+ run by third-party partners (one source); about 60% of orders from rural areas (company report) | Company-reported. Jumia shut its food delivery in Kenya. No sign Jumia left Kenya. | V (300+, 100+ towns, 60%) / R (price, 80%) | S42, S43, S98 |
| **Bolt Send, Glovo, Uber/SafeBoda boda delivery** | On-demand motorcycles | No published flat price. One blog estimates about KES 300 per parcel for an on-demand courier vs about 180 for an in-house boda fleet; a failed first delivery costs 180-300. | Bolt Send orders +130% after adding motorcycles (Oct 2026 report) | Prices set per order by distance and demand. | R | S39, S40, S41, S97 |
| **Chui smart lockers** | Locker-to-locker courier with own sorting centre and vans | **KES 249 flat**, transport included | 134 sites listed (homepage says 100) | See R5. FoxPost supply unverified. | V | R5 |
| **Beba Beggie** | Storage lockers; also sells them | KES 20-50 an hour; monthly plans | 3 sites on its website; 7 sites reported for Nov 2023 | Office hours. The 76-locker report belongs to ParcelPoint (R5.2). | V | T26 |
| **ParcelPoint** | Storage and parcel lockers | Storage KES 50 + 5-20/hour; sending 100-300 | 3 sites | Exists; says lockers work without internet. See R5. | V | R5 |
| **Luggage-storage apps (Bounce, Stasher)** | Substitute for lockers in CBD | From US$4/day (Bounce); US$1.49/bag/day (Stasher) | n/a | Price anchor for "safe locked space" in the CBD. | R | search summary |
| **Seller's own rider / boda** | Instagram/WhatsApp seller dispatches a boda; rider phones buyer for location | Delivery price set by location; no figure found | Dominant for social commerce | The "default" substitute. | R | S35 |
| **Matatu to boda chain into CBD stalls** | Seller consolidates via matatu, boda carries into shared stalls; seller absorbs damage | n/a | n/a | | R | S35 |
| **Sendy** (collapsed 2023) | Logistics marketplace | n/a | $26.5m raised | See section 5 | V | S1 |
| **Copia** (collapsed 2024) | Agent-based rural e-commerce | n/a | about $123m raised | See section 5 | R | S4, S5 |

### 1.3 Social sellers, pay on delivery and payment habits

- Instagram is the shopfront, WhatsApp or DMs the sales desk, M-Pesa the payment layer; the seller hands the buyer's number to a boda rider who calls to ask where the buyer is. Delivery can be within two to three hours. [R S35]
- A Caribou Data / FDA study cited by Quartz: 92% of Kenyan SMEs use social commerce. A separate study reported by the Standard: 49% of Kenyans have bought via social media. Methods differ; do not combine them. [R S37, S38]
- Official Glovo cash-on-delivery path, as one customer describes it: pay a PayBill with the rider's ID as the account, not the rider's personal number. [V S29]
- Fraud heuristic from ESET: sellers who ask for a **personal M-Pesa number instead of a Paybill or Till** are a red flag; SMS-only payment trails give no independent receipt. [V S28]
- Fake-message apps that imitate M-Pesa confirmations are used against sellers [R S96]; fake "release fee" courier SMS and cloned courier sites are used against buyers [V S28].
- Mobile money subscriptions 53.4 million, +3.9% in Jan-Mar 2026 (CA figures quoted by ESET). [V S28]
- Trust is the stated barrier to online buying in surveys by a courier company (DHL) and the Star; both are commercial or press framing. [R S82, S84]

### 1.4 Estates, gates, CBD and campus

- After a string of home invasions by people posing as visitors in cars, estate managers were urged to tighten access (Sep 2025). Gated estates control who enters; a rider reaching the gate is where guards get involved. No source gives a general rule for delivery riders. [R S85]
- Syokimau residents' association linked boda operations to insecurity (Jul 2026). [R S86]
- Taxi drivers say they avoid some estates, especially at night. [R, old Standard piece]
- The CA found online marketplace adoption "slow" because of delivery cost, fragmented markets and unclear street and building naming; a separate figure says only 3.6% of customers waited for goods to be delivered. The second figure is unexplained, so low confidence. [R, search summary]
- Campus: only small student-run delivery ventures found (Moi University "Unimall"). No hostel-delivery data. **Gap.** [R S94]
- CBD luggage insecurity is the stated origin of Beba Beggie. [R S18]

---

## 2. Kenya: other relevant facts

- Bolt added motorcycle parcel delivery (Mombasa expansion, Sep 2025). [R S40]
- CA is consulting on postal/courier market structure (Sep 2025) and reports a "modernise Kenya's postal system" commitment (Oct 2025). Regulation of the parcel space may change. [R S92]
- Posta's May 2026 results credit growth in courier/parcel via EMS (Star, 15 May 2026); no locker mention. [R]
- Internet users: 23.4m, 40.5% penetration at end of 2025 (one source); e-commerce revenue estimates vary three-fold, US$762m (2024) to US$886m (2025) to US$2.66bn (2025). [R S73, S74, S75]

---

## 3. User-pain findings, tagged by persona

Personas: **RCP** recipient/buyer; **SEL** seller (social or SME); **RDR** rider/courier; **AGT** agent or shop host; **RUR** rural recipient; **HST** site host (estate, mall, landlord); **OPS** operator (us); **STU** student/young urban.

All rows are from news, blogs, a forum or company pages (see access limits). No row comes from X, Facebook, Instagram or Reddit.

| # | Persona | Pain finding | Tag | Source |
|---|---|---|---|---|
| 1 | RCP | Fake SMS says a parcel is held or a delivery was missed and asks for a small "clearance/redelivery fee" via a spoofed courier link. | V | S28 |
| 2 | RCP | Victims respond before checking because messages look authentic; the payment instruction is the conversion point. | V | S28 |
| 3 | RCP | SMS-only payment trails give no independent receipt, so fraud is hard to detect. | V | S28 |
| 4 | RCP | A Glovo rider asked the customer to send cash to the rider's personal number "for fuel or balancing", then faked a wrong-number call; the customer paid twice. | V | S29 |
| 5 | RCP | Fake discount shop pages offer laptops/phones with "pay on delivery"; the scammer buys the item from a real shop, which dispatches a boda unknowingly; the buyer pays the scammer. | V | S30 |
| 6 | SEL | In that scheme the real shop's rider arrives and the shop is never paid. | V | S30 |
| 7 | RDR | Fraudsters place real COD orders, send the rider to a secluded pinned spot and take the parcel; riders have been robbed or harmed. | V | S28 |
| 8 | RDR | A rider's killing in South B (Nov 2025) was linked by police and media to an online fraud group. | R | S32 |
| 9 | RDR | Logistics firms are said to be re-evaluating delivery zones and cash-handling rules after rider attacks. | R | S31 |
| 10 | SEL | Fake-message generator apps imitate M-Pesa confirmations shown to sellers. | R | S96 |
| 11 | RCP | Jiji handset swap: buyer inspects a working phone, leaves with a dummy; reported use of others' IDs to open accounts. (Blog source, garbled; low confidence.) | R | S33 |
| 12 | RCP | A Jiji car buyer paid KES 1.1m to a "lawyer's" account and never received the car. | R | S34 |
| 13 | RCP | Posta parcels are late (sometimes weeks), sometimes damaged. | R | S89 |
| 14 | RCP | No formal recourse when Posta delivers late, loses or damages a parcel. | R | S89 |
| 15 | RCP | Users on an expat forum say Posta tracking is poor and suggest insured shipping so a lost parcel can be refunded. | R | S87 |
| 16 | RCP | A courier's staff stopped answering calls after a parcel sat a week; a customs fee was demanded; compensation was refused. | R | S88 |
| 17 | RCP | A courier-company survey found over 20% of deliveries are normally missed, even for big retailers. | R | S15 (search summary of paywalled text) |
| 18 | RCP | Consumers face restricted courier operating hours and waiting for parcels. | V | S15 |
| 19 | SEL | Each failed delivery forces a return or redelivery; one blog prices a failed first delivery at KES 180-300. | R | S39 |
| 20 | SEL | On-demand courier about KES 300 per parcel vs about KES 180 with an in-house boda fleet. | R | S39 |
| 21 | SEL | Sellers move goods by matatu then boda into shared CBD stalls and pay for damage themselves. | R | S35 |
| 22 | SEL | Delivery price depends on the buyer's location, and the rider must phone to find the buyer. | R | S35 |
| 23 | SEL | Reconciling cash from many riders is slow and error-prone. | R | S82 (DHL) |
| 24 | SEL | Returns are the least satisfying part of buying online in a study of Kenyan shoppers. | R | search summary (DOAJ paper) |
| 25 | SEL | Delivery fees and limited options for sending goods hurt SMEs. | R | S9 |
| 26 | SEL | Mpost price hikes (individuals about +400%, corporates 400 to 9,450 a year) raise the cost of a postal address. | R | S21, S22 |
| 27 | RUR | Rural last mile is the costliest stage; poor roads and no standard addresses cause wasted trips. (DHL, commercial interest.) | R | S83 |
| 28 | RUR | Jumia's logistics head puts average rural delivery cost at about KES 300. | R | S43 |
| 29 | RUR | In some rural towns delivery takes two to four days depending on distance to a pickup station. | V | S42 |
| 30 | RUR | Older rural residents are often unfamiliar with e-commerce platforms. | R | search summary (Star, Sep 2025) |
| 31 | RUR | CA report: unclear street and building naming slows marketplace adoption. | R | search summary |
| 32 | AGT | Agents earn a commission per package collected; the amount is not disclosed, so economics cannot be assessed. | V | S8 |
| 33 | AGT | The agent layer is one of the places where fake courier SMS fraud is felt. | V | S28 |
| 34 | RCP | Before 2023 Pick Up Mtaani buyers waited for an SMS and had no live tracking; payment was upfront. | V | S8 |
| 35 | RCP | Pick Up Mtaani was Nairobi-only in 2023. | V | S8 |
| 36 | HST | Gated estates tightened entry after impostor-visitor home invasions. | R | S85 |
| 37 | HST | Residents link boda operations to insecurity (Syokimau). | R | S86 |
| 38 | RDR | Taxi and ride-hail drivers avoid some estates, especially at night. | R | search summary |
| 39 | RCP | CBD commuters had no safe short-term place to leave bags, which created a locker market. | R | S18 |
| 40 | RCP | Beba Beggie lockers need a smartphone, "like using an ATM". | R | S18 |
| 41 | OPS | Evening outages: Wednesday evening was the likeliest outage window in 2025. | R | S67 |
| 42 | OPS | March 2026 rains caused blackouts reported at 6-24 hours; one report says 4.5m households (figure unverified). | R | S69 |
| 43 | OPS | Several nationwide blackouts occurred 2020-2024, attributed to technical failures. | R | S66 |
| 44 | OPS | Reserve margin down to 3.3% exposes the country to blackouts during plant maintenance. | R | S68 |
| 45 | OPS | Estlands (Nairobi) businesses carry heavy costs from outages. | R | S95 |
| 46 | RCP | Pay-on-delivery change problems: Glovo riders carry pre-counted small notes to avoid failed deliveries. (Reported for a non-Kenyan market.) | R | search summary (DHL) |
| 47 | STU | Student-run delivery ventures exist because no formal campus option was found. | R | S94 |
| 48 | SEL | Social sellers pay roughly KES 5-40 per ad click, so repeat failed deliveries wipe out margin. (Citizen figure; margin link is my inference.) | R / I | S35 |
| 49 | RCP | Trust, not price, is named as the main barrier to online shopping. (Commercial and press framing.) | R | S82, S84 |
| 50 | RDR | Unlicensed courier operators exist and attract CA raids. | R | S91 |

**Count: 50 findings** (23 verified, 27 reported or mixed).

---

## 4. Other African markets

| Market | Operator | Model | Scale | Pricing | What worked / lessons | Tag | Source |
|---|---|---|---|---|---|---|---|
| South Africa | **Pargo** | Click-and-collect at existing shops (pickup points), retailer integrations | "4000+" (own site); about 4,000 (2023); 3,500 (ITWeb); 3,000 (2021) | Not found | Existing retail as hosts; Takealot runs its own smaller network (about 80 points, unclear date) | R | S44, S45 |
| South Africa | **pudo (The Courier Guy)** | Smart lockers, locker-to-locker | See R10 (2,500+ locker locations, Nov 2026) | Secondary: R59-R248 locker to locker; windows reported 36 h to 3 days | Courier's delivery arm; rollout paused in load shedding (reported) | R | S46, T42 |
| South Africa | **Bob Box** | Lockers, PIN collection | Not found | Not found | PIN-based opening | R | S93 |
| Nigeria | **Fez SafeLocker** | Lockers at fuel stations, malls (Lagos, Abuja) | Launched 10 Jan 2024; a handful of sites; Circle Mall added Apr 2025 | Launch fee N999; site later says free within Lagos/Abuja and N2,000 from other states to Lagos/Abuja lockers | Fuel stations: footfall, CCTV, lighting, long hours. OTP pickup; dashboard, app, WhatsApp or API | R | S49, S50 |
| Nigeria | **SmartParcel** | Plans 5,000 lockers in 12 African cities by 2027 | Plan only | OTP access | Plan, not result | R | S93 |
| Nigeria | GIG, Kwik pickup hubs | not found | not found | not found | **Gap**: no usable source | - | - |
| Egypt | **Pargo Egypt** | Pickup points at Fawry, Circle-K, Basata stores; "Cash on Collection" | 150-point pilot, 500+ at launch (Oct 2024); $4m funding; target 7,000 points by 2026 (unmet or unverified) | Not found | Cash-based economy; Noon as client | R | S51 |
| Egypt | **Mylerz, Bosta, Aramex** | Courier; Mylerz uses Fawry (250,000+ agents) to deposit COD cash | Aramex had more than double the volume of the next entrants combined (older source) | n/a | COD preference persists; NORBr: 57% of e-commerce transactions in cash in 2022. No Egyptian lockers found. | R | S52, S53 |
| Rwanda | **Nisawa, Vanoma, Vuba Vuba** | Landmark-based map in Kigali; local delivery platforms | Not found | n/a | Landmarks (businesses, churches) used as addresses because formal addressing is missing | R | S54, S55 |
| Ethiopia | Eshi Express | Urgent last-mile | n/a | n/a | One mention only; little else found | R | search summary |
| Ghana | none found | - | - | - | Only a 2016 article found; **gap** | - | - |
| Morocco | Jumia Logistics | Jumia reports about 3,000 pickup stations across 11 markets | 3,000 | n/a | No lockers found | R | search summary |
| Pan-African | **Jumia** | Pickup stations via about 600 mostly small last-mile partners | 3,000 stations, 11 markets | n/a | Asset-light partner model | R | search summary |

**Transferable pattern in Africa**: lockers or points placed in existing high-footfall, guarded, powered sites (fuel stations, malls, shops); short pickup windows; OTP/PIN access; cash-on-collection where cash dominates.

---

## 5. Why earlier attempts failed

| Attempt | What happened | Causes stated or inferred | Lesson for EasyLocker | Tag | Source |
|---|---|---|---|---|---|
| **Sendy** (Kenya) | 10% layoffs Jul 2022; 54 laid off and "Supply" product closed Oct 2022; left Nigeria Feb 2023; ran out of funds mid-2023; asset sale; administration Sep 2023. $26.5m raised. | Targeted $100m in 2022, got a fraction from MOL PLUS; talks at $40-60m valuation (earlier over $80m) fell through when an investor backed out; B2B e-commerce companies "ran into operational costs and marginal customer pricing" (TechCrunch's phrase); multiple pivots; small buyer pool for assets. | Do not depend on one funding round. Customer pricing too low to carry operating cost. Avoid multi-product pivots. | V (TechCrunch) / R (rest) | S1, S2, S3 |
| **Copia** (Kenya) | Cut operations and 350 staff Jul 2023; closed Uganda; rolled back Nigeria/Ghana/South Africa/Mozambique plans; $20m raise Dec 2023; administration May 2024 (KPMG); 1,000+ laid off; liquidation Jul 2024. About $123m raised, never profitable. | Could not raise capital on terms acceptable to all stakeholders; years of losses; couldn't make payroll; expansion before unit economics. | Same: cash burn plus geographic expansion before per-parcel margin was proven. Agent-hub model needs dense demand per agent. | R | S4, S5, S6, S7 |
| **Jumia food** (Kenya and 6 markets) | Food delivery shut. | Date unclear. | Product breadth beyond core is a risk. | R | search summary |
| **Posta Mpost** | Virtual postal address, SMS alerts; price rises of 400% (individuals) and over 2,000% (corporates) in Jul 2024. | Price as friction; Posta competes with couriers handling 17x its domestic parcels. | A state-style product with weak service and price shocks loses to private networks. | R | S16, S21, S22 |
| **Smartbox, QikPod (India)** | Smartbox began 2016 with 12 terminals at Delhi metro stations and business centres; QikPod had $9m from Accel, Flipkart, Delhivery. Current status of both not confirmed. | Not established. | Do not infer failure. Smartbox now reported working with a private bank. | R | S56, S58, S57 |
| **Locker startups in Kenya** | Beba Beggie operating; Chui launched Jul 2026. No Kenyan parcel-locker failure found. | n/a | Too early to know. Chui's utilisation numbers are the thing to watch. | R | S15, S17, S18 |
| **Pickup networks that stalled** | Pargo Egypt target of 7,000 points by 2026 unverified. | n/a | Treat targets as aspirations. | R | S51 |

**Common causes (inferred from the above)**: (1) capital-hungry models before margin per parcel was proven; (2) thin pricing against high operating cost; (3) geographic and product expansion too early; (4) reliance on agent or partner density that did not exist; (5) no control over hosts' behaviour. For lockers add: (6) utilisation per compartment; (7) host site rent and security; (8) hardware downtime from power and connectivity.

---

## 6. Comparable markets and what transfers

| Market | Findings | Transfers to Kenya? | Tag | Source |
|---|---|---|---|---|
| **India** | Smartbox (2016, Delhi metro) and QikPod; India Post pilot in Kolkata with SMS OTP; Blue Dart with India Post "digital parcel lockers" in post offices (Nov 2023), built with Podrones. | OTP by SMS; lockers in public-service buildings; partner with the national post (Posta is weak, so lower priority). | R | S56, S57, S58 |
| **Indonesia** | Mall lockers (Jakarta, 2023-24); J&T and SiCepat investing; convenience-store pickup (Indomaret, Alfamart) broader than lockers; Rakuten: 19% of Indonesian shoppers used collection points (2021). | Retail-chain pickup beats lockers on coverage; lockers need host chains. | R | S60, search summary |
| **Philippines** | LBC "Cash on Pickup" at branches (1,400 or 1,600 depending on source); DHL added 155 collection points in 2022. No lockers found. | Pay-at-collect in existing branch networks. | R | S62, S63 |
| **Vietnam** | Lazada/Ilogic locker pilot 2019; Viettel Post builds platform with partners for last mile; VietnamNet projects demand for 24,200 devices by 2029. | National post can partner; demand projections are forecasts. | R | S61 |
| **Malaysia, Singapore** | Rakuten 2021: 50% of Singaporean and 38% of Malaysian shoppers had used collection points. | Adoption rises with density. | R | S60 |
| **Brazil / LatAm** | Mercado Libre bought Kangu (2021): 5,000 delivery points in 700 cities across Brazil, Mexico, Colombia; "places" are ordinary shops with partner logos; about 4,000 Mercado Livre points plus 11,000 Correios agencies cited (date unclear). Clique Retire could not be found by name. | Neighbourhood-shop network with marketplace anchor; same pattern as Jumia and Pick Up Mtaani. | R | S59 |
| **Seattle (US) residential lockers** | Median time-to-pickup 4.2 h; mean 12.5 h; 84% within 24 h; 99% within a week. | Different context; use only for shape. | R | S80 |

**What transfers**: hosts with existing foot traffic and security; very low entry price per parcel; short free storage then returns; SMS/OTP; integration with one large anchor customer (a marketplace); COD converted to "pay at collection".

---

## 7. Constraints that shape design

### 7.1 Power
- Outages are frequent and unevenly timed; Wednesday evenings were the likeliest slot in 2025 [R S67]; March 2026 blackouts ran 6-24 hours [R S69]; reserve margin about 3.3% [R S68]. Wind and solar plants lack battery storage [R S68]. The Energy Ministry is encouraging commercial solar plus storage for buildings [R S69].
- No source found for outage hours per year at the site level. **Gap**; use KPLC SAIDI/SAIFI if obtainable.

### 7.2 Connectivity
- Population coverage: 2G 98%, 3G/4G about 97-98% (CA statement Mar 2024; Safaricom 2022) [R S70, S72]. Geographic 3G/4G coverage only 56.3% of land area (2021-22) [R S71]. 5G about 30% of population per one CA item (undated) [R].
- A large section of the population still uses 2G feature phones (Safaricom statement); no percentage found [R].
- No USSD usage share found. USSD works on every handset [R S93 search summary].

### 7.3 Identity, KYC, data protection
- SIM registration rules in force 30 May 2025 require original ID; proxy registration banned except parents for minors; operators must follow the Data Protection Act 2019 [R S76, S77]. A phone number is therefore a reasonably identity-linked handle, but numbers are recycled; confirm before relying on it.
- Huduma card (national digital ID) was ruled unconstitutional in Oct 2021 pending safeguards [R S76]. Do not build on Huduma.
- No source found on KYC thresholds for locker use. Recommend phone-first, ID optional.

### 7.4 M-Pesa Daraja patterns
First written from third-party notes; now checked against Safaricom's documentation. Field-level detail is in [research 11](11-provider-integration-dossier.md), section 1.

- C2B: register validation and confirmation URLs per shortcode. With External Validation enabled, M-Pesa holds funds, calls your validation URL, you accept or reject; if your URL is unreachable the registered `response_type` (Completed or Cancelled) decides. Confirmation arrives after completion. Validation is off until Safaricom enables it, must be answered within about 8 seconds, and the payer's phone number arrives **masked**. [V, research 11]
- Daraja callbacks are not signed, so deduplicate on transaction ID and verify by other means (IP allowlist, Transaction Status query). [R S64]
- Reversal API covers C2B, not B2C; asynchronous; identified by M-Pesa receipt ID and shortcode; result via callback URL. [V, research 11] That the amount must equal the original is a third-party claim Safaricom's page does not state. [R S64]
- Safaricom says a customer reversal update is shared within 2 hours; reversal does not refund transaction cost. [R S65]
- Limits: KES 250,000 per transaction, KES 500,000 a day. STK push and B2C details are in research 11. [V]
- **Not found**: the reversal time window, whether partial reversals are allowed, B2C rules for COD remittance. Ask Safaricom before design freeze.

### 7.5 COD remittance
- Pick Up Mtaani lets sellers withdraw collected funds via "Pochi". [V S8]
- Mylerz uses Fawry agents to deposit COD cash in Egypt. [R S52]
- Reconciling riders' cash is slow and error-prone. [R S82]

### 7.6 Permits, rent, duty and fabrication
- Nairobi's Tariffs and Pricing Policy 2025-2030 reportedly sets a baseline of KES 844 per square metre of commercial space under the Single Business Permit and KES 24,539 a year for outdoor advertising per premise; unconfirmed against gazette [R S79]. Unified Business Permit combines business, fire, health, advertising licences. A 2013 schedule lists a kiosk charge and a "light or temporary construction under 5 sq.m" category (likely superseded).
- **No site-rent norm found** for kiosks or lockers.
- Import duty: EAC bands 0/10/25/35%; a courier site cites 25% finished goods, 16% VAT, 2.5% IDF, 2% RDL; confirm HS code with KRA. [R S78]
- No Kenyan locker unit cost found. Chui used Hungarian hardware [R S15]. Beba Beggie builds locally (a mechatronics engineer's IoT design) [R S19].

### 7.7 Vandalism and guards
- Fez places lockers at fuel stations with real-time CCTV [R S49]. No vandalism statistic found for Nairobi lockers.

---

## 8. Design requirements for emerging markets

Each requirement cites evidence rows (finding numbers `#` from section 3, sections, or sources).

| # | Requirement | Evidence |
|---|---|---|
| D1 | **Offline pickup**: a pickup code must open the door with no backend call (signed, time-boxed, locker-verified), with a mechanical or battery-backed fallback. | #41-45; 7.1; 7.2 |
| D2 | **Keypad entry on the locker** (no smartphone needed): phone number last digits plus code, or code alone. | #40; 7.2 |
| D3 | **USSD flow** (`*xyz#`): check parcel, get code, pay, resend. Works on every handset. | 7.2; S93 |
| D4 | **SMS as primary channel**, short, English and Swahili; app and WhatsApp secondary. | #1, #30; 7.2 |
| D5 | **M-Pesa payment of the operator's fee before the door opens** (prepaid parcels only at launch; goods inspection per R3). | #4, #5, #7; R3 |
| D6 | **Server-side confirmation only**; never trust a screenshot or forwarded SMS. Show on-screen "payment confirmed" before the door opens. | #3, #10 |
| D7 | **Official payment channel only**: Paybill/Till shown in every message; staff and riders never take payment to a personal number. | #4; S28 |
| D8 | **Daraja C2B with validation URL**; define `response_type` for outages; dedupe on transaction ID; verify callbacks by source and Transaction Status. | 7.4 |
| D9 | **Reversal design**: refunds via Reversal API only; avoid refunds by letting the same payment re-open the door; log receipt IDs; expect non-refunded fees. | 7.4 |
| D10 | **Agent-assisted lockers**: an attendant (shop, guard, kiosk owner) can help with codes, hold overflow and accept returns; paid commission per handled parcel. | #32, #33; S8; S42 |
| D11 | **Guard override** with separate permission, reason, time box, alert, and daily report. | #36, #37; plan H23 |
| D12 | **Phone-first identity**: recipient identified by phone number; national ID optional and only for high-value COD or business accounts; ID type behind a registry. | 7.3 |
| D13 | **Landmark/site addressing**: sellers and recipients choose a locker by name and landmark, not street address. | #31; S54 |
| D14 | **No cash at the locker.** Item money goes from buyer to seller directly at launch; platform collection only with a licensed partner. | #7, #23; R4 |
| D15 | **Deferred:** COD remittance to sellers (B2C) until Safaricom consent and Central Bank authorisation, or a licensed partner, exist. | R4 |
| D16 | **Safe rider handover**: rider drops at a known locker site (guarded, lit, CCTV) instead of going to an unknown pinned location. | #7, #8, #9 |
| D17 | **Anti-phishing messages**: fixed sender ID, fixed phrase, no links asking for fees, a "verify by USSD" step; publish how EasyLocker will never ask for money. | #1, #2 |
| D18 | **Battery backup of at least 24 hours** for lock, controller, modem; optional solar. | #42 |
| D19 | **Fail-state for doors on power loss decided per site**: mechanical key held by named custodian; audited use. | #11 guard; 7.1 |
| D20 | **Dual connectivity**: GSM modem plus optional Wi-Fi; 2G fallback; IoT SIM with remote dashboard. | 7.2; S19 |
| D21 | **Heartbeat tolerance**: do not flag a locker as faulty on short outages; classify "grid down, on battery". | #41-45 |
| D22 | **Short pickup window** (default 48-72 h; configurable), grace on outage and on payment failure. | S46, S81 |
| D23 | **Low-entry price** per parcel for the sender (pudo R50 benchmark); transparent fee in KES. | S46; S11 |
| D24 | **Multi-carrier intake**: any courier, matatu sacco counter or rider can drop with a simple scan or code; matatu-to-locker for upcountry flows. | #21; S24, S25 |
| D25 | **Seller onboarding without integration**: WhatsApp or web link to create a shipment, no API required. | S35, S37, S38 |
| D26 | **Seller payout visible and quick** to build trust. | S8 |
| D27 | **Site host agreement**: hosts get a per-parcel share; guarded 24-hour sites preferred (fuel stations, malls). | S49; 7.7 |
| D28 | **Rural pickup point mode**: the same software on an agent shelf (no locker) for towns where a locker is not justified. | #27-30; S42 |
| D29 | **Returns and unclaimed flow** run through agent or courier with a defined fee. | #24; plan H27 |
| D30 | **Fit/size tiers** that match typical social-commerce items (clothes, phones, shoes); few compartment sizes. | S35 |
| D31 | **Low-literacy UI**: large icons, Swahili, voice or short text; no long forms. | #30 |
| D32 | **Remote monitoring** and photo events to catch tamper or theft. | S19; 7.7 |
| D33 | **Data minimisation** under the Data Protection Act; retention schedule. | 7.3 |
| D34 | **Trust signals**: licence/registration display, CA complaint channel, tracking page. | #14, #15, S89 |
| D35 | **Fake-order defence**: COD parcels require sender verification and, above a threshold, prepay or deposit. | #5-#7 |

(35 requirements.)

---

## 9. Go-to-market

### 9.1 First cities

| City | Parcel demand signal | Competition | Pros | Cons | Verdict |
|---|---|---|---|---|---|
| Nairobi | Largest e-commerce and courier concentration | Chui (134 sites listed), ParcelPoint, Beba Beggie, Pick Up Mtaani, Jumia | Density; hosts; payment habit | Most contested; fleet ownership does not pay yet (R6) | Pilot with an anchor customer |
| Mombasa | Bolt Send added motorcycles there | Bolt, Posta | Second city; tourism, port | Thinner data | Second wave |
| Kisumu, Nakuru, Eldoret | Pick Up Mtaani expanding (unofficial blog) | Fewer | Less competition | Lower volume; weaker power | Third wave; agent mode |

(Verdict column is my judgement [I]; city volumes were not found.)

### 9.2 Site types

| Site type | Why | Risk | Evidence |
|---|---|---|---|
| Fuel stations | Long hours, CCTV, lighting; Fez model | Host margin; fire rules | S49 |
| Malls | Footfall, parking, guards; Garden City hosted lockers (one report) | Rent, exclusivity | S18 |
| Apartment estates and gated communities | Doorstep substitute; guards and associations | Association approval; guard policy varies | S85 |
| Universities | Young online shoppers; hostel delivery hard | No data found | S94 |
| Matatu sacco offices and bus stations | Parcels already flow there; Easy Coach etc. | Hours; sacco cooperation | S24, S25 |
| CBD buildings | Commuter flows; luggage lockers prove demand | Rent; permits | S18 |
| Post offices | Posta wants modernisation | Slow partner | S14, S92 |
| Safaricom shops, pharmacies, supermarkets | Trust and footfall | Not researched | - |

### 9.3 Partners

| Partner | Role | Why | Risk |
|---|---|---|---|
| Pick Up Mtaani | Agent network, or competitor | 150+ agents; pay on delivery; sellers | Overlap |
| Jumia Kenya | Anchor customer for pickup | 300+ stations; mostly third-party run | Wants own network |
| Couriers (Fargo, G4S, Speedaf) | Fail-over for missed deliveries | Over 20% missed | Margins |
| Posta | Regulator-friendly partner | National footprint | Slow; weak service |
| Chui | Competitor | Holds many forecourt and mall sites (R5.1) | Channel conflict |
| Safaricom (M-Pesa, Mpost) | Payments; Daraja | Essential | Platform dependency |
| Social-seller tools (e.g. Chpter) | Seller onboarding | Seller reach | Small |

(Ranking is my judgement [I].)

**Suggested sequence [I]**: (1) one Nairobi estate/mall cluster with 10-20 social sellers; (2) fuel-station sites; (3) a marketplace pilot; (4) agent mode in a second city.

---

## 10. Demand estimate

### 10.1 Volume arithmetic [I from V S14]

| Item | Figure |
|---|---|
| Formal domestic parcels per quarter (Jul-Sep 2026) | 3,718,961 private + 592,565 Posta = 4,311,526 |
| Per day (92 days) | about 46,900 |
| Per year (x4) | about 17.2m |
| Nairobi share | unknown; assume 50-60% [I] gives about 8.6-10.3m/yr |
| 2% national share | about 345,000 parcels/yr, about 945/day |
| Compartments needed | Superseded by R6: break-even and payback per 24-door unit |
| Revenue per unit | Superseded by R6 |

Sections 10.1 and 10.2 are superseded by R1, R2 and R6.

### 10.2 Growth
- Superseded by R1: on comparable quarters the official market is flat (3.71m to 3.72m, Jul-Sep 2024 to Jul-Sep 2026).
- E-commerce revenue growth estimates 15-20% a year [R S73, S75].

### 10.3 First ten customer types and willingness to pay [I unless noted]

| # | Customer | Need | What they might pay | Evidence for need |
|---|---|---|---|---|
| 1 | Instagram/WhatsApp fashion and electronics sellers (Nairobi) | Cut failed deliveries and rider cost | KES 50-100 per parcel (below KES 180-300 failed-delivery cost) | #19, #20, S35 |
| 2 | Pickup-network operators (Pick Up Mtaani type) | After-hours capacity | Revenue share | S8, S10 |
| 3 | Couriers (Fargo, G4S, Speedaf) | Failed-delivery fallback | KES 50-100 per parcel | #17 |
| 4 | Marketplaces (Jumia, Kilimall) | Pickup in towns and estates | Per-parcel fee below station cost | S42 |
| 5 | Estate and apartment associations | Secure gate-side receiving | Monthly service charge | #36 |
| 6 | Malls and fuel stations | Footfall | Receive revenue share | S49 |
| 7 | Universities | Student parcels | Campus contract | S94 |
| 8 | Matatu saccos | After-hours collection for upcountry parcels | Share | S24 |
| 9 | Banks and fintechs (card, document pickup) | Collect cards and documents | Per item (Smartbox bank case) | S57 |
| 10 | Pharmacies and telcos | Reserved item pickup | Per item | not researched |

None of these prices is observed; they are hypotheses to test in interviews.

---

## 11. Numbers for simulation

| Parameter | Value | Tag | Source / note |
|---|---|---|---|
| Kenya formal domestic parcels, Jul-Sep 2026 | 4.31m per quarter, about 46,900/day | V + I | S14 |
| Private-courier growth | about 0% on comparable quarters, Jul-Sep 2024 to Jul-Sep 2026 | V | R1 |
| Share of Nairobi in parcels | 50-60% (assumption; calibrate) | I | none found |
| Plan's current planning figure | 50,000/day for the operator | - | Equals the national total; replace with 500-5,000/day in year 1-3 |
| Pickup delay (reference shape) | Seattle residential lockers: median 4.2 h; mean 12.5 h; 84% within 24 h; 99% within 7 days | R | S80, single building, US |
| Pickup delay for Kenya | No data. Suggested start: log-normal, prepaid median 6-12 h; COD median 18-30 h; 10-20% of COD uncollected by 72 h | I | calibrate with pilot |
| Storage windows | pudo 36 h; InPost 72 h | R | S46, S81 |
| Failed/missed delivery rate (home delivery) | over 20% (R); Jumia group cash-on-delivery failures 25% of gross orders in 2025 (V) | R / V | S15, R3 |
| Cost of a failed delivery | KES 180-300 | R | S39 |
| COD share | Kenya: not found. Egypt: 57% of e-commerce transactions in cash, 2022 | R | S53; use 40-70% as sensitivity range [I] |
| Fraud/failed COD refusal | not found | - | gap |
| Grid outage: hours per event | 6-24 h in major events (March 2026) | R | S69 |
| Grid outage: frequency | national FY2025/26: 13.16 h and 3.91 interruptions per customer a month; long-tail events several hours to a day | V | R7 |
| Site-level outage minutes | not found; suggested sensitivity: 2-6 h/week short cuts plus 1-3 multi-hour events per year | I | calibrate |
| Connectivity | 2G 98%, 4G about 97% of population; geographic 3G/4G 56.3% of land area | R | S70, S71 |
| Sites that lose GSM in basements or kiosks | not found; assume 5-15% of sites [I] | I | calibrate |
| Locker use | 0.3-0.5 parcels per door a day planning band; 0.8-1.2 upside | I | R6.7 |
| Beba Beggie usage (luggage) | 3,000 hours over 700 sessions across 7 sites to Nov 2023 | R | S19 |
| Pick-Up Mtaani agent-to-agent price | KES 100-200 Nairobi; 200-400 intercity | R | S11 |
| Rural delivery cost | about KES 300 | R | S43 |

---

## 12. Changes this implies for `docs/IMPLEMENTATION_PLAN.md`

| Plan item | Change | Reason |
|---|---|---|
| **D1 Market** | Default to Kenya, KES, English and Swahili. Keep the identifier registry. Add Kenyan ID types and KRA PIN for business clients; Romanian CNP/CUI become one optional validator. Phone number is the primary recipient handle. | 7.3 |
| **D3 `refundable_value`** | Keep `cod_amount` in the model but disable platform COD at launch; no remittance ledger until a licensed partner exists. Pay-on-delivery is an attended-point capability paid to the seller. | R3, R4 |
| **D4 Locker hardware** | Replace "online-only pickup in v1" with **offline-capable keypad pickup using pre-synced grants** (research 04, section 2.3). Add keypad as first-class input. | D1, D2, D18; R7 |
| **D5 Payment gateway** | Replace the Stripe stand-in with **M-Pesa Daraja** (STK push, C2B, Reversal) for the operator's own fee only. B2C later. Keep the port and the fake. | 7.4, R4 |
| **D6 First mile** | Add matatu-sacco counter and rider intake as first-mile options; allow multi-carrier drop. | D24 |
| **D7 Tenancy** | Add an "agent/host" role (custodian) with limited rights. | D10, D27 |
| **D10 SMS/email** | SMS first; add a USSD gateway as a port; sender-ID rules. | D3, D4, D17 |
| **H22 rotating QR** | Add non-smartphone alternatives (keypad, USSD code); QR stays as an option. | D2, D3 |
| **H23 manual override** | Name the role "site custodian/guard"; mechanical key custody, audited use, daily report. | D11, D19 |
| **H24 pay then unlock** | Keep. Add validation-URL fallback behaviour and Daraja callback hardening (no signature). | D5, D8 |
| **H40 volumes** | Plan for 3-5 pilot sites and a few hundred parcels a day in year 1; keep 500-5,000 a day as a design load and 50,000 as a stress test. | R2, R6 |
| **H43 time zones** | Single zone (EAT) in v1; keep the field. | - |
| **C06 locker loses network** | Do not mark FAULT on short outages; distinguish "on battery", "grid down", "no GSM". Pickups still work offline. | D1, D21 |
| **C10 gateway down at locker** | Add: if payment cannot be confirmed, queue and let sender choose prepay. | D5 |
| **C12 SMS provider down** | Add USSD "get my code" as a fallback. | D3 |
| **C17 courier offline** | Extend to riders and agents; add fake-order defences for COD. | D16, D35 |
| **New chaos rows** | Fake M-Pesa message presented to custodian; personal-number payment request; phishing SMS using our name; rider lured to a secluded drop; grid outage 24 h; GSM loss at a basement locker; sender fakes COD order. | #1-#10 |
| **Pricing** | Configurable `pricing_policy`; a locker fee below KES 150 does not pay on own hardware (R6). Return fee; agent commission. | R6 |
| **Contracts (P11, P29)** | Site host share per parcel; host guard obligations; outage and vandalism clauses. | S49 |
| **Data model** | Add `custodian`, `agent_handling` event, `offline_code_batch`, `locker_power_state`. `cod_remittance` only once licensed. | D10, D15, D21 |
| **Out of scope** | Keep Stripe/card out. Add: Huduma ID, cash handling in lockers, locker-to-locker. | 7.3 |
| **Milestone M2** | "M-Pesa paid pickup and reversal handling"; COD remittance moves to a later milestone gated on licensing. | R4 |
| **Competition** | Confirm Chui and ParcelPoint sites, prices and use by visit (R8.6). | R5, R8 |

---

## 13. Open questions that need a human

1. Read X, Facebook seller groups, Instagram comments, TikTok and Reddit directly; this research could not.
2. Ask Safaricom for the reversal window, rate limits and tariff. The API documentation and payment limits have been read (research 11).
3. Visit Chui, ParcelPoint and Beba Beggie; count compartments in use (checklist R8.6).
4. Obtain KPLC outage statistics and site-level outage logs for candidate hosts.
5. Obtain County permit rules and rent quotes for specific sites.
6. Get unit quotes for imported and locally fabricated locker cabinets; confirm HS code with KRA.
7. Interview 15-20 social sellers (R8.1) and bring back the five numbers in R8.8.
8. Get legal advice on third-party funds and licensing before any money flow beyond the operator's own fee (R4).

---

# Revision 2 sections

Tags as in section 0: **[V]** page or document opened, **[R]** search summary or secondary only, **[I]** my arithmetic or judgement. New sources are `T##`, listed in R11. Where these sections disagree with sections 1-13, **these win**.

## R1. Regulator series (Communications Authority of Kenya)

Read from the quarterly Sector Statistics Reports themselves [V T1]. Financial year runs July-June; latest restatement used.

### R1.1 Quarterly series

| Quarter | Private courier: domestic parcels | Domestic letters | Intl parcels out / in | Posta: domestic parcels |
|---|---|---|---|---|
| Oct-Dec 2023 | 1,451,307 | 288,233 | not reported | not reported |
| Jan-Mar 2024 | 1,797,398 | 373,293 | not reported | not reported |
| Apr-Jun 2024 | 1,911,237 | 415,818 | 1,123,856 / 897,276 | 142,363 (equals an annual figure; doubtful) |
| *series break* | | | | |
| Jul-Sep 2024 | 3,712,537 (first printed 9,116,737) | 962,411 | 141,668 / 729,834 | 542,325 |
| Oct-Dec 2024 | 3,706,664 | 813,741 | 22,927 / 206,369 | 641,262 |
| Jan-Mar 2025 | 2,762,007 | 764,948 | 24,638 / 194,148 | 161,331 |
| Apr-Jun 2025 | 3,365,968 (first printed 3,012,791) | 770,896 | 24,809 / 187,802 | 141,932 |
| Jul-Sep 2025 | 3,438,959 | 883,278 | 27,619 / 134,185 | 113,874 |
| Oct-Dec 2025 | 3,923,635 | 796,578 | 25,083 / 150,625 | 108,348 |
| Jan-Mar 2026 | 3,683,993 | 636,566 | 17,221 / 190,097 | 102,890 |
| Apr-Jun 2026 | 3,371,364 | 912,480 | 19,275 / 244,545 | 667,978 |
| Jul-Sep 2026 | 3,718,961 | 695,842 | 16,694 / 261,632 | 592,565 |

- **The three press figures are different quarters, not a conflict.** 3.37m is Apr-Jun 2026; 3.72m is Jul-Sep 2026; the Standard's "3.9m, up 14.1%" is Oct-Dec 2025 (3,923,635 against 3,438,959 = +14.09%), printed two quarters late. [V/I]
- **Do not compute growth across mid-2024.** The jump from 1.9m to 3.7m and the collapse of international items look like a reporting break; the annual report cites low licensee compliance (48.9% in FY2024/25). [V/I]
- **On comparable quarters, the market is flat:** 3.71m (Jul-Sep 2024) to 3.72m (Jul-Sep 2026). Revision 1's "growing 9-10% a quarter" was wrong to present single quarters as a trend.
- FY totals, private domestic parcels: FY2023/24 7.84m; FY2024/25 13.19m; FY2025/26 14.42m (+9.3%, but the FY2024/25 base includes the unrevised quarter). [V]
- Posta's jump in Apr-Jun 2026 is attributed by CA to EMS items after an embargo lifted and a last-mile partnership, so it is probably not organic demand. [V]

### R1.2 What the statistic includes

- "Source: CA, Operators' Returns": items reported by **licensed** operators; e-commerce volumes are stated as included. Posta is reported separately. Unlicensed operators are out (96 received cease notices in FY2024/25). No response rate or imputation method was found. [V T1]
- October 2026 licence list: 55 international and 328 national courier licensees plus Posta. Roughly 80-90 national licensees look, **by name**, like saccos, shuttle or coach firms (2NK, Mololine, Super Metro and others), so bus parcels are in scope **if** those firms file. How many file is unknown. Boda and app platforms (Bolt, Uber, Little, Pick-Up Mtaani) also hold licences. A separate courier-hailing licence took effect on 29 July 2026. [V T2, T3] New courier regulations separately reportedly took effect on 20 September 2026. [R, research 11]

### R1.3 Revenue per parcel: cannot be derived

| Calendar year | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|
| National courier revenue, KES bn | 0.62 | 0.90 | 1.20 | 2.01 |
| International courier revenue, KES bn | 4.93 | 5.32 | 5.08 | 4.69 |

Revenue covers courier letters **and** parcels together. National 2025 revenue divided by all domestic items (16.7m) is about KES 120 (KES 88 for 2024). This is **not** a parcel price: the revenue and volume returns may come from different sets of operators, and the figure is far below published tariffs, so revenue is probably under-reported. [V/I] The CA data therefore gives no usable revenue per parcel.

## R2. Parcel movements outside the official count (Nairobi)

| Evidence | Figure | Tag / source |
|---|---|---|
| Matatu and bus parcels | **No published volume, revenue or office count found** (operator sites, sacco reports, press, NTSA, academic search) | gap |
| Pick Up Mtaani | 500 deliveries a day in Apr 2021 with 50+ drop points; website has claimed "1m+ packages" and "150+" points unchanged since at least Jan 2025; no current daily figure | V T4, T5 |
| Jumia | Group physical-goods orders 22.6m in FY2025 and 6.3m in Q3 2026; 76% of shipped packages via pickup stations (Q3 2026); Kenya order count not disclosed; Kenya about 15% of group physical-goods GMV | V (group), R (Kenya share) T6 |
| Bolt Send | Over 1 million deliveries in Kenya since Sep 2025 (company claim), over 95% in Nairobi (reported): about 2,700 a day | V / R T7 |
| Kilimall, Glovo, Uber, Little | No parcel volume found | gap |

**Estimate, parcels per day starting or ending in Nairobi** [I]:

| Component | Low | Mid | High | Method |
|---|---|---|---|---|
| Official domestic courier | 20,200 | 26,300 | 32,300 | 40,400 a day nationally x assumed Nairobi share 50 / 65 / 80% |
| Official international | 2,100 | 2,400 | 2,700 | 3,000 a day x 70 / 80 / 90% |
| Jumia not already counted | 0 | 1,750 | 5,600 | Kenya 7k-12k a day (from GMV share) x Nairobi 30-45%; 0 / 50 / 100% treated as extra |
| Bolt Send not counted | 0 | 2,000 | 6,000 | Same overlap rule |
| Pick Up Mtaani not counted | 0 | 1,500 | 6,000 | Assumed 1k / 3k / 6k current |
| Kilimall | 500 | 1,500 | 4,000 | Pure assumption |
| Matatu and bus, uncounted | 2,000 | 8,000 | 30,000 | **Pure assumption.** Cross-check only: 150-600 Nairobi parcel desks x 20-80 a day |
| Informal boda and sellers' riders | 3,000 | 15,000 | 50,000 | **Pure assumption** |
| **Total, rounded** | **28,000** | **58,000** | **137,000** | |

Only about 22,000-35,000 a day rests on measured counts, and even that needs an assumed Nairobi share. **The five-fold range is the finding.** Do not plan on the upper values. To narrow it: count parcels at a sample of CBD parcel desks for a week, and interview Pick Up Mtaani and two saccos.

## R3. Inspect before pay

### R3.1 Why Kenyans pay on delivery: not established

- No Kenyan source found that **measures** why buyers choose pay-on-delivery. "To see the goods first" is plausible and unproven. [I]
- CA satisfaction survey 2024/25 (e-commerce users, n=1,292): preferred payment mobile money 65.7%, cash on delivery 13%, card 10.2%, bank 8.3%. It mixes method with timing (paying by M-Pesa at the door may be counted as mobile money). Top e-commerce problems: delivery cost 43.6%, fraud 41.7%. [V T8]
- Jumia's filing says many customers lack a bank account or distrust online payment. [V T9]
- The competition regulator reports rising online-trade fraud complaints, with no count. [V T10]

### R3.2 How refusal is handled today

| Seller or platform | Pay on delivery | Inspect or refuse | Returns | Who pays the return | Tag |
|---|---|---|---|---|---|
| Jumia Kenya | Yes, some limits | May hand goods back unpaid; sealed items stay sealed | Start within 7 days, drop within 3; refund 2-7 business days after drop plus payment time | No fee stated on pages read | V T11 |
| Jiji "Safe Deal" | No: pays at checkout, held by a partner bank | 24-hour window after "delivered" | Defective or not as described; seller refunds within 5 working days | Not stated; a service fee may apply, usually seller-paid | V T12 |
| Pick Up Mtaani | Yes, agent collects | Terms silent on inspection or refusal | Uncollected after 3 days goes back; KSh 100 a day after 10; claims capped KSh 2,000 | Not stated | V T13 |
| Kilimall | No official option found | n/a | Accept return offer, return within 3 days | Not found (help centre needs login) | R |
| Glovo | Cash orders exist | not found | not found | not found (terms refused access) | R |
| Social sellers | Mix; deposits for made-to-order goods | informal | informal | informal | R |

**Failure rates.** Jumia reports failed deliveries of **25% of gross cash-on-delivery orders** in 2025, across nine countries, not Kenya, and including absent buyers as well as refusals [V T9]. **No Kenyan or reliable African refusal rate found.**

### R3.3 Designs that keep inspection with nobody present

| Design | Evidence it exists | Main failure modes [I] | Cost to seller [I] | Hardware |
|---|---|---|---|---|
| Pay, open, inspect, put back within minutes, refund after check | InPost lockers let a recipient open, start a complaint and put the parcel back (research 04, section 6.5); **no instant-refund version found** | Item swapped or partly removed; buyer takes goods and claims refusal | Return leg, handling, idle stock, swap losses | Door sensor, camera, weight cell |
| Return later at any locker | Omniva / SmartPosti code returns [R] | Used or swapped goods; slow refund | Return fee, locked capital | Return codes |
| Payment held, released on acceptance or timeout | Jiji Safe Deal [V] | False "problem" reports; dispute workload | Fee, delayed payout | None, but licensed partner |
| Weight and camera evidence | No locker example found | Same-weight substitute passes; camera cannot test function | Review time | Load cells, cameras, storage |
| Photo at drop plus tamper bag | Common dispute evidence [R] | Proves what was photographed only | A minute per parcel, bag | Seller phone |
| Attended point, open before paying | Jumia hand-back [V] | Agent skips the step; collusion | Agent fee, failed trip | Staffed point |

A warning from research 04: an automatic refund after a locker "return" was exploited in Warsaw (reported Sep 2026). **No refund should fire on a door-close event alone.**

### R3.4 Recommended default [I]

**At launch (no third-party money, see R4):**
1. **Lockers take prepaid parcels only.** The buyer pays the seller directly, before or at dispatch. The operator collects only its own fee.
2. **Pay-on-delivery parcels go to a staffed agent point**, where the buyer may open before paying and pays the **seller's** own Till, never the operator.
3. Lockers offer a dispute option: put back, close, file with photos; the compartment is held as evidence; a person decides; the seller refunds.
- Cost to seller: no escrow fee; return transport on a rejection (about KES 100-120 at agent-network prices [R]; at an **assumed** 5-25% rejection that is KES 5-30 per order if the seller bears all of them); the seller loses the "pay when you see it" sales that would not prepay (unknown share: measure it).

**Target once a licensed partner exists:** buyer pays into the partner's escrow; door opens; a 10-minute accept-or-put-back window (guess, to test); weight at drop and re-close; camera; seller photo and numbered tamper bag; release on acceptance or on an empty compartment; refund only after the returned item is checked. Adds an escrow fee (not quoted), payout delay, and swap losses that someone must be named to carry.

Publish exclusions (sealed, hygiene, food, software) before payment and limit repeat rejecters.

## R4. Payment costs

**Caveat first:** safaricom.co.ke returned 403, so **no official tariff page was opened**. Bands are mostly from one third-party site [V T14] and conflict in places. Confirm on a merchant agreement before pricing.

**Two constraints that change the design:**
- Safaricom's 2026 Lipa na M-PESA terms (clause 12.14) reportedly bar collecting, holding, settling or paying out **third parties' money** through a Till or PayBill without Safaricom's written consent and regulatory approvals. [R T15]
- The National Payment System Act 2011 s.12 requires Central Bank authorisation to act as a payment service provider; the 2014 regulations set core capital of KES 5m for electronic retail providers. [R T16] **Get legal advice before the platform holds sellers' money.**

### R4.1 Tariffs (KES)

| Item | Who pays | Amount | Tag |
|---|---|---|---|
| Till (Buy Goods) | Merchant; customer free | 0.55%, cap 200, free up to 500 since 7 Aug 2026 (was 200). Two third-party sources agree [V, research 11] | T14, T17 |
| PayBill 1-100 | nobody | 0 | V T14 |
| PayBill 101-500 | Buyer (Business Bouquet or Mgao) or operator (Customer Bouquet) | 5 (other sites say 7-8) | V / R |
| PayBill 501-1,000 / 1,001-1,500 / 1,501-2,500 | by option | 10 / 15 / 20 | V |
| STK push | no separate fee found | billed at the Till or PayBill underneath | I |
| B2C payout, two conflicting schedules A / B | operator | 101-1,000: 5 / 6-12; 1,001-1,500: 5 / 20; 1,501-2,500: 9 / 23; 2,501-5,000: 9 / 33-45 | R / V |
| Seller's agent withdrawal | seller | 101-2,500: 29; 2,501-3,500: 52; 3,501-5,000: 69 | V |
| Pochi la Biashara | customer pays; receiving free | promotional rates 1 Aug-31 Oct 2026; nothing found for after; **no source says it can be driven by API** | V / R |
| Settlement to bank | operator | 0-100 per sweep, T+0 or T+1 | V |
| Airtel Money merchant fee | - | not found | - |

### R4.2 Reversals and timing
- SMS 456 reverses person-to-person sends and own airtime only, within 24 hours; not Till or PayBill. For Till/PayBill the customer calls Safaricom, the business must agree, 3-7 business days. Merchant terms: a manifest error reversed within 72 hours [R]. Daraja's Reversal API covers completed C2B only; a B2C payout can only be reversed manually in the portal [V, research 11]. Whether fees are returned: not established. [V / R T18]
- The maximum is KES 250,000 per transaction [V, research 11]. STK timeout is quoted anywhere from 30 seconds to 3 minutes; no official figure found. Treat the callback as delayed and query status.
- Go-live needs a sandbox test, own shortcode, HTTPS callbacks and a settlement account; 1-10 business days (sources differ). [V / R]

### R4.3 Cost per parcel [I]

| Model | Operator pays per parcel | Buyer pays extra |
|---|---|---|
| Operator collects **only its fee** (KES 50-150), Till | 0 | 0 |
| Same, PayBill | 0 or 5 | 5 or 0 |
| Operator collects item + fee by Till, remits by B2C: item KES 500 | 8-12 | 0 |
| item KES 1,500 | 14-31 | 0 |
| item KES 3,000 | 26-52 | 0 |
| item KES 5,000 | 37-75 | 0 |

Excludes bank sweeps, reversals, tax and aggregator margin. At a KES 100 fee, remitting a KES 3,000 sale costs a quarter to half of the fee. **Do not remit item money at launch.**

## R5. Competitors

### R5.1 Chui (Speedy Chui Africa Ltd): much further along than Revision 1 said

| Item | Finding | Tag |
|---|---|---|
| Sites | Its locator lists **134** (27 indoor, 107 outdoor); homepage says "100 Active Locations"; a few entries are its own warehouses. 51 lockers at launch in early July 2026 | V T19, T20 |
| Hosts | Fuel stations (TotalEnergies, Rubis, Astrol, Galana, Stabex, Be Energy, Shell), malls, Quickmart, Naivas, railway stations, apartments | V T19 |
| Price | **Flat KES 249 per parcel**, all sizes up to 25 kg, VAT and cash-on-delivery handling included; no recipient charge shown | V T21 |
| Flow | Order on web or app, pay by M-Pesa, scan QR to drop, locker to sorting centre to locker, SMS code; 72 h to collect, reminder at 48 h, then back to warehouse | V T21 |
| Returns, liability | Start within 24 h, selected merchants; liability is the lower of declared value or an unstated cap | V T21 |
| Host deal | Chui installs, runs and maintains at no cost to the host; no host payment mentioned | V T21 |
| Partners, integration | Jumia (pickup at checkout); WooCommerce plugin and partner API | V T21 |
| Licence | On the CA list of October 2026 as national postal/courier operator | V T2 |
| App | Android, 10+ downloads, no ratings; no iOS app found | V T22 |
| Hardware, funding | Reported founded by a FoxPost co-founder; **FoxPost supply unverified**; Estonian developers not found; no funding amount; 200 custom lockers and a 2,000 target are reported only | R T23 |
| Hiring | Van drivers, sales, DevOps, sorting-centre manager (April 2026) | R |
| Utilisation | **Nothing found** | gap |

Reading [I]: Chui is a vertically run courier with lockers, not just a locker host. It already holds many of the best forecourt and mall sites. Its price includes transport.

### R5.2 Others

| Operator | What it is | Sites | Price (KES) | Tag |
|---|---|---|---|---|
| **ParcelPoint (exists)** | Lockers for storage and parcels; says lockers store and release without internet; offers reserved lockers, API, white label | Garden City (48 lockers), Ronald Ngala St, Stanbank House | Storage 50 + 5-20 an hour (24 h: 170-530); sending 100-300 | V T24, T25 |
| Beba Beggie (iLockit Africa) | Storage lockers; also sells them | 3 | 20-50 an hour; 1,800-5,500 a month; lockers sold at 130,000-180,000 | V / R T26 |
| Pickspot | Address and locker pilot, Eastleigh | pilot | not given | V T27 |
| Trukflow | Pre-launch | none live found | - | R |

### R5.3 Posta: no deployed lockers found
Posta's Strategic Plan 2023-2027 lists "Mapping and installation of 2000 Parcel Lockers" [V T28]. Its site search returns nothing for "locker", its courier page offers no locker or pickup-point option, and no launch appears in 2020-2026 press. MPost yearly prices now: individual address KES 2,050; digital 11,599; business 23,199; Business 360 34,799 [V T29]. **Lockers are a stated plan, not a service.** A plan for 2,000 lockers is also a possible partnership or tender.

## R6. Unit economics: one 24-door locker in Nairobi

Sized to match the bill of materials in research 04, section 1.4 (24 doors, parts KSh 150k-457k **before** shipping, duty, assembly, canopy, anchoring, software and certification). KES 130 per US$ (CBK bulletin: 130.13 on 10 Dec 2026 [V T30]).

### R6.1 Capital cost [I on the inputs shown]

| Scenario | Build-up | Installed cost, KES |
|---|---|---|
| Local build | 04 parts (mid-range) + assembly 40k + canopy and anchoring 40k + install 30k + design share 30k | **450,000** (600k at the high end) |
| Imported turnkey (Chinese) | FOB US$2,000 (14-18 door units list at US$900-1,800; scaled) + freight and insurance US$425 + duty 35% + IDF 2.5% + RDL 2% + inspection and clearing US$700 = about 530k; + install, battery, canopy 100k | **630,000** |
| Imported certified (Western) | FOB US$6,000 (low end of a published US$6,000-21,000 range) | **1,350,000** |

- Duty: EAC tariff 9403.20 "other metal furniture" 35% [V T31]; a Kenya-specific 45% is reported [R], which adds about KES 30-40k. Lockers as safes (8303) 25%. Get a KRA ruling. VAT 16% is assumed recoverable and is excluded.
- Inland freight for a single crate was not found (assumed inside the clearing figure).

### R6.2 Monthly cost per unit

| Line | KES/month | Basis |
|---|---|---|
| Site rent or host share | 10,000 | **Assumption** (no ATM or locker rent found; kiosk space 10-30k [R]; ParcelPoint space about 20-30k [V T25]; Chui reports no host payment) |
| Power | 700 | about 30 W at KES 25-30 per kWh [I from EPRA tariffs] |
| SIM and data | 1,000 | assumption (consumer 5 GB about KES 1,000 [R]) |
| Maintenance | 3,000 | about 5% of capital a year |
| Security contribution, camera storage | 1,500 | assumption; host's own guard |
| Insurance | 600 | assumption, about 1% a year |
| County permit | 350 | KES 4,000 a year, small kiosk [V T32] |
| Software hosting share | 1,000 | assumption |
| Support and technician share | 3,000 | assumption: one team per 30 units |
| **Total fixed** | **21,150** | |

Per parcel: 3 SMS at KES 0.8 = 2.4; payment charges 0.6; loss and dispute provision 3.0 = **6.0**. The 0.6 predates the wider free band: by till, a fee up to KES 500 now costs nothing to collect, so the tables below are slightly pessimistic and were not recalculated. Revenue is the locker fee **net of 16% VAT**. A dedicated day-and-night guard would add about KES 38,000 a month (statutory minimums 18,047 and 20,134 [V T33]) and nearly triples the break-even.

### R6.3 Break-even

| Fee per parcel (KES) | Contribution after VAT and variable cost | Break-even parcels a day | Per door a day |
|---|---|---|---|
| 50 | 37.1 | 18.8 | 0.78 |
| 100 | 80.2 | 8.7 | 0.36 |
| 150 | 123.3 | 5.6 | 0.24 |
| 249 (Chui) | 208.7 | 3.3 | 0.14 |

### R6.4 Monthly profit per unit, KES (before company overhead and capital)

| Fee \ parcels per door per day | 0.3 (7.2/day) | 0.5 (12) | 0.8 (19.2) | 1.2 (28.8) |
|---|---|---|---|---|
| 50 | -13,000 | -7,600 | 500 | 11,300 |
| 100 | -3,600 | 8,100 | 25,700 | 49,100 |
| 150 | 5,800 | 23,800 | 50,800 | 86,800 |
| 249 | 24,500 | 55,000 | 100,600 | 161,500 |

### R6.5 Simple payback in months (local / imported turnkey / certified)

"never" = monthly loss. No discounting, no ramp-up, no replacement. Treat anything over 60 months as not paying.

| Fee \ per door a day | 0.3 | 0.5 | 0.8 | 1.2 |
|---|---|---|---|---|
| 50 | never | never | over 800 | 40 / 56 / 119 |
| 100 | never | 55 / 78 / 166 | 18 / 25 / 53 | 9 / 13 / 28 |
| 150 | 77 / 108 / 231 | 19 / 26 / 57 | 9 / 12 / 27 | 5 / 7 / 16 |
| 249 | 18 / 26 / 55 | 8 / 11 / 25 | 4 / 6 / 13 | 3 / 4 / 8 |

### R6.6 Sensitivities (break-even parcels a day)

| Site cost a month | KES 50 | KES 100 | KES 150 |
|---|---|---|---|
| 0 (free host) | 9.9 | 4.6 | 3.0 |
| 10,000 (base) | 18.8 | 8.7 | 5.6 |
| 25,000 | 32.0 | 14.8 | 9.6 |
| 38,000 | 43.6 | 20.2 | 13.1 |

**Company overhead** (developer, operations, sales, support, office, cloud, legal: assumed KES 650,000 a month) with capital spread over 48 months (imported turnkey): units needed to break even are **52** at KES 100 and 0.8, **61** at KES 150 and 0.5, **17** at KES 150 and 0.8, **9** at KES 150 and 1.2. At KES 100 and 0.5, or at 0.3 and KES 150 or below, **no number of units works**.

**If the fee must also cover transport** (as Chui's KES 249 does), and bulk transport costs an assumed KES 100 a parcel: at KES 150 the unit loses money up to 1.2 per door; at KES 249 it makes KES 2,600 a month at 0.3, 18,500 at 0.5, 42,300 at 0.8. Imported turnkey payback: never-practical (over 200 months) at 0.3, about 34 months at 0.5, 15 at 0.8.

### R6.7 How much utilisation is believable?
- No locker operator anywhere in this research publishes parcels per door.
- Takealot's supermarket counters average about 15 collections a day each, with a captive retailer volume [V T34, I]. Pick Up Mtaani averaged at most 10 a day per point in 2021 [V T4, I].
- So **0.3-0.5 per door (7-12 a day) is the realistic planning band for a new independent network; 0.8 and 1.2 are upside**, not base case.

### R6.8 Verdict

**Owning lockers in Nairobi does not pay as a stand-alone business at today's evidence.** At the realistic band (0.3-0.5) and a locker-only fee of KES 100 or less, a unit loses money or takes 4.5 years or more to repay before any company overhead. It can pay only with (a) an anchor customer that guarantees about 12 or more parcels a day per site, (b) a fee of KES 150 or more that the sender accepts on top of transport, and (c) free or cheap hosting. Chui already sells locker delivery **including transport** at KES 249 from about 100-130 sites.

| Model | Result [I] | What it needs |
|---|---|---|
| Own locker network | Capital at risk; needs 17-61 units at KES 150 and 0.5-0.8 per door, plus demand nobody has shown | Anchor customer contract first |
| **Agent shelf** (assumed commission KES 30 on a KES 100 fee; setup about KES 15k; KES 1,300 a month) | Contribution about KES 50 a parcel; a point breaks even at about 1 a day. Covering overhead needs about 60 points at 8 a day, or 30 at 15 | Recruiting agents against Pick Up Mtaani (150+ claimed) |
| **Software for other operators** (assumed KES 2,000-5,000 per locker a month, overhead KES 450k) | Needs 300 / 150 / 100 lockers at KES 2,000 / 3,500 / 5,000 | Kenya's visible installed base is about 140 sites, mostly one operator with its own software. So this is an export or enterprise product (estates, campuses, offices, couriers elsewhere in Africa), not a Kenyan carrier sale |

**Recommendation:** build the platform (hardware-agnostic, as planned), but do **not** fund a Nairobi fleet. Pilot 3-5 sites, each attached to an anchor that commits volume, with agent mode as the cheap second format, and decide on a fleet only after measured parcels per door.

## R7. Offline or online-only: what the data can and cannot say

Research 04 (Revision 2) now also recommends offline-capable keypad pickup for v1, so the two files agree. The numbers below show how much that buys.

| Input | Figure | Tag |
|---|---|---|
| Grid interruption per customer, national FY2025/26 | 13.16 hours a month (SAIDI), 3.91 interruptions (SAIFI), mean 3.23 hours (CAIDI); worst month May 2026, 27.3 hours | V T35 |
| Same for Nairobi or by region; share of outages over 24 h | **not found** | gap |
| Mobile data service availability, FY2024/25 | Safaricom 98.50%, Airtel 95.24% (national; definition is network-system, not per site) | V T36 |
| Safaricom self-reported unavailability | about 27 minutes (period not defined) | V T37 |
| Weekly unavailable minutes rose from 4.1 to 19.3 (year to Mar 2024) due to power cuts | | V T38 |
| M-Pesa | planned 3-hour night window (Sep 2025); unplanned outages Aug and Oct 2026 | V / R T39 |
| Competitor practice | ParcelPoint says its lockers store and release without internet | V T25 |

**Estimate of pickups that fail at first try under online-only with 24 h of battery** [I]:
- Power: with 24 h of battery the locker itself fails only in outages longer than 24 h. Without battery it would be dark about 1.8% of the time (13.16 of 730 hours).
- Network 0.26% (if Safaricom's figure is weekly) to 1.5% (CA availability), plus our own backend at an assumed 0.5%, plus M-Pesa for pay-at-pickup about 0.1%.
- **Total about 0.8% to 2.1%**: at 12 parcels a day, about 3-8 delayed pickups per locker a month. A second SIM from another network pushes toward the low end, though outages are correlated.

**Conclusion:** national averages cannot settle it for a given site; the tail matters and is unmeasured. Offline keypad pickup is justified as insurance if it is cheap, which it is when the controller holds the code hash from deposit time (prepaid parcels). Keep payment, reservation and revocation online; short code expiry bounds the revocation lag.

**Two-week site measurement** (a phone or small board per candidate site): every minute, mains present or not; for each of two SIMs, registration, signal strength and a round trip to a test server; hourly, one sandbox or KES 1 payment-prompt test where permitted; log start and end of every gap; note weather and announced maintenance. Report: minutes without mains (longest gap), minutes without each network and without both, failures during 07:00-09:00 and 17:00-20:00. Two weeks will not capture a rare blackout: add host and neighbour recollection for the past year.

## R8. Field kit (what desk research cannot answer)

Rules for every visit: ask before recording; write themes, not names; take no photo of people, parcel labels or screens with numbers; do not promise a launch date or price. Ask about the last real event before asking for opinions.

### R8.1 Social sellers: 20 questions
1. What do you sell, and on which channels?
2. How many parcels did you send last week? In a busy week?
3. Of the last 10, how many went to Nairobi, and to which areas?
4. How did each travel (your rider, app rider, agent shop, sacco, courier, buyer collected)?
5. What did you and the buyer each pay for the last delivery?
6. Of the last 10, how many were paid before dispatch, on delivery, or part-deposit?
7. Why do your pay-on-delivery buyers want it? Give the words the last one used.
8. Of the last 10 pay-on-delivery parcels, how many were refused or never collected? Why?
9. What did the last refusal cost you (transport both ways, damage, time)?
10. How long after you dispatch does the buyer usually pay or collect?
11. Tell me about the last parcel that was lost, swapped or damaged. Who paid?
12. Has anyone shown you a fake payment message? What do you do now?
13. How do you receive money (personal number, Pochi, Till, Paybill)? Why that one?
14. What do you lose sleep over between dispatch and payment?
15. Show me how you arrange a delivery today, step by step. (Observe and time it.)
16. If the buyer could open the parcel at a locker and return it at once for a refund, would you use it? What would worry you?
17. Which three places would your buyers collect from without complaint?
18. Price ladder, asked one at a time: at KES 50, 100, 150 and 200 per parcel, would you use it this week?
19. Who pays that fee, you or the buyer?
20. Will you send 5 real parcels through a pilot next month, paying the fee? (A yes without parcels does not count.)

### R8.2 Riders (10 questions)
1. Parcels carried yesterday, and how many needed a second trip or call?
2. Longest wait for a buyer this week?
3. What do you earn per parcel, and per day after fuel?
4. Do you collect cash or M-Pesa for sellers? How do you hand it over?
5. Where do you refuse to go, and when?
6. Last time a delivery went wrong (robbery, fake order, refusal): what happened?
7. Which buildings or estates stop you at the gate?
8. Would you drop at a locker for the same fee? For less? How much less?
9. What phone do you use, and where does signal fail?
10. What would make a locker slower than handing over in person?

### R8.3 Estate or apartment manager (8 questions)
1. Who receives parcels today, and where are they kept?
2. How often does a parcel go missing or cause a dispute?
3. What are the gate rules for riders?
4. Who can approve equipment on the premises, and how long does approval take?
5. Is there a socket with its own meter, and how often does power fail? Is there a generator, and what does it cover?
6. Which phone networks work at the proposed spot?
7. Would you want rent, a share per parcel, or a resident service at no charge?
8. What would make you remove it?

### R8.4 Courier operations manager (10 questions)
1. Parcels per day in Nairobi, and share home delivery vs counter collection?
2. First-attempt failure rate, and the top three causes?
3. Cost of a second attempt?
4. Days a parcel may wait at a branch, and share never collected?
5. How is collect-on-delivery money reconciled and remitted, and how often does it not match?
6. Would you place parcels in third-party lockers? Who carries liability?
7. What integration can you do (API, spreadsheet upload, app scan)?
8. What price per drop would beat your current cost?
9. What licence or contract terms would you require?
10. Have you tried lockers or agent points? What happened?

### R8.5 Mall or fuel-station manager (8 questions)
1. Daily footfall and opening hours?
2. What do ATMs, vending machines or kiosks pay here, per month, per square metre?
3. Who provides power, at what rate, and what backup exists?
4. Is the spot covered, lit and on camera? Who watches it at night?
5. Approvals needed (head office, landlord, county, fire)?
6. Contract length and notice period?
7. Rent, revenue share or both?
8. Has any locker or self-service machine been removed? Why?

### R8.6 Observation checklist: competitor locker (no tampering, use it only as a paying customer)
- Site, host type, date, time, weather, power state.
- Number of doors by size; doors visibly out of order; screen or keypad or app only.
- Network bars for Safaricom and Airtel at the spot.
- Steps and seconds from arrival to open door; what the buyer must have (smartphone, number, code).
- When payment is taken, how, to what Till or Paybill name, and the fee shown.
- What the screen or SMS says about refusal, return, overdue fees and support.
- Guard, camera, lighting, shelter; signs of damage.
- Users in a 60-minute count at lunch and at 17:30-18:30.

### R8.7 Observation checklist: pickup agent shop
- Parcels on the shelf now; how they are labelled and secured.
- Arrivals and collections in a 60-minute count.
- Code check: what is verified before handover.
- Whether buyers open parcels at the counter, and what happens if they refuse.
- Commission per parcel, payout frequency, liability for loss (ask the owner).
- Opening hours, power and network failures last week.

### R8.8 The five numbers to come back with
1. **Parcels per seller per week that would really go to a locker** (count from 15-20 sellers, not opinion).
2. **Fee per parcel at which at least half of those sellers commit real parcels**, and who pays it.
3. **Pay-on-delivery share, and refusal or non-collection rate**, from sellers' last 10 parcels each.
4. **All-in monthly cost of one good site** (rent or share, power, security) from two written quotes.
5. **Site availability over 14 days** (power and each mobile network), from the logger in R7.

## R9. What public reviews say (themes, no names)

No login used; app-store and review-site pages only [V unless marked]. Counts are hand-coded from small, self-selected samples and are not incidence rates.

| Service | Rating (count) | Sample read | Main themes |
|---|---|---|---|
| Pick Up Mtaani | Apple KE 2.66 (79); Play 2.95 (233) | 43 reviews, 2023-2026 | App faults about 21; late delivery 10; rude or unhelpful staff or riders 8; support silent 6; wrong or missing tracking 6; slow payout 4; lost 3; point hard to find or closed 3; positive 4 |
| Jumia Kenya | Apple KE 4.72 (36k); Trustpilot 3.0 (241) | about 93 | Mostly goods quality, not transport; fee; no pay on delivery; refunds |
| Kilimall | Play 4.79 (215k); Trustpilot 2.9 (10) | 30 | Wrong item; support; refunds; pickup-station notices and ID disputes |
| Posta app | Play 2.75 (13) | 8 | App faults; wants arrival notices |
| Glovo, Bolt, Uber | Apple KE 4.8-4.9 | 50 each | Refunds, support, drivers; almost nothing on parcels |
| G4S, Fargo | no Kenyan app | directory summaries only [R] | Delay, unanswered calls, tracking |
| Locker services | **no user reviews found for any** | - | - |

CA's 2022 draft baseline survey (527 customers): satisfaction Posta 49.75%, private couriers 67%; complaint resolution 45% and 61%; it recommends parcel lockers as a supplement [V T40].

**Cross-service themes a locker network can act on** [I]: (1) nobody answers when something goes wrong; (2) late or unpredictable delivery, which lockers do not fix; (3) wrong or missing status; (4) pickup-point hours, location, staff and ID friction, the clearest locker advantage; (5) lost or disputed parcels; (6) app and login failures, so pickup must not need an app; (7) slow payouts and refunds.

**What this still cannot tell us:** what Facebook, WhatsApp, TikTok, X or Reddit users say; anything from offline, rural or Swahili-only users; how often any problem happens; whether buyers would use a locker at all.

## R10. Africa: updated comparison

| Operator | Scale over time | Price | Storage window | Payment | Money, utilisation | Lesson for Nairobi [I] |
|---|---|---|---|---|---|---|
| **Pargo** (staffed counters) | about 500 (2015), 3,000+ (Jun 2021), 3,500+ (Apr 2023), 4,000+ SA and 500+ Egypt (Oct 2024); 4,500+ reported Nov 2025 | no public list; third party "from about R65" | 8 days | card, EFT, business credit; cash on collection in Egypt | US$4m round 2024; no revenue or utilisation | Counters scale without hardware, sold to retailers |
| **Pudo / The Courier Guy lockers** | 300 (Aug 2020), 1,100 (May 2023), 1,200+ (Mar 2024), 2,500+ "locker locations" (Nov 2026); 300+ Engen forecourts | secondary: locker to locker R59-R248 (Nov 2026) | sources conflict: 36 h to 3 days | not established | owner fully acquired by Adenia Partners (Mar 2024); rollout paused in load shedding (reported) | Grew as an established courier's delivery arm; design power autonomy in |
| **Takealot pickup points** (retailer) | 2019 launch; 155 reported 2025; Pick n Pay counters 2 (2023) to 30 (Jul 2025) | reportedly R35, free above R750 | 7 days | prepaid | 14,000+ collections a month across Pick n Pay counters; group profitable FY2026 | Anchor volume first; host inside a shop |
| **Fez SafeLocker** (Nigeria) | launched Jan 2024; 13 locations listed Jun 2026; 1,500+ orders through two lockers (period unstated) | N699 in-city (Jun 2026, third party) | 48 h reported | not found | no revenue figures | A courier's own locker tier stayed small |
| **SmartParcel** (Nigeria) | targets of 10,000 and 5,000 announced; **no installed count found** | N500 per 6 h, from N800 inter-locker [R] | 48 h reported | not found | franchise model, owners reportedly up to 50% | Targets are not deployments |
| **DSV Locker** (South Africa, closed) | about 260, mainly forecourts, ended May 2024 | - | - | - | company cited lower public use than expected [R] | **A host network alone does not create demand** |

Sources T34, T41-T46. No operator publishes fill rate or locker-level profit. Ghanaian, Moroccan and Egyptian lockers were not properly searched.

## R11. Revision 2 sources

All accessed 2026-12-24. "V" = opened.

| ID | Source | URL | Date | V/R |
|---|---|---|---|---|
| T1 | CA Sector Statistics Reports, Q1 FY2023/24 to Q1 FY2026/27 (latest shown) | https://www.ca.go.ke/sites/default/files/2026-12/Sector%20Statistics%20Report%20Q1%20FY%202026-2027%20Designed.pdf ; earlier quarters in 2023-12 to 2026-09 folders; Annual Report FY2024/25 at /2026-07/ | 2023-2026 | V |
| T2 | CA licensed postal and courier operators | https://www.ca.go.ke/sites/default/files/2026-10/Licensed%20Postal%20and%20Courier%20Operators%20October%202026.pdf | 2026-10 | V |
| T3 | TechTrends KE: courier-hailing licence | https://techtrendske.co.ke/2026/07/06/kenya-courier-hailing-licence-delivery-apps/ | 2026-07-06 | V |
| T4 | Safaricom Newsroom: Pick Up Mtaani | https://newsroom.safaricom.co.ke/pick-up-mtaani-delivery-start-up-helping-e-commerce-to-thrive/ | 2021-04-09 | V |
| T5 | Pick Up Mtaani site | https://new.pickupmtaani.com/ | n.d. | V |
| T6 | Jumia Q4 2025 release and Q3 2026 release (SEC) | https://www.sec.gov/Archives/edgar/data/1756708/000175670826000029/os-jumiaxex991q32026.htm | 2026-11-18 | V |
| T7 | TechTrends KE: Bolt Send one million | https://techtrendske.co.ke/2026/10/01/bolt-send-kenya-one-million-deliveries/ | 2026-10-01 | V |
| T8 | CA Customer Satisfaction Survey 2024/25 | https://www.ca.go.ke/sites/default/files/2025-12/Customer%20Satisfaction%20Survey%20Report%202024-2025.pdf | 2025-12 | V |
| T9 | Jumia 20-F FY2025 | https://www.sec.gov/Archives/edgar/data/1756708/000175670826000015/jmia-20251231.htm | 2026-02-24 | V |
| T10 | Techweez: CAK annual report | https://techweez.com/2026/07/21/cak-annual-report-2024-25-ai-digital-markets/ | 2026-07-21 | V |
| T11 | Jumia Kenya help: pay on delivery, returns, delivery | https://www.jumia.co.ke/sp-cash-on-delivery/ ; /sp-return-policy/ ; /sp-delivery-timelines/ | n.d. | V |
| T12 | Jiji escrow terms and FAQ | https://jiji.co.ke/jiji-pages/escrow-terms ; https://jiji.co.ke/faq/200 | 2026-10-02 | V |
| T13 | Pick Up Mtaani terms | https://new.pickupmtaani.com/terms | n.d. | V |
| T14 | PaybillKE: Till, PayBill, withdrawal, B2C guides (third party) | https://paybillke.com/guides/mpesa-paybill-charges-business-2026 ; /mpesa-till-charges-business-2026 | 2026-08 to 10 | V |
| T15 | Safaricom Lipa na M-PESA terms 2026 | https://www.safaricom.co.ke/images/Downloads/Lipa-na-M-PESA-Terms-and-Conditions-2026.pdf | 2026 | R |
| T16 | National Payment System Act 2011; Regulations 2014 | https://new.kenyalaw.org/akn/ke/act/2011/39 ; https://new.kenyalaw.org/akn/ke/act/ln/2014/109/eng@2022-12-31 | 2011, 2014 | R |
| T17 | TechInAsh (tech-ish): Pochi and Buy Goods tariff cuts | https://tech-ish.com/2026/08/01/mpesa-pochi-buy-goods-tariff-cuts-2026/ | 2026-08-01 | R |
| T18 | PaybillKE: reversals, Daraja guide | https://paybillke.com/guides/how-to-reverse-mpesa-transaction ; /mpesa-daraja-api-complete-guide-2026 | 2026 | V |
| T19 | Chui locations | https://www.chui.africa/en/locations | n.d. | V |
| T20 | Nipashe Biz: Chui launch | https://nipashebiz.co.ke/chui-launches-smart-locker-network-to-transform-parcel-delivery-across-nairobi/ | 2026-07-02 | V |
| T21 | Chui prices, FAQ, how, return, terms, partners, host pages | https://app.chui.africa/en/prices ; https://www.chui.africa/en/faq ; /en/terms ; /en/host-a-parcel-machine | n.d. | V |
| T22 | Google Play: Chui App | https://play.google.com/store/apps/details?id=com.chuiafrica.chui_app | 2026-12-18 | V |
| T23 | Briev: digital parcel locker network (403) | https://briev.ai/story/former-foxpost-founder-launches-digital-parcel-locker-network-in-b998c407 | 2026-12 | R |
| T24 | ParcelPoint site, prices, FAQ | https://parcelpoint.co.ke/ ; /prices/ ; /faq/ | n.d. | V |
| T25 | Business Daily: ParcelPoint | https://www.businessdailyafrica.com/bd/corporate/enterprise/how-entrepreneurs-are-making-over-sh200-000-a-month-5410536 | 2026-04-01 | V |
| T26 | Beba Beggie locations and pricing | https://bebabeggie.com/locations ; https://bebabeggie.com/pricing | n.d. | V |
| T27 | Business Daily: Pickspot | https://www.businessdailyafrica.com/bd/corporate/technology/pickspot-hopes-to-unlock-kenya-s-delivery-economy-5174270 | 2025-08-31 | V |
| T28 | Posta Strategic Plan 2023-2027 | https://posta.co.ke/wp-content/uploads/2024/02/CSP-2023-2027-4.pdf | 2023 | V |
| T29 | MPost packages | https://mpost.co.ke/packages | n.d. | V |
| T30 | CBK weekly bulletin | https://centralbank.go.ke/wp-content/uploads/documents/Weekly-CBK-Bulletin-December-11-2026.pdf | 2026-12-11 | V |
| T31 | EAC Common External Tariff 2022 | https://www.kra.go.ke/images/publications/EAC-CET-2022-VERSION-30TH-JUNE-Fn.pdf | 2022-06-30 | V |
| T32 | PaybillKE: single business permit | https://paybillke.com/guides/single-business-permit-kenya-2026 | 2026-10-28 | V |
| T33 | Grant Thornton wages guide (gazette reprint) | https://www.grantthornton.co.ke/globalassets/1.-member-firms/kenya/insights/pdf/wages-guide-2026.pdf | 2026-05 | V |
| T34 | Takealot Group: Pick n Pay pickup points | https://takealotgroup.com/newsroom/takealot-expands-pickup-points-at-pick-n-pay-as-shoppers-flock-to-convenient-collection-option/ | 2025-07 | V |
| T35 | EPRA Energy and Petroleum Statistics Report 2026 | https://www.epra.go.ke/sites/default/files/2026-09/Energy%20%26%20Petroleum%20Statistics%20Report%202026.pdf | 2026-09 | V |
| T36 | CA Quality of Service report FY2024/25 | https://www.ca.go.ke/sites/default/files/2026-03/Quality%20of%20Service%20%28QoS%29%20Performance%20by%20Mobile%20Network%20Operators%20%20Report%20FY%202024-2025.pdf | 2026-03 | V |
| T37 | Techweez: Safaricom sustainability report | https://techweez.com/2026/10/29/safaricom-2026-sustainable-business-report/ | 2026-10-29 | V |
| T38 | Business Daily: outages on power blackouts | https://www.businessdailyafrica.com/bd/corporate/companies/safaricom-network-outages-up-on-power-blackouts-4801560 | 2024-10-24 | V |
| T39 | K24: M-Pesa suspension; AllAfrica: outage | https://k24.digital/411/safaricom-announces-3-hour-suspension-of-all-m-pesa-services ; https://allafrica.com/stories/202610280340.html | 2025-09, 2026-10 | V |
| T40 | CA postal and courier baseline survey (2022 draft) | https://www.ca.go.ke/sites/default/files/2023-06/Baseline%20urvey%20for%20Postal%20and%20Courier%20Services%20in%20Kenya%20Report%202022.pdf | 2022 | V |
| T41 | Pargo: ITWeb 2021; SCN Africa 2023; Wamda 2024; FAQ | https://www.itweb.co.za/article/pargo-extends-pickup-points-throughout-sa/KzQenqjVaa1qZd2r ; https://pargo.co.za/faq/ | 2021-2024 | V |
| T42 | Memeburn: pudo launch; IT-Online: locker locations; TrendType: Engen | https://memeburn.com/2020/08/pudo-the-courier-guy-launches-new-smart-locker-courier-app/ ; https://it-online.co.za/2026/11/03/shiprazor-adds-courier-guy-lockers-ahead-of-black-friday/ | 2020, 2026 | V |
| T43 | Africa Private Equity News: Adenia acquires The Courier Guy | https://www.africaprivateequitynews.com/p/adenia-acquires-south-african-delivery | 2024-03 | V |
| T44 | ThisDay and Fez location page; Liners price report | https://www.fezdelivery.co/blogz/locate-the-nearest-fez-safelockers-to-you-deliver-your-packages-with-convenience ; https://liners.com/news/fez-delivery-lockerdash-3-0-699-naira-pricing | 2025-2026 | V |
| T45 | Guardian Nigeria: SmartParcel (403) | https://guardian.ng/news/firm-to-revolutionise-african-last-mile-delivery/ | n.d. | R |
| T46 | DSV: locker discontinuation (404) | https://www.dsv.com/en-za/about-dsv/press/news/za/2024/04/dsv-locker-discontinuation | 2024-04 | R |

Refused or unreadable, not worked around: safaricom.co.ke, briev.ai, fuzu.com, hirnavigator.hu, Kilimall help centre (login), Glovo terms, thecourierguy.co.za, businesstech, mybroadband, guardian.ng, techcabal, nation.africa, Kenya Times, Kenyan Wall Street, africabz directories, GSMA blog, one Apple app page (429).

---

## 14. Source list

| ID | Source | URL | Date |
|---|---|---|---|
| S1 | TechCrunch: Kenyan logistics startup Sendy shuts down | https://techcrunch.com/2023/08/08/kenyan-logistics-startup-sendy-shuts-down-embarks-on-asset-sale/ | 2023-08-08 |
| S2 | The Standard: Sendy goes into administration | https://www.standardmedia.co.ke/business/the-standard/article/2001482365/logistics-firm-sendy-now-goes-into-administration | 2023-09 (per search) |
| S3 | TechCabal: Sendy lays off 20% and shuts product (403) | https://techcabal.com/2022/10/05/kenyan-startup-sendy-lay-off-20-of-its-staff-and-shuts-down-product/ | 2022-10-05 |
| S4 | TechCabal: Copia enters administration (403) | https://techcabal.com/2024/05/24/copia-enters-into-administration-after-failing-to-secure-funding/ | 2024-05-24 |
| S5 | TechCabal: Copia begins liquidation | https://techcabal.com/2024/07/03/copia-begins-liquidation-after-failing-to-raise-money/ | 2024-07-03 |
| S6 | TechCabal: Copia founders new startup | https://techcabal.com/2025/07/23/copia-founders-new-startup-stahili/ | 2025-07-23 |
| S7 | ImpactAlpha: Trouble at Twiga, Copia, Sendy | https://impactalpha.com/?p=102236 | n.d. |
| S8 | Techweez: Pick Up Mtaani new mobile app | https://techweez.com/2023/09/17/pick-up-mtaani-mobile-app/ | 2023-09-17 |
| S9 | Vodafone: Pick Up Mtaani profile | https://www.vodafone.com/news/newsroom/digital-society/pick-up-mtaani | 2021-04-23 |
| S10 | Apple App Store: Pickup Mtaani | https://apps.apple.com/ke/app/pickup-mtaani/id6448919500 | n.d. |
| S11 | MyDuka: courier services Kenya comparison | https://myduka.link/blog/courier-services-kenya-comparison | n.d. (labelled 2026) |
| S12 | Techweez: courier deliveries up 9% | https://techweez.com/2025/09/29/kenyas-courier-industry-grows-amid-e-commerce-shift/ | 2025-09-29 |
| S13 | Capital FM: private couriers lift parcels to 3.06m | https://www.capitalfm.co.ke/business/2025/09/private-courier-firms-lift-parcels-handled-in-q4-to-3-06mn | 2025-09 |
| S14 | TechTrends KE: courier parcels rise 10.3% | https://techtrendske.co.ke/2026/12/19/kenya-courier-parcels-q1-fy-2026-2027/ | 2026-12-19 |
| S15 | The Standard: courier sector races to keep pace (paywalled) | https://www.standardmedia.co.ke/business/article/2001551897/kenyas-courier-sector-races-to-keep-pace-with-e-commerce-boom | 2026-07-03 |
| S16 | Tech-ish: private couriers handle 17x more parcels than Posta | https://tech-ish.com/2025/06/30/private-courier-firms-handle-over-17x-more-domestic-parcels-than-posta-ca-reveals/ | 2025-06-30 |
| S17 | Chui blog: Chui arrives in Nairobi | https://p01--website--yr6lf6ffx7mt.code.run/en/posts/chui-arrives-in-nairobi--kenyas-first-smart-parcel-network | 2026 (n.d.) |
| S18 | Kenyans.co.ke: Beba Beggie | https://www.kenyans.co.ke/news/68351-beba-beggi-innovation-kenyan-electronic-lockers | n.d. |
| S19 | Royal Academy of Engineering Africa Prize: Charles Oduk | https://africaprize.raeng.org.uk/2024-cohort/charles-oduk/ | 2024 |
| S20 | Business Daily: luggage storage earnings | https://www.mwanaspoti.co.tz/bd/corporate/enterprise/how-entrepreneurs-are-making-over-sh200-000-a-month-5410536 | n.d. |
| S21 | The Star: Posta raises Mpost charges | https://www.the-star.co.ke/news/2024-07-18-posta-increases-mpost-charges-by-over-2000-for-corporates-400-for-individuals | 2024-07-18 |
| S22 | Citizen Digital: Mpost price 400 to 9,450 | https://citizen.digital/article/posta-increases-mpost-address-price-from-ksh400-to-ksh9450-n346122 | 2024 |
| S23 | Africanews: Mpost virtual boxes | https://www.africanews.com/2019/11/30/mpost-kenyans-to-use-mobile-phone-numbers-as-post-office-boxes/ | 2019-11-30 |
| S24 | Bizna Kenya: Easy Coach parcel charges | https://biznakenya.com/easy-coach-parcel-delivery-charges-routes-and-fares/ | checked 2026-11-01 |
| S25 | Business Radar: bus parcel services compared | https://businessradar.co.ke/bus-parcel-services-kenya-compared/ | 2026-10-25 |
| S26 | Kenya Times: G4S parcel rates | https://thekenyatimes.com/featured/g4s-parcel-delivery-rates-in-kenya/ | 2024-09 |
| S27 | Kenya Times: Wells Fargo courier rates | https://thekenyatimes.com/lifestyle/personal-finance/wells-fargo-courier-parcel-delivery-rates-in-kenya/ | 2025-04 |
| S28 | Bizna Kenya (ESET author): courier scam evolution | https://biznakenya.com/evolution-of-the-courier-scam-in-kenya/ | 2026-08-06 |
| S29 | HapaKenya: scammed by a Glovo rider | https://hapakenya.com/2025/10/25/how-i-was-scammed-by-glovo-delivery-rider/ | 2025-10-25 |
| S30 | K24: pay-on-delivery scams warning | https://k24.digital/entertainment/alex-mwakideu-warns-kenyans-over-rising-pay-on-delivery-scams-targeting-online-shoppers | 2026-05-05 |
| S31 | Streamline Feed: SMS courier scams and riders | https://streamlinefeed.co.ke/news/kenya-courier-scam-sms-mobile-money-fraud-delivery-riders | n.d. |
| S32 | Citizen Digital: South B rider murder and fraud | https://www.citizen.digital/news/south-b-boda-boda-riders-murder-linked-to-online-fraud-syndicate-n373416 | 2025-11 (per search) |
| S33 | MalwareTips: Jiji handset swap | https://malwaretips.com/blogs/jiji-kenya-phone-scam-dummy-handset-swap/ | n.d. |
| S34 | Mwananchi: Jiji car deal scam | https://mwananchi.co.tz/kenya/business/beware-kenyans-lose-cash-in-online-car-deal-scam--2719792 | n.d. |
| S35 | Citizen Digital: boom of social commerce | https://citizen.digital/tech/boom-of-social-commerce-how-kenyan-traders-are-beating-competitors-and-algorithms-to-make-money-n352340 | n.d. |
| S36 | TechCabal: Kenya's silent e-commerce takeover | https://techcabal.com/2024/10/21/kenyas-silent-e-commerce-takeover/ | 2024-10-21 |
| S37 | Quartz Africa: WhatsApp, Facebook, Instagram for African business | https://qz.com/africa/2069970/importance-of-whatsapp-facebook-instagram-for-african-businesses | n.d. |
| S38 | The Standard: half of Kenyans bought via social media | https://standardmedia.co.ke/business/amp/enterprise/article/2001498684/study-half-of-kenyans-have-made-purchases-via-social-media-platforms | n.d. |
| S39 | Kolonell: last-mile dispatch by boda in Nairobi | https://kolonell.com/en/blog/last-mile-delivery-dispatch-boda-nairobi-2026 | 2026 |
| S40 | Capital FM: Bolt enters parcel delivery | https://www.capitalfm.co.ke/business/2025/09/bolt-enters-parcel-delivery-services-in-kenya/ | 2025-09 |
| S41 | AllAfrica: Bolt Send orders +130% | https://allafrica.com/stories/202610010507.html | 2026-10-01 |
| S42 | Techweez: rural Kenya 60% of Jumia orders | https://techweez.com/2025/11/18/rural-kenya-60pc-online-shopping-jumia-report/ | 2025-11-18 |
| S43 | AllAfrica: rural Kenya drives 60% of purchases | https://allafrica.com/stories/202511180063.html | 2025-11-18 |
| S44 | Daily Maverick: click and collect | https://www.dailymaverick.co.za/article/2023-06-18-hate-waiting-all-day-for-your-online-order-click-and-collect-is-solving-one-of-the-biggest-bugbears-of-ecommerce-delivery/ | 2023-06-18 |
| S45 | Pargo | https://pargo.co.za/ | n.d. |
| S46 | BusinessTech: pudo | https://businesstech.co.za/news/industry-news/663321/pudo-the-best-way-to-send-parcels-simply-and-affordably-in-south-africa/ | n.d. |
| S47 | Engineering News: smart locker adoption | https://www.engineeringnews.co.za/article/smart-locker-adoption-soars-amidst-global-increase-in-courier-delivery-and-shipping-demand-2023-03-14 | 2023-03-14 |
| S48 | IOL: Pudo, Pargo, Paxi, PostNet compared | https://iol.co.za/business-report/companies/2023-05-01-comparing-pudo-pargo-paxi-and-postnet-for-parcel-delivery/ | 2023-05-01 |
| S49 | TechPoint: Fez SafeLockers launch | https://techpoint.africa/coverage/fez-sets-a-new-milestone-for-last-mile-delivery-in-nigeria-as-it-launches-its-eco-friendly-safe-lockers/ | 2024-01 |
| S50 | ThisDay: Fez Circle Mall locker | https://www.thisdaylive.com/2025/04/30/fez-delivery-expands-safelocker-service-with-new-location-at-circle-mall-lagos/ | 2025-04-30 |
| S51 | Wamda: Pargo expands to Egypt | https://www.wamda.com/en/2024/10/south-africa-pargo-expands-egypt-4-million-fresh-investment | 2024-10 |
| S52 | Zawya: Mylerz CEO interview | https://www.zawya.com/en/business/interview-with-samer-gharaibeh-ceo-and-founder-of-mylerz-1613214 | n.d. |
| S53 | Parcel and Postal Technology International: Egypt last mile | https://www.parcelandpostaltechnologyinternational.com/analysis/why-the-egyptian-last-mile-is-set-to-boom.html | n.d. |
| S54 | Replit blog: Nisawa in Kigali | https://replit.com/blog/nisawa | n.d. |
| S55 | WeAreTech: Vuba Vuba | https://www.wearetech.africa/en/fils-uk/solutions/vuba-vuba-emerges-as-rwanda-s-leading-local-delivery-platform | 2025-12 |
| S56 | Parcel and Postal Technology International: Smartbox India | https://www.parcelandpostaltechnologyinternational.com/news/lockers-pudo/smartbox-launches-parcel-locker-network-in-india.html | n.d. |
| S57 | Business Standard: Blue Dart and India Post lockers | https://business-standard.com/companies/news/blue-dart-introduces-automated-digital-parcel-lockers-with-india-post-123112000340_1.html | 2023-11-20 |
| S58 | TechCrunch: QikPod | https://techcrunch.com/2015/12/09/qikpod/ | 2015-12-09 |
| S59 | Rio Times: Mercado Libre buys Kangu | https://www.riotimesonline.com/mercado-libre-buys-100-of-kangu-delivery-platform/ | 2021 |
| S60 | Rakuten Insight: Southeast Asia e-commerce logistics | https://insight.rakuten.com/parcelmonitor-com-the-e-commerce-logistics-race-south-east-asia | 2021 |
| S61 | VietnamNet: Vietnam logistics bottlenecks | https://vietnamnet.vn/en/vietnam-logistics-bottlenecks-time-for-new-infrastructure-model-2481893.html | n.d. |
| S62 | ABS-CBN: LBC pick-up services | https://abs-cbn.com/advertorial/business/08/03/18/lbc-launches-safe-delivery-pick-up-services-for-online-sellers | 2018-08-03 |
| S63 | DHL Philippines: Hubbed/M Lhuillier pickup points | https://www.dhl.com/ph-en/home/press/press-archive/2022/dhl-express-partners-with-hubbed-m-lhuillier-to-expand-shipment-pick-up-points-in-the-philippines.html | 2022 |
| S64 | Daraja C2B SDK docs (third-party) | https://daraja.hexdocs.pm/Daraja.C2B.html | n.d. |
| S65 | Safaricom: M-PESA reversal terms | https://safaricom.co.ke/media-center-landing/terms-and-conditions/m-pesa-reversal | n.d. |
| S66 | Nation: power cuts in Kenya | https://nation.africa/kenya/business/power-cuts-in-kenya-here-s-what-went-wrong-and-how-to-fix-it-8447044 | n.d. |
| S67 | The Standard: Blackout Wednesday | https://www.standardmedia.co.ke/business/amp/financial-standard/article/2001537461/blackout-wednesday-why-you-experience-weekly-power-outages | 2025 |
| S68 | Business Daily: reserve shrinks to 3.3% | https://www.businessdailyafrica.com/bd/corporate/industry/kenya-risks-electricity-cuts-as-reserve-shrinks-to-3-3pc-5572288 | n.d. |
| S69 | Streamline Feed: March blackouts | https://streamlinefeed.co.ke/news/energy-cs-wandayi-explains-march-blackouts-amid-heavy-rains | 2026 |
| S70 | Techweez: 4G/3G coverage 96% | https://techweez.com/2022/03/02/kenya-4g-3g-network-coverage-96-percent/ | 2022-03-02 |
| S71 | Nation: Uganda pips Kenya in mobile internet | https://nation.africa/kenya/business/uganda-pips-kenya-in-mobile-internet-access-4099248 | n.d. |
| S72 | Dig.Watch: Kenya | https://dig.watch/countries/kenya | n.d. |
| S73 | ecommerceDB: Kenya | https://ecommercedb.com/markets/ke/all | 2025 |
| S74 | Spherical Insights: Kenya e-commerce | https://www.sphericalinsights.com/blogs/kenya-s-e-commerce-market-set-for-rapid-growth-as-digital-payments-and-online-shopping-expand | n.d. |
| S75 | Business Today: Kenya's booming e-commerce | https://businesstoday.co.ke/kenyas-booming-e-commerce-what-is-driving-it/ | n.d. |
| S76 | AllAfrica: Kenya's new SIM rules | https://allafrica.com/stories/202511190115.html | 2025-11-19 |
| S77 | CM Advocates: SIM registration regulations 2025 | https://cmadvocates.com/en/blog/kenyas-sim-registration-regulations-2025-a-new-era-for-digital-identity-inclusion-and-compliance | 2025 |
| S78 | DHL Kenya: customs duty, VAT, IDF, RDL | https://www.dhl.com/discover/en-ke/logistics-advice/import-export-advice/Kenya-Customs-Charges--Duty-VAT-IDF-and-RDL | n.d. |
| S79 | Kenya Times: Nairobi licence fee breakdown | https://thekenyatimes.com/counties/nairobi-county-breakdown-of-licence-fees-for-billboard-advertising-and-traders-under-new-policy/ | 2026 |
| S80 | arXiv: dynamic demand management for parcel lockers | https://arxiv.org/pdf/2409.05061 | 2024 |
| S81 | ParcelsApp: parcel locker pickup times (InPost 72 h) | https://parcelsapp.com/en/parcel-locker-pickup-times | n.d. |
| S82 | DHL Kenya: trust factor in online shopping | https://www.dhl.com/discover/en-ke/e-commerce-advice/e-commerce-trends/the-trust-factor-powering-kenya-s-online-shopping-boom | n.d. |
| S83 | DHL Kenya: rural delivery | https://www.dhl.com/discover/en-ke/small-business-advice/growing-your-business/turning-rural-delivery-into-business-growth | n.d. |
| S84 | The Star: online trade faces trust, delivery, payment hurdles | https://beta.the-star.co.ke/business/markets/2025-09-18-kenyas-online-trade-faces-trust-delivery-and-payment-hurdles | 2025-09-18 |
| S85 | Kenyans.co.ke: robbers target gated Nairobi estates | https://www.kenyans.co.ke/news/116663-alarm-raised-robbers-driving-high-end-cars-target-gated-nairobi-estates | 2025-09 |
| S86 | The Star: Syokimau insecurity | https://www.the-star.co.ke/counties/eastern/2026-07-04-syokimau-residents-raise-concern-over-rising-insecurity | 2026-07-04 |
| S87 | Expat.com forum: sending and receiving packages in Kenya | https://www.expat.com/en/forum/africa/kenya/817794-sending-and-receiving-packages-in-kenya.html | n.d. |
| S88 | Business Daily: reputation challenge for courier firm | https://www.businessdailyafrica.com/bd/opinion-analysis/columnists/reputation-challenge-for-courier-firm-3390128 | n.d. |
| S89 | Kenyan Wall Street: Posta under pressure (403) | https://kenyanwallstreet.com/posta-kenya-under-pressure-as-e-commerce-shoppers-seek-better-delivery-options | 2026-08 |
| S91 | The Star: CA raids unlicensed couriers | https://www.the-star.co.ke/news/2025-08-21-ca-raids-unlicensed-courier-service-providers-arrests-9 | 2025-08-21 |
| S92 | CA: public consultation on postal-courier market structure | https://www.ca.go.ke/sites/default/files/2025-09/Public%20Consultation%20-%20Postal-Courier%20Market%20Structure_0.pdf | 2025-09 |
| S93 | TechCentral: And Africa smart lockers (also covers SmartParcel/USSD context) | https://techcentral.co.za/and-africa-llc-launches-smart-locker-delivery-service-in-sa-andprom/169819/ | n.d. |
| S94 | Capital FM: Moi University Unimall | https://www.capitalfm.co.ke/thesauce/moi-university-students-cash-unimall-delivery-business/ | n.d. |
| S95 | Citizen Digital: Estlands businesses and outages | https://citizen.digital/article/when-the-lights-go-dark-nairobi-estlands-businesses-grapple-with-costly-outages-n377954 | n.d. |
| S96 | The Star: customers cheating traders via M-Pesa | https://www.the-star.co.ke/opinion/star-blogs/2021-08-26-adhiambo-rahab-customers-cheat-businesspeople-through-m-pesa | 2021-08-26 |
| S97 | Business Daily: ride-hailing bets on motorbikes | https://www.businessdailyafrica.com/bd/corporate/shipping-logistics/ride-hailing-firms-bet-big-on-motorbikes-5568514 | n.d. |
| S98 | Jumia Kenya: rural e-commerce report (PDF, not opened) | https://group.jumia.com/download/files/community/articles/jumia-kenyas-2nd-rural-e-commerce-report-expanding-access-driving-inclusion-connection-border-to-border-1771847915.pdf | 2026 |

Count: 97 listed (S90 unused). Sources opened and read in full or in the relevant part: S1, S8, S12, S14, S15 (first paragraph only), S28, S29, S30, S42. Every other source was consulted through search summaries only.
