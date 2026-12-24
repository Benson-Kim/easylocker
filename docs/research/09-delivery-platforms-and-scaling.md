# 09 - Delivery platforms, operators and scaling: who is strong, who fails, what to build

Research date: 2026-12-24. Desk research only; no product was tested and nobody was interviewed. Builds on `01`, `06` and `docs/BUSINESS_MODEL.md`; it does not repeat their locker, Chui, ParcelPoint, Posta, M-Pesa-tariff or Nairobi-volume material.

## 0. How to read this file

**Evidence tags** (as in `06`): **V** verified = a page was opened and read by me or a fetch helper (the page says it; that does not make it true). **R** reported = search-engine summary or secondary or competitor source, original not read. **I** inferred = my arithmetic or judgement. Every source is dated by access date 2026-12-24 unless a page date is given. Currency: KES at KES 130 per US$ (the rate used in `06`) where I convert, marked I; other currencies as published.

### Access note

- **Refused (HTTP 403), skipped, not worked around:** tookan.jungleworks.com/pricing; getapp.com Tookan pricing; capterra.com Track-POD pricing and Onfleet reviews; techcabal.com (five pages: Sendy layoffs, Jumia asset-light Kenya, Copia administration, Kobo360 layoffs, Greenwheels protest, Uber-Nigeria); allafrica.com (one Jumia rural-cost page); thekenyatimes.com (G4S rate page); parcelandpostaltechnologyinternational.com; businesswire.com (Mercado Libre release); accessnewswire.com (Jumia results release).
- **Unreadable or timed out, not refused:** Jumia earnings-call and results PDFs (compressed, could not be decoded); Jumia Kenya rural report (over 10 MB); myduka.link (timeout); Morgan Stanley abridged Shadowfax prospectus (timeout, not retried). Track-POD pricing URLs returned 404.
- **Consequence:** G2 and Capterra pages mostly refused, so review ratings are **R** from search snippets. Several Jumia figures are **R** from search summaries of filings. Where a primary page was refused I used a substitute and say so.
- **Not searched:** Reddit, X, Facebook, Instagram, TikTok (unreadable in earlier files). No private individual was searched for. No searches carried any information about the owner or project.

### Headline findings

1. **Nobody in the stack is strong at everything, and the strengths do not sit in the same company.** Software vendors are strong at dispatch and proof of delivery but are priced in USD, assume data coverage and have no visible M-Pesa support. Operators are strong at density and price but their software is private. Kenyan informal channels (bus desks, boda sellers, Pick Up Mtaani) are strong at reach and trust but have no tracking, rate cards or reconciliation. The gap is the connective layer, not another network.
2. **Failures in Africa were capital and working-capital failures, not demand failures.** Sendy ($26.5m raised), Copia (about $100m+), Twiga, Lori, Kobo360 and Wasoko owned trucks, agents or inventory and needed fresh money to cover thin per-customer pricing. Survivors either have a second income line (Jumia: marketplace, ads), keep the balance sheet small (Leta, Fez: software), or have a native offline footprint and no venture debt (GIG).
3. **The only audited all-in last-mile benchmark in the region is Jumia's fulfilment expense of about $2.01 per order (FY2025)** (R), roughly KES 261 (I). Chui's flat KES 249 including transport (V, file 06) is the same order of magnitude. A new network cannot undercut that on cost; it must compete on reach, reliability or the cost it removes from merchants.
4. **Cash on delivery is where parcel profit disappears.** India's measured gap is 37.5% returned-to-origin for COD versus 5.3% prepaid (V, ClickPost). Kenyan COD failure of 15-30% is vendor-blog only (R). Software that reconciles cash without holding it (file 06 R4 limit) is a real need; software that merely tracks parcels is not.
5. **Pricing in software is per task, order, stop or driver, and the cheapest credible tiers are tiny.** Shipday free to 300 orders; Routific free to 100; Detrack $29 per driver; Spoke $65 per month for 1,000 stops with unlimited drivers; Fleetbase $29 per month plus $5 per driver. A Kenyan software-only business cannot charge much per courier. It must earn from volume or from money-adjacent services.
6. **Recommendation (section 5):** a merchant-facing booking, carrier-aggregation and proof-of-delivery layer that treats staffed points, lockers, riders and bus desks as interchangeable delivery options, funded per parcel. Not a fleet, not a hardware network, not a courier-software subscription alone.

---

## 1. Delivery and courier management software

### 1.1 Comparison (published information only)

Prices: most pages carry no date; footers or images suggest 2026 (V). USD assumed where no code shown (I). Review scores are R (snippets).

| Product | Published price | Unit | Offline driver app | Proof of delivery | API | Reviews (R) | Africa evidence |
|---|---|---|---|---|---|---|---|
| **Onfleet** | $619 / $1,349 / from about $3,099 per month (2,500 / 5,000 / 10,000+ completed tasks); Courier Suite add-on from $299 (V) | completed task; overage rate not listed | Not documented (gap) | Photo and signature on lowest plan; barcode and age check higher; recipient PIN only on Enterprise (V) | All plans; webhooks (V) | G2 4.6 (143); Capterra about 4.6. Praised: ease, routing, notifications. Criticised: steep for small fleets | None found. SMS rates listed only for US, Canada, UK (V) |
| **Shipday** | Free to 300 orders and 10 drivers; $29-$399; Enterprise from $3,499; overage $0.06-0.25 per order. Page internally inconsistent (V) | order | Not mentioned | Photo and signature on all plans (V) | One tier mentions API (V) | Capterra 4.7 (29); G2 none. Praised: simple driver app. Criticised: cluttered while driving | None found. WhatsApp and SMS notifications on paid plans |
| **Tookan** (Jungleworks) | Official page refused. Third party: about $99-129 per month for 1,000 tasks, overage about $0.12-0.15; sources disagree (R) | task | Reviewers report sync delays and battery drain on poor data (R) | Yes (feature pages) | Yes | G2 4.2 (163). Praised: dashboard, tracking. Criticised: paid add-ons, support, downtime | **Powers Musanga, an Africa-wide logistics platform (R, vendor)** |
| **Bringg** | None published | quote | Not found | Yes | Yes | G2 4.6 (14 reviews, small sample) | None found |
| **Locus** | None published; "priced per deployment" | quote | Not found | Yes | Yes | G2 4.4 (57) | None found |
| **Shipsy** | None published | quote | Not found | Yes | Yes | G2 4.5 (158) | **Press names Kenya, Egypt, South Africa as focus; no named customers (R)** |
| **FarEye** | None published | quote | Not found | Yes | Yes | G2 4.7-4.8 | Africa page, no named customers (R) |
| **Detrack** | $29 (Pro) / $39 (Advanced) per driver app per month; unlimited office users; no per-job fee (V) | driver | **Vendor claims photos, signatures and updates captured offline and synced; no independent test (R)** | Signature, up to 10 photos, location, timestamp (V) | Both plans (V) | No count found | None found; USD, SGD, AUD, NZD billing |
| **Routific** | Free to 100 orders a month; $150 per month for 1,000, then $0.15 falling to $0.03 per order; SMS add-on (V) | order | Not found | Photo, signature, barcode (V) | Separate priced API | G2 4.8 (46). Driver app reportedly English-only | None found |
| **Spoke** (formerly Circuit) | $65 / $100 / $500 per month for 1,000 / 2,000 / 12,000 stops; unlimited drivers; page dated 19 Nov 2026 and **shows Kenya as pricing country, USD** (V) | stop | Not mentioned | Signature, geotag, timestamp; photos capped at 5 or 10 (V) | Read, write and webhooks on all plans (V) | Capterra 4.8 (105). Criticised: bugs, slow support | No Kenyan customers or KES billing |
| **Track-POD** | Official pages 404 or refused. Third party: per driver about $49-99, three-driver minimum; per-order from about $285 for 1,500 (R) | driver or order | App Store claims offline; **a G2 reviewer says offline misbehaves (R)** | Yes | Yes | G2 4.5 (35) | None found |
| **Fleetbase** (open source, AGPL-3.0) | Cloud $29 per month plus $5 per driver or vehicle; self-host from $699 per install plus $79 per month; implementation $2,500; support tiers $1,000 and $3,500 per month (V) | driver | Store listing says offline actions queue (R); README silent | Driver app Navigator | REST included; metered above 100,000 calls (V) | Not assessed | No case studies; no Swahili in the app (R) |

Not found as an open-source courier dispatcher: any second option. OpenBoxes is inventory software, not dispatch (I).

### 1.2 What the category does well and where it fails

| Strength to copy | Evidence |
|---|---|
| Proof of delivery as a tiered feature set: photo, signature, barcode, recipient PIN, timestamp and location on every task | Onfleet, Detrack, Spoke, Routific (V) |
| One cheap unit with unlimited drivers or users, so a tiny courier can start | Spoke, Routific, Detrack unlimited office users (V) |
| Notification links with a tracking page; SMS and WhatsApp | Onfleet, Shipday (V) |
| API and webhooks as standard, not an enterprise upsell | Spoke, Onfleet, Fleetbase (V) |

| Weakness to exploit | Evidence |
|---|---|
| No visible M-Pesa, KES billing, Swahili, or African SMS rates on any vendor page read | Absence on all pages (V absence, not proof) |
| Offline behaviour is claimed by one vendor and contradicted by reviewers for two others | Detrack claim; Track-POD and Tookan complaints (R) |
| Entry price too high for a small courier at the top tier; PIN and barcode locked to high tiers | Onfleet $619 floor (V) |
| Priced per task, so the vendor's income rises with the courier's volume while the courier's margin per parcel in Kenya is small | I from price structures |
| Cash handling is absent as a first-class feature: no COD reconciliation, rider float, or settlement view in any feature list read | Not found on pages read (I) |
| Enterprise tools (Bringg, Locus, Shipsy, FarEye) hide price and need implementation work | G2 pricing pages (R) |

**Do small African couriers get served?** Weakly. The one named African deployment is Tookan via Musanga (R). Shipsy and FarEye target Africa but name no customers (R). Local operators with software revenue (Leta, Fez) built their own. The cheapest realistic choices for a small Kenyan courier are Shipday's free tier, Detrack per driver, Spoke per stop or self-hosted Fleetbase (I). None is built around parcel hand-offs between partners, pickup points or cash.

---

## 2. Operators whose model matters

### 2.1 Global

| Operator | Model | Best at | Where it fails | Evidence | Tag |
|---|---|---|---|---|---|
| **Delhivery** (India) | Heavy, owned network: 111 gateways, 45 automated sort centres, about 4,550 delivery centres, about 62,000 staff; clients pay per shipment | Reach (18,833 PIN codes) and a full-service stack; became profitable at scale | Thin margin: FY25 express service EBITDA 16.2% (18.4% prior year), consolidated EBITDA 4.2%, 752m shipments; revenue about Rs 70.7 per express shipment (I, division) and about Rs 60 a year later; largest client 16% | Q4 FY25 call transcript; yield figures from ClickPost citing Inc42 | V / R |
| **Shadowfax** (India) | Asset-light: crowdsourced riders paid per order, owns sort centres | Fast scaling for marketplaces and quick commerce (436m orders FY25); fast COD remittance to SMEs | Four clients about 74% of revenue; rider pay about 52% of revenue (about Rs 28 an order, I); adjusted EBITDA 4.7%; listed below issue price on concentration | Annual report, TechCrunch Jan 2026, Inc42 | V / R |
| **InPost** (Poland, EU) | Heavy: own lockers and own to-door; senders pay per parcel; consumers free | Locker density: 606m of 763m Poland parcels through lockers (79%, I); Poland adjusted EBITDA 49% of revenue, about PLN 4.6 a parcel (I) | Eurozone adjusted EBITDA only 15.5%; a handful of heavy app users produce over 70% of locker volume; group profit guided flat | FY25 presentation (opened and read) | V |
| **J&T Express** | Franchise plus owned line haul and sorting | Unit cost falling with automation: US$0.28 per parcel China, US$0.48 SE Asia (FY25) | Newest markets reached positive EBIT (US$4m) only at 404m parcels a year; gross margin pressure from price war (11% to 9.8%) | Results release | V / R |
| **Ninja Van** | Owned and contracted networks, many countries | Early multi-country brand | FY25 net loss S$136m; exited Vietnam 2025; Indonesia entity dissolved Nov 2026 | DealStreetAsia | V |
| **SF Express** | Heavy, direct-run, premium | Reliability sold at a price: RMB 308bn revenue, 16.6bn domestic parcels | Net margin 3.6% | Cision release | V |
| **Cainiao** | Platform orchestrating partner carriers | Partner orchestration and cross-border data | Margin falling; works because Alibaba supplies volume (I) | Search snippets | R |
| **Amazon Logistics** | Amazon sets routes and technology; independent partners employ drivers; Flex gig drivers for peaks | Density, routing and flexible capacity; risk pushed to small contractors | Flex time-pay disputes reported; thin partner margins reported by consultants | Amazon page (driver pay about US$24 an hour, V); rest R | V / R |
| **Mercado Envios / Libre** | Fulfilment plus carriers plus Flex drivers plus pickup points (Kangu) | Cut Brazil unit shipping cost 11% through density; speed as the product | Couriers' flat daily rates unchanged three years while stops per shift rose from about 40 to over 100: a labour dispute and a stoppage threat | Rio Times 12 Sep 2026; Business Wire refused | V / R |
| **Loggi** | Gig and partner couriers plus hubs | SMB access in Brazilian cities | Layoffs, CEO change, holding marked down from US$47.8m to US$9m | Press (R) | R |
| **Rappi** | Gig couriers, on-demand marketplace | Fast onboarding of couriers | Contractor status disputes; Colombia deal set a minimum per delivery (COP 3,050) | Search snippet | R |

Lessons (I): (a) the same market supports owned and asset-light models, both at single-digit margins; (b) client concentration is the main valuation risk (Shadowfax 74%); (c) density, not country count, decides unit cost (Ninja Van versus J&T); (d) productivity from density is captured by the platform and becomes a rider dispute (Mercado), so pay should move with stops; (e) the cheapest endpoint is a paid point: Kangu points reportedly receive R$0.60 a package (R, one blog).

### 2.2 Africa and Kenya

Chui, ParcelPoint, Posta, Pick Up Mtaani basics and Copia basics are in `06`. Rows here add evidence.

| Operator | Model | Does better than anyone | Where it fails | Evidence | Tag |
|---|---|---|---|---|---|
| **Sendy** (KE) | B2B logistics marketplace matching trucks, bikes and vans | Early trust through live tracking; SME and enterprise demand | Target $100m raise yielded a fraction; valuation talks fell from over $80m to $40-60m; investor withdrew; layoffs 2022; Nigeria exit Feb 2023; closed Aug 2023; TechCrunch cites "marginal pricing" and high operating costs; no unit economics published | $26.5m raised | V |
| **Copia** (KE) | Agent-based rural e-commerce | 50,000 agents at peak | Administration May 2024 (KPMG); never profitable; fixed costs where revenue never arrived | about $100-123m raised | V / R |
| **Twiga** (KE) | B2B produce distribution | Supply aggregation | Aug 2023: 283 staff cut (about a third), in-house delivery ended in favour of per-use contractors | Series C $50m 2021 | V |
| **Wasoko / MaxAB** | B2B restocking of small shops | Reach into kiosks | Layoffs, exits, stake written down 48% | Press | R |
| **Lori Systems** | Truck marketplace | Back-haul matching; rail last-mile contract | Slow customer payments strained working capital; bridge round $2m at $5m (peak $120m); pivot to bank-financed drivers cuts margin | Dabafinance | V |
| **Kobo360** (NG, KE) | Truck booking | Digital freight at scale | Cut at least 30 of 50 Nigerian staff, at least NGN10bn bank debt, could not pay truck owners (R) | $79m raised, Series B $48m | R |
| **Gokada, MAX** (NG) | Bike hailing, then delivery | Rider networks | Lagos okada ban (Feb 2020) removed the core product | Press | R |
| **Kwik** | On-demand bike and van | Lagos brand | Dutch parent bankrupt May 2025; Nigerian unit says healthy | Conflicting figures | R |
| **Glovo Kenya** | On-demand couriers; third-party fleets | Rider density in Nairobi; pledged about US$97m by 2030; 12,000 couriers served since launch | Fairwork score fell 7 (2021) to 3 (2023); 3PL couriers reportedly KES 85 per order, no base pay (undated) | Fairwork page V; pay R | V / R |
| **Bolt Send** | Ride-hail app extended to parcels | No new fleet capex; over 1m Kenya deliveries in about a year | Commission not published; ride-hail 18% cap suspended in court | Press | R |
| **Uber, SafeBoda** | Boda hailing with delivery | Trust features, GPS, SOS | Service fee cut from 25% to 18% reported; e-bike partner riders protested deductions (Nov 2025) | Press | R |
| **Jumia Logistics** | Own marketplace; partner stations; commission agents | Lowest disclosed continental cost: fulfilment $2.01 an order FY25; 2,422 pickup stations; **76% of shipped packages via pickup stations (Q3 2026)** | Pays for it with marketplace commission and ads ($7.6m ads, $4.2m value-added services FY25); 2018 Kenya COD leakage about $800,000 uncollected; retreated from JumiaPay app orders | Jumia release V; 20-F counts R; 76% from `06` R2 V | V / R |
| **Pargo** (ZA, EG) | Click-and-collect in existing shops | No new real estate; 4,000+ points | No cost or volume data | `06` | R |
| **The Courier Guy / pudo** (ZA) | Courier with lockers | About 2,400 lockers, 60,000+ transactions a day (about 25 a locker a day, I); built for power cuts and weak signal | No prices, cost or utilisation published | Post and Parcel article | V |
| **Fez** (NG) | Per-delivery plus business subscriptions plus SaaS for small fleet owners; later SafeLocker | Software revenue beside parcels | Small ($1m seed, 200,000 trips 2022) | Company claim | R |
| **GIG Logistics** (NG) | Offline-first: 85 centres, own vehicles; grew from a bus company | No venture money; reportedly profitable 2019; 3,000 parcels a day then | Revenue undisclosed (author estimate only) | Techpoint | V |
| **Leta** (KE) | Logistics SaaS and routing; 35+ businesses | Subscription, no fleet; raised about $5m 2025 | Early | TechCrunch | R |
| **Fargo Courier / Wells Fargo, G4S** | Manned branches, secure handling | Brand, branches (claims 141+ branches, 600 vehicles, 30,000+ transactions a day: promotional) | No independent complaint or tariff data | Issuu, `06` | R |
| **Bus and matatu desks** (Easy Coach, Guardian, Mash, Modern Coast) | Counter to counter; waybill; collect with ID | Reach into every town, trust, no cold start | **No published rate cards; tracking is a waybill number and a phone call; no loss data; CA has warned unlicensed saccos** | Business Radar compared (V); CA notice Apr 2024 (V) | V |
| **Mololine, Super Metro, 2NK** | Unknown | - | Nothing found | - | gap |

Lessons (I): (1) every marketplace that held trucks, agents or stock needed capital it could not raise in 2022-24; (2) software-only and platform-extension models (Leta, Fez, Bolt Send) are surviving; (3) the offline footprint with no debt (GIG) outlasted the funded ones; (4) cash and counterparty payment delays (Lori, Kobo360, Jumia COD) recur; (5) Jumia's delivery is cheap only because marketplace revenue pays for it.

---

## 3. Strengths to copy and weaknesses to exploit, by function

| Function | Strength to copy (who) | Weakness to exploit (who) | Implication for this platform | Tag |
|---|---|---|---|---|
| **Booking** | Chui flat KES 249 and one-screen web/app booking (V, `06`); Shipday/Onfleet merchant order forms | Bus desks quote at the counter by weight with no rate card; Pick Up Mtaani, Jumia tables conflict across blogs | Public rate cards per carrier or point; booking by phone-number-only for walk-ins | V / R |
| **Addressing** | Rwanda landmark maps; Pickspot and what3words claims; Pick Up Mtaani drops to a known shop | About 80% of Kenyans lack a usable address (Business Daily, V); riders lose time phoning | Point-to-point first; address = landmark plus pin plus recipient phone; avoid door delivery as the only mode | V / R |
| **Pricing** | InPost: locker parcels priced below door (PLN 8.8 versus 10.8, I); Spoke/Routific tiered volume bands | Jumia Kenya tables internally inconsistent (R); Mercado pay frozen as workload rose | Flat zone price by weight band, point cheaper than door; pay riders per stop | V / R |
| **Dispatch** | Batching cuts cost per drop from about KES 250 to 150 in Nairobi (vendor, R); Spoke and Routific are cheap routing engines | Small Nairobi bike runs are 8-12 parcels; full route optimisers are overkill early | Integrate or white-label routing; do not build an optimiser first | R / I |
| **Rider supply** | Bolt, Uber, Glovo already hold riders; Shadowfax pays per order; Amazon uses Flex for peaks | Riders earn about KES 1,100 a day asset-financed (R); pay per order KES 85 (R); churn unknown; licensing tightening, 29 Jul 2026 courier-hailing licence (V) | Do not recruit riders at first: use sellers' own riders, existing couriers and points; offer them work only via per-parcel jobs | R / V |
| **Tracking** | Sendy won trust by live tracking (R); SMS and WhatsApp links (Onfleet, Shipday) | Bus desks: waybill plus phone call (V) | Scan-based status plus WhatsApp and SMS; tracking is the cheapest differentiator against saccos | R / V |
| **Proof of delivery** | Photo, signature, barcode, PIN (Onfleet, Detrack, Spoke); Chui's SMS code at lockers | Offline unreliable (Track-POD, Tookan reviews); PIN only on top tier (Onfleet) | Offline-first POD with recipient code as the base tier, photo as supplement; written to the dispute record | V / R |
| **Payment and cash** | Pick Up Mtaani flat delivery fee prepaid by M-Pesa PayBill (R); Shadowfax and Shiprocket fast COD remittance (R); Pargo Egypt cash on collection (R) | COD returns: India 37.5% versus 5.3% prepaid (V); Jumia Kenya $800,000 uncollected 2018, rider cash theft case KES 22,000 (R); Safaricom terms bar third-party funds without consent (`06`) | Reconcile COD, do not hold it; prepaid default; pay-at-point at staffed points; remittance through a licensed partner later | V / R |
| **Returns** | Chui returns within 24 h for selected merchants (V, `06`); Shiprocket RTO tooling (R) | Most Kenyan channels have no return flow; RTO costs Rs 350 on a Rs 1,200 order in India (V) | Return-to-merchant leg as a first-class parcel with a price and a scan | V / R |
| **Support** | Chui and Jumia call centres and automation (R) | Posta complaints of loss without recourse (R, `06`); sacco desks have none | A case view with scans, POD and payment in one place (matches `02`) | R |
| **Claims** | Chui liability stated (lower of declared value or a cap, V) | Sacco waybill insurance varies; no loss data (V gap) | Declared value at booking, cap per rate card, photo at handover; claims queue | V |
| **Merchant integration** | Chui WooCommerce plugin, partner API and Jumia checkout (V); Pargo shop plugins; Fleetbase and Spoke APIs | Social sellers sell on Instagram and WhatsApp with no integration (`06`) | Link and phone-number booking for social sellers; WooCommerce and Shopify plugin later | V / R |
| **Cross-border** | Cainiao, SF, J&T cross-border networks; Delhivery cross-border line | East Africa cross-border consignees; no Kenyan source found for parcels between Kenya, Uganda, Tanzania | Out of scope for 12 months; record the partner hand-off fields so it is not blocked | R / gap |

---

## 4. Scaling economics

### 4.1 Cost and price per parcel, with the leg where known

No neutral first-mile, sort, line-haul, last-mile, returns split exists in anything I could read. Last-mile "41% to 53% of cost (2018-2023)" is a Statista chart citing a vendor and attributed to Capgemini by another vendor; I could not confirm a primary source (R). BCG says 50-60% (R). InPost says about half (R). Treat the share as a range 40-60%, undated and unaudited.

| Operator or source | Figure | What it covers | Tag |
|---|---|---|---|
| Jumia | Fulfilment expense $2.01 per order FY25 (FY24 $2.30; Q4 FY25 $1.97) | Middle mile, last mile, warehousing, returns; excludes JumiaPay-app orders. About KES 261 at 130 (I) | V (Q4), R (FY) |
| Chui | KES 249 flat, transport included, up to 25 kg, locker to locker | Price, not cost | V (`06`) |
| J&T | US$0.28 China; US$0.48 SE Asia per parcel (FY25) | Full cost | V |
| Delhivery | Revenue about Rs 70.7 per express shipment FY25 (I); about Rs 60 later (I) | Revenue, not cost; implied service cost about 84% of revenue (I) | V / R |
| Shadowfax | Rider cost about 52% of revenue, about Rs 28 an order (I) | Last mile partner cost | R |
| InPost | Revenue PLN 8.8 per locker parcel versus 10.8 door; EBITDA about PLN 4.6 (I) | Price and margin | V |
| Glovo Kenya (3PL) | KES 85 an order to courier (undated) | Rider pay only | R |
| Nairobi vendor estimates | KES 250 a drop ad hoc, 150 batched; point drop 150-250 | Unaudited | R (low) |
| Kenya intercity price points (vendor, Aug 2026) | 0-5 kg: Thika 300, Nakuru 400, Mombasa 600, Kisumu 550; range 300-1,500; bus and matatu typically 300-1,500 | Prices, undated | R |

Reading (I): at KES 85 to the rider and a flat price near KES 250 to the shipper, the rider is about a third of the price, the rest funds collection, sorting, support, payment fees (file 06 R4) and margin. That ratio matches Shadowfax's 52% only if you ignore points and sort cost. It leaves little room for a locker or a point fee on top, which is why `06` concluded a fixed-cost locker fleet does not pay alone.

### 4.2 Density

| Evidence | Tag |
|---|---|
| InPost: couriers handle 6-8x the parcel volume per drop compared with door; 86% fewer couriers per 1,000 lockers (vendor research); one retailer's carriage cost fell 19% when one in five customers chose lockers (vendor case) | V (claim on page) / R |
| Mercado: stops per shift 40 to over 100 with flat pay, so the cost per stop fell but became a labour dispute | V |
| J&T: cost per parcel 0.28 versus 0.48; new markets broke even only at 404m parcels across five countries | V |
| Delivery time per stop falls until about 40 stops then flattens (academic simulation, search snippet) | R |
| Pudo about 25 transactions per locker a day (I from V totals), against `06` locker break-even of 5-19 a day per unit | V / I |
| No Kenyan audited stops-per-hour data | gap |

### 4.3 Asset-light versus asset-heavy, and marketplace cold start

- Delhivery (heavy) 4.2% consolidated EBITDA at 752m shipments; Shadowfax (light) 4.7% adjusted EBITDA at 436m orders; both single-digit (V/R). Neither model escapes thin margins; the light model survives lower volume with less capital (I).
- African failures were light in name but heavy in working capital: Sendy matched trucks but fronted cash; Kobo360 paid truck owners about half in advance; Lori financed drivers' costs; Twiga held produce (R/V). Reducing working capital, not just fleet, is the test (I).
- Cold start: every marketplace solved it supply-first (contracted carriers or agents) and hand-signed the first demand, then paid in headcount (Sendy founders signed clients; Lori contracted trucking companies) (R). No source shows a clean two-sided method.

### 4.4 Rider economics (Kenya)

| Item | Figure | Tag |
|---|---|---|
| Petrol boda gross | KES 2,500-5,300 a day; take-home 1,750-4,000 after fuel 500-800, maintenance 200-400, parking and fines 100-200 (financier marketing, 16 Jul 2026, high-end) | V (page) |
| Asset-financed riders, survey | about KES 1,100 a day, 26,400 a month; riders on rented bikes pay up to KES 300 a day | R |
| Platform fee | Ride-hail cap 18% proposed, reported 20-25% before; suspended in court | R |
| Licensing | KES 10-15k to licence (3k plus training); new rider registration from Sep 2025; delivery-boda separation bill not passed | V / R |
| Platform per-order pay | Glovo 3PL KES 85 an order; implies about 13 orders to reach KES 1,100 (I, different bases) | R / I |
| Insurance | Many riders uninsured; cover often fails to pay (R) | R |
| Fuel | About KES 200 a litre in 2026 (R) | R |
| Churn, Pick Up Mtaani pay | not found | gap |

### 4.5 Cash on delivery and loss

| Item | Figure | Tag |
|---|---|---|
| Kenya preference for COD | 72% (Jumia survey, undated), 51% (GeoPoll, undated) | R |
| India COD share | 59% on ClickPost network; 72% Meesho H1 FY26 | V |
| India returns | COD 37.5% versus prepaid 5.3%; Meesho undelivered 22.3% versus 2.7%; loaded RTO about Rs 350 on a Rs 1,200 order | V |
| Kenya (Nairobi) COD failure | 15-30% (vendor blogs, inconsistent); courier survey says over 20% of deliveries missed even for large retailers | R (low) |
| Jumia Kenya 2018 | about $800,000 COD never collected; failed deliveries and returns 14.4% of GMV; agent fraud | R |
| Rider theft | One conviction for about KES 22,000; fake orders to isolated places | R |
| Remittance delay | About 8 days standard; fast COD products in 2 days (Shiprocket) | R |
| Cost of cash handling as % of COD | not found | gap |

Planning range (I): 15-30% COD failure in Nairobi versus low single digits prepaid, by analogy to the Indian 5-8x gap. Each failure costs two-way freight plus handling.

### 4.6 What killed or nearly killed the failures

Ranked by evidence: (1) a failed funding round after fixed-cost expansion (Sendy, Copia, Twiga, Wasoko, Kobo360); (2) pricing too thin to carry operating cost (Sendy, TechCrunch wording); (3) working-capital gaps from slow payers or prepaying suppliers (Lori, Kobo360); (4) regulation removing the asset (Lagos okada ban: Gokada, MAX); (5) premature product and market sprawl (ImpactAlpha on 2020-21 capital); (6) parent-company collapse (Kwik); (7) COD leakage (Jumia 2018). Numbers are in the table in 2.2. None of the sources gives per-parcel unit economics for a failed African operator; the cause is inferred from funding and layoff chronology (I).

### 4.7 Revenue lines that carried the survivors

| Line | Who | Evidence | Tag |
|---|---|---|---|
| Marketplace commission and advertising | Jumia | Ads $7.6m and value-added services $4.2m FY25 (+48%) against fulfilment expense $45.5m; JumiaPay app orders dropped to residual | V |
| Per-parcel fees from large clients | Delhivery, Shadowfax | Revenue per shipment Rs 55-71; four clients 74% of Shadowfax | V / R |
| Software subscription and SaaS | Fez (SaaS for small fleet owners), Leta (35+ business customers); Fleetbase, Onfleet list prices | No revenue split published | R |
| Financial services | Shiprocket: about 30% of revenue from emerging lines including COD-float financing and merchant lending, with an analyst flagging 25% RTO as lending risk; Shadowfax fast-COD plans | Indian data; not evidenced for any African operator | R |
| Fulfilment and warehousing | Jumia (120,000 sqm), Mercado | Not split | R |
| Offline footprint, no venture debt | GIG | Reportedly profitable 2019 | V |
| Bank-financed drivers | Lori | Cuts margin | V |
| Advertising in Africa other than Jumia | not found | gap |

---

## 5. Three candidate business models for Kenya

Common frame. Overhead assumption from `06` and `BUSINESS_MODEL.md`: KES 650,000 a month (assumed, not quoted). Exchange rate KES 130 per US$ (I). Nairobi parcels a day: 28,000 / 58,000 / 137,000 (low, mid, high; mostly assumption, `06` R2).

### Model A: Merchant shipping layer (booking, rate cards, carrier and point aggregation, proof of delivery, COD reconciliation)

| Item | Content |
|---|---|
| Idea | Social sellers and small online shops book one parcel from one screen, choose a carrier, rider, staffed point, locker or bus desk, get one tracking link, one proof of delivery and one reconciliation. The platform owns no fleet. Carriers and points are supply on rate cards. Closest analogues: Shiprocket (aggregator with financial lines, R), Pargo (points as destinations), Fez and Leta (software without fleet, R). |
| Who pays | Merchant: a per-parcel markup on the carrier price, plus a small subscription for the portal, plus reconciliation and later COD-float services once a licensed partner exists. Carriers and points: nothing at first; they get volume. |
| First 100 customers | Instagram and WhatsApp sellers already using boda riders (`06`, dominant substitute), ten to twenty each through two or three seller communities; small shops with WooCommerce; Pick Up Mtaani-type agents as supply; Chui and Jumia not as customers but as comparison. |
| What must be true | (1) Sellers will pay a small markup for tracking, proof and reconciliation; (2) carriers or boda groups give usable rate cards and accept scans or codes; (3) the prepaid or reconcile-only cash model is legal and good enough; (4) enough parcels flow through one account that markup covers support. |
| Unit economics, as far as evidence allows | Per parcel gross margin is a guess: at an assumed 6-10% of a KES 150-300 carrier price (I) = KES 9-30. Covering KES 650,000 a month overhead needs about 22,000-72,000 parcels a month, or 700-2,400 a day (I), about 1-4% of mid Nairobi volume. Payment cost: 0 to 0.8 per KES 100 fee under `06` R4.3 if only fees are collected. Software subscription at Shipday-scale tiers ($29-99, about KES 3,800-12,900) is a secondary income, not the base (I). |
| Falsified in 90 days if | Fewer than 20 of the first 50 contacted sellers ship at least five paid parcels through it in four weeks; carriers refuse rate cards; or the average margin after support and payment costs is below KES 10 a parcel. |

### Model B: Operating system for small couriers, saccos and parcel desks (software and hub scans)

| Item | Content |
|---|---|
| Idea | Sell the dispatch, offline proof-of-delivery, manifest, waybill and cash-reconciliation tools to the thousands of unlicensed or lightly licensed small couriers, bus parcel desks and agent shops that have only paper waybills and phone calls. Closest analogues: Tookan via Musanga (R), Fez SaaS and Leta (R), Detrack per driver, Fleetbase. |
| Who pays | Courier or desk owner: subscription per rider or per desk, or a per-parcel fee. |
| First 100 customers | One-person couriers and rider SACCOs on the CA register (347 licensed operators in Feb 2026, V, plus unlicensed riders), bus company parcel offices (Easy Coach, Guardian, Mash, Modern Coast: counter systems unknown), Pick Up Mtaani-style agent shops. |
| What must be true | (1) Small operators will pay for software at all; (2) they do not already build or get free dispatch tools (Shipday's free tier and Fleetbase self-host are free competitors); (3) an offline app is demonstrably better than the paid vendors' (Detrack claim; Tookan and Track-POD complaints); (4) licensing pressure (CA Apr 2024 warning, 29 Jul 2026 licence) drives demand for records. |
| Unit economics, as far as evidence allows | Published anchors: Detrack $29 per driver, a five-driver courier $145-195 a month (I), about KES 19,000-25,000 (I); Spoke $65 for 1,000 stops. A Kenyan price near the low end, say KES 5,000-10,000 per courier (I), needs 65-130 paying couriers to cover KES 650,000 overhead. `BUSINESS_MODEL.md` already found operators build their own, and no Kenyan buyer pays reference exists. |
| Falsified in 90 days if | Fewer than 10 of 40 couriers and desks pay anything after a free trial; or two of the first five say they already use a free tool; or none will run the app for a week with data off. |

### Model C: Neutral pickup-point and locker network funded per parcel

| Item | Content |
|---|---|
| Idea | Build the staffed points and selected lockers that carriers and merchants hand parcels to, as Pargo does in South Africa and Jumia's third-party stations do. |
| Who pays | Merchants or carriers per parcel handled (Pargo model), or hosts via revenue share. |
| First 100 customers | Merchants and carriers who already ship to points: Jumia sellers, Pick Up Mtaani-style senders, Chui's competitors; 100 host shops. |
| What must be true | Parcel volume per point is at least one a day for a staffed point (`BUSINESS_MODEL.md`: break-even about one a day versus 5-19 for a locker); a carrier or anchor guarantees volume; the market is not already filled by Chui (134 sites), Jumia (300+ stations) and Pick Up Mtaani. |
| Unit economics, as far as evidence allows | Point pay may be as low as R$0.60 per package (Brazil, R, one blog); Jumia's fixed-cost stations are cheap only with its own volume; Pudo about 25 transactions per locker a day (I). Kenya point fee unknown. `06` R6 gives lockers negative or very long payback at believable utilisation. |
| Falsified in 90 days if | After signing ten host shops, fewer than one parcel per point per day arrives for four weeks; or no carrier will commit to a written volume. |

### Recommendation: Model A, with points and lockers as delivery options inside it

Reasons (I): it carries the least capital (the failures all needed capital), the strongest observed gap (booking, tracking, proof, reconciliation across fragmented channels), and it still uses the locker and pickup design already done as one destination type. Model B is a feature set of A that can be sold later to desks and couriers as the supply side. Model C is the part that depends most on volume nobody has measured.

**What I am least sure of:** whether Kenyan social sellers will pay any markup, and whether a reconcile-only cash model satisfies them. The evidence for willingness to pay is the existence of paid services (Chui KES 249, Pick Up Mtaani fees, Glovo) not any measurement of a markup. No published take rate for an aggregator in East Africa was found. The 6-10% margin is my assumption, not a finding. Second: whether carriers and boda groups will publish rate cards and accept scans. Third: the legal reading of courier licensing for a platform that books but does not carry; I found nothing on it.

---

## 6. Software scope implied

Ranked by evidence of need (strongest first). "Build / integrate" is my suggestion (I).

| Rank | Module | Evidence of need | Build or integrate |
|---|---|---|---|
| 1 | **Order intake and rate cards** (merchant form, phone-number booking, flat zone and weight bands, declared value) | Chui's flat price and booking flow (V); sacco desks quote at the counter with no rate card (V); Jumia tables inconsistent (R) | Build |
| 2 | **Rider and handover app with offline proof of delivery** (recipient code, photo, signature, barcode, queued events) | Every vendor lists POD; offline is a documented weakness for Tookan and Track-POD (R) and a claim only for Detrack; `04`/`06` Rev 2 want offline pickup | Build; borrow Fleetbase Navigator (AGPL) only if the licence is acceptable |
| 3 | **Point and desk hand-offs** (staffed point, bus desk, locker as locations; scan in and out; waybill number) | Pick Up Mtaani, Jumia (76% of packages via stations Q3 2026, V), bus waybills (V), Pargo, Pudo | Build; locker is one adapter |
| 4 | **Cash reconciliation** (COD expected versus collected, rider float, daily close, shortage flag) without holding funds | COD preference 51-72% (R); India RTO gap (V); Jumia leakage and rider theft cases (R); legal bar in `06` R4 | Build; remittance through a licensed partner later |
| 5 | **Tracking and notifications** (SMS, WhatsApp, public link) | Sendy trust story (R); sacco desks phone-only (V); Onfleet and Shipday notifications (V) | Integrate gateway; build status model |
| 6 | **Addressing** (landmark, pin, recipient phone, saved places, point-first default) | 80% lack addresses (V); riders call (R) | Build light; no national scheme to wait for |
| 7 | **Merchant portal and API** (bulk upload, webhooks, WooCommerce plugin, social-seller link) | Chui plugin and API (V); Spoke, Onfleet API standard (V) | Build; plugin later |
| 8 | **Returns and claims** (return leg as parcel, declared value cap, photo evidence, case view) | Chui returns and liability (V); Posta no recourse (R); `02` need for a human in one step | Build, after 1-7 |
| 9 | **Manifests and hub scans** (batch scan, discrepancy list, line-haul hand-off) | Needed only if carrying parcels between towns; Delhivery and J&T depend on it (V); bus desks lack it | Build minimal; full sortation later |
| 10 | **Partner and carrier hand-offs** (rate card per carrier, booking API to carrier, status mapping) | Shiprocket-style aggregation (R); no Kenyan carrier API found | Build adapters as partners sign |
| 11 | **Route planning and dispatch** | Batching saves about 40% per drop (vendor, R); 8-12 parcels a bike run | Integrate (Spoke, Routific price points are cheap); do not build first |
| 12 | **Compliance** (licence records, rider registration, consent, data protection) | CA licence changes (V); rider registration (R) | Build records; advice needed |

No module is evidenced for sortation robotics, an optimiser, cross-border customs, or a marketplace front end at this stage (I).

---

## 7. Source list

Access date 2026-12-24 unless noted. V = read; R = snippet or secondary; Refused = HTTP 403 not worked around.

**Software**
- SW1 Onfleet pricing: https://onfleet.com/pricing (V)
- SW2 Shipday pricing: https://www.shipday.com/pricing (V)
- SW3 Detrack pricing: https://www.detrack.com/pricing/ ; product: https://www.detrack.com/product (V; offline claim R)
- SW4 Routific pricing: https://www.routific.com/pricing (V)
- SW5 Spoke pricing: https://spoke.com/dispatch/pricing (V, page dated 19 Nov 2026)
- SW6 Fleetbase pricing: https://fleetbase.io/pricing ; Navigator: https://github.com/fleetbase/navigator-app ; App Store: https://apps.apple.com/us/app/fleetbase/id1554208255 (V/R)
- SW7 Tookan: https://jungleworks.com/tookan/pricing-tookan (V); https://www.upperinc.com/blog/tookan-pricing/ (R); Musanga: https://jungleworks.com/musanga-powering-the-future-of-african-logistics/ (R); official pricing Refused
- SW8 Track-POD: https://www.upperinc.com/blog/track-pod-pricing/ ; https://costbench.com/software/fleet-management/track-pod/ ; https://apps.apple.com/au/app/track-pod-proof-of-delivery/id1242578215 (R); Capterra Refused
- SW9 Bringg, Locus, Shipsy, FarEye: https://www.g2.com/products/bringg/pricing ; https://locus.sh/blogs/locus-pricing-2026/ ; https://g2.com/products/shipsy-shipsy/pricing ; https://itweb.co.za/office/shipsy/content/nWJadMbNZggMbjO1 ; https://fareye.com/first-choice-for-last-mile-africa (R)
- SW10 Review pages used as snippets: https://www.g2.com/products/onfleet ; https://www.capterra.com/p/142633/onfleet/ ; https://www.capterra.com/p/211323/Shipday/reviews ; https://www.capterra.com/p/210604/Spoke/reviews ; https://www.g2.com/products/tookan/reviews ; https://www.g2.com/products/Track-POD/reviews (R)

**Global operators**
- G1 Delhivery Q4 FY25 call transcript: https://www.delhivery.com/uploads/2025/05/EarningsCallTranscript_Q4FY25.pdf (V)
- G2 Shadowfax FY25 annual report: https://www.shadowfax.in/sfx_fy25/Shadowfax_Annual_Report_FY24-25.pdf (V); https://techcrunch.com/2026/01/27/indias-shadowfax-slips-on-listing-as-client-concentration-spooks-investors (V); https://inc42.com/features/shadowfaxs-inflection-point-and-the-next-frontier/ (R)
- G3 InPost FY25 presentation: https://inpost.eu/sites/default/files/2026-03/Q4%20and%20FY%202025%20presentation_0.pdf (V); http://inpost.eu/investors/why-invest-inpost (V); https://www.rte.ie/news/business/2026/0318/1563923-inpost-results-expectations (R)
- G4 J&T FY25 release: https://tools.prnewswire.com/en-us/live/20823/release/20260330EN22127 (V)
- G5 Ninja Van: https://www.dealstreetasia.com/?p=502845 (V)
- G6 SF Holding FY25: https://www.aap.com.au/aapreleases/cision20260330ae22593/ (V)
- G7 Amazon DSP: https://www.aboutamazon.com/news/transportation/amazon-dsp-program-investment-2026 (V)
- G8 Mercado couriers: https://www.riotimesonline.com/mercado-livre-couriers-stoppage-goias-df-september-2026/ (V, 12 Sep 2026); Business Wire release Refused
- G9 ClickPost: https://www.clickpost.ai/blog/ecommerce-shipping-cost-statistics-india ; https://www.clickpost.ai/blog/ecommerce-rto-statistics-india (V, vendor)
- G10 Delhivery and Shadowfax FY26 coverage: inc42.com and indianstartupnews.com (R); Delhivery Q4 FY26 via inc42.com/bwdisrupt.com (R)

**Africa and Kenya**
- A1 Sendy: https://techcrunch.com/2023/08/08/kenyan-logistics-startup-sendy-shuts-down-embarks-on-asset-sale/ (V); https://impactalpha.com/?p=102236 (V); https://techtrendske.co.ke/2023/09/27/sendy-goes-into-administration/ (R); TechCabal pages Refused
- A2 Twiga: https://techcrunch.com/?p=2585261 (V)
- A3 Lori: https://dabafinance.com/en/news/lori-systems-raises-2m-at-deep-discount-amid-logistics-pivot (V)
- A4 Kobo360: https://dabafinance.com/en/news/kobo360-cuts-jobs-amid-leadership-changes-financial-struggles (R); TechCabal Refused
- A5 Copia: https://techpoint.africa/news/kenyas-copia-resorts-to-liquidation/ ; https://allafrica.com/stories/202605050472.html (R)
- A6 Wasoko: https://techcrunch.com/2024/03/27/african-b2b-e-commerce-giant-wasoko-marked-down-to-260m-after-vc-halves-stake ; https://techcrunch.com/2024/08/27/wasoko-maxab-complete-merger (R)
- A7 Glovo, Bolt, Uber: https://fairwork.oii.ox.ac.uk/en/ratings/platforms/kenya-glovo/ (V); https://allafrica.com/stories/202605080242.html ; https://techtrendske.co.ke/2026/10/01/bolt-send-kenya-one-million-deliveries/ ; https://allafrica.com/stories/202610010507.html (R)
- A8 Jumia: https://investor.jumia.com/news/news-details/2026/Jumia-Reports-Fourth-Quarter-and-Full-Year-2025-Results/default.aspx (V); SEC XBRL R30 (R); https://tech-ish.com/2025/07/25/jumia-delivery-charges-and-timelines-in-kenya/ (V, unusable)
- A9 Pudo: https://postandparcel.info/?p=162400 (V)
- A10 GIG: https://techpoint.africa/insight/gigl-ecommerce-giant/ (V); Fez: https://techcabal.com/2023/03/28/fez-delivery-a-techstars-backed-logistics-startup-announces-seed-raise-of-1-million-led-by-ventures-platform/ (R); Leta: https://techcrunch.com/2025/03/18/google-speedinvest-back-kenyas-leta-which-uses-ai-to-make-logistics-cheaper (R)
- A11 CA licensing: https://www.kenyans.co.ke/news/124940-communications-authority-introduces-new-licence-courier-apps-kenya ; https://www.kenyans.co.ke/news/99986-communication-authority-kenya-warns-psvs-offering-courier-services-without-licences ; https://www.businessdailyafrica.com/bd/corporate/companies/uber-bolt-glovo-get-higher-permit-fees-for-delivery-services-5519332 (V)
- A12 Bus desks: https://businessradar.co.ke/bus-parcel-services-kenya-compared/ (V)
- A13 Addressing: https://www.businessdailyafrica.com/bd/corporate/technology/kenya-s-private-sector-races-to-set-up-digital-addresses-6148830 (V); https://what3words.com/partner/runex (R)
- A14 Riders: https://allafrica.com/stories/202505010013.html ; https://www.citizen.digital/news/boda-boda-riders-with-asset-financed-bikes-earn-more-than-those-using-rented-motorcycles-survey-n361268 ; https://www.standardmedia.co.ke/counties/article/2001539711/how-boda-boda-insurance-fails-riders-when-accidents-happen (R); https://www.m-kopa.com/blog/the-electric-boda-boda-revolution-how-kenyas-riders-are-earning-more-and-spending-less (V, marketing); https://www.kenyans.co.ke/news/111224 (V)
- A15 Kolonell blogs (vendor): https://kolonell.com/en/blog/last-mile-delivery-route-optimization-nairobi-2026 ; https://kolonell.com/en/blog/intercity-parcel-delivery-ecommerce-kenya-2026 ; https://kolonell.com/en/blog/reduce-failed-delivery-rate-cod-nairobi-2026 (R, low quality)
- A16 COD and cash: https://www.nairobinews.nation.africa (Jumia rider KES 22,000 refund order) (R); https://www.sacra.com (Shiprocket) ; https://www.inc42.com/buzz/beyond-shipping-shiprockets-emerging-bets-gather-pace/ (R)
- A17 Cost share: https://www.statista.com/statistics/1434298/last-mile-share-of-total-shipping-costs ; https://gobolt.com/blog/last-mile-delivery-cost/ ; https://www.bcg.com/publications/2026/how-cost-intelligence-is-reshaping-parcel-logistics ; https://inpost.pl/en/news-courier-or-parcel-machine ; https://channelx.world/2026/09/superdry-delivery-costs-cut-19-when-1-in-5-customers-chose-inpost-lockers/ (R)
- Local: `docs/research/01-market-and-competitors.md`, `06-kenya-africa-emerging-markets.md` (Chui, Jumia 76%, M-Pesa tariffs, Nairobi volumes, locker economics), `docs/BUSINESS_MODEL.md`.

---

## 8. What is solid, what is weak, what I could not find

**Solid (read and consistent):** software price pages for Onfleet, Shipday, Detrack, Routific, Spoke and Fleetbase; Delhivery FY25 and InPost FY25 figures; J&T and SF results; Jumia Q4 FY25 and FY25 results; Sendy, Twiga and Lori failure chronology; Kenya courier licence fees and the 29 Jul 2026 change; bus desks publish no rate cards; the 80% no-address figure (repeated, one primary outlet); India COD versus prepaid return gap.

**Weak:** all review scores (snippets only); Tookan and Track-POD prices (third-party); the last-mile cost share (no primary source); every Nairobi cost-per-drop and COD-failure figure (vendor blogs); Glovo and rider pay (undated, one survey); Jumia FY per-order cost and station counts (search summary of a filing); Wasoko, Kobo360, Kwik, Gokada details (press snippets); my model A margin, which is an assumption, and the model B and C customer counts, which are targets not evidence.

**Could not find:** any Kenyan buyer of delivery software paying a reference price; M-Pesa, KES billing or Swahili support in any vendor; offline tests of any driver app; first-mile, sort, line-haul and return costs by leg from a primary source; an African aggregator's take rate; Jumia's COD share, JForce cost and a trusted Kenya fee table; pudo and Pargo prices and utilisation; matatu sacco (Mololine, Super Metro, 2NK) parcel practice and loss rates; Pick Up Mtaani agent commission and rider pay; rider churn; delivery-rider insurance premiums; current Kenyan COD share and measured failure; cash-handling cost; Gokada closure facts; Amitruck status; Twiga 2025 status; whether a platform that books but does not carry needs a courier licence; a cross-border Kenya-Uganda-Tanzania parcel source; Amazon Flex pay, Loggi and Rappi unit economics, Mercado Flex shares.

**Conflicts left unresolved:** Delhivery yield (Rs 70.7 FY25 against about Rs 60 in a later quarter) is a period difference, not a contradiction; Jumia's Kenya fee table (KES 900 versus "from KES 160"); Shipday's pricing page lists the same plan names with different allowances; Tookan third-party prices disagree.
