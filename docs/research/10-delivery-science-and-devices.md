# 10 — Delivery science, addressing, trust and low-resource devices (beyond lockers)

Research date: 2026-12-24. Desk research only (web). Four parallel readers each wrote a notes file; this document is the merged and edited result. It does not repeat `03-science-and-expert-knowledge.md` (locker location, capacity, dwell, admission). Where a number below is also in 03 it is cross-referenced, not re-derived.

## 0. How to read this

**Tags.**
- **VERIFIED** — the paper, report or page was opened and the passage read. Where only a fetch tool's summary of an HTML page was seen, the entry says "(via summary)". Where a PDF was read from extracted text, it says "(text)".
- **ABSTRACT-ONLY** — abstract or catalogue record only.
- **REPORTED** — search snippet, press, vendor page or secondary source.
- **INFERRED** — my arithmetic or judgement from other entries.

**Evidence kind**, always stated for numbers: **FIELD** (measured in operations or an experiment), **OBS-CF** (observed data compared with a model-computed counterfactual), **MODEL** (simulation, replay, theory or an assumed input), **SURVEY**, **VENDOR** (measured by a company selling a related product, method not auditable), **TARGET** (a regulatory or design target, not a result).

### Headline conclusions

1. **The evidence base for the platform's actual setting is thin.** Nothing independently measured was found for: stops per hour or minutes per stop for motorcycle couriers anywhere; minutes lost searching for a recipient; share of deliveries needing a call to the recipient; customer pin-drop error; first-attempt failure, recipient-not-found or return rates in Kenya, Nigeria or East Africa; rider cash shortfall; rider no-show; hub or counter queueing; USSD drop rates in Kenya; ODK/CommCare sync conflicts; the effect of one-time codes, photos or geofences on disputes; any randomised test of notifications or time-window choice on failure.
2. **What is solid** (measured, opened, and relevant): Kenya device and network counts from the regulator and the national household survey (sections 4.2); cargo-bike and van service-time distributions from Seattle, London and Brussels; the courier-versus-optimiser gap in Shanghai; learned delivery points from rider GPS (JD, Amazon); USPS scan-compliance audits; Medhi et al. on non-literate users; Fairwork Kenya.
3. **What is weak**: almost every rate for failure, COD, return-to-origin, churn and fraud comes from vendors, company filings or executives' statements. Their direction is consistent (cash on delivery is several times worse than prepaid in India), their levels are not trustworthy for Kenya.
4. **Practical consequence for the simulation:** for 8 of the 9 requested parameters the honest default is a wide prior plus a plan to measure it in the first pilot. Section 6 gives the ranges and says which are borrowed.

## 1. Last-mile operations beyond lockers

### 1.1 Stops per hour and service time, by vehicle (measured)

| Vehicle / place | Measure | Value | Kind |
|---|---|---|---|
| Truck, downtown Seattle, 9–13h, 2018 [O1] | delivery locations/hour | 17 (before pilot), 20 (during) | FIELD |
| Cargo e-bike, same area, one bike one month [O1] | delivery locations/hour | 5 (rising over the month); 16 locations and 59 packages per tour vs 40–62 and 248–296 for trucks | FIELD |
| Amazon van, 4 US cities [O2] | service time per stop | median 102 s, mean 154 s, P10–P90 42–314 s; mean travel between stops 80 s | planned by Amazon's model, **not observed** |
| Cargo bike, London and Brussels GPS [O2] | service time per stop | median 210 s (London), 223 s (Brussels); P10–P90 95–429 s | FIELD, small fleets |
| Couriers, Shanghai (Cainiao) [O3] | stops per route | mean 12.65, median 8 | FIELD data |
| Couriers, Beijing Ele.me [O21] | orders per delivery wave | about 3.4 (INFERRED from two counts) | ABSTRACT-ONLY |
| Motorcycle couriers, Africa/India/SE Asia/LatAm | stops/hour, minutes/stop | **nothing measured found** | — |

The Amazon figure is a planning input. The UFL truck "stop" is a parking dwell that serves several locations (median 17.5 min), so it is not a per-address time. Anecdote only for motorcycles: one SafeBoda rider says about 12 deliveries a day [O22, REPORTED]; Kampala boda passenger trips averaged 31/day [O23, REPORTED]. Neither is a stops-per-hour figure.

### 1.2 Routing and dispatch: what the field says versus the models

- **Human couriers do not follow the optimiser, and the model says they pay for it.** In 1.4M Shanghai deliveries, couriers chose the TSP's next stop 47% of the time (65% with 2 left, under 30% with 14 or more left). Their chosen sequences had median +54% predicted travel time over the TSP route, but the TSP ignores time windows, parking, stairs and local knowledge, and only 6.2% of routes beat it [O3]. This is OBS-CF, not a field A/B test. Read it as "an optimiser's suggestion will be overridden about half the time", not "couriers lose 54%".
- **Pooling and batching.** On public Meituan data, a 3-minute wait window pooled over 90% of jobs and saved about 30% of travel distance (upper bound 50%); a 1-minute window saved over 20% [O4, MODEL/replay]. The only live evidence is Meituan's own A/B: orders per hour +3.7%, single-order couriers −16.3 percentage points; in one noon-peak hotspot, courier efficiency +45–55% [O5, FIELD but vendor-authored, no significance test, read via summary]. Over 85% of orders in the Meituan data were already pooled [O4].
- **Dispatch delay.** Meituan offers orders about 5 min after placement and assigns 3–5 min after creation at the lunch peak [O4]. Delay is a deliberate lever, not an inefficiency.
- **Crowd-shipping.** No field trial of an operating platform was found. The one experiment is nine volunteer cyclists in The Hague: about 5 hand-overs per parcel, 727–852 s per delivery, which shows relay behaviour but not cost or supply [O6, FIELD, tiny]. A Bain team's own driving for a platform in Australia/NZ reported US$1.40 vs $4.60 per unit [O24, REPORTED, anecdote]. Simulation literature on crowd versus dedicated fleets finds dedicated fleets generally better except under surges [O25, REPORTED].
- **Route deviation is normal.** A beverage distributor's drivers deviated from plan on about half of routes in Mexico and four in five in the US; a model predicted deviation with 71–84% accuracy [O7, article only].

### 1.3 Hubs, micro-hubs, consolidation with public transport

- Cargo-bike telematics from London: bikes were 1.61× faster than modelled van routes; parcels/hour quoted as 7 vs 4 or 10 vs 6 depending on the outlet; van side modelled [O26, REPORTED, supplier data]. Brussels 10.1 vs 4.9 deliveries/h is a LinkedIn post [O27, REPORTED, low confidence].
- A micro-hub plus e-bike network model found 7.7% less vehicle travel per package at highest demand and no significant cost difference [O28, MODEL, REPORTED].
- **Freight on passenger transit (matatu, bus):** only concept and simulation work from Europe [O29–O31, REPORTED]. **Nothing measured in Africa or Latin America.**
- **Hub dwell, consolidation delay, load factors:** nothing measured found.
- Kenya-specific: a study of walking and freight in Nairobi streets exists (Gateri et al. 2026, not opened) [O32, REPORTED]; interviews with seven Kenyan online-retail managers name the missing national addressing system as the main last-mile problem [O33, REPORTED].

### 1.4 Failed first attempts, presence, time windows, returns

- **Measured (Canada, one operator):** 6.68% of 183,872 stops had some failure; customer-not-home 1.46%, rescheduled by dispatch 0.80%, refused 0.60%, cancelled 0.49%, not in stock 0.34%. Confirmation-call status was the strongest association with not-at-home (voicemail raised failure) — an association, not a tested effect [F1, VERIFIED text, FIELD].
- **Seattle downtown:** failed first deliveries 0.8% (truck), 0.7% (e-bike), dense commercial addresses [O1].
- **Vendor and press figures** (8–20% "typical"; Germany first-attempt success 92.8% in Q1 2024 falling to 80.4% in Q1 2025; "no one home" 36–55% of failures) are REPORTED, definitions unknown [F7–F10].
- **Time-window presence model:** assigning windows by modelled presence raised the hit rate from 82% to 97.9% and cut cost per parcel about 16%, but the 82% baseline follows from assumed presence profiles [F3, MODEL, VERIFIED].
- **Notification effect:** vendor claims of "35% fewer failures" have no study behind them [F11, REPORTED]. No controlled test found.
- **Returns:** US online returns 24.5% of sales value, in-store 8.7%, total 13.2% (2024) [F12, REPORTED, industry report]. Kenya/Nigeria return rates: nothing found. In six African markets over a third of surveyed small sellers said customers found returning items difficult [F2, SURVEY]; COD lets buyers refuse at the door, which pushes returns into delivery.
- **India return-to-origin (RTO):** COD 22–38% vs prepaid 1.5–5.3%, from a vendor network (37.5% vs 5.3%), a marketplace's prospectus (22.3% vs 2.7% in FY25; 24.2% vs 3.6% H1 FY26) and a seller platform (30.1% vs 1.5%) [F4, F13, VENDOR/REPORTED]. About 97% of RTOs began with a failed attempt; first-failure attribution (vendor model): COD refusal or non-payment 28–38%, address failure 18–26%, unreachable 14–20%, fake orders 6–12%. Selection effects are not controlled: customers who choose COD differ.

## 2. Addressing where streets have no names

### 2.1 What exists

- **Plus Codes (Open Location Code):** open specification; 10 digits ≈ 13.9 m cell at the equator, 11 digits ≈ 2.8×3.5 m; short codes need a reference locality and can recover to the wrong place if it is far [A9, VERIFIED]. Google's Address Maker has been used in The Gambia, South Africa, Kenya (application-based, no adoption counts or accuracy evaluation found) [A10, REPORTED].
- **what3words:** a reconstruction from the patent, with a substitute word list, estimated that 20–26% of addresses have more than 3 confusable other addresses and about two-thirds have at least one; this is MODEL, preprint, not field data [A1, VERIFIED text]. UK mountain-rescue complaints of "dozens" of wrong addresses have no denominator [A11, REPORTED]. No independent evaluation of Mongolia or Rwanda was found [A12, REPORTED].
- **National systems:** Kenya has a draft National Addressing Policy (2023) and a KEBS draft standard (2024); a 2025 conceptual paper reviews the policy but measures nothing [A6, VERIFIED]; enactment not confirmed. India's DIGIPIN (2025; 10 characters, cell ≈ 3.8 m), Nigeria's postcode (launched 1 Oct 2026), Ghana's digital address and Rwanda's street naming are all REPORTED only [A13–A16]. A critique of Ghana's system says uptake was driven by ID-card requirements and delivery apps barely used it [A15, REPORTED]. Kenya had no national addressing standard per the GSMA Africa e-commerce report, which says poor addressing causes delayed and failed deliveries and false delivery claims [F2, VERIFIED].
- **Map data in the setting:** open building footprints average 24% completeness in urban centres worldwide and 30% in Sub-Saharan Africa (modelled), with no Nairobi, Lagos or Kampala figure [A8, VERIFIED via summary]. Google and Microsoft building footprints overlap OSM polygons in Nairobi only 32% and 41% of the time (IoU 0.40 and 0.52), with OSM itself the reference [A7, via summary, low confidence in exact figures].

### 2.2 What is measured about finding the door

- **Commercial geocoders in China** are within 300 m for 80.9% of addresses; courier-confirmed delivery coordinates are within 300 m only 50.3% of the time, because couriers confirm early or late [A2, VERIFIED text, FIELD].
- **Learning delivery points from courier traces** raised 300 m accuracy to 93–95% (100 m accuracy only 45–50%) and in an A/B test cut parcel re-routings by 3.3% (910 per day) [A2]. At Amazon, a learning-to-rank model cut median error about 16-fold against the previous method on a labelled sample and improved service time significantly in a 10% live test (US; no number given) [A4]. Amazon India and UAE text-embedding geocoding cut median error 42.8% (India) and 90.3% (UAE) against a locality centroid, absolute metres withheld [A3].
- **Search time:** no measured minutes. An analogy only: modelled parking search at 9 minutes per stop made search 77% of a Cook County tour [A5, MODEL, assumed input].
- **Phone-call navigation:** a Rwandan postal operator relied on street numbers or phoning recipients, with gaps outside cities [A17, REPORTED]. No call-rate was found anywhere.
- **Interventions with measured effect:** learned delivery points (A2, A4). Customer pin confirmation, landmark fields, WhatsApp location share, address-from-photo: **nothing measured found**; only vendor and patent descriptions.
- **UPU brief** claims first-attempt success up to 23% higher with better addresses, and a vendor survey attributes 19% of failed deliveries to inaccurate addresses (UK/US/Germany); neither method was seen [A18, A19, REPORTED].

## 3. Proof of delivery, trust, riders, cash on delivery

### 3.1 Proof of delivery and fraud

- No measurement was found of how one-time codes, photos, geofences or signatures change dispute or fraud rates. Carriers list photo, geolocation, one-time passcode and signature as accepted proof [F14, REPORTED].
- **Location spoofing:** a location-intelligence vendor reports 11.9M spoofed events across 80,000 delivery-app devices (no denominator, no period), driver apps at 6.5× the spoofing rate of other app types, 2.6% of devices with several driver accounts [F15, VERIFIED release, VENDOR]; a case study of one platform: about 1% of couriers spoofing, about 3% multi-account [F16, REPORTED].
- **Dispute rate:** the "2–3% not-received" figure in a vendor blog is an example, not data [F17, REPORTED].
- **Wrong-place scans:** USPS analytics found about 0.1% of two billion delivery scans (1.9M) were made at the post office rather than the address [D2/D3, FIELD]; 8.3M scans had no location at all because of GPS obstruction or devices without GPS [D3].
- **Sellers' fraud experience:** 19–45% of surveyed African small sellers reported fraudulent or incorrect transactions (country mapping unrecovered; all payment types) [F2, SURVEY].
- **Mis-sent money:** about 70% of 30 Rwandan merchants had made a mis-send or wrong-amount error, 95% of those wrong-recipient; 17 of 30 checked payment on the customer's phone because SMS confirmations were delayed or went only to the owner [D5, VERIFIED text, interviews].

### 3.2 Riders and platform workers

- **Kenya (Fairwork 2022, interviews, not representative):** no platform could evidence net earnings at the KES 15,201 monthly minimum wage; workers reported about 12 hours a day and 60 hours a week; Glovo and Little scored 4/10, Jumia Food 0; only Glovo and Uber evidenced insurance or training [F5, VERIFIED text]. A December 2023 edition could not be opened [F20, REPORTED: Glovo, Little Ride, Yego 3/10].
- **Safety:** the only Kenyan rider study found sampled only riders who had crashed (n=200, Thika, 2014), so it gives no crash rate; night-time injury unadjusted OR 5.3 [F6, VERIFIED text]. A hospital-based report found 56% serious injury among injured motorcyclists [F21, REPORTED]. No crash rate per rider-kilometre or per rider-year was found.
- **Churn:** Zomato's CEO is quoted at 65% annual attrition and 2.3% of riders active over 250 days a year; a Zepto director says 20–30% monthly churn in quick commerce [F22, F23, REPORTED, executive statements]. A small TISS dissertation found 72% of 6–12-month riders planning to leave [F24, REPORTED]. **Nothing for Kenya or Africa.**
- **ILO** (12,000 workers, 100 countries): platform work is the main income for 90% of app-delivery workers; developing-country platform workers earn about 60% less after controls [F25, REPORTED]. SE Asian Fairwork reports (Thailand 2025, Indonesia 2023) describe 10–14 hour days and below-minimum pay after costs [F26, REPORTED].
- **Rider no-show:** nothing measured.

### 3.3 Cash on delivery

- **Share:** conflicting. Cash as the main online payment method: Kenya 40%, Egypt 57%, Morocco 66% (Statista, 2022); Kenya cash about 5% of e-commerce and Nigeria COD down 17% in a year (dLocal, 2025); mobile wallets 58% in Kenya (trade.gov). Definitions differ [F27–F29, REPORTED]. India: COD 60–65% of orders (2024) and a marketplace's COD share falling from 88.7% (FY23) to 72.0% (H1 FY26) [F4, F13].
- **Seller view:** COD was the preferred method of many small sellers in six African markets, up to about three quarters of micro-sellers in at least one, and is "resource heavy to manage and prone to theft" [F2, VERIFIED].
- **Prepay nudges:** a vendor claims a WhatsApp nudge within 30 minutes converts 8–12% of COD orders [F30, REPORTED, no method]. India's prepaid share rose from 32% (2024) to 41% (2025) [F4].
- **Rider cash theft:** anecdote only (one case of about US$8,000 over two months) [F31, REPORTED]. **No measured shortfall rate exists.** The Kenyan money-handling constraints are covered in 04 and 06.

## 4. Any-device and low-resource computing

### 4.1 USSD, SMS, IVR, WhatsApp

- **USSD at scale:** the only operator-measured success figure found is MTN Uganda, about 91.5–92% of roughly 2 billion sessions a month (early 2022; "success" undefined) [D4, VERIFIED text, FIELD operator]. A design target of 0.1–1% completion failure [D12] and a simulated 98–99% [D13] are not measurements. Kenya USSD drop rates: nothing found.
- **SMS:** application-to-person failure 0.44–0.86% a month in MTN Uganda, 1.2–1.6 billion messages a month [D4, month-value alignment uncertain]. Kenya's regulator target is over 95% delivered, with best practice under 30 s for 95% [D7, TARGET]; no measured latency distribution found. A merchant's anecdote: "only three of six" payment confirmations arrive immediately [D5].
- **IVR:** across 37,500 calls in 44 campaigns (Tanzania, Uganda, Rwanda, Ghana, Colombia), completion was 16–38% outside the pre-consented Colombia sample; airtime US$0.04–0.10 a minute [D10, via summary, FIELD, author ran most studies].
- **Two-way SMS in Africa** (31 trials, 17 in Kenya): appointment attendance RR 1.03 (0.95–1.12), medicine adherence RR 1.14 (1.07–1.21) [D11, via summary, high risk of bias].
- **Mobile money usage:** in the Rwanda interviews 27 of 30 merchants used USSD exclusively [D5].
- **SIM swap:** Safaricom reported 47 investigations (+327%) in 2025; an Interpol-linked figure cites 123,000 fraudulent SIMs. Press only [D14, REPORTED].

### 4.2 Kenya and East Africa device and network facts

| Indicator | Value | Period | Source | Tag |
|---|---|---|---|---|
| Mobile SIM subscriptions | 84.09M (157.7% of population; SIMs, not people) | Jan–Mar 2026 | CA sector statistics [D1] | VERIFIED |
| Smartphones / feature phones | 50.18M (63.7%) / 28.53M (36.3%, my arithmetic) | same | [D1] | VERIFIED / INFERRED share |
| Mobile broadband share of data subscriptions | 84.4% | same | [D1] | VERIFIED |
| Mobile money subscriptions; agents | 53.4M; 602,470 | same | [D1] | VERIFIED |
| Individual mobile phone ownership | 53.7% (urban 64.6, rural 48.6); users 64.9% incl. 11.3% sharers | Mar–May 2024 | KNBS/CA Housing Survey, 25,000+ households [D8] | VERIFIED |
| Household phone ownership; internet access | 93.8%; 36.3% | 2023/24 | [D8] | VERIFIED |
| Individual internet use | 35.0% (Nairobi 64.7, Turkana 12.7) | 2023/24 | [D8] | VERIFIED |
| Data availability, operator counters | Safaricom 98.5%, Airtel 95.2%, Telkom 73% | FY2024/25 | CA QoS [D6] | VERIFIED, with the report's caveat that its own measurement system was unavailable |
| Drive-test score vs 80% target | Safaricom 90.4, Airtel 76.5, Telkom 47.9 | FY2024/25 | [D6] | VERIFIED |
| Pay-as-you-go tariff | data KSh 4.65/MB, SMS about KSh 1.18 | Q3 FY25/26 | [D1] | VERIFIED; not bundle prices |
| Mean price of 1 GB | US$0.59 (rank 57/237) | probably 2023 | cable.co.uk survey [D15] | VERIFIED via summary, year uncertain |
| Android versions, web traffic | 13: 17.6%, 15: 16.9%, 14: 15.6%, 12: 12.8%, 16: 11.6%, 11: 10.4% | Jul 2026 | StatCounter [D16] | REPORTED, over-represents browsing devices |
| Outages | utility SAIDI about 113 h/yr or 8.4 h/month (units unreconciled); firms modal 3–5 outages/month (2013, unweighted) | 2013–2026 | KPLC, EPRA, World Bank [D17, D18] | REPORTED |
| RAM classes, Android Go share, SSA smartphone share, Opensignal Kenya speeds, A4AI Kenya affordability 2024/25 | **not found** | — | — | — |

Press coverage mixes these up: 53.7% is individual ownership, 93.8% is households, 35.0% is internet use, and one often-quoted 94.6%/23.8% pair is for households with children under 15 only [D8, D19].

### 4.3 Usability, offline, power

- **Low-literacy users (Medhi et al. 2011, India; Kenya ethnography only):** in a mobile-banking task with 58 non-literate and semi-literate subjects, text/USSD interface 0% task completion, spoken dialogue 72%, graphical interface 100% (13 vs 5.2 minutes for voice; slower, with many more prompts). Data entry errors per entry: electronic forms 4.2%, SMS 4.5%, a live operator 0.45% [D9, VERIFIED text, FIELD, small n, dated handsets]. In Kenya, South Africa and India the interviews showed a strong preference for voice calls over texting.
- **Older users:** a field note that older farmers largely did not respond to IVR [D20, REPORTED]; no measured older-user study found.
- **Offline-first data collection:** design papers claim disconnected operation (ODK 2.0, ODK-Liberia) [D21, REPORTED]. **No measured sync-conflict rate, battery study or CommCare/KoBo evaluation with numbers was found.**
- **Charging and power:** old Uganda field data put off-grid charging at US$1–3 a month; Kenyan outage figures are unreconciled (table above). No device battery study was found.

## 5. Reliability engineering applied to logistics

- **Scan compliance.** USPS's true scan-compliance rates are "business proprietary"; GAO reports that all but one of 67 districts met goals, one district missed about 0.73% of expected delivery scans in a week (about 155,000 parcels fiscal-year-to-date), 84% of scans are automated and 16% handheld, and causes were procedures not standardised and supervisors not monitoring [D2, VERIFIED text, FIELD]. The OIG audit of two billion scans: about 0.1% were wrong-place stop-the-clock scans, 5% of scans were manual, and the audited subset was 25.5M scans [D3]. The widely repeated "33%" is a share of that subset, not of all scans.
- **Misloads and mis-sorts.** Misloads 0.01–0.1% hub-to-hub, 0.1–0.3% at preload, about 0.2% in the last mile [D22, REPORTED, study not opened]. A 0.25% mis-sort figure is a 2014 trade-column opinion [D23] and should not be used. No measured mis-sort rate found.
- **Lost parcels.** UK/EU peak 2024: 0.06% declared lost, up to about 0.7% including parcels with no tracking update for five days [D24, REPORTED, vendor platform data].
- **Outages.** Nothing found on measured cost of logistics-system outages. Kenyan network availability figures are in 4.2.
- **Human error at hand-offs.** Evidence is indirect: wrong-recipient mis-sends (70% of merchants, D5), operator versus form entry errors (D9), USPS wrong-place scans (D3).
- **Queueing at counters and hubs.** Nothing measured. Locker and service-point capacity is modelled as a finite queue [D25, MODEL, REPORTED]. Pickup dwell: Seattle building locker median 4.2 h, mean 12.5 h, 84% within 24 h, 99% within a week; delivery inter-arrival exponential, mean 43.7 min; 3.8 packages per courier batch [D26, VERIFIED text]. Public-network dwell is in 03.

## 6. Numbers for simulation

"Default" is my suggestion and is **INFERRED** unless stated. Where nothing measured exists the default is a prior for sensitivity analysis, to be replaced by pilot data. Kind: F=FIELD, M=MODEL, V=VENDOR, S=SURVEY, T=TARGET, A=anecdote.

| Parameter | Value / range found | Place | Year | Source | Tag | Suggested default (INFERRED) |
|---|---|---|---|---|---|---|
| Stops/hour, truck/van | 17–20 locations/h (F); van planned 102 s service + 80 s travel ⇒ about 20/h (my arithmetic) | Seattle; US | 2018; ~2021 | O1; O2 | VERIFIED | 15–20 |
| Stops/hour, cargo bike | 5 (F, one bike); service median 210–223 s | Seattle; London, Brussels | 2018; 2021–23 | O1; O2 | VERIFIED | 5–10 |
| Stops/hour, motorcycle | **nothing measured**; anecdote ~12 deliveries/day (A) | Kampala | 2022 | O22 | REPORTED | prior 4–12, wide; calibrate in pilot |
| Minutes per stop | van median 1.7 min, bike 3.5–3.7 min (planned/FIELD); Seattle walk to door median ~30 m | US, UK, BE | 2018–23 | O1; O2 | VERIFIED | motorcycle prior 3–6 min incl. finding recipient |
| Stops per route/wave | mean 12.65 (median 8) Shanghai; about 3.4 orders per wave Beijing | China | 2020–23 | O3; O21 | VERIFIED; ABSTRACT-ONLY | — |
| Batching window | 1 min ⇒ >20% distance saved; 3 min ⇒ ~30% (M) | China | 2022 data | O4 | VERIFIED | 1–3 min hold |
| Dispatch delay | offered ≈5 min; assigned 3–5 min at peak | China | 2022 | O4 | VERIFIED | 2–5 min |
| Failed first attempt | 6.68% any failure (F, Canada); 0.7–0.8% (Seattle); vendor 8–20%; Germany ≈19.6% not first-attempt-delivered Q1 2025 (V) | CA; US; DE | 2018–25 | F1; O1; F7 | VERIFIED; REPORTED | Kenya prior 5–15%, split by prepaid vs COD |
| Recipient-not-found | 1.46% of stops not-at-home (F, Canada, scheduled); share of failures 36–55% (V); India unreachable 14–20% + address 18–26% of RTOs (V) | CA; global; IN | 2018–26 | F1; F8–9; F4 | VERIFIED; REPORTED | prior 3–10% of stops (no African measurement) |
| Address-related share of failures | 19% (V survey, UK/US/DE); "up to 23% uplift" (method unseen) | — | 2021; 2025 | A18; A19 | REPORTED | — |
| Delivery-point accuracy | geocoder 80.9% within 300 m; courier "delivered" coordinate 50.3% within 300 m; learned 93–95% within 300 m, 45–50% within 100 m | China | 2022 | A2 | VERIFIED | model pin error as heavy-tailed, median unknown |
| Return rate | US online 24.5% of value; Kenya **nothing measured** | US | 2024 | F12 | REPORTED | prior 5–20% by category |
| RTO / refusal (COD) | COD 22–38% vs prepaid 1.5–5.3% | India | FY25–26 | F4; F13 | VERIFIED page; VENDOR/filing | COD refusal as a separate input, 10–30% prior if COD allowed |
| Cash shortfall | **nothing measured**; anecdote; an unsourced "2–5%" claim should not be used | — | — | F31 | REPORTED | model as a stress scenario, not a rate |
| Rider no-show / acceptance | **nothing measured** | — | — | — | — | prior 5–15% per shift |
| Rider churn | 65% annual (Zomato, A); 20–30% monthly (Zepto, A); Kenya **nothing** | India | 2023–25 | F22; F23 | REPORTED | 40–100% annual for scenario analysis |
| Rider hours | 12 h/day, 60 h/week; earnings below KES 15,201 minimum wage not evidenced | Kenya | 2022 | F5 | VERIFIED | — |
| Hub / micro-hub dwell | **nothing measured** | — | — | — | — | treat as a policy parameter (cut-off times) |
| Pickup-point dwell | locker: median 4.2 h, mean 12.5 h (building, Seattle); public networks longer — see 03; staffed point in Africa **nothing measured** | Seattle | 2023 | D26; 03 | VERIFIED | use 03's defaults for lockers; staffed point prior median 24 h |
| Scan compliance | missed delivery scans 0.73% (one district-week); wrong-place 0.1%; 16% manual | US | 2016–18 | D2; D3 | VERIFIED | missed scan 0.5–2% in a developing network |
| Lost parcel / misload | 0.06–0.7% (V); misload 0.01–0.3% (V) | UK/EU | 2024 | D24; D22 | REPORTED | 0.1–0.5% |
| USSD session success | about 91.5–92% (F operator); 98–99% (simulated, not usable) | Uganda | 2022 | D4; D13 | VERIFIED | 90–95% per session, multi-step flows multiply |
| SMS failure | 0.44–0.86% (F operator); latency target 95% under 30 s (T) | Uganda; Kenya | 2021–25 | D4; D7 | VERIFIED | 1–3% failure, tail delays of minutes |
| IVR completion | 16–38% | 5 countries | 2015–21 | D10 | VERIFIED via summary | — |
| Non-literate task completion | text/USSD 0%; voice 72%; graphics 100% | India | 2011 | D9 | VERIFIED | — |
| Network availability | data availability 98.5% / 95.2% / 73% by operator | Kenya | FY24/25 | D6 | VERIFIED, caveated | outage windows per operator |
| Power outages | 8.4 h/month (utility) or modal 3–5/month (firms, 2013) | Kenya | 2013–26 | D17; D18 | REPORTED | assume daily short outages for field devices |
| Feature-phone share of devices | 36.3% | Kenya | 2026 | D1 | VERIFIED + INFERRED | 35% |
| Individual phone ownership | 53.7%; 11.3% of users borrow | Kenya | 2024 | D8 | VERIFIED | 50–55% own; sharing frequent |

## 7. Design rules and open problems

### 7.1 Twenty evidence-backed design rules

Each rule names its evidence and how strong it is. Rules built on weak evidence say so and ask for a measured pilot.

1. **Never rely on one address system.** Store free text, a customer-confirmed pin, a landmark, a phone number, and optionally a Plus Code. Building data covers about 30% of Sub-Saharan urban areas, what3words has modelled confusability, and Kenya's national scheme is still a draft [A1, A6, A8]. *Strong on the problem, none on the best combination.*
2. **Learn delivery points from your own handover events**, not from a map. Courier-derived points lifted accuracy and cut re-routings in two large operators [A2, A3, A4]. Keep a per-recipient and per-neighbourhood point store with confidence.
3. **Label learning data with a trusted handover, not "delivered" taps.** Courier-confirmed coordinates were within 300 m only 50.3% of the time [A2]. A recipient code entered at the door gives a cleaner label. *INFERRED combination.*
4. **Offer out-of-home delivery as the default for hard addresses.** Addressing is named as the cause of failed deliveries and false claims in the region [F2, O33]; a pickup point turns the last 100 m into a known coordinate. *INFERRED; no measured comparison.*
5. **Prepay by default; treat COD as a priced exception.** COD return-to-origin was 4–20× prepaid across three Indian sources [F4, F13]. Selection bias is unmeasured, so run an A/B on deposit or prepay incentives before assuming the full gap.
6. **Confirm before dispatch.** In the one large measured data set, confirmation-call status was the strongest association with not-at-home [F1]. Send a pre-dispatch confirmation by the channel the recipient actually uses (USSD, SMS, WhatsApp, call) and log answers. *Association only.*
7. **Use one-time codes as the primary proof of handover; photos and GPS are secondary.** GPS spoofing exists (vendor: about 1% of couriers on one platform) and GPS is missing on many scans [F15, F16, D3]. *Fraud and dispute rates by method have not been measured; instrument them.*
8. **Never block a handover on a geofence.** 8.3M audited scans had no location data and GPS obstruction was the main cause [D3]. Record distance as evidence and allow a reason-coded override.
9. **Scan at every custody change and reconcile counts at hand-off.** Missed scans of 0.7% in a district-week and wrong-place scans of 0.1% persisted despite goals being "met"; the causes were non-standard procedure and no monitoring [D2, D3]. Make the scan part of the physical action (lock, bag seal, code entry).
10. **Hold dispatch for 1–3 minutes to batch.** Replay savings of 20–30% distance and a +3.7% live gain in orders per hour [O4, O5]. Evidence is Chinese platform data, vendor-authored for the live part.
11. **Suggest routes, never force them.** Couriers followed the optimiser's next stop 47% of the time, and the model gap overstates real loss [O3]. Log deviations as data.
12. **Record arrival and handover timestamps from day one.** No motorcycle service-time data exists; the platform's own logs are the only way to get stops per hour and minutes per stop [section 1.1].
13. **Keep USSD flows short and resumable.** One operator's USSD success was about 92% [D4], so a five-step flow with independent failures would complete far less often. Store state server-side and keep operations idempotent. *The multiplication is my arithmetic.*
14. **Offer a voice or operator route for low-literacy users.** Non-literate users completed 0% of text/USSD tasks versus 72% with a spoken dialogue and 100% with graphics, and a live operator's data entry error was 0.45% versus 4.2–4.5% for forms and SMS [D9]. Old, India-based, small; test in Kenyan languages.
15. **Do not make a code's validity depend on an SMS arriving.** SMS failure was 0.44–0.86% and merchants report delayed confirmations [D4, D5]. Let the recipient fetch the code by USSD or call, and let the rider verify the code offline (04e covers offline codes).
16. **Do not bind identity to a handset.** Individual ownership is 53.7% and 11.3% of phone users borrow [D8]. Support a named proxy collector and pickup by code plus ID.
17. **Support feature phones as first-class.** 36% of Kenyan devices are feature phones [D1]. Rider-facing and recipient-facing core flows must work without an app.
18. **Make the rider app offline-first and light.** Network data availability is 73–98.5% by operator [D6], outages are routine [D17, D18], and pay-as-you-go data costs KSh 4.65/MB [D1]. Queue events locally, sync as append-only events, cap payloads. *No measured sync-conflict or battery data exists; test on real devices.*
19. **Design for rider churn and thin earnings.** Platform workers in Kenya worked about 12 hours a day without evidenced minimum-wage earnings [F5]; Indian delivery churn is reported at 65% a year or more [F22]. Keep delivery-point knowledge and customer notes in the platform, not in riders' heads, and make onboarding a one-day process. *Churn for Kenya is unmeasured.*
20. **Do not make riders carry cash.** Cash is "prone to theft" per sellers [F2], no shortfall rate exists to size the risk, and the Kenyan constraints on holding third-party funds are in 04 and 06. Use prepay, or pay at a staffed point.

### 7.2 Open problems nobody has solved (in the evidence found)

1. A measured stops-per-hour and minutes-per-stop distribution for motorcycles in an African city.
2. Minutes lost per address search, and the share of deliveries that need a phone call.
3. A controlled test of customer pin-drop, landmark fields or photo-of-gate on recipient-not-found rates.
4. An independent field evaluation of what3words, Plus Codes or a national address in a delivery operation.
5. First-attempt failure, return and refusal rates for Kenyan e-commerce, split by COD and prepaid.
6. A measured cash-shortfall and cash-theft rate for riders, and the effect of float limits.
7. The fraud and dispute rate under each proof method (code, photo, geofence, signature).
8. Rider no-show, acceptance and churn in Kenya, and the effect of pay design on them.
9. Hub dwell, consolidation delay and load factor for freight on matatus or buses; no field trial.
10. Counter and pickup-point queueing times in staffed points in East Africa.
11. Sync-conflict rates, battery drain and failure modes of offline-first apps on low-end Android in the field.
12. Kenya USSD drop rate by step, and a measured SMS latency distribution.
13. A field trial of crowd-shipping with payment, beyond a nine-volunteer experiment.
14. Whether learned delivery points still work where building and street data are sparse and rider turnover is high (the evidence comes from China and the US).

## 8. Annotated bibliography

IDs are used in the text above. "Deep read" items are marked **DR**. Each line: citation, finding or role, tag.

### 8.1 Last-mile operations [O]

- **O1 (DR).** Urban Freight Lab, Univ. of Washington / Seattle DOT (2020). *Cargo E-Bike Delivery Pilot Test in Seattle.* Report, https://www.urbanfreightlab.com/wp-content/uploads/2023/04/Cargo-E-Bike-Delivery-Report.pdf — truck 17–20 vs e-bike 5 locations/hour, failed first delivery 0.8% vs 0.7%, cruising median 2.1 min. VERIFIED (text), FIELD, not peer reviewed.
- **O2 (DR).** Schrader et al. (2024). *Urban context and delivery performance: modelling service time for cargo bikes and vans.* arXiv:2409.06730 — service-time distributions; read the first 100k of about 155k characters. VERIFIED (partial), Amazon values are planned not observed.
- **O3 (DR).** Martínez-de-Albéniz V., Krigul C. (2025). *Human Agency in Last Mile Delivery.* IESE working paper — 1.4M Shanghai deliveries, 47% adherence to TSP, median +54%. VERIFIED (text), OBS-CF.
- **O4 (DR).** Ma H., Ma W., Romero M. (2026). *Potential-Based Greedy Matching for Dynamic Delivery Pooling.* arXiv:2502.16862 v3 — Meituan data; 1–3 min windows; the paper's order count (569 million) looked inconsistent and is not used. VERIFIED (text), MODEL.
- **O5 (DR).** Liang et al. (2024). *Harvesting Efficient On-Demand Order Pooling from Skilled Couriers.* arXiv:2406.14635 — online A/B +3.7% orders/hour. VERIFIED (via summary), vendor-authored.
- **O6 (DR).** Lin X., Nishiki Y., Tavasszy L. (2020). *Performance and intrusiveness of crowdshipping systems: an experiment with commuting cyclists in The Netherlands.* Sustainability 12(17):7208 — nine volunteers. VERIFIED (text), FIELD, tiny.
- **O7 (DR, article only).** Li Y., Phillips W., Winkenbach M. (2019). *Learning from route plan deviations in last-mile delivery.* MIT CTL capstone, SCMR article — deviation on about half (MX) to four in five (US) of routes. VERIFIED (article only; thesis PDF returned 404).
- **O21.** Zhang, Xiao (2025). *Deciphering Delivery Mobility.* arXiv:2507.11584 — Ele.me Beijing, 79,648 waves, 267,529 orders. ABSTRACT-ONLY.
- **O22.** UNCDF (2022), SafeBoda article — one rider about 12 deliveries a day; about 500 delivery riders. REPORTED, anecdote.
- **O23.** Makerere dissertation on SafeBoda safety training — boda drivers averaged 31 passenger trips a day. REPORTED.
- **O24.** Bain & Company, "What we learned as last mile delivery drivers" — US$1.40 vs 4.60 per unit. REPORTED, consultant anecdote.
- **O25.** Castillo et al. (Ohio State), crowdsourced versus dedicated fleets — dedicated generally better, crowd wins in surges. REPORTED.
- **O26.** Univ. of Westminster / Pedal Me (2021) cargo-bike study — 13,735 bike deliveries; 1.61× faster than modelled vans. REPORTED, supplier data.
- **O27.** Urbike / Kale AI Brussels, LinkedIn post — 10.1 vs 4.9 deliveries/h. REPORTED, low confidence.
- **O28.** Univ. of Washington thesis on truck to e-bike micro-hub network — −7.7% vehicle travel per package. REPORTED, MODEL.
- **O29.** Decomposition approach to last-mile delivery using public transport, arXiv:2306.04219. REPORTED, MODEL.
- **O30.** MIT "Cargo hitching" (bus-hailing for passengers and parcels). REPORTED, concept.
- **O31.** TU Delft MSc thesis, "Lockers in Transit". REPORTED, MODEL.
- **O32.** Gateri et al. (2026), *Walking and freight delivery operations: space-sharing conflicts in Nairobi*, African Transport Studies. REPORTED, not opened.
- **O33.** *The Last Mile Delivery Problem: A Kenyan Retail Perspective* (seven retail-manager interviews). REPORTED.
- **O34.** Transportation Science (2025), doi 10.1287/trsc.2025.0095, *Value of Dispatching Flexibility in On-Demand Delivery*. ABSTRACT-ONLY, MODEL.
- **O35.** Jakarta delivery-motorcycle study, Transportation Research Interdisciplinary Perspectives (2024), 235 instances. REPORTED; page returned 403.

### 8.2 Failures, proof of delivery, riders, cash on delivery [F]

- **F1 (DR).** Sharma, Glatard, Gelinas, Tagmouti, Jaumard (2018). *Data models for service failure prediction in supply-chain networks.* arXiv:1810.09944 — 6.68% stops failed; not-home 1.46%. VERIFIED (text), FIELD, one operator, preprint.
- **F2 (DR).** GSMA Mobile for Development (2023). *E-commerce in Africa: unleashing the opportunity for MSMEs.* 84-page report — COD preference, fraud 19–45%, addressing; country labels in charts lost in extraction. VERIFIED (text), SURVEY of sellers.
- **F3 (DR).** Seghezzi A., Mangiaracina R. (2023). *Smart home devices and B2C e-commerce: a way to reduce failed deliveries.* Industrial Management & Data Systems 123(5):1624. DOI 10.1108/IMDS-10-2022-0651 — hit rate 82% → 97.9% (model); about 100k of 118k characters read. VERIFIED (partial), MODEL.
- **F4 (DR).** ClickPost (2026). *E-commerce RTO statistics India.* https://www.clickpost.ai/blog/ecommerce-rto-statistics-india — COD vs prepaid RTO, causes. VERIFIED (page), VENDOR.
- **F5 (DR).** Fairwork Kenya (2023). *Fairwork Kenya Ratings 2022: towards regulating the platform economy.* https://fairwork.oii.ox.ac.uk — scores, hours, pay. VERIFIED (text), interviews not representative.
- **F6 (DR).** Matheka D., Alkizim F., Kipsaina C., Witte J. (2015). *Road traffic injuries in Kenya: a survey of commercial motorcycle drivers.* Pan African Medical Journal 21:17 — sampled crashed riders only. VERIFIED (text).
- **F7.** Parcel Perform via vendor pages (Germany first-attempt success 92.79% → 80.42%). REPORTED, vendor.
- **F8.** Locus, *Introducing FADR* — "no one at home" 54.9% of failures. REPORTED, vendor.
- **F9.** OneRail and others — 8–20% first-attempt failure, 36% not-at-home. REPORTED, vendor compilations.
- **F10.** GBG survey of 300 retailers — 24% saw over one in ten orders fail first attempt. REPORTED, vendor.
- **F11.** ShippyPro, Sendcloud and similar vendor blogs — "35% fewer failures" from notifications. REPORTED, no study behind it.
- **F12.** Appriss Retail / Deloitte (2024). *Consumer Returns in the Retail Industry.* — US returns, 24.52% online. REPORTED.
- **F13.** Meesho prospectus figures as quoted by ClickPost; Razorpay COD blog; Qikink; Unicommerce D2C report 2026. REPORTED (filing and vendor, secondary).
- **F14.** Amazon shipping claims guidance — accepted proofs of delivery. REPORTED, policy.
- **F15.** Incognia (2022). *Mobile App Fraud Insights Report: Food Delivery*, press release — 11.9M spoofed events, 80,000 devices. VERIFIED (release), VENDOR.
- **F16.** Incognia courier-fraud case study. REPORTED, one client.
- **F17.** Upper blog, "Delivery not received disputes". REPORTED, example not data.
- **F20.** Fairwork Kenya 2023 edition via The Star. REPORTED; PDF timed out.
- **F21.** FIA Foundation / Multimedia University, "A Fare Price" — injured-motorcyclist outcomes. REPORTED.
- **F22.** People Matters (Zomato CEO, attrition). REPORTED, executive statement.
- **F23.** Tribune India (Zepto director, 20–30% monthly churn). REPORTED, executive statement.
- **F24.** TISS dissertation on food-delivery riders. REPORTED.
- **F25.** ILO (2021). *The role of digital labour platforms in transforming the world of work.* — 12,000 workers. REPORTED (summary).
- **F26.** Fairwork Thailand 2025, Indonesia 2023, Philippines 2023. REPORTED.
- **F27.** Statista, online payment methods in African countries (2022). REPORTED.
- **F28.** dLocal Africa payments handbook 2025 via WeeTracker. REPORTED.
- **F29.** US trade.gov Africa e-commerce spotlight. REPORTED.
- **F30.** Base.com, "Convert COD orders to prepaid" — 8–12%. REPORTED, vendor.
- **F31.** CartonCloud and Easysell blogs on rider cash theft. REPORTED, anecdote.
- **F32.** Bonomi et al. (2024), customer availability profiles. ABSTRACT-ONLY; 403.
- **F33.** Anjum S., Chai J. (2020). SAGE Open 10(3), COD in Pakistan. ABSTRACT-ONLY; 403.
- **F34.** Sharma et al. (2023). Int. J. Electronic Business 18(4):373 — Indian COD adoption, 387 respondents. ABSTRACT-ONLY.

### 8.3 Addressing [A]

- **A1 (DR).** Arthur R. (2023). *A Critical Analysis of the What3Words Geocoding Algorithm.* arXiv:2308.16025 — modelled confusability. VERIFIED (text), MODEL, preprint.
- **A2 (DR).** Hong Z. et al. (2022). *CoMiner: nationwide behavior-driven unsupervised spatial coordinate mining from uncertain delivery events.* SIGSPATIAL '22. DOI 10.1145/3557915.3560944 — JD Logistics. VERIFIED (text), FIELD, China.
- **A3 (DR).** Govind, Sohoney (2022). *Learning geolocations for cold-start and hard-to-resolve addresses via deep metric learning.* EMNLP 2022 Industry Track, 332–341 — relative reductions only. VERIFIED (text).
- **A4 (DR).** Forman G. (2021). *Getting your package to the right place: supervised machine learning for geolocation.* ECML PKDD 2021 (LNAI 12978). VERIFIED (text; read selectively).
- **A5 (DR).** Reed S., Campbell A. M., Thomas B. W. (2022). *Does parking matter? The impact of search time for parking on last-mile delivery optimization.* arXiv:2107.06788 — assumed search times. VERIFIED (text), MODEL.
- **A6 (DR).** Kipkemoi I., Ngare I. O. (2025). *Transforming Kenya's addressing landscape.* Frontiers in Sustainable Cities 7:1411904 — conceptual. VERIFIED (read selectively).
- **A7 (DR).** Okyere F., Lu M., Brunn A. (2025). *Evaluating the quality of open building datasets for mapping urban inequality.* arXiv:2508.12872 — Nairobi, Accra. VERIFIED (via summary); internal inconsistencies flagged.
- **A8 (DR).** Herfort B. et al. (2023). *A spatio-temporal analysis investigating completeness and inequalities of global urban building data in OpenStreetMap.* Nature Communications 14:3985. VERIFIED (via summary; about 100k of 121k characters).
- **A9.** Open Location Code specification (google/open-location-code). VERIFIED (via summary).
- **A10.** Google Maps content partners help, Address Maker. REPORTED.
- **A11.** Mountain Rescue England and Wales statements on what3words (via press). REPORTED.
- **A12.** NPR (2016) on Mongolia; what3words/WEF material on Mongol Post. REPORTED, vendor side.
- **A13.** India DIGIPIN technical document and repository. REPORTED; the PDF download failed.
- **A14.** Nigeria digital postcode launch coverage (Nairametrics, BusinessDay, Oct 2026). REPORTED.
- **A15.** Ghana: Research Square preprint (title only readable) and The Conversation / Phys.org critique. REPORTED.
- **A16.** World Bank blog, street naming in Accra; SAGE article on Kigali street naming. REPORTED.
- **A17.** New Times (Rwanda), Iposita codified addressing. REPORTED.
- **A18.** UPU Think Tank Brief 2025 No. 13, address accuracy. REPORTED, method unseen.
- **A19.** Loqate (2021), *Fixing Failed Deliveries.* REPORTED, vendor survey.
- **A20.** Sirko et al. (2021). Continental-scale building detection (Google Open Buildings), arXiv:2107.12283. ABSTRACT-ONLY.
- **A21.** Ruan et al. (2022). *Discovering actual delivery locations from mis-annotated couriers' trajectories.* ICDE 2022. ABSTRACT-ONLY.
- **A22.** Dalla Chiara, Goodchild (2025). *The role of walking in last-mile urban deliveries.* Transportation. REPORTED, not opened.
- **A23.** Amazon India tech blog on loosely structured addresses; Grab Engineering on correcting restaurant locations; DoorDash patent US12411015B2. REPORTED, none gives error numbers.

### 8.4 Devices, power, reliability [D]

- **D1 (DR).** Communications Authority of Kenya (2026). *Sector Statistics Report Q3 FY2025/26.* VERIFIED (text).
- **D2 (DR).** US GAO (2018). *USPS: enhancing procedures could improve product scanning*, GAO-18-638. VERIFIED (text).
- **D3 (DR).** USPS OIG (2017). *Package Delivery Scanning – Nationwide*, DR-AR-18-001. VERIFIED (text; appendices not read).
- **D4 (DR).** MTN Uganda (2022). *Mobile Money Quality of Service*, ITU workshop slides. VERIFIED (text); chart alignment partly uncertain.
- **D5 (DR).** Adewusi et al. (2026). *Security and privacy considerations for confirming payments in Rwandan mobile money systems.* USENIX Security 2026 — 30 interviews. VERIFIED (text).
- **D6 (DR).** CA (2025/26). *Report on QoS performance by mobile network operators FY2024-2025.* VERIFIED (text); the report says its performance system was unavailable.
- **D7.** Same CA QoS report, Table 2 targets (SMS and USSD). VERIFIED, TARGET.
- **D8 (DR).** KNBS and CA (2025). *Analytical report on ICT based on the 2023/24 Kenya Housing Survey.* VERIFIED (text; executive summary read).
- **D9 (DR).** Medhi I., Patnaik S., Brunskill E., Gautama S. N. N., Thies W., Toyama K. (2011). *Designing mobile interfaces for novice and low-literacy users.* ACM TOCHI 18(1), art. 2. DOI 10.1145/1959022.1959024. VERIFIED (text).
- **D10 (DR).** Eitzinger A. (2021). *Data collection smart and simple: evaluation and meta-analysis of call data from studies applying the 5Q approach.* Frontiers in Sustainable Food Systems 5:727058. VERIFIED (via summary).
- **D11 (DR).** Ødegård et al. (2022). *Two-way text message interventions and healthcare outcomes in Africa.* PLoS ONE 17(4):e0266717. VERIFIED (via summary).
- **D12.** ITU-T Focus Group on Digital Financial Services (2017) — USSD failure target range. REPORTED, TARGET.
- **D13.** arXiv 2607.07650 (2026), USSD "success cliff" simulation. REPORTED, MODEL.
- **D14.** Safaricom SIM-swap figures (AllAfrica, Business Daily, Oct 2025). REPORTED.
- **D15.** Cable.co.uk worldwide mobile data pricing. VERIFIED (via summary), year uncertain.
- **D16.** StatCounter Android version share, Kenya. REPORTED.
- **D17.** EPRA bi-annual energy statistics 2024/25; Kenya Power annual report. REPORTED, units unreconciled.
- **D18.** World Bank Enterprise Survey, Kenya 2013 variable F1. REPORTED, unweighted.
- **D19.** CA/KNBS ICT analytical report from the 2022 KDHS. REPORTED.
- **D20.** CGIAR Big Data, IVR and maize agronomy technical report (2020). REPORTED.
- **D21.** ODK 2.0 design paper; ODK-Liberia study (PMC7036217); Dimagi vendor pages. REPORTED.
- **D22.** Urban Freight Lab on misloads. REPORTED.
- **D23.** Parcel and Postal Technology International (2014) opinion on mis-sorts. REPORTED, opinion — do not use.
- **D24.** Metapack (2025) lost-parcel report. REPORTED, vendor.
- **D25.** Raviv et al. (2023). *The service points' location and capacity problem.* REPORTED, MODEL.
- **D26 (DR).** Ranjbari A., Diehl C., Dalla Chiara G., Goodchild A. (2023). *What is the right size for a residential building parcel locker?* Transportation Research Record 2677(3):1397. DOI 10.1177/03611981221123807. VERIFIED (text; results and method excerpts). Also covered in 03.

Counts: 32 deep-read entries (O1–O7, F1–F6, A1–A8, D1, D2, D3, D4, D5, D6, D8, D9, D10, D11, D26), of which 26 were read from extracted full text (some selectively) and the rest through fetch summaries or an article only. Items marked DR include official reports and slides as well as papers; at least 15 are full papers read from text. About 100 bibliography entries in total.

## 9. Access note

- No site demanded a login. The following refused or failed and were **not worked around**: MIT CTL thesis PDF (404); Jakarta delivery-motorcycle paper at DOAJ (403); a Springer paper that redirected to a sign-in endpoint (not followed); Fairwork Kenya 2023 PDF (timeout); Politecnico di Milano and Brescia repository PDFs (403); SAGE Open Anjum & Chai (403); GSMA State of Mobile Internet Connectivity 2024 PDF (404); India DIGIPIN technical PDF (download produced no file); Research Square Ghana preprint (title only).
- Not opened at all (snippet-level only): GSMA Mobile Economy SSA 2024 (registration), StatCounter, Opensignal, A4AI, EPRA, Kenya Power reports, World Bank Enterprise Survey microdata, DataReportal, ILO WESO 2021 full report, Fairwork India and SE Asia PDFs, the Meesho prospectus, Westminster full report, Gateri et al. 2026.
- Fetched PDFs sometimes came back as raw bytes; text was extracted locally from the publicly served files. Arxiv PDFs over the size limit were read as HTML (partial).
- The search tool is US-only and returns snippets of uneven quality; several snippet claims were corrected from primary text (a misattributed author, the USPS "33%" base, the Seattle locker figures).
- No search or request used any personal, company or project name.

## 10. Report: what is solid, weak, and missing

**Solid.** Kenya device, SIM, smartphone/feature-phone, mobile-money, individual-ownership and internet-use figures from the regulator and the national survey; the regulator's quality-of-service results (with their stated caveat); Seattle, London and Brussels service-time and stops-per-hour data; the Shanghai courier-versus-optimiser gap; courier-derived delivery-point learning at JD and Amazon; USPS scan audits; Medhi et al. on non-literate users; Fairwork Kenya's pay and hours findings; the Canadian failure breakdown.

**Weak.** Everything about cash on delivery, return-to-origin, churn, fraud and first-attempt failure (vendor, filing or executive statements); the live gains from batching (vendor-authored); what3words confusability (reconstructed model); the Amazon van service times (planned); USSD and SMS rates (one Ugandan operator); IVR and SMS-intervention studies (health and agriculture contexts, high bias); the Kenya numbers for mean data price (year uncertain) and outages (units unreconciled).

**Could not find.** Motorcycle stops/hour and minutes/stop; minutes lost to address search; share of calls to recipients; pin-drop error; African failure, recipient-not-found and return rates; rider cash shortfall, no-show and crash rate; proof-of-delivery method effects; hub dwell; freight-on-transit trials; counter queueing; offline sync and battery measurements; Kenya USSD drop rates; Android Go and RAM shares; Opensignal Kenya speeds; independent evaluations of what3words in Rwanda or Mongolia. Section 7.2 lists these as open problems, and section 6 marks the corresponding simulation inputs as priors to be replaced by pilot data.
