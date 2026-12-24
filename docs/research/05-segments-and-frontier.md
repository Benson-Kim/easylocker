# 05. Segments beyond parcel delivery, and the AI-agent frontier

Research date: 2026-12-24. Web research only; nothing was bought or contacted.

## Revision 2 (2026-12-24)

Second round after review. Pages were opened this time.

**What changed the conclusions**

- **Old rank 1 (software for small couriers and postal operators) fails** and drops to rank 5 in a narrow form (section 5A).
- **"Software-first, hardware-agnostic, with an API" is already claimed** by several vendors. It is not a differentiator on its own (section 4A).
- **The agent section was materially wrong.** ACP has had typed pickup options, including `pickup_type: "locker"`, since 2026-01-30, and UCP is released with pickup and location search. Recommendation reversed: build a good point-search and event API, not a separate agent surface (sections 2 and 3).
- **Several numbers were wrong.** bpost installed 365 lockers in 2024 (1,260 was the installed base). PostNL had about 1,100 (not 1,600), with 500+ planned. The CleanCloud partnership is explicitly *non-integrated*. Bibliotheca's +30% is holds, not 24/7 pickup. Happy Returns now reports 10,000 locations.
- **Public procurement gives prices**, so "not published" is replaced where records exist (section 4B).
- **New:** competitor table, operator stacks, 41 procurement records, incumbent pickup-point interfaces, pharmacy rules, demand evidence, two segments (21, 22), tenancy counter-argument.

**Claims re-checked: 102 ledger rows** (numbers and top-15 sources: 71; agent claims: 31; appendix A).

| Result | Numbers and top-15 | Agent claims | Total |
|---|---|---|---|
| Confirmed | 44 | 18 | 62 |
| Changed (page says something different) | 12 | 7 | 19 |
| Not found on the page, or page unopenable | 15 | 5 | 20 |
| Not re-checked | 0 | 1 | 1 |

**Tag changes in the numbers ledger (70 pre-existing rows):** 25 changed tag: 10 raised R to V, 11 R claims dropped, 4 V claims dropped. One replacement V claim was added. In the agent ledger most rows had no tag before and now carry one.

**What revision 2 still does not do.** Sections 2.4 (delegation), 2.5 (robots, drones, mobile lockers) and 2.6 (AI in operations) were not re-opened and are demoted to **U**. So are all sources not in the two ledgers. No Kenyan procurement record, Australian, UN or World Bank record was obtained. No operator or buyer was interviewed.

## 0. Evidence tags

- **V** read on the primary page or spec (operator, institution, regulator, standard, or a vendor about its own product fact).
- **R** read on a page, but it is press, analyst or vendor marketing.
- **U** seen only in a search-result summary; page not opened. A lead, not evidence.
- **I** my inference.

Most pages were read through a fetch tool that summarises, so check wording against the page before publishing a quote. Spec schemas were read raw. Sections copied from the research passes keep their own source prefixes: **S** original list, **C** competitors, **O** operators, **P** procurement, **A** agent specs, **H** pharmacy rules, **D** demand (all in section 9).

---

## 1. Part A: segment table

Market context (**R**, definitions differ, do not average): smart parcel lockers about $1.08B in 2024, 11.9% a year to 2033 [S22]; $0.94B in 2025 to $1.43B in 2030 at 8.8% (knowledge-sourcing.com); $0.99B in 2024 to about $1.52B in 2030 at 7.5% (read on the report publisher Arizton, since [S23] was refused); wider "smart locker" $2.41B in 2025 to $7.58B in 2035 [S24]. Commercial and corporate offices were the largest segment in 2024 [S22].

"Price evidence" comes from section 4B; per-door figures are my arithmetic (**I**) on published records.

| # | Segment | Current practice | Deployments / vendors | Buyer and budget holder (I) | Must-have features | Integration needs | Price evidence / WTP |
|---|---|---|---|---|---|---|---|
| 1 | Residential estates | Lockers as amenity; full lockers push parcels to the leasing office, uncollected ones returned after 5-7 days (R, D13). Nairobi: guards or reception take parcels (R, D14) | Parcel Pending, Luxer One, Smiota, Package Concierge (C) | Property manager or owner | Capacity, overflow plan, pickup time limits, maintenance, poor-connectivity tolerance | Property-management software (U) | Vendor claim of payback within 8 months, on a page from 2017 [S25] (R). Hackney concession: GBP 80m published vs GBP 3-5m in the decision paper (P26) |
| 2 | Offices and coworking | Personal parcels at work raise HR policy questions (R, D24) | EY case: reserve a locker near that day's desk [S28] (R); Vecos, Gantner (C) | Facilities / workplace; IT for laptops | Daily reservation, badge login, visitor access | Access control, workplace apps (U) | No office-specific price record. Demand weak and dated |
| 3 | Universities and schools | Laptop issue and return lockers; parcel lockers; library holds | Bournemouth, three sites [S31] (V); UAlbany about 920 lockers, outgrown (R, D16); Rutgers 5,000+ deliveries (V, D18) | University IT, library, estates, mail services | Track issue and return; campus ID/SSO; role-based admin; audit export; notifications; maintenance | SSO, AD/LDAP, carrier APIs, library system (SIP2), existing lockers over open APIs (P5, P10) | UK awards GBP 20k-100k; GBP 570 per laptop bay (P10, I); UC San Diego budget USD 80k (P4) |
| 4 | Hospitals and pharmacies | Collection lockers for dispensed prescriptions; chronic-medicine pickup | Guy's with Boots, 114 lockers [S35] (V); Dartmouth Hitchcock [S36] (V); Pelebox [S40] (V); Collect & Go [S42] (R); Groote Schuur pilot [S38] (R) | Pharmacy manager, health department, funder | Identity check, pharmacist release record, excluded-item list, expiry and return, non-smartphone route (section 4C) | Dispensing system, SMS | NHS Berkshire est. GBP 130k / 60 months (P18); R1,637 hardware per door, R3,017 first year all-in, 2020 costing (P51, I). 48.9% of surveyed Nigerian patients unwilling to pay (D6) |
| 5 | Retail click-and-collect and returns | Label-free QR returns via lockers and drop-off partners | Happy Returns 10,000 locations (R); InPost label-free returns [S45] (R, trade press) | Retailer e-commerce, carrier | QR open, return authorisation, drop-off receipt | Order and returns APIs | No buyer price record |
| 6 | Grocery and temperature-controlled | Refrigerated lockers, hardware-led | Click n Collect, 36-40°F [S47] (V) | Grocer | Temperature class, log, alarm | Order management | No price record |
| 7 | Restaurants and food pickup | Heated or ambient pickup lockers | Vendors and chains named in revision 1 are U | Operator | Hold timers, ready notice | POS | Revision 1 price range dropped (not on the cited page) |
| 8 | C2C and resale | Platform-owned lockers | Vinted Go: "4000 lockers in just 2 years" [S50] (R); about 10,000 locations across FR, BE, NL incl. points [S51] (R) | Marketplace logistics | Instant drop-off receipt, tracking, dispute route (D20, D21) | Marketplace order and payment | UK: 34% of adults have used a locker to send a sold item (D19). Jiji claims dropped (page refused) |
| 9 | Libraries | 24/7 hold lockers, some removals | Bibliotheca, one library +30% holds [S54] (R); Emory outdoor hold lockers (V); Chapel Hill **removed** theirs: damage, old hardware, low use, cost (V, D27) | Library director, board | Library-card pickup, holds integration, usage figures, weatherproofing | ILS via SIP2 | Hardware USD 463-1,253 per door; service USD 82-151 per door per year (P1, I); Lawrence USD 99,210 for 3 lockers (P2) |
| 10 | Government services | Self-service document kiosks; uniform and kit collection | Hong Kong travel-document kiosk [S56] (V); KEBA pickup terminal H10 [S57] (V); RAF via Quadient (P32) | Agency, public procurement | Identity, audit, data residency (P37) | Registry systems | RAF GBP 839k / 5 years (P32); Spanish municipal bundles EUR 183k-513k (P33-P35) |
| 11 | Banks | Branch-front lockers for cards and cheque books | ICICI iBox [S61] (V); Nedbank 92,060 card parcels Jan-May 2022 [S60] (R); two Bangladeshi banks (D22) | Bank operations | Identity accepted as signature, audit | Card issuing, CRM | No price record; demand weak |
| 12 | Telcos | None found | None | n/a | n/a | n/a | Unproven |
| 13 | Laundry, repair, rental | Lockers front a partner cleaner | Tide Cleaners [S62] (V); Highmark + CleanCloud, **non-integrated** [S63] (V) | Cleaner owner | Two-way flow, status notice | POS | About $575 per locker for 5-9 lockers, unclear vendor (R) |
| 14 | Key and access exchange | Key points in shops, smart locks as substitute | KeyNest: one page says both "over 1500" exchange locations and "over 7,000" points [S64] (R) | Host, property or fleet manager | Time-boxed code, handover log | Property and fleet software | No price record |
| 15 | Luggage and day-use | Booked storage, some lockers | Stasher with 1,640+ Parcel Pending lockers [S66] (V); Which?: Stasher 6,300+ points [S67] (R) | Traveller | Hourly booking, payment | Booking platform | Stasher London from £1.49 + £0.99 fee, on a competitor's blog (R) |
| 16 | Industrial tool cribs | Lockers and vending replace manned cribs | SecuraStock [S69] (R) | Maintenance manager, distributor | User-level checkout | ERP/CMMS | Vendor claims $65-80K per manned crib per year (text also says $55-80K); payback 6-12 months (R) |
| 17 | Postal operators | Large out-of-home rollouts | bpost: 365 installed in 2024, base 1,260, 1,200+ planned for 2025 [S70] (V); PostNL about 1,100, 500+ planned [S73] (V); Posti almost 2,200 [S72] (V); Royal Mail 45,000 points (all types) by 2030 [S71] (R) | Postal capex | Outdoor modular units, mains or battery, service, ISO 9001/27001 (P41) | Tracking and sorting | bpost framework EUR 50m per lot estimated (P38) |
| 18 | Small courier firms | Own networks or shared ones | Courier Guy about 1,200 battery + 1,200 grid lockers (R, O12); Fez lockers (R); CHUI (V, O1) | Courier owner | Pay per use, offline, mobile money | Own dispatch | CHUI KES 249 per parcel (V); ParcelPoint from KES 55 (V) |
| 19 | NGOs and health programmes | Chronic-medicine pickup | Collect & Go [S42] (R); Pelebox 70+ communities, 56,000+ patients a month [S40] (V) | Funder, health department | OTP, community site, reporting | Dispensing data, SMS (R, [S41]) | Eastern Cape lacked funds [S41] (R) |
| 20 | Rural and peri-urban agents | Agent and pickup-point networks | Jumia: 300 stations, about 25,000 agents (V, Jumia Group 2025-01-22); India kirana nodes [S79] (V) | Courier, marketplace | Works with agents, SMS, cash | Courier APIs | Kenya 28.7% and Chui claims from the Standard dropped (paywall) |
| 21 | Marketplace and social sellers, emerging markets | Delivery trust problems; pay-on-delivery fraud (R, D30); agent pickup (R, D1: 50,000+ vendors) | Pickup Mtaani (agents, not lockers) | Seller (small per-parcel spend) | Release only against confirmed payment, proof of handover, inspect before pay (I) | Mobile money, chat commerce (I) | From KES 120 per parcel at agent points. **Demand for lockers not found** |
| 22 | Evidence and chain of custody | Pass-through evidence lockers in US police; many mechanical | Bradford Systems, Casper (P27-P29) | Police, city council | Pass-through, per-person log, refrigeration, audit | Evidence/records system (I) | USD 38k-268k awards, mixed with furniture (P27-P29); Leicestershire GBP 190k pre-tender (P31). US demand evidenced (D35); Africa weak (D36); courts not found |

**Design input (I):** segments differ by *identity bar*, *custody bar*, *item type* and *who deposits*. Pickup by code is common.

---

## 2. Part B: AI agents, pickup points, automation

### 2.1 Status (deployed, pilot, announced kept apart)

| Status | Items as of 2026-12-24 |
|---|---|
| Deployed | Carrier point-finder APIs, widgets and shop plugins; Shopify native pickup points for listed carriers; Shopify pickup-point Functions (restricted); Google UCP checkout for select merchants; ChatGPT Wallet (US Pro users); released specs ACP 2026-04-17, UCP 2026-08-25, MCP 2026-07-28, AP2 v0.2 |
| Pilot / preview | Visa Intelligent Commerce Connect (R); Shopify Fulfillment Option Generator (dev stores); UCP food capability (draft) |
| Announced / proposed | UCP carrier-locker proposal (#1138, PR #1139, not merged); Visa Agent Score and Agentic Directory |
| Removed or reduced | ChatGPT standalone Instant Checkout |

### 2.2 What the specifications say

#### 2.2.1 ACP (Agentic Commerce Protocol)

Version: released spec **2026-04-17**; repo head 2026-07-17 has an `unreleased` set; status beta; maintainers listed as OpenAI, Stripe, Meta (README text still says governed by OpenAI and Stripe) [A1, A2]. (V)

- `CheckoutSession.fulfillment_options[]`: one of `FulfillmentOptionShipping | Digital | Pickup | LocalDelivery`.
- `FulfillmentOptionPickup` (no extra properties allowed):
  - required `type:"pickup"`, `id`, `title`, `location`, `totals[]`
  - `location {name*, address*, phone, instructions}`
  - `pickup_type`: `"in_store" | "curbside" | "locker"`
  - `ready_by`, `pickup_by` (RFC 3339)
- `selected_fulfillment_options[] {type, option_id, item_ids[]}`.
- `fulfillment_groups[] {id*, item_ids*, destination_type* (shipping|pickup|local_delivery|digital), fulfillment_details, location_id, instructions}`.
- `fulfillment_details {name, phone_number, email, address}`.
- After purchase: fulfillment `status` includes `ready_for_pickup`.
- Discovery: RFC for `/.well-known/acp.json`.
- **Not in the pickup option:** location id, coordinates, opening hours, compartment size, availability, pickup code. No request field to search for points by area. (V for absence in the schema.)
- History: no pickup option in 2025-09-29, 2025-12-12 or 2026-01-16; present from 2026-01-30. 2025-09-29 used `fulfillment_option_id`, which is where revision 1's claim fits. (V)

**Is it live in ChatGPT?** `developers.openai.com/commerce/specs/checkout.md` now returns 404. The commerce index lists product feeds, plugins, Wallet and browser access, no checkout spec [A19, A20]. (V) The spec is public on GitHub; Instant Checkout in ChatGPT is no longer the deployment route.

#### 2.2.2 UCP (Universal Commerce Protocol)

Version: **2026-08-25** (`latest`); earlier 2026-04-08, 01-23, 01-11 [A5]. (V)

Fulfillment extension `dev.ucp.shopping.fulfillment` [A3]:

- `methods[] {id*, type*, line_item_ids*, destinations[], selected_destination_id, groups[]}`; `type` is an open string, well-known `shipping`, `pickup`.
- `groups[] {id*, line_item_ids*, options[], selected_option_id}`.
- `options[] {id*, title*, description, carrier, earliest_fulfillment_time, latest_fulfillment_time, totals*}`.
- Destination `type`: `shipping_address` or `business_location`.
- Pickup destinations are **response-only and authored by the Business**: `{type, id, name, address, media}`. The platform only picks an `id`.
- Catalog filter `fulfills_to {address_country, address_region, postal_code, location}`.
- `available_methods[] {type, line_item_ids, fulfillable_on, description}`.

Location capability `dev.ucp.common.location.search` / `.lookup` (new in 2026-08-25) [A4]:

- `Location {id*, name*, address, media, geo, amenities{reverse-DNS key: {description}}, hours[{day, opens, closes}], exception_hours[{valid_from, valid_through, opens, closes, title}], timezone}`.
- Filters: `distance`, `serves`, `filters.hours.open_at`, `filters.amenities[]`, `filters.items[]`.
- IDs are stable and **Business-scoped**. `items` filtering is about goods in stock, not locker compartments.

Not present in the released schemas: compartment size, free-door count, reservation or hold, pickup code. Order events list shipping-style types (`shipped`, `in_transit`, `delivered`, ...), with no "ready for pickup" among the named common values. `type` is open. (V)

Food ordering: the food capability is on the main branch only, not in the 2026-08-25 release. Its `order.label` is a short callout for the "counter, shelf, or locker", which is the nearest thing to a pickup code and is not a secret credential [A7]. (V)

**Proposal, not adopted** [A6]: destination `carrier_point` keyed by (`network`, `country`, `point_id`), plus `point_type` (`locker`/`staffed`), `available`, `unavailable_reasons[]`, per-point `pickup_period` and `recipient_requirements`, informational size `limits`, events `deposited_at_point` (with `pickup_by`), `collected_at_point`, `pickup_expired`, `returning_to_sender`. It states `available: true` does not reserve a compartment; opening hours and point lookup are out of scope.

#### 2.2.3 AP2

Version **v0.2** (released 2026-04-28; repo head 2026-04-29) [A8]. Google contributed AP2 to the FIDO Alliance on 2026-04-28 [A9]. (V)

- Roles: Shopping Agent, Credential Provider, Merchant, Merchant Payment Processor, Trusted Surface (must be non-agentic).
- Mandates are SD-JWT credentials with `vct` such as `mandate.checkout.1`, `mandate.checkout.open.1`, plus payment mandates. A checkout mandate binds a merchant-signed `checkout_jwt` via `checkout_hash`.
- Open-mandate constraints include `checkout.allowed_merchants`, `checkout.line_items`.
- With UCP, the signed payload is the UCP Checkout object; UCP ships an AP2 mandates extension.
- Nothing about collection, proxy pickup or locker credentials. (V for the pages read.)

So revision 1's grant example's `mandate {issued_by_agent, user_consent_ref, signature}` is not AP2 format. Call it a local consent record, or wait for a real standard. (I)

#### 2.2.4 MCP

Current revision **2026-07-28**, published 2026-07-28 [A10, A11]. The old "exact date unclear" is resolved. (V)

- Authorization is **optional**. When used over HTTP, the server is an OAuth 2.1 resource server, **MUST** implement Protected Resource Metadata (RFC 9728); clients **MUST** send RFC 8707 resource indicators. stdio **SHOULD NOT** follow it.
- Resource server plus RFC 9728 is **not new** in 2026-07-28; it is already in 2025-06-18 [A12].
- What is new: protocol is stateless (no `initialize` handshake), `server/discover` is mandatory, `Mcp-Session-Id` removed, tasks moved to an extension, Dynamic Client Registration deprecated in favour of Client ID Metadata Documents, `iss` validation (RFC 9207) [A10].
- Design consequence: revision 1's capability list's "`tools/list`" discovery should also name `server/discover`; holds must be explicit handles passed as arguments. (I)

Other items: A2A 150+ supporting organisations (April 2026; support is not production use). Mastercard's global completion not found (its page refused). x402 is of low relevance. Adobe: AI-referred retail traffic +693.4% in the 2025 holiday season and +91% on Cyber Monday 2026; both measure clicks.

### 2.3 How software picks a pickup point today (the real incumbent interface)

#### 3.1 Shop platforms

**Shopify** (all V from shopify.dev unless noted) [A38, A39, A40]

- Function: **Pickup Point Delivery Option Generator Function API**, targets `purchase.pickup-point-delivery-option-generator.fetch` (and `.run`). The stable versions 2026-04 and 2026-07 say "isn't supported"; the reference is served under `unstable`, while the guide says to keep using it in production. Check the version before building.
- Access: **restricted**. Custom apps on Shopify Plus or dev stores only; public App Store apps and non-Plus stores have none. `fetch` network access must be enabled by Shopify. Reading the chosen point needs protected-customer-data approval.
- Fields: `pickupPoint {externalId!, name!, provider! {name!, logoUrl! (cdn.shopify.com)}, address! {address1!, city!, countryCode!, latitude!, longitude!, phone, ...}, businessHours[{day!, periods![{openingTime!, closingTime!}]}]}`, plus `cost`, `metafields`. No capacity or availability field.
- Successor: **Fulfillment Option Generator**, `cart.fulfillment-options.generate.fetch` / `.run`, developer preview, dev stores only.
- Checkout UI extension targets: `purchase.checkout.pickup-point-list.render-before` / `render-after`, read-only; collection hours are not exposed [A41]. The general guide limits information/shipping/payment-step extensions to Plus.
- Native (no app): Chronopost, Colissimo, Correos, DHL Germany, Evri, Mondial Relay, Poste Italiane, Royal Mail [A42].
- **Meta's agentic checkout does not support pickup points**, local delivery or in-store pickup [A43]. (V) Useful counter-evidence.
- Shopify's Checkout MCP docs mention changing "fulfillment options" but not pickup points; `complete_checkout` needs a token, other tools accept unauthenticated calls [A45]. (V)

**WooCommerce**: InPost Global plugin (needs InPost API credentials and a Geowidget key) [A46] (V index entry); official Packeta plugin, v2.3.2, "8,000+ active installations" [A47] (R).

**Magento / Adobe Commerce**: InPost "Magento 2 International" plugin and third-party integrations [A48] (R); official `Zasilkovna/magento2` module, pushed 2026-09-29 [A49] (V repo metadata).

#### 3.2 Point-finder interfaces

| Provider | Auth / access | Open or gated | Useful fields | Capacity / availability | Tag |
|---|---|---|---|---|---|
| InPost Location API `/location/v1/points`, `/{id}`, `/search-by-location` [A50] | OAuth 2.1 (client credentials or auth code), scope `api:points:read` | Gated (credentials) | `id, type (APM/PUDO), displayName, coordinates, address, location247, operatingHours, capabilities, locationType`, `guaranteedLockerTemperatures` (detail) | **None in the documented schema** | V |
| InPost public points endpoint `api-global-points.easypack24.net/v1/points` [A51] | No auth on two test calls | Answers openly; terms of use for third parties **not checked** | `name, type, status, location, address, opening_hours, location_247, functions[], physical_type, supported_locker_temperatures, unavailability_periods` | **`locker_availability {status, details{A,B,C}}`**. Samples: PL page of 200 all `NO_DATA`; GB 100: 77 `NORMAL`, 20 `NO_DATA`, 2 `VERY_LOW`, 1 `LOW` | V |
| InPost Geowidget [A46, A52] | Token tied to the shop's domain | Merchant account | Map selection | Point statuses include `Overloaded` (meaning not confirmed) | R |
| DHL Location Finder (Unified) [A53] | `DHL-API-Key` header; default quota, upgrades on request | Self-serve key, rate limited | Opening hours, holiday closures, services | Changelog: `availableCapacity` for lockers (v1.1.0), per-weekday average for German lockers (v1.3.0). **The portal rejected my fetch; not verified** | R |
| Packeta feeds `/v5/{key}/branch\|box\|carrier/json` and Widget v6 [A54, A55] | API key from client account | Customer account | `id, name, address, latitude, longitude, openingHours {regular, exceptions}, maxWeight, hasKeypad, wheelchairAccessible` | `status` includes "temporarily does not receive packets due to exceeded capacity". No free-door counts | V |
| GLS ParcelShop search (ShipIT REST; developer portal) [A56] | HTTP Basic or OAuth 2.0; credentials from GLS | Contract (central service); portal catalogue behind sign-in | Search by id, country, area | Not found | R |
| Pargo `/pickup_points` [A57] | OAuth2 with Pargo-issued username | Contract | Address or lat/lng search, distance sort | Not found (docs are script-rendered; not read) | R |
| Pickup / DPD (e.g. NL ParcelShopFinder) [A58] | `delisId` + `authToken` (NL); Bearer JWT (CH) | Contract; widget after signing | Postcode or coordinate search | Not found | R |

Notes: DPD and GLS differ by country. Nothing here offers a compartment **reservation** to third parties except a filter in Posti's 2026-04 API mentioning lockers that allow reservation [A59] (R, not opened).

#### 3.3 Is there a standard for pickup-point data?

**No adopted interchange standard for pickup-point or locker data was found.** (R: absence after search, not proof.)

- schema.org has `DeliveryMethod` members `LockerDelivery`, `OnSitePickup`, `ParcelService` (no `ParcelLocker` type). These label a method; they do not define a point feed [A60]. (V)
- OpenStreetMap has the community tag `amenity=parcel_locker` [A61]. (V that the page exists.) Community data, not an operator feed.
- UPU, CEN, OASIS, GS1: nothing found by search; their catalogues were not searched directly.
- UCP `Location` plus the carrier_pickup proposal is the nearest emerging shape.

### 2.4 Delegated and proxy pickup (not re-opened: U)

Code or QR sharing is offered by InPost [S96], Amazon Locker [S97] and bpost [S98] (all **U**). Scoped, identity-bound delegation by an agent: none found; no protocol checked has a pickup-code field (V for schemas).

### 2.5 Robots, drones, terminals, mobile lockers (not re-opened: U)

| Item | Status claimed in revision 1 | Source |
|---|---|---|
| Serve to Wing robot-to-drone relay | Pilot, 2024 | [S80] |
| DroneUp locker with drone loading | Pilot, 2024 | [S81] |
| Cleveron robotic terminals | Deployed (about 2020 story) | [S85] |
| InPost solar lockers; Bloq.it 20,000-unit deal | Pilot; contract | [S83, S84] |
| DHL Smarcel, OnTrac/BoxBot mobile lockers | Pilots | [S86, S87] |
| Robot-to-locker docking | None found | n/a |

### 2.6 AI in locker operations (not re-opened: U)

Support bots at InPost [S92, S93] and Allegro [S94]; ML availability forecasting at Posti [S89]; dynamic demand steering in research [S88]; computer vision in research only [S90, S91]. Predictive maintenance and dynamic pricing: none found.

### 2.7 Who would call an agent-facing locker API in 2027?

#### 2.7.1 Who would call it

| Caller | Realistic in 2027? | What they need |
|---|---|---|
| Merchant checkout backends and shop plugins | Yes. This is today's caller | A boring point feed/search API, labels, events |
| Multi-carrier aggregators | Plausible | Same, plus stable ids |
| General agents through ACP/UCP | They call the **merchant**, not the locker operator | The merchant maps your points into the protocol |
| Browser agents (Wallet cloud browser, Comet) | Yes, growing | A checkout widget that automation can operate |
| Hobby/consumer MCP users | Tiny | "Where is my parcel", codes |
| Property, office, pharmacy ops agents | Speculative | Operator API with roles |

(All I, based on A3, A19, A44.)

#### 2.7.2 Volume, with arithmetic

Formula (I): locker orders touched by agent checkout = operator parcels × share of purchases completed by an AI platform.

- Share input: eMarketer estimate of **1.5% of US retail e-commerce through AI platforms in 2026** (forecast made December 2025) [A62] (R). It is US-only, not locker-specific, and definitions include app checkouts. I use 0.1% to 1.5% as a range (I).
- Assumed example operator: 10,000 parcels a month (**assumption**, not data).
  10,000 × 0.1% = **10**; 10,000 × 1.5% = **150** agent-touched parcels a month.
- Even these reach the operator through the merchant. Expected **direct** calls from a general-purpose agent to a small operator's own API: **about zero** unless a named partner integrates (I).
- Contrast: the same operator's merchant integrations would send every one of the 10,000 through the ordinary point API.

#### 2.7.3 Counter-evidence

- ChatGPT Instant Checkout was de-emphasised within six months; merchant checkouts are now preferred [A17]. (V)
- OpenAI's current route is the merchant's existing checkout in a cloud browser, and it warns bot protection can make purchases fail [A19]. (V)
- Google UCP checkout is limited to select merchants via an interest form [A21]. (V)
- Meta agentic checkout excludes pickup points [A43]. (V)
- Platform access is contested: Amazon sued Perplexity; the injunction was overturned on 2026-08-04, the case continues [A63]. (V)
- AI referral growth slowed from 693% (2025 season) to 91% on Cyber Monday 2026 [A34, A35]. (V; different periods, so indicative only.)

Evidence the other way: ChatGPT Wallet launch, Google Universal Cart (US, October 2026, R [A22]), UCP adding Location search and a live carrier-pickup proposal. Agent checkout is not dead; it is not yet asking locker operators for anything new. (I)

#### 2.7.4 What would show building it now is premature (and what would reverse that)

Premature if, when checked (I):

1. No merchant or aggregator has asked for pickup points over UCP or ACP.
2. UCP #1138/#1139 is still unmerged, so any carrier-point shape would be a private guess.
3. Logs show under, say, 1% of checkout sessions that include your points come from identified agents, or agents cannot be identified at all.
4. No named partner wants delegation by agent; users share the code by message.
5. You cannot yet publish accurate per-size availability, which an agent API would depend on.

Reversal triggers: the proposal (or equivalent) reaches a UCP release; a shop platform opens pickup-point generation to public apps; a partner contracts for it; agent traffic becomes measurable.

**Recommendation (I):** do not build a separate agent surface in 2027 planning. Build one good point-search and event API (stable ids, coordinates, hours with exceptions, size limits, `available` with reason, `pickup_by`), which serves plugins today and maps onto UCP `Location` and `carrier_point` later. Defer MCP wrapper, delegation mandates, Web Bot Auth and x402. Make sure the checkout widget works with browser automation.

---

## 3. Agent-ready locker platform (revised: one good API, no separate agent surface)

All **I**. "Agent-ready" should mean the ordinary API is precise enough for any caller, including a plugin, a merchant backend and later a protocol mapping.

### 3.1 Capability list

**Build in v1**

1. Stable point ids, coordinates, opening hours with exceptions, time zone.
2. Size limits per compartment class; `available` with a reason; `pickup_by`.
3. Server-computed quote with expiry.
4. Idempotent, time-boxed hold, passed as an explicit handle.
5. Signed events: `deposited`, `ready`, `collected`, `expiring`, `expired`, `returning`, `exception`.
6. Scoped one-time grants with window, use count, identity level and revocation (people first).
7. Per-client credentials, rate limits, no enumeration, no personal data beyond the task.
8. OpenAPI contract, sandbox, public docs.
9. A checkout widget that browser automation can operate.

**Defer until a partner asks**

10. MCP server (authorization is optional in the spec; if exposed over HTTP it must follow OAuth 2.1 with protected-resource metadata).
11. UCP or ACP mapping (map points into `Location` or a pickup option; wait for the carrier-locker proposal to land).
12. Agent principals, delegation by agent, signed user-consent records, Web Bot Auth, x402.

### 3.2 Example API surface

| Operation | REST | Notes |
|---|---|---|
| Search points | `GET /v1/points?near=&radius_m=&size=&temp=&open_at=` | Field names kept close to UCP `Location` |
| Point detail | `GET /v1/points/{id}` | Hours, limits, availability |
| Quote | `POST /v1/quotes` | `quote_id`, `expires_at`, `total`, `lines[]` |
| Hold / confirm / cancel | `POST /v1/holds`, `/{id}/confirm`, `/{id}/cancel` | `Idempotency-Key` |
| Grant / revoke | `POST /v1/items/{id}/grants`, `DELETE /v1/grants/{id}` | |
| Status | `GET /v1/items/{id}` | Redacted by role |
| Events | `POST /v1/webhooks` | HMAC-signed, retried, deduplicated |

```json
{
  "grantee": {"type": "person", "contact_ref": "rcpt_81f2"},
  "scope": ["pickup"],
  "not_before": "2027-01-10T08:00:00Z",
  "expires_at": "2027-01-10T20:00:00Z",
  "max_uses": 1,
  "identity_level": "code_plus_otp",
  "consent_record_ref": "cns_5d0e"
}
```

`consent_record_ref` is a local record. It is **not** an AP2 mandate: AP2 authorises checkout and payment, not collection by a proxy.

---

## 4. Part C: prospects

### 4.0 By segment

"Competition" and "Fit" (for a software-first, hardware-agnostic team) are **I**. Sizes are in section 1.

| Segment | Demand evidence (section 4D) | Competition | Fit |
|---|---|---|---|
| Universities / campus | Evidenced | Medium-High (Quadient, Ricoh, resellers win awards) | High: buyers write software requirements |
| Pharmacy collection | Evidenced, strongest | Medium (Pelebox, Collect&Go in South Africa) | Conditional on licensing |
| Residential | Evidenced US; not found in Africa | High (US) | Medium |
| Libraries | Evidenced, mixed | Medium (library vendors) | Medium |
| C2C | Evidenced UK; not found in Africa | Low outside platform networks | Medium |
| Police / evidence | Evidenced US | Medium (furniture resellers) | Medium, software rarely specified |
| Couriers / postal | Weak | High (bundled software) | Low-Medium |
| Emerging-market sellers | Trust problem yes; locker demand not found | Agent networks | Unknown |
| Banks, offices | Weak | Medium | Medium |
| Retail, government, key, rural, NGO | Not separately researched this round | Medium | Medium |
| Grocery, restaurants, industrial, luggage | Not researched this round | Medium-High | Low |

### 4A. Software competitors

In this table **U** means search summary only.

#### Summary table

| Vendor | Sells | Price (published) | Hardware | Public API docs | Regions / named customers | Src |
|---|---|---|---|---|---|---|
| Harbor Lockers (US) | Pay-per-use locker network, API/SDK V | From $1/transaction; Semi-Private from $25/mo; no setup/monthly fee on platform V | Own (Anywhere Locker, Gateway) I | Open docs + Swagger UI; GitHub libraries; production keys on request; webhooks/sandbox not seen V | 500+ sites, 80+ US cities; Best Buy, Luxer One logos V | C1-C4 |
| Bloq.it (PT) | Bloq.OS suite + own lockers + services V | Not published ("modular") V | Any manufacturer (claim R) | "API" claimed; no docs link found on page V | Europe; Vinted Go, DHL, GLS, Evri, InPost, Dropp, DeinFach V | C5 |
| Parcel Hive / Cyber HIVE | Lockers + agnostic software V | €29-99/location/month; integration €2k-50k+; hardware €4k-52k V | Own + third party (names Luxer One, Smiota) R | No endpoints or access terms published V | EU, N. America, Middle East; Speedy, DPD, Aramex named R | C6-C7 |
| Smiota (US) | Lockers, package rooms, mailroom SW V | Not published V (per-unit subscription, lease U) | Own-branded; third party not stated V | No docs on homepage V; REST API claimed U | US; 500+ clients claimed, none named V | C8 |
| Luxer One (US) | Package lockers/rooms V | Not published V | Own (in-house U) | None public; "open API" claims U | Portofino Apts, Wood Partners, Horizon Realty (testimonials) V | C9, C30 |
| KEBA (AT) | Lockers; loxmate SaaS; loxmate Core dev kit; KePol SDKs V | Not published ("transparent licensing") V | Own (HAL on loxmate); third party not stated V | SDKs; no public API reference seen V | Austria HQ; customers not named V | C10-C11 |
| Cleveron (EE) | Robots/lockers + CleverOffice, CleverService V; S2 platform U | Not published V | Own, end to end V | "API-first" V; public API claimed U; no reference found | Migros (CH) headline V | C12 |
| TZ Limited (AU) | Smart lockers, PAD and Keyvision software U | Not published (not found) | Own locks I | None found; "library of APIs" U | CapitaLand, Frasers, Guocoland (2024 filing) U | C13 |
| Package Concierge (Quadient, US) | Lockers, package rooms U | Not found | Own I | "REST + JSON API, interactive portal" U; portal not found | US; property-software integrations U | C14 |
| Lockerim (Rav-Bariach, IL) | Bluetooth school-locker smart locks + app U | 49 NIS/yr rental or 289 NIS purchase (undated) U | Own U | None found | Israel; "hundreds of schools" U | C15 |
| Smartbox (US/IN) | Cloud locker SW + smart locks V | Not published; no sign-up fee V | "Hardware-agnostic integrations" V; also designs own hardware U | "Our API" claimed; no docs V | NY and Noida offices; none named V | C16 |
| Parcel Pending / Quadient | Lockers + Open Locker Network V | Not published V | Own V | "Open API" + UPI; no public reference V | Royal Mail, UPS (UK), Lowe's, Marine Home Center V | C17-C18 |
| Pitney Bowes (ParcelPoint) | Lockers + SaaS U | Quote only; 36/60-month terms U | Own I | Docs site with Parcel-Point and locker endpoints listed U; not read | US/UK | C19 |
| Vecos (NL) | Office lockers + Releezme SW V/U | Not published V | Own, in-house V | "337+ live integrations"; no public reference seen V | Compliant in 62 countries; 1.4M+ lockers online V | C20 |
| Gantner (AT) | Electronic locks + eLoxx software U | Not published | Own I | Developer portal redirects to login (gated) V; auth + webhooks API, key by request, staging URL U | Gallagher integration U | C21 |
| Durolt (IN) | Platform, app, kiosk, lock, IoT controller V | Not published V | Claims third-party bodies/hardware V | "REST, OAuth 2.0, webhooks" V; no docs link V | "India and globally"; Blue Dart shown as logistics partner V | C22 |
| OMNIC (IT) | EcomGate, CubeCore, BroadGate SW + lockers V | Not published V | Own models shown; third party not addressed V | "Open API" V; no reference seen | Offices IT/US/UAE/PL/GE/SA/CN; none named V | C23 |
| CHUI (KE) | Locker sending network V | KES 249 flat per parcel, M-Pesa V | Own network I | "Partner API" linked V; not readable (fetch check rate-limited) | Nairobi; "100 Active Locations" V (51 lockers per July 2026 press U) | C24 |
| ParcelPoint (KE) | Locker storage; sells lockers V | KES 55 first hour, then KES 50 + 5-20/h V | Own I; works offline (claim) | None described V | 3 Nairobi sites listed; no business clients named V | C25 |
| Bob Box (ZA) | Courier-agnostic network V | Not published V | Own I | Not mentioned V | ~250 lockers; Citi Sprint, Fastway, Internet Express, MTE Xpress V | C26 |
| SmartParcel (NG) | Locker network, franchise U/R | Not published | Not stated | None found | NIPOST, Sterling Bank, Aramex partners; 5,000-locker plan by 2027 R/U | C27 |
| The Courier Guy Lockers / PUDO (ZA) | Courier + locker network U | R59-R248 locker-to-locker by size (third-party page) R/U | Own I | REST docs, sandbox, webhooks (shipment status) U; docs page returned 403 | South Africa | C28 |

#### Open-source stacks

| Project | Stars | Last push | Licence | Notes |
|---|---|---|---|---|
| Open-Locker/Open-Locker | 33 V | 2026-12-24 V | AGPL-3.0 V | React Native + Laravel, MQTT to Pi/ESP32, RS485 lock boards. Built for lending/sharing; parcel use out of scope per an issue S. (C29) |
| OpenParcelBox/specs | 1 V | 2026-05-30 V | not detected V | Planning and specs only, no production code V. (C31) |
| dimasrahmandaalfarizi/smart-parcel-locker-iot-app | 12 V | 2026-07-29 V | none V | App; without a licence it is not reusable I. (C32) |
| JingzOoi/parcel-locker-system | 9 V | 2021-07-12 V | none V | Final-year student project V. (C32) |

I: no maintained, permissively licensed, parcel-grade stack turned up. This was a shallow search (stars-sorted GitHub search plus web search), not proof that none exists.

#### Weaknesses and notes (I unless tagged)

- **Harbor:** the closest thing to a self-serve developer platform found, with a published price. US-only city list; runs on its own hardware, so no help to someone who already owns lockers. Webhooks/sandbox were not visible on the pages read, which does not show they are absent.
- **Bloq.it:** the most direct "software layer on any hardware" competitor, with strong named references. No price, no public docs found, no third-party hardware brands named (V: page read), so agnosticism cannot be checked. Sales-led (I).
- **Parcel Hive:** publishes prices, but its own page is inconsistent (refrigeration premium and multi-zone price given two ways) V. No API docs. Also mentions "TheLockerOS" R; I could not confirm it as a separate vendor.
- **Smiota, Luxer One, Parcel Pending, Package Concierge:** quote-only, property/retail focused, APIs for partners, not self-serve. Quadient acquired Package Concierge (closed 2024-12-17) S.
- **KEBA, Cleveron:** manufacturers; software tied to their own machines as far as the pages show. KEBA Core still needs an in-house development team V.
- **TZ, Vecos, Gantner:** office/enterprise access control more than parcel networks. Gantner docs are gated.
- **Smartbox, Durolt, OMNIC:** "agnostic/open API" claims with no public reference to test.
- **Lockerim:** Bluetooth lock product, not a platform. No API or cloud documentation found.
- **African operators:** consumer networks, not platforms to build on, except CHUI's Partner API (unread) and TCG Lockers' courier API.
- **Components, not platforms:** Chinese makers (Winnsen: API/web services and custom development U; Kerong: RS485/TCP lock boards, API/SDK support claimed U) sell cheap hardware a new entrant could drive (I). (C33)

#### Why a new software-first entrant would win or lose (all I)

It would most likely **lose** if it sells "hardware-agnostic locker software with an API" as such. Bloq.it, Parcel Hive, Smartbox and Durolt already say that (OMNIC offers locker software with an open API), Harbor already offers pay-per-use API access, and manufacturers bundle software with the box. In East Africa the further problem is that few third parties appear to own lockers that need software: the Kenyan operators found run their own networks, the market is small (CHUI about 100 "locations", ParcelPoint three listed sites), and a KES 249 parcel leaves little margin for a per-door or per-location fee such as €29-99 a month. I found no Tanzanian or Ugandan operator, which may mean open ground or no demand; this research cannot tell which. It could **win** on things none of the pages read demonstrate together: public self-serve docs with sandbox and webhooks; tested drivers for low-cost RS485 lock boards; offline-safe opening and reconciliation; mobile-money pay-on-collect and SMS/USSD for feature phones; transparent per-transaction pricing in local currency; and local installation and support. Several of these exist separately (M-Pesa and SMS codes at ParcelPoint and CHUI, offline claimed by ParcelPoint), so the edge is the packaging and the service, not a moat. The sensible test before building much is to sign one or two anchor customers who already have parcels or doors (a courier, a fuel-station chain, a property manager) and confirm they would pay for a platform rather than build or buy a turnkey network.

#### Gaps and access limits

- The fetch tool's domain safety check was rate-limited; after at most one later attempt these were left unread: tz.net, docs.shipping360.pitneybowes.com, pitneybowes.com, lockex.io, linqubox.com, lockera.in, partners.chui.africa, docs.gateway.harborlockers.com. Lockex, Linqu, Lockera, LoQit (API claims, U only) are therefore not in the table.
- Gated: developers.gantner.com (login redirect), not followed. Refused: shiplogic.com TCG docs (403), not retried.
- Failed: cleveron.com home (500), bloq.it/pricing and /products/software (404), cleveron.eu product page (404 on retry), packageconcierge.com/smart-retail-lockers (404), api-sandbox.pudo.co.za (certificate mismatch), kerong.hk (DNS).
- Star and push data came from the public GitHub API.

### 4B. What buyers actually specify and pay

#### Tenders, awards and buyer documents

##### Library

| P | Buyer, country | Date, type | Quantity | Value, term | Requirements listed | Winner |
|---|---|---|---|---|---|---|
| P1 | West Bloomfield Twp Public Library, US | Dec 2024, board packet with vendor quote | Outdoor 61 doors (17 + 2x22); indoor 38 doors (4 + 3x10 + 4 return) | USD 316,869.12 for the whole package, **including** self-checkout, RFID and software. Locker lines in the per-door arithmetic below. Year 1 warranty included, then 4 years prepaid service | Quote: onsite maintenance, parts, remote software support; UL/FCC certification claimed by the vendor; pre-site inspection; training. Holds-locker policy adopted Nov 2025 | Bibliotheca (proposal) |
| P2 | Lawrence Public Library, US | Oct 2024, board request | 3 lockers; 56 compartments per locker (I, from "56 total" against 44 today) | USD 99,210; annual service fee ns ("significant savings" over rival) | Selection factors: stainless steel, weatherproof, simple loading, vendor support, compatibility with current self-checks | MK Solutions (recommended) |
| P3 | North Olympic Library System, US | Sept 2026 (I, year from 2026 budget), board award announcement | All branches; count ns; first install early 2027 | ns; 2026 capital budget, grant and Friends funding | Outdoor units; patron picks locker as hold pickup location; network and power work needed | FE Technologies |

##### University and staff IT

| P | Buyer, country | Date, type | Quantity | Value, term | Requirements listed | Winner |
|---|---|---|---|---|---|---|
| P4 | UC San Diego, US | Mar 2024, RFP 2412JO | One parcel location (Revelle); doors ns | **Budget USD 80,000.** 2 years + 3x1 | 2-year parts and labour warranty and 2-year maintenance; 5-year-scale references; audited accounts for 3 years; data security appendix (not opened); remote troubleshooting; state hardware/software interoperability both ways; training; prevailing wage; price rises capped at lower of CPI-U or 3%. Score: cost 25, design 20, installation 15, maintenance 15, company/sustainability 15, qualifications 10 | ns |
| P5 | UNC Wilmington, US | Oct 2025, RFP 72-PALG26015 | Min 240 + 240 rear-loading metal compartments at two halls | Price ns. 1 year + 2x1 | 120V with surge protection; wired Cat6 or secure Wi-Fi; SSO; AD/LDAP; FERPA; iOS/Android app; Apple/Google Wallet campus ID; NFC or BLE reader; admin web dashboard with role-based access, audit logs, CSV/PDF export; email/SMS alerts; carrier APIs (USPS, UPS, FedEx, Amazon); new software must also run the existing Telezygology lockers over open APIs; ADA; training | ns |
| P6 | Bournemouth University, UK | Oct 2025, contract details | ns | GBP 48,832.80 incl VAT; 5 years | Supply, install, 5-year maintenance subscription | Ricoh UK |
| P7 | Nottingham College, UK | Aug 2023, award | ns | GBP 100,000 | Secure, charging, self-service laptop lockers (CPC framework) | Stone Technologies |
| P8 | Bath Spa University, UK | Apr 2025, award | 6 smart charging lockers | GBP 45,000; 2025-2029 | Laptop loans, charging | Stone Technologies |
| P9 | Leeds Trinity University, UK | Mar 2024, award | ns | GBP 38,731; 1 year | Track usage and tell IT whether a loan came back correctly (NHS SBS framework) | Softcat |
| P10 | University of Bedfordshire, UK | Apr 2021, single tender | 36 bays | GBP 20,527 | Library system (Sierra) over **SIP2**; charging; barcode ID | Digital Devices |
| P11 | University of Southampton, UK | Mar 2023, award | ns | GBP 39,843.10; 1 year | Laptop charging lockers (SUPC framework) | XMA |
| P12 | New College Swindon, UK | Jan 2025, award | ns | GBP 41,741.28; 2 years | "All-in-one smart locker solution" (detail behind login) | Getech |
| P13 | Thomas More University of Applied Sciences, Belgium | Sept 2024, framework award | ns | ns | SaaS locker management; automated loan of laptops, tablets, calculators; student and staff storage; usage monitoring | Olssen B.V. |
| P14 | Nottinghamshire County Council, UK | Sept 2023, direct award | ns | GBP 80,000; 5 years | Staff collect ICT equipment from central locations | Ricoh UK |
| P15 | United Lincolnshire Hospitals NHS, UK | Mar 2024, framework call-off | ns | GBP 28,246.32; Mar-Jul 2024 (range on notice up to 100,965) | Equipment distribution and tech bars | CCS Media (LapSafe lockers) |
| P16 | City of Wolverhampton Council, UK | Apr 2022, early engagement | ns | ns | IT kit issue and return; print collection; key management | none |

##### Health and pharmacy

| P | Buyer, country | Date, type | Quantity | Value, term | Requirements listed | Winner |
|---|---|---|---|---|---|---|
| P17 | Nottingham University Hospital, UK | Jan 2023, DPS award | ns | GBP 114,284.40; 2 years | Staff phone storage and charging | iLockerz |
| P18 | Berkshire Healthcare NHS FT, UK | Aug 2026, contract notice | ns | Est. GBP 130,000 ex VAT; 60 months + 2x12 | Patients collect pre-labelled medicines out of hours; safety, confidentiality, information governance, regulatory compliance. Award on price | ns |
| P19 | KwaZulu-Natal Dept of Health, South Africa | Feb 2026 (closed 9 Mar 2026), tender ZNB 5147/2025-H | ns | ns; 3-year subscription | Supply, deliver, install, test; support; prepacked chronic medicines at various institutions; compulsory briefing | ns |
| P20 | HSRC, South Africa | Dec 2022, RFP (HSRC 1990) | 1 mobile trailer unit | ns | "Smartlocker mobile trailer, medication dispensary unit"; documents archived | ns |
| P21 | VITAZ hospital group, Belgium | Apr 2026, contract notice | About 620 (Lokeren, ~12 consoles) + 470 (Beveren, ~5 consoles) lockers | ns | Metal and HPL; central software; staff badge, patient/visitor QR or barcode; remote management; bidder turnover at least EUR 500k/year in smart lockers; 3 references, at least 1 hospital; Dutch-speaking first-line service and helpdesk | ns |
| P22 | UMC Groningen, Netherlands | Nov 2023, market consultation | ns | EUR 700,000 shown | Staff changing, office and care lockers plus locker management system and maintenance | none |

##### Parcel, residential and campus mail

| P | Buyer, country | Date, type | Quantity | Value, term | Requirements listed | Winner |
|---|---|---|---|---|---|---|
| P23 | University of Nottingham, UK | Jul 2022, call-off | ns | GBP 46,800; 2022-2025 | Mail and parcel lockers, student hub and estates store | Quadient |
| P24 | University of Nottingham, UK | Dec 2021, call-off | ns | GBP 20,305; 3 years | Student parcel lockers | Quadient |
| P25 | University of Strathclyde, UK | Aug 2026, pre-tender notice (read via aggregator) | External units holding at least 95 parcels | GBP 40,000; 2027-30 | Annual maintenance, software updates at visits, helpdesk, **24-hour call-out**, courier liaison, reports on availability, use, stale parcels and assets | none yet |
| P26 | London Borough of Hackney, UK | Oct 2026, concession tender 103495-2026 (earlier engagement Jul 2025, decision Dec 2025) | Estates borough-wide; count ns | Est. GBP 80m ex VAT concession value; 8 years + 1 + 1. The Dec 2025 decision paper said GBP 3-5m over 10 years and GBP 300-500k/year income to the council (large conflict, both published) | Supplier surveys, supplies, installs, gets consents, provides power and connectivity, operates, supports, maintains, reports, removes and reinstates. Quality 50, price 40, social value 10 | open |

##### Police and evidence

| P | Buyer, country | Date, type | Quantity | Value, term | Requirements listed | Winner |
|---|---|---|---|---|---|---|
| P27 | City of Wheaton IL, US | Sept 2024, resolution (Sourcewell co-op) | ns | USD 37,626.01 not to exceed (budget 30,000) | Chain of custody; replace failing mechanical lockers. No software listed | Bradford Systems |
| P28 | City of East Peoria IL, US | 2025-26, resolution 2526-088 (Sourcewell) | Personnel, duty and 3 pass-through evidence lockers plus shelving | USD 268,388.10 combined | Delivery and professional installation. No software listed | Bradford Systems |
| P29 | City of St. Clair Shores MI, US | Sept 2025, bid award (minutes) | Personal, evidence and booking lockers; count ns | USD 230,523.92 incl tax | Lifetime frame warranty, 5 years on moving parts. Some evidence lockers have electronic locks; the lower bid omitted them | Casper Corporation |
| P30 | Toronto Police Service, Canada | Oct 2022, RFI 2022-05 | ns | ns | Software plus physical lockers to store and track assets and property including evidence | none (RFI) |
| P31 | Police and Crime Commissioner for Leicestershire, UK | Jun 2026, pre-tender (read via aggregator) | ns | GBP 190,000 | Return of property to the public through off-site commercial lockers, secure on-site lockers, force-managed smart locker pilot | none yet |

##### Government and municipal

| P | Buyer, country | Date, type | Quantity | Value, term | Requirements listed | Winner |
|---|---|---|---|---|---|---|
| P32 | Crown Commercial Service for RAF 2 Group, UK | Dec 2024, framework call-off | All 2 Group bases; count ns | GBP 839,383.54; 5 years | Purchase, installation, maintenance for clothing delivery and collection | Quadient |
| P33 | Castellón de la Plana, Spain | Apr 2024, award | ns | EUR 294,657.60 (est. 469,200), bundle | Multi-temperature lockers, management software, multi-merchant marketplace linked to lockers, support and maintenance | Urban Manzana |
| P34 | Santa Cruz de Tenerife, Spain | Jul 2024, award | ns | EUR 183,483.66 (est. 317,573.83), bundle | E-commerce platform, smart lockers and website for a municipal market | Atlantis Tecnología y Sistemas |
| P35 | Diputación de Valladolid, Spain | Oct 2024, award | 1 locker bank in each of 6 municipalities | EUR 512,660, bundle | Lockers plus OTT and marketplace platforms, training, promotion | Telefónica Soluciones |
| P36 | French social ministries | Dec 2026, contract notice | ns; two sites | Est. EUR 108,000 (max 220,000); 24 months | Concierge service through connected lockers for staff | open |
| P37 | Canadian federal or provincial body, name ns | 2024-25 (from file name), RFI | ns | ns | Asks about: smart lockers with parcel tracking; data location, Canadian server, server security; cloud or local; camera and alarm; power failure; rent vs buy; warranty; subscriptions; staff with secret clearance | none (RFI) |

##### Postal and logistics

| P | Buyer, country | Date, type | Quantity | Value, term | Requirements listed | Winner |
|---|---|---|---|---|---|---|
| P38 | bpost, Belgium | Oct 2025, award (notice Dec 2024) | ns | EUR 50m per lot estimated; 3 years | Outdoor, weatherproof, modular, touchscreen and barcode reader; lot 1 mains, lot 2 battery with optional solar | Direct4me; Modern-Expo |
| P39 | Posten Bring, Norway/Sweden/Denmark | Nov 2025, contract notice | ns | ns | Parcel lockers, hardware, software, services | ns |
| P40 | Canada Post | Jul 2024, RFP Doc1119913926 | ns | ns; lump sum | Charge and track Zebra RS5100 and Honeywell 8675i staff scanners; device management | ns |
| P41 | Bw Bekleidungsmanagement (army clothing), Germany | Mar 2025, framework notice | Parcel stations: min 22, plus est. 333, max 461 | ns; 48 months | Manufacture, wrap, deliver, install, commission, maintain; turnover at least EUR 3m; reference of 50 units within 12 months; **ISO 9001 and ISO 27001** | ns |

#### Published prices, costs and savings (not tenders)

Vendor and vendor-adjacent figures are claims, not audits.

| Source | Kind | Cost or saving stated | P |
|---|---|---|---|
| KioskForce (Oct 2026) | Vendor price guide | 12-door bank with courier touchscreen USD 1,950 ex-works China; 50-100 cell system about USD 8,000-20,000; software about USD 100 per location per month; freight and install extra | P42 |
| GoVELocks | Vendor guide | USD 300-1,200 per door (150-400 basic; above 1,000 specialised); software USD 2-10 per door per month | P43 |
| HonestWaves | Vendor guide | Charging locker systems USD 2,500-14,000 per system | P44 |
| ForwardPass | Vendor guide | USD 3,000-12,000 per unit for mid-range | P45 |
| Parcel Pending, university guide | Vendor | No list price. Cites Valencia College at about USD 500,000 first-year shipping savings; method not shown | P46 |
| Parcel Pending, Malmö University | Vendor case study | Lockers integrated with TOPdesk by API for IT issue and return; no money figure | P47 |
| Parcel Pending, unnamed large university | Vendor case study | 6 outdoor systems for about 10,000 parcels a month; data sharing with tracking software was mandatory in the bid | P48 |
| Southwest Solutions | Vendor page | 250 lockers: 2,900 sq ft of mailroom wall reduced to 150 sq ft; 96% of parcels collected within 24 h | P49 |
| Brainerd Public Library, US (May 2023, press report of council memo) | Buyer figures | 39-bin unit USD 19,628.11; shipping 4,400; site survey 563.72; training 918; licence 288.30/year | P50 |
| Right e-Pharmacy, Collect&Go costing (Dec 2020) | Supplier programme document | 3 units x 40 doors: console R66,400, aircon R60,000, standard R55,000, delivery R15,000; support R3,800/month; site agent R6,500/month; site rental R3,500/month; first year R362,000. Patients waited 9 min at lockers vs 112 at clinics | P51 |
| The Citizen (Pelebox) | Press quote, date unreliable | About R230,000 to install, R3,400/month maintenance | P52 |
| Singapore General Hospital staff-prescription lockers | Peer-reviewed quality project | 15 min vs 26 min per prescription; 1,908.6 h/year, 0.88 pharmacist FTE | P53 |

#### Price per door or bank (arithmetic)

| Case | Calculation | Result | Basis |
|---|---|---|---|
| P1 outdoor hardware | (13,648.94 + 14,596.66) / 61 | **USD 463/door** (I) | Excludes install, shipping |
| P1 indoor hardware | (13,250.30 + 23,509.95 + 9,198 + 1,189 + 459) / 38 = 47,606.25 / 38 | **USD 1,253/door** (I) | Excludes install, shipping |
| P1 outdoor service after year 1 | (2,514.24 + 2,496) / 61 | **USD 82/door/year** (I) | |
| P1 indoor service | (1,919.04 + 2,877.12 + 959.04) / 38 | **USD 151/door/year** (I) | |
| P2 | 99,210 / 3 = 33,070 per locker; / 168 | **USD 591/compartment** (I) | Assumes 56 each |
| P10 | 20,527 / 36 | **GBP 570/bay** (I) | |
| P8 | 45,000 / 6 | **GBP 7,500/locker bank** (I) | Doors ns |
| P6 | 48,832.80 / 5 | GBP 9,767/year all-in (I) | Incl VAT, size ns |
| P25 | 40,000 / 95 | at most about GBP 421/parcel slot (I) | Weak: a PIN budget, and parcels may not equal doors |
| P50 hardware | 19,628.11 / 39 | **USD 503/door** (I) | |
| P50 with shipping, survey, training | 25,509.83 / 39 | USD 654/door (I) | Licence 7.39/door/year |
| P51 hardware and delivery | 196,400 / 120 | **R1,637/door** (I) | 2020 prices |
| P51 first year all-in | 362,000 / 120 | R3,017/door (I) | Includes agent and rent |
| P43, P42 (claims) | as published | USD 300-1,200/door; 1,950/12 = USD 163/door ex-works (I) | |

#### What buyers actually specify, by segment

"Recurring" means seen in two or more records, except where marked "single". Samples are small.

| Segment | Recurring mandatory requirements | Price | Terms |
|---|---|---|---|
| Library (P1-P3, P50; P10 for SIP2) | Integration with the library system (SIP2 at P10); outdoor weatherproof units; patron self-pickup by library card; service plan; training; easy staff loading | Hardware USD 463-1,253/door (I); P2 591 (I); P50 503 (I); USD 20k-45k per site (I, from P2 and P50) | 1-year warranty then annual service; 4 years prepaid offered at 4% off (P1, single) |
| University and IT (P4-P16) | Software to track issue and return; charging; campus ID, SSO or directory; integration with existing systems; maintenance; training | GBP 20k-100k per award; GBP 570/bay (I, P10); P4 budget USD 80k | 1-5 years; P4 2+3; P5 1+2; framework call-offs are common |
| Health and pharmacy (P17-P22, P51-P53) | Central software with remote management; patient code (QR, barcode or OTP) and staff badge; confidentiality and regulatory compliance; support and maintenance; hospital references | GBP 114k-130k per NHS record; R1,637/door hardware (I, 2020) | 2 to 5+2 years; 3-year subscription (P19) |
| Parcel, residential, campus mail (P23-P26, P4, P5, P48) | Notifications; carrier or courier access; usage and stale-parcel reports; helpdesk; maintenance; integration with tracking software | GBP 20k-47k per university award; concession alternative where the operator pays (P26) | 3-4 years supply; 8+1+1 concession |
| Police and evidence (P27-P31) | Chain of custody; pass-through doors; installation; warranty. Software only in P30 and P31 | USD 38k-268k, mixed with non-evidence furniture; no usable per-door figure | Mostly one-off co-op purchase (Sourcewell) or local bid |
| Government and municipal (P32-P37) | Install and maintain; management software; often bundled with a wider platform or service; data location (P37) | EUR 108k-513k bundles; GBP 839k/5 years (RAF) | 2-5 years |
| Postal and logistics (P38-P41) | Outdoor weatherproof modular units; mains or battery/solar; touchscreen and barcode; hardware plus software plus service; ISO 9001/27001 and volume references (P41, single) | Framework ceilings only (EUR 50m/lot, P38); unit prices ns | 3-4 year frameworks |

**Across segments**
- Maintenance or support term appears far more often than a numeric SLA. I read only one explicit response time in an in-range buyer document: 24-hour call-out (P25). No record stated an uptime percentage.
- Data rules named: FERPA (P5), UC data security appendix (P4), information governance (P18), ISO 27001 (P41), data residency questions (P37).
- For an African bid (I): expect South African tenders to add a compulsory briefing and multi-year subscription (P19). The 2020 costing shows site agent and site rent as large running costs (R120,000 of the R362,000).

#### Blocked or unreadable (skipped, not worked around)

| Site | What happened |
|---|---|
| kznhealth.gov.za (P19 bid PDF) | TLS certificate chain error in both fetch tools; verification not disabled |
| tenders.go.ke (Kenya PPIP) | HTTP 429 "Too Many Attempts" on the first queries; stopped. No Kenyan record obtained |
| etenders.gov.za (South Africa) | Keyword parameter did not filter the listing; bulk paging not attempted |
| esppra.co.sz (Eswatini EPTC smart parcel locker RFT) | HTTP 404. Search snippets suggest 2 units of 100 boxes; **not verified, not counted** |
| ted.europa.eu notice PDF pages | HTTP 405; used the official API |
| govtribe.com (US VA and Air Force locker solicitations), govmarket.com.au (North Metropolitan TAFE smart locker award) | HTTP 403 |
| canadabuys.canada.ca (IT asset smart locker award), bidstats.uk, citizenportal.ai, santaclara.legistar.com, gcpld.org (Garfield County bid), greenfieldreporter.com, businessmediamags.co.za | HTTP 403 |
| Contracts Finder attachment for P32 | HTTP 403 |
| montgomerytn.gov; asteres.com PDF | HTTP 522; HTTP/2 protocol error |
| CalUSource (P4 statement of work), Atamis (P18), MultiQuote (P12), InTend, MERX documents, Ariba (P40) | Need login or registration |
| AusTender, UNGM, World Bank | Searches surfaced no locker record; portals not searched directly. **No Australian, UN or World Bank record** |

### 4C. Pharmacy: what the rules require

#### Headlines

- A **locker holding an already dispensed, sealed parcel** and a **machine that dispenses** are regulated differently in South Africa, Kenya (draft) and Texas. The product should be the first. (I)
- **Kenya** now has a draft rule that names "medicine collection points". It is not in force. The Act separately bans selling poisons from automatic machines.
- **South Africa** has detailed rules for dispensing units (RADU). I found **no specific rule for a passive parcel locker** and no published authorisation for Pelebox or Collect&Go.
- **UK** law allows collection from non-pharmacy premises as part of a pharmacy's arrangement. GPhC guidance names lockers.
- **Texas** has the clearest software-level rule (22 TAC §291.121(d)): audit fields, photo of the collector, 2-year retention.

#### Kenya

| Rule | Instrument, section, date | Quote | Software must enforce | Tag |
|---|---|---|---|---|
| Collection point defined | PPB Guidelines for Digital Pharmacy Services, 2026 ed. (Rev 02), **DRAFT** "Nov 2026", Definitions [H1] | "An approved, secure location from which a patient collects a patient-specific package" | Point register with approval reference; only patient-specific parcels, dispensed, labelled and sealed at licensed premises | V (draft) |
| Scope covers collection points | Same, §1.3.1(e) | "Medicine collection points, and similar decentralised service points" | The guideline applies to the locker operator or its pharmacy client | V (draft) |
| Self-service release is not dispensing | Same, Definitions, "Automated distribution" | "does not constitute dispensing of a prescription medicine" | No prescription dispensing by machine; release only products PPB expressly approves | V (draft) |
| Licensing and channels | Same, §2.1.1-2.1.4, 2.1.9, 2.2.1 | "shall operate from licensed physical pharmacy premises" | Block tenants without a current PPB licence; register SMS/WhatsApp/app channels; show Health Safety Code | V (draft) |
| Excluded medicines | Same, §4.1.3 | "Schedule IV or other controlled medicines" | Block controlled drugs, administer-only, therapeutic-monitoring and facility-only products | V (draft) |
| Identity check | Same, §5.4.2 | "Identity verification shall be conducted prior to handover of medicines." | Verify patient or authorised recipient before the door opens | V (draft) |
| Counselling | Same, §4.3.2-4.3.3 | "Clients shall receive adequate counselling and information" | Record counselling delivered (video, audio or message) and confirmation | V (draft) |
| Professional unavailable | Same, §4.4.4 | "Regulated functions shall not proceed when the required professional is unavailable." | Fail closed where a regulated step needs a pharmacist or pharmtech | V (draft) |
| Delivery audit, returns | Same, §5.5.1-5.6.2 | "Delivery records shall include date, time, route including any stops" | Chain-of-custody log; recall hold; quarantine of undelivered parcels | V (draft) |
| Temperature | Same, §5.7.2-5.7.5 | "shall not remain in transit for more than six (6) hours" | Cold-chain flag; transit timer; excursion record. No locker temperature limit stated | V (draft) |
| Outer label | Same, §5.2.4(b) | "shall not display the name of the medicine, medical condition" | Screens, SMS and labels show no drug or condition | V (draft) |
| Security and access | Same, §3.1.12-3.1.13, 3.1.16 | "encrypted at rest and in transit" | Encryption, role tiers, incident and breach logging | V (draft) |
| Records | Same, §4.7.3-4.7.4 | "protected from modification or deletion" | Append-only audit. **No retention period stated** | V (draft) |
| In-force internet pharmacy rule | PPB Guidelines for Internet Pharmacy Services, Rev 02, April 2023, §7.1 [H2] | "provides a verifiable audit trail for the medicine" | Audit from request to collection or return; cold chain; returned medicine not resold (§7.1.6). No locker rule | V |
| In-force GPP | PPB Good Pharmacy Practice Standards 2026, Standard 4 (4.1.2) [H3] | "including two-factor authentication (2FA) and role-based access control" | 2FA, RBAC, encryption. Names "automated medication dispensing systems"; I found no collection-point or locker rule | V |
| Automatic machines | Pharmacy and Poisons Act Cap 244, s.35, as at 2023-12-11 [H4] | "exposing for sale any poison in or by means of an automatic machine" | No sale of poisons at the locker. Whether release of a prepaid, pre-dispensed parcel is caught is untested (I) | V text |
| Health data | Data Protection Act 2019, ss.44, 46 [H5] | "by or under the responsibility of a health care provider" | Process health data under a provider (or other duty of confidentiality, s.46) | V |
| DPIA, retention, registration | Same, ss.18, 31, 39 | "only as long as may be reasonably necessary" | DPIA before launch; retention schedule and deletion; check ODPC registration | V |

**Not found:** collection time limit, locker temperature range, how a collection point gets "approved".
**Ask PPB:** (1) Is the draft final, and what is the approval procedure and fee for a collection point? (2) Does s.35 apply to a parcel locker? (3) May a pharmacist-absent, 24/7 collection happen? (4) Retention period.

#### South Africa

| Rule | Instrument, section, date | Quote | Software must enforce | Tag |
|---|---|---|---|---|
| Dispensing units (in pharmacy) | SAPC GPP rule 1.9, added by BN 50 of 2015; read in 2017 manual [H6][H7] | "not accessed and/or received directly by the patient" | An ADU is not patient-facing. Do not build the locker as an ADU | V |
| RADU: who may operate | GPP rule 1.11, BN 193 of 2016, in 2017 manual [H7]. Title limits it to **institutional public pharmacy** | "apply to Council for approval of an installation of a RADU" | Store approval, location and operating pharmacy; chronic medicines only | V (2017 text; later change not ruled out) |
| RADU: pharmacist | Rule 1.11.5(a)-(c), (f) | "only by a pharmacist through the audio-visual interface" | Live AV pharmacist for phases 1 and 3; one script at a time; signature; no operation without AV link (1.11.8(e)) | V |
| RADU: records | Rule 1.11.7(b) | "continuous temperature monitoring records" | Log access, stock loader, AV recordings, temperature, transactions, maintenance. No period stated | V |
| RADU: refusal, display | Rules 1.11.5(e),(h),(i), 1.11.9 | "Contact details of the pharmacist-on-duty must be displayed visibly" | Lock refused medicine; show pharmacist contact, hours, certificates | V |
| Collection by others | GPP rule 2.7.5.3, substituted 2017 [H7] | "the patient has provided written consent" | Record written consent before an agent or caregiver can collect | V |
| Counselling and transport | GPP rule 2.7.5.2, 2.7.5.4 | "enable access to counselling of the patient by a pharmacist" | Counselling route on every collection; cold chain evidence; proof of delivery; failure returns to storage or pharmacy | V |
| CCMDD proxy and ID | NDoH CCMDD SOP 2, April 2021 [H8] | "Proxies must be older than 12 years old." | Up to two nominated proxies; patient ID plus proxy ID at collection | V (programme SOP, not law) |
| CCMDD uncollected | National DMOC SOPs 2023, EX-PUP (5.3) [H9] | "will only remain at the EX-PUP for 28 calendar days" | Reminder and report to CCMDD after 7 days; return after 28 days; identity check | V (programme SOP; HIV/chronic adherence model) |
| Older 7-day figure | Right ePharmacy slides 2020 [H10] | "Defaulters (more than 7 days late for collection)" | Make the window configurable per programme | R |
| How the lockers run today | Right ePharmacy slides 2020 [H10] | "Collect & Go SmartLockers act as external PuPs" | SMS plus OTP; reverse logistics. Operator is contracted as a CCMDD pick-up point | R |

**No specific rule found** for a passive locker holding pre-dispensed parcels, and no published SAPC or SAHPRA authorisation for Pelebox or Collect&Go. Secondary pages only say they meet pharmacy rules.
**Not checked:** Medicines Act General Regulations (retention, schedules), Pharmacy Act practice regulations, POPIA ss.26-33. The 2015 BN 49 draft (community RADU, 5 km limit, no Schedule 5/6) was a comment draft: do not rely on it. SAFLII refused (403); skipped.
**Ask SAPC and NDoH:** What instrument or approval lets a locker act as a pick-up point? Does it need a pharmacy, a PuP contract or both? Schedule limits and temperature? Is rule 1.11 still current?

#### United Kingdom (GB and Northern Ireland)

| Rule | Instrument, section, date | Quote | Software must enforce | Tag |
|---|---|---|---|---|
| Collection away from pharmacy | Human Medicines Regulations 2012, reg 248(1)-(2), as amended 2026-01-07 [H11] | "do not apply to the supply of a medicinal product on premises" | Prescription items only; prepared at a registered pharmacy; record the pharmacy and the arrangement. reg 248(2)(a) describes premises "capable of being closed ... to exclude the public": **an outdoor public locker needs legal advice** | V text; I on locker |
| Hand-out without pharmacist, UK wide wording | reg 220B, inserted 2026-01-07 by SI 2025/1249 [H12] | "ready for sale or supply to or for the person" | Record pharmacist check before loading and the authorisation for release by staff in absence | V |
| Technician supervision, **GB only** | reg 220A, in force 2026-12-10 [H13] | "This regulation does not apply in relation to Northern Ireland." | Jurisdiction switch: technician authority valid in GB, not NI | V |
| Hub and spoke | SI 2025/758, in force 2025-10-01, UK incl. NI [H14] | "come into force on 1st October 2025" | If a hub fills and a locker is the collection point: record hub, spoke, labelling. No locker rule in what I searched | V |
| Lockers named | GPhC guidance, pharmacy services at a distance, Feb 2025 [H15] | "an automated prescription collection machine or a locker" | Guidance applies to the registered pharmacy using the locker | V |
| Secure access | Same, delivery section (4.3) | "a secure code or password which is only made available to the right person" | Per-parcel secret to the verified recipient; track and monitor | V |
| Equipment and continuity | Same, Principle 5 | "Keep maintenance logs for as long as appropriate." | Maintenance log, outage plan, patient notice of delay, vulnerability awareness | V |
| NHS terms (England) | SI 2013/349 Sch 4 [H16] | n/a | **No collection-point or locker rule found** by keyword search (not a full read) | V, limited |

**No specific rule found:** collection time limit, locker temperature figure, excluded drugs for lockers (controlled drugs law not checked), retention period, registration of the locker point.
**Ask GPhC / PSNI / NHS England:** Does reg 248 cover an outdoor or 24/7 locker? Controlled drugs in lockers? Any NHS notification of collection points? NI, Scotland and Wales NHS terms were not checked. UK GDPR Art 9 not reviewed.

#### United States: Texas

| Rule (22 TAC §291.121(d), rule book dated 2026-12-01 [H17]) | Quote | Software must enforce | Tag |
|---|---|---|---|
| (3)(B) counselling | "prior to the release of any new prescription" | Block new prescriptions until a Texas pharmacist counsels by live audio or video | V |
| (3)(C) pharmacist access | "accessible at all times" | 24/7 contact route | V |
| (3)(D)-(E) choice and notice | "given the option whether to use the system" | Opt-in; on-screen pharmacy name, address, 24/7 statement | V |
| (3)(F), (4)(C)(iii) temperature | "shall be stored at proper temperatures" | Temperature monitoring to USP/NF and §291.15 | V |
| (3)(G), (4)(A) site and pharmacy approval | "at a board-approved remote delivery site" | Refuse operation at an unapproved site; 2-year renewal date | V |
| (4)(C)(i)-(iv) access and security | "designated in writing by the pharmacist-in-charge" | Named, trained staff only; lock; security camera | V |
| (4)(E) accuracy tests | "at a minimum of every six months" | Test schedule and results; also after any upgrade | V |
| (4)(F)(iii) downtime | "maintain a written plan for recovery" | Outage and degraded-mode procedure | V |
| (5)(A) retention | "for at least two years" | Per-site audit of delivery and retrieval; produce within 72 hours | V |
| (5)(B)(ii)-(iii) fields | "documentation that the consultation was performed" | System, user, date, Rx number, drug, strength, form, count, patient, prescriber, pharmacist; stocker and checker | V |
| (5)(D) image | "records a digital image of the individual accessing the system" | Camera capture at pickup, kept 2 years | V |
| §291.33(c)(8) returns | "not been picked up by or delivered to the patient" | Return-to-stock flow with pharmacist evaluation. No day limit seen | V |

This section covers a pharmacy's remote "automated dispensing and delivery system". §291.33 also lets such a system hand out previously verified prescriptions while the pharmacist is off-site. HIPAA, federal controlled-substance rules and other states were **not** checked.

#### Consolidated "software must enforce" checklist

Build as per-jurisdiction policy, fail closed. J = where it comes from: KE (draft), ZA, UK, TX.

1. **Tenant gate:** licensed pharmacy, superintendent or pharmacist-in-charge, licence expiry (KE, ZA, UK, TX).
2. **Point register:** approval or registration reference per site; block unapproved sites (KE, ZA RADU, TX).
3. **Mode:** collection of pre-dispensed, sealed, patient-specific parcels only. Dispensing mode is a separate, out-of-scope product (KE, ZA).
4. **Release preconditions:** pharmacist check recorded; authorisation recorded (UK); counselling done where required (TX new Rx) or offered (KE, ZA).
5. **Excluded items:** configurable block list; controlled drugs blocked by default (KE; default elsewhere is I).
6. **Identity:** verify before opening (KE, UK); proxy with recorded written consent and ID (ZA).
7. **Consent and choice:** opt-in to locker use, withdrawable (TX; hub-and-spoke and data law elsewhere I).
8. **Time limit:** per-programme reminder and return windows (ZA CCMDD 7 and 28 days; none found in law elsewhere).
9. **Temperature:** monitoring, excursion hold, cold-chain flag; no refrigerated items in an ambient locker (KE transit, ZA, TX; the ambient block is I).
10. **Returns and recall:** remote hold, quarantine, pharmacist evaluation before restock (KE, TX).
11. **Staff access:** named, role-based, 2FA, trained; technician rules differ GB and NI (KE, ZA, UK, TX).
12. **Audit:** append-only custody and access log with the Texas field set; retention configurable, minimum 2 years in TX.
13. **Privacy:** no drug or condition on screen, SMS or outer label; encryption; DPIA (KE).
14. **Contact and outage:** pharmacist contact displayed; degraded-mode plan (ZA, UK, TX).

#### Verdict: pharmacy as opportunity rank 2

This verdict judges pharmacy on regulation only (I); demand is in section 4D and price records in section 4B.

**Keep it second only in a narrow form, and conditionally:** software for licensed pharmacies, or a contracted CCMDD pick-up point, managing collection of already dispensed parcels. Do not offer dispensing.

- For: the locker pattern already operates at scale in South Africa (R); UK guidance names lockers; Texas gives a clear spec.
- Against: Kenya's collection-point rule is a draft with no approval process; South Africa has no published basis for passive lockers and has incumbents (Pelebox, Collect&Go); the compliance load (audit, temperature, identity, pharmacist workflow) is well above ordinary parcel lockers.
- **Demote below any ordinary parcel use if near-term Kenya revenue is required.** Promote if PPB finalises the draft and confirms in writing how a collection point is approved and that s.35 does not apply.
- Demand, pricing and willingness to pay were not researched.

### 4D. Demand-side evidence

In these tables **U** means search summary only (page refused, failed or not opened).

#### Small couriers and postal operators

| Finding | Type | Who | Date | Src | Tag |
|---|---|---|---|---|---|
| Closing 125 of 625 post offices; moving investment to courier and e-commerce | Trade news | Posta Kenya | 2026-05-15 | D1 | V |
| Shoppers report delays, no tracking, misrouting; some switch to private couriers | News, complaints | Kenya | 2025-06-24 | D2 | V |
| Negative: reviews cite full or offline lockers, failed PINs, wrong-locker deposits | Consumer reviews | PUDO users, South Africa | 2026-11 | D3 | U |
| Negative: locker-choice and support failures in the shop integration | App reviews | Online merchants, South Africa | 2023-2025 | D4 | U |
| Negative: one operator estimated only 2-4% of parcels go directly to lockers | Interview study | European operators | 2025 | D5 | U |

**Need (I):** tracking and notification, reliable full/offline handling, a supported integration.
**Demand:** weak. Nothing found from a small courier saying it wants lockers.

#### Pharmacy and chronic medication

| Finding | Type | Who | Date | Src | Tag |
|---|---|---|---|---|---|
| "Very likely" to use: diabetes 74.4%, HIV 45.9%, cancer 16.0% (n=728 patients/caregivers) | Peer-reviewed survey | Nigeria, 5 states | 2024-03-07 | D6 | V |
| Negative: 48.9% of patients unwilling to pay; most payers capped at 200 naira | Same | Same | 2024-03-07 | D6 | V |
| Abstract and results swap the headline acceptance figures (43%/51%); do not quote them | Reading of paper | Same | 2024-03-07 | D6 | V |
| Lockers at about 200 sites; none in Eastern Cape, which cites lack of money | Journalism | South Africa | 2024-09-25 | D7 | V |
| About a fifth of 25,000 parcels in one district uncollected (not locker-specific) | Journalism | Chris Hani district | 2024-03 data | D7 | V |
| Pick-up programme liked for convenience; stigma, visibility, missed-date friction remain (not locker-specific) | Peer-reviewed qualitative | Durban patients | 2024-11 | D8 | V |
| Hospital installs 114 lockers so eligible patients skip the queue; smartphone needed | Trust announcement | Guy's, London | 2026-09-15 | D9 | V |
| Negative: excludes fridge items, controlled drugs, counselling cases, no smartphone | Patient pages | Kingston, Swindon NHS | 2026-03-19; 2026-06-04 | D10, D11 | V |
| Study of patients' Pelebox experience exists; findings not read (403) | Peer-reviewed | North West, South Africa | 2026 | D12 | U |

**Need (I):** collection without queues, 24-hour access, phone notification, non-smartphone route, expiry and return handling, free to the patient.
**Demand:** evidenced (strongest segment). Independent outcome data on lockers themselves was not read.

#### Residential estates (incl. Kenya and Africa)

| Finding | Type | Who | Date | Src | Tag |
|---|---|---|---|---|---|
| Full lockers push parcels to the leasing office; staff handle them by hand | Trade press | US operators | 2026-12-14 | D13 | V |
| Operators return uncollected parcels after about 5-7 days | Same | Same | 2026-12-14 | D13 | V |
| Nairobi: security or reception often takes parcels; riders meet at gate; no lockers mentioned | Serviced-apartment blog (commercial) | Nairobi | 2026-03-15 | D14 | V |
| Negative: posters report lapsed maintenance, Wi-Fi drop-outs, parcels left for days | Forum thread | Property managers, US | about 2024 | D15 | U |

**Need (I):** enough capacity, pickup time limits, overflow plan, maintenance cover, works through poor connectivity.
**Demand:** evidenced in the US; **not found** for Kenya or African estates. The guard or reception desk is the current substitute (D14).

#### Universities and campus

| Finding | Type | Who | Date | Src | Tag |
|---|---|---|---|---|---|
| About 920 lockers (about $500k) outgrown; 20-25% of parcels not collected in 48h | Student newspaper | UAlbany | 2025-11-17 | D16 | V |
| Job duty includes overseeing the university locker system (advert expired) | Job advert | Johns Hopkins | undated | D17 | V |
| 1,500+ users, 5,000+ deliveries; 14% of pickups outside opening hours | Library project page | Rutgers | covers 2024-2025 | D18 | V |

**Need (I):** capacity planned for growth, pickup nudges and limits, library-system integration, named operator.
**Demand:** evidenced.

#### C2C marketplace handover

| Finding | Type | Who | Date | Src | Tag |
|---|---|---|---|---|---|
| 34% of UK adults have used a locker to send a sold item (n=2,109) | Survey | YouGov | 2026-12-14 | D19 | V |
| Non-users: 26% prefer a person, 14% distrust lockers, 11% have none nearby | Same | Same | 2026-12-14 | D19 | V |
| Negative: drop-off not reflected for up to two days; sellers had no proof | Forum thread | UK marketplace sellers | 2026-04 | D20 | V |
| Negative: faulty locker screen, wrong-address items, weak redress | Consumer story | UK seller | 2026-02-05 | D21 | V |

**Need (I):** instant drop-off receipt, real-time tracking, a clear dispute route.
**Demand:** evidenced in the UK; **not found** for African C2C handover.

#### Banks

| Finding | Type | Who | Date | Src | Tag |
|---|---|---|---|---|---|
| Two banks use branch-front OTP lockers for cards, cheque books, statements; eases crowding | News (bank-sourced claims) | BRAC Bank, City Bank, Bangladesh | 2026-10-12 | D22 | V |
| Cards not couriered to homes for security; collection normally needs a signature | Same | Same | 2026-10-12 | D22 | V |
| Most replacement cards had to be collected in person at branches | News (context only, not lockers) | Malaysian bank association | 2016-12-21 | D23 | U |

**Need (I):** after-hours collection with identity proof accepted as signature, and an audit trail.
**Demand:** weak. One rollout; no survey, complaint data or negative evidence found. Below the 3-item target.

#### Offices

| Finding | Type | Who | Date | Src | Tag |
|---|---|---|---|---|---|
| Personal parcels to work is framed as a new HR policy question | Consultancy article | US employers | 2025-11-24 | D24 | V |
| 44% of consumers regularly had shopping sent to work (old; courier's survey) | Survey cited in trade press | Ireland | 2014 (cited 2015-08-12) | D25 | V |
| Negative: some employers ban personal deliveries outright | News | UK employers | 2015-2019 | D26 | U |

**Need (I):** take personal parcels off reception, with a clear policy.
**Demand:** weak and dated. Nothing on Africa; no facilities-forum complaints found.

#### Libraries

| Finding | Type | Who | Date | Src | Tag |
|---|---|---|---|---|---|
| Negative: lockers removed (flood damage, old hardware, low use, cost, construction) | Library notice | Chapel Hill | 2025 (last pickup 12-01) | D27 | V |
| Negative: lockers largely did not reach people who otherwise could not visit | Same | Same | 2025 | D27 | V |
| 24/7 lockers well used across nine libraries (see the campus evidence) | Project page | Rutgers | 2024-2025 | D18 | V |
| Board discussed book lockers and asked for usage statistics first | Board minutes | Provo | year not shown | D28 | U |
| Lockers placed at grocery store and recreation centre to build use | News | Lawrence, Kansas | 2025-07-05 | D29 | U |

**Need (I):** high-footfall siting, holds-system integration, usage figures to justify cost.
**Demand:** evidenced but mixed.

#### Marketplace and social-commerce sellers, emerging markets

| Finding | Type | Who | Date | Src | Tag |
|---|---|---|---|---|---|
| Pay-on-delivery scam: fraudster collects payment for a real shop's couriered goods | News | Kenya | 2026-05-05 | D30 | V |
| Pickup Mtaani serves 50,000+ vendors, from KES 120 (agent points, not lockers) | Trade news | Kenya | 2026-05-15 | D1 | V |
| MSMEs still prefer cash on delivery; trust and reliable delivery are barriers | Survey of 1,500+ MSMEs | GSMA, six African markets | 2023 | D31 | U |
| 39% of digital-fraud money losers hit by third-party seller scams | Survey, news coverage | TransUnion, Kenya | 2026 H1 | D32 | U |
| Police warned of Instagram orders not delivered or not as advertised | Advisory | DCI Kenya | undated | D33 | U |
| Vendors spend much time reassuring buyers before a sale closes | News feature | Nigeria | 2022-09-26 | D34 | U |

**Need (I):** release goods only against confirmed payment, proof of handover, a way to inspect before paying, low per-parcel price.
**Demand:** delivery-trust and pickup-point need evidenced; **demand for lockers specifically not found**. D30 implies a locker release would need payment tied to the correct seller (I).

#### Evidence and chain-of-custody (police, courts, public bodies)

| Finding | Type | Who | Date | Src | Tag |
|---|---|---|---|---|---|
| Council approves up to $150,000, incl. pass-through lockers; evidence room full, overflow off-site | Local news | Trussville police, Alabama | 2026-07-15 | D35 | V |
| Cash and items missing from an exhibit store; audits of all Gauteng stores ordered | Journalism | SAPS, South Africa | 2022-05-28 | D36 | V |
| Evidence role covers intake, tracking, release, annual audits; lockers not mentioned | Job advert | San Marcos, Texas | 2026-10-27 | D37 | V |
| About $429,673 for lockers and storage, incl. refrigerated units | Local news | Norfolk council | 2026-06 | D38 | U |
| Pass-through evidence lockers and prep casework, cap $51,337 | Council agenda | Dixon, Illinois | 2026-01 | D39 | U |
| Negative (status quo): court evidence unsecured, no known inventory or audit | State audit | Utah courts | old, date not shown | D40 | U |

**Need (I):** pass-through deposit, per-person access log, refrigeration, capacity, audit reports.
**Demand:** evidenced for US police; **weak** for Africa (the problem is shown, no locker procurement found); **not found** for court or public-body locker purchases. No removals or complaints about evidence lockers found.

#### Refused or failed (not worked around)

- 403: tandfonline.com (D12), ajol.info, gsma.com, nation.africa, citizen.digital, mybroadband.co.za, thefrontonline.com, hellopeter.com, multifamilyinsiders.com, techcabal.com, allafrica.com, palmbayfl.gov.
- Bot check: one PMC article (the Nigeria acceptability study); read instead on the publisher's PLOS page. A second PMC link also showed a bot check.
- Other: norfolkdailynews.com 429; home.iape.org did not resolve; a Neenah council packet and a Wits dissertation page timed out; ljworld.com redirect loop.
- WebFetch's domain check was rate-limited for a while; one later retry worked.

### 4E. What the named operators actually run

In this section **U** means search summary only.

#### Operators

| Operator | Hardware | Supplier | Software | Built or bought | Scale / status | Evidence |
|---|---|---|---|---|---|---|
| Chui (Speedy Chui, Kenya) | QR/OTP lockers; "custom-built" | "CHUI Smart Lockers developed" the solution (R, O2); factory not found | Web portal, Partner API, WooCommerce plugin (V, O1) | Own brand; probably built (I: founder is ex-Foxpost per U, O3; DevOps job runs microservices, U, O4) | Alive. 51 at launch 2026-07-02 (R, O2); "100 Active Locations" (V, O1); ~200 (U, O3); job ad says 200 to 1,500+ (U, O4). Counts conflict | No third-party software seen; absence is not proof |
| Fez Safe Lockers (Nigeria; site also cites Kenya, U) | Touchscreen lockers | Not found | Not found | Not found | Launched Jan 2024 with Ardova (R, O5); page still prices pickup at N699 (V, O6); count not found | O5, O6 |
| SmartParcel (Nigeria) | Own-branded lockers, up to 50 compartments | Says it produces them (R, O7); component source not found | Locker app, mobile app, web portal, chatbot, AWS (R, O7) | **Built**: claims fully indigenous (R, O7, 2023-07-10) | 8 Lagos + 2 Abuja sites (U, O8), against a 2022 aim of 774 LGAs and a 2023 plan of 25,000 | Alive as a site; rollout far behind (I) |
| NIPOST (Nigeria) | "Smart parcel lockers" | SmartParcel partnership 2022 (U, O9); 2025 announcement names no supplier (R, O10) | Not found | Partner-supplied (I) | Announced May 2025, no number (R, O10) | Current deployment not verified; Guardian page blocked (403) |
| The Courier Guy / Pudo (South Africa) | Grid lockers, then battery Rovlocker R7 | KERN named in TCG's API field `locker_provider` (V, O11); Rovenma (Turkey) since 2025 (R, O12; V, O13) | TCG has its own customer API (V, O11). Original system likely licensed from Pudo/kernTerminal (I; U, O14). Rovenma sells its own AWS SaaS or on-premise software with the lockers (V, O15, O16) | **Bought hardware, probably bought platform**; TCG owns the API layer (I). Which software runs R7 units at TCG: not stated | Alive, growing. 1,200 R7 + about 1,200 grid (R, O12, 2026-07-20); "2,500+" (V-vendor title, O13, Aug 2026); 3,000+ expected by end 2026 | Pudo brand dropped June 2025, contract expired (U, O14) |
| Pargo (South Africa) | Staffed retail pickup points; no lockers found | n/a | Own platform and shop plugins (U, O17) | n/a | "4000+ Pargo Points" (V, O18) | Home page does not mention lockers. Not a locker operator on this evidence |
| Pelebox (Technovera, South Africa; medicine, not parcels) | Own IoT lockers | Technovera; assembles in Johannesburg (U, O19) | Own platform (R, O20, 2019-08-28) | **Built** | Alive; "over 120 communities" (U, O21); 2-10 staff (U, O22) | A vendor, not a buyer |
| Right ePharmacy Collect&Go (South Africa; medicine) | Own lockers, local factory 2019 (U, O23) | Right ePharmacy | BBD, on AWS (R, O24, 2019-11-04) | **Software bought as custom development** | Up to 400 units planned (U, O23); current status not verified | Shows a buyer who wanted bespoke, not a product |
| Smartbox (India) | Sells own indoor/outdoor units | Says it is an OEM (U, O25) | Own; claims it integrates with any locker hardware (U, O25) | **Built**, and already sells the proposed product | "Thousands of lockers", one private bank (R, O26, advertorial 2025-11-18). Not independently verified | A competitor, not a prospect |
| LocQar (Ghana) | Solar lockers | Not found | Portal, REST API, webhooks (V, O27) | Appears built (I) | Alive (terms updated 2026-06-10, U, O28); Jumia 5 Accra sites, 2022 (U, O29); 4 staff (U, O30) | O27-O30 |
| ParcelPoint (Kenya) | Lockers, M-Pesa, works offline | Not found | Has "Integrations" and "Buy a locker" pages (V, O31) | Not found | 3 sites listed, 12,000+ parcels claimed (V, O31) | Another local vendor |
| Unnamed Kenyan last-mile network | Linqu lockers | Linqu (China) (V, O32) | M-Pesa-integrated; maker of the software not tied to this project (V, O32) | **Hardware bought**, software probably from vendor (I) | Undated, customer unnamed | O32 |
| Egypt Post "Post Collect" | Parcel lockers | Not found | Not found | Not found | 200-locker pilot, more in 2026 (U, O33) | No supplier named |
| Posta Kenya | Smart parcel lockers not found | No tender found (U, O34) | n/a | n/a | Not found | Do not cite as a prospect with lockers |
| PickUp Mtaani (Kenya) | Agents and shelves, no lockers found (U, O35) | n/a | Own apps (U) | n/a | 150+ agents (U) | Possible future adopter only (I) |

Not found: Speedaf lockers in Kenya, Nigeria or Egypt (U, O36). Aramex: 2014 InPost joint venture, outcome in Africa not established; MyBox 100+ lockers in South Africa (U, O36).

#### Failed or withdrawn ventures
- DSV South Africa ended its Engen locker service (end May 2024), citing lower public support than expected (U, O37; page returned 404 when opened).
- ParcelLock (DPD and Hermes, Germany) closed in 2022 on weak user numbers (U, O38). Outside target markets.
- No operator found that built its own locker software, struggled and then bought a platform. No operator found that bought **standalone** hardware-agnostic software for lockers it already had. Both are search gaps, not proof of absence.

#### Decision: FAILS as rank 1. A narrower version is worth testing, not ranking first.

**Against**
1. Operators with lockers already have software: built (SmartParcel, Pelebox, Smartbox, probably Chui and LocQar) or obtained with the hardware or brand (TCG, I).
2. Hardware makers bundle it. Rovenma offers monthly-billed SaaS or on-premise software with integration to courier systems (V, O15, O16). kernTerminal does too (V, O39).
3. The largest example, TCG, already runs two hardware suppliers behind its own API (I). Scale players solve multi-vendor themselves.
4. Small networks mean small software budgets (I). Lockers have also failed on demand (DSV, U).
5. Smartbox already claims the hardware-agnostic position (U).

**For**
1. TCG and Right ePharmacy did buy outside technology (O11, O12, O24): operators are not all builders.
2. TCG changed hardware supplier in 2025 (O12, O13). Multi-vendor estates create a real integration job (I).
3. Postal operators (NIPOST, Egypt Post, Posta Kenya) show no in-house locker software in anything found. They are the least-evidenced and possibly most open segment (I).
4. Small makers and networks may have weak software; a vendor claim says legacy Nigerian boxes have none (U, O40). One claim only.

**Narrowed hypothesis (unvalidated):** operators about to buy lockers, or holding two or more vendors' lockers, with no software team, mainly postal operators buying through tender and couriers moving from agent points to lockers. The operators cited in the draft are mostly evidence of competitors or self-suppliers, not of demand.

#### Evidence that would settle it
1. Interview 8-10 operators: whose software, contract end, monthly fee per locker, switching pain, would they pay separately from hardware. Start with Chui, Fez, NIPOST, Posta Kenya, one Courier Guy integrator or ex-staff.
2. Postal and government tenders (tenders.go.ke, Nigeria and Egypt procurement, Eswatini RFT 25 of 2024-25, O41): is software a separate lot, or bundled?
3. Rovenma, KERN, Linqu, Winnsen price lists: is software free or cheap with hardware, and do they allow third-party control of their lockers (open protocol or API)? Without that, "hardware-agnostic" does not work.
4. Count of operators with mixed-vendor estates.
5. Pass mark (suggested): at least 3 operators prepared to sign a paid pilot for software alone.

#### Blocked or skipped
403: fuzu.com job ad, techcabal.com SmartParcel article, briev.ai, hirnavigator.hu, mybroadband.co.za article, guardian.ng. 404: dsv.com notice, Chui careers. Domain safety check rate-limited: brightermonday.co.ke, htxt.co.za, smartbox.in (also offerzen.com, not retried). smartparcel.ng returned only a title. rovenma.com PPTI interview timed out. The sibling Kenya note's "FoxPost hardware" for Chui was **not confirmed**: only a founder link was found.

---

## 5. Top 15 opportunities (re-ranked)

All ranks are **I**. They weigh evidenced demand, evidence that buyers pay, difficulty and incumbents, without knowing whom the owner can reach. That one fact could reorder the list.

| Rank | Segment / opportunity | Need | Evidence | Difficulty | Why incumbents leave room |
|---|---|---|---|---|---|
| 1 | Campus and staff-IT lockers software (parcels, IT, library on one identity) | SSO, audit, issue/return tracking, drive existing lockers | P4-P16; P5 requires running existing lockers over open APIs; D16-D18; [S31] | Med | Awards go to hardware-led vendors and resellers. **Mostly a UK/US market** |
| 2 | Collection software for licensed pharmacies and health programmes | Identity, pharmacist release, return windows, non-smartphone route | D6-D11; P18, P19; section 4C | Med-High | Few products carry per-jurisdiction rules. Pelebox and Collect&Go hold South Africa |
| 3 | Carrier-neutral estate lockers | Capacity, overflow, time limits, maintenance | D13 (US); Africa not found | Med | Crowded in US; African estates unproven either way |
| 4 | Library hold lockers | ILS integration, usage reporting | P1-P3, D18; counter-evidence D27 | Med | Small buyers, served through library vendors |
| 5 | Operators buying lockers or running two vendors' lockers without a software team (mainly postal tenders) | Third-party software over mixed hardware | P38, P39, P41; section 4E | Med-High | **Old rank 1, demoted:** most operators built or bundled their software |
| 6 | Police and public-body evidence custody | Pass-through, per-person log, audit | P27-P31; D35 | Med | Current buys are mostly furniture; software rarely listed |
| 7 | Point-search and event API plus plugins | Stable ids, hours, limits, availability | Section 2.3 | Low | Not a segment; an enabler. InPost, DHL, Packeta already have their own |
| 8 | Payment-released pickup for social and marketplace sellers | Release against confirmed payment | D1, D30; lockers not requested | Med | Agent networks serve them; test with agents first |
| 9 | C2C handover where no platform network exists | Drop-off receipt, disputes | D19-D21 (UK); Vinted [S50] | Med | Platform networks are captive |
| 10 | Mid-size merchant collect and returns | Returns without carrier lock-in | Happy Returns; [S45] | Med-High | Carrier networks serve their own parcels |
| 11 | Offices | Daily reservation, parcels off reception | [S28]; D24 | Med | Demand weak |
| 12 | Government and municipal bundles | Lockers inside a wider service | P32-P37 | High | Procurement-heavy, turnover thresholds (P21, P41) |
| 13 | Banks | After-hours card pickup with audit | [S60], [S61]; D22 | Med | Bank-specific projects |
| 14 | Key exchange | Time-boxed codes | [S64] | Low-Med | Smart locks and KeyNest substitute |
| 15 | NGO and rural hybrid | SMS, offline, agents | [S42]; Jumia agents | High | Funding-dependent |

Dropped from the list: laundry and luggage (evidence weakened on re-check).

---

## 6. Platform primitives that unlock the most segments

All **I**.

| Primitive | Used by | Note |
|---|---|---|
| Scoped one-time grant (code, QR, OTP) | Nearly all | Delegation is a new row |
| Configurable workflow per locker | Nearly all | Who deposits, who collects, what is checked, what is charged |
| Append-only custody and access log with export | Pharmacy, evidence, campus, bank, government | Retention configurable (Texas: 2 years minimum) |
| Identity levels | Pharmacy, campus (SSO), bank, evidence, library card | |
| Point data, availability, events API | Every integration | Section 2.3 |
| Hardware adapters | Any "agnostic" claim | Needs makers that allow third-party control; low-cost lock boards (U) |
| Two-way and pass-through flows | IT loan, returns, laundry, evidence, library | |
| Jurisdiction and programme policy, fail closed | Pharmacy | Section 4C |
| Mobile money, SMS, offline operation | Emerging markets | |
| Size and temperature classes as data | Pharmacy, grocery | |
| Telemetry from day one | Operations, later ML | |

---

## 7. Changes this implies for `docs/IMPLEMENTATION_PLAN.md`

All **I**.

1. **D7 Tenancy:** keep single-operator behaviour; add only the cheap option in 7.1. (Revision 1 asked for full multi-organisation tenancy. Withdrawn.)
2. **Item kind and custody level:** add `kind`, `handling_profile`, `custody_level` to `parcel`; do not fork the aggregate.
3. **Workflow profile per locker:** who may deposit and collect, identity level, COD, return, hold duration. The state machine stays.
4. **Compartment attributes and hardware capabilities:** temperature class; `LockerGateway` (D4) reports door sensor, temperature, camera, offline codes. Before claiming hardware independence, confirm which makers allow third-party control.
5. **Grants:** `grantor`, `grantee_type`, `scope`, `max_uses`, `identity_level`, `consent_record_ref`.
6. **Custody log:** device door events as H29 requires, export, configurable retention.
7. **Quote and hold as API operations** in P14-P17.
8. **Point-search and event API before any agent surface:** stable ids, hours with exceptions, size limits, availability with reason, `pickup_by`; publish OpenAPI and signed webhooks in Phase 3.
9. **Defer** agent principals, MCP, delegation mandates, Web Bot Auth, x402.
10. **Notifications:** SMS first-class, WhatsApp adapter later; no sensitive content in messages or on screens.
11. **Offline operation:** ADR in P01; first post-v1 item if the first customer is in a low-connectivity market.
12. **D1 jurisdiction:** keep the validator registry; make currency, locale and SMS provider settings, not constants.
13. **Pharmacy (only if chosen):** per-jurisdiction policy, pharmacist release record, block list, return windows, append-only audit. Collection only, never dispensing.
14. **Chaos register:** hold hoarding, enumeration, revoked grantee, full locker and overflow, uncollected items, temperature excursion, identity-check outage.
15. **Out of scope on purpose:** drones and robots, computer vision, dynamic pricing, temperature hardware control, ILS and POS connectors until a customer needs one.

### 7.1 Multi-organisation tenancy: the case against, the cheap option, the deciding evidence

**Strongest argument against building it now.** Nobody has asked for it, and the thesis that justified it (selling software to many operators) failed in this round. Tenancy touches every query, unique constraint, background job, outbox message, setting, price rule and notification provider. It creates a new worst-case failure, one customer seeing another's data, which a single-operator system cannot have. Row-level policies add connection and session-context complexity and a second axis of tests. Some likely buyers ask about data location and security (P37, P4) and could prefer their own instance, which one deployment per customer satisfies without any tenancy.

**Cheapest version that keeps the option open.** One `organisation` table with a single row; `organisation_id NOT NULL` with a default on the root records only (client, locker, user); business codes and the tax-id blind index made unique *per organisation*, because unique constraints and code namespaces are the expensive things to change later; all reads through the repository layer the plan already has. No row-level policies, no tenant UI, no per-tenant settings. A second early customer gets a second deployment.

**What should decide it.** Build real isolation when, and only when, a second paying organisation wants to share one hosted deployment and accepts that in writing. Evidence to collect first: of the next 10 prospects, how many want shared SaaS and how many their own instance or in-country hosting; whether any contract requires partners (site owner, courier) to administer their own data; and what running separate deployments costs per month. If isolation is triggered, add row-level policies and cross-tenant tests **before** onboarding the second organisation.

---

## 8. Open questions for the owner

- Who can you reach in the next three months: a university or hospital buyer, a licensed pharmacy chain, a courier, an estate manager? This matters more than the ranking.
- Is the first market Kenya, Romania (plan D1) or the UK/US? The best-evidenced paying segments are UK/US; the best-evidenced pharmacy demand is African.
- Software only, or also operating lockers?
- Will you run 8-10 operator interviews before building for operators (section 4E)?

---

## 9. Sources

All accessed 2026-12-24. "Not opened" sources carry no verified date and support nothing above V or R.

### 9.1 Original list (S), with round-2 status

| # | Source | URL | Date | Round-2 status |
|---|---|---|---|---|
| S1 | Stripe, Developing an open standard for agentic commerce | https://stripe.com/gb/blog/developing-an-open-standard-for-agentic-commerce | 2025-09-29 | Read: V |
| S2 | Stripe, Instant Checkout in ChatGPT and ACP | https://stripe.com/newsroom/news/stripe-openai-instant-checkout | 2025-09-29 | Read: V |
| S3 | OpenAI, Agentic Checkout Spec | https://developers.openai.com/commerce/specs/checkout.md | not opened | Dropped: 404 |
| S4 | Adyen, AI agent integration (ACP) | https://docs.adyen.com/online-payments/agentic-commerce/agent-platform/ai-agent-integration-acp.md | undated; accessed 2026-12-24 | Read: V |
| S5 | Google, UCP for food ordering | https://developers.google.com/actions-center/verticals/ordering/ucp | undated; accessed 2026-12-24 | Read: V |
| S6 | Shopify, Universal Commerce Protocol | https://www.shopify.com/au/ucp | undated; accessed 2026-12-24 | Read: V |
| S7 | O'Reilly, The agentic commerce revolution | https://www.oreilly.com/radar/the-agentic-commerce-revolution/ | 2026-02-05 | Read: V |
| S8 | Linux Foundation, A2A one year, 150+ organisations | https://linuxfoundation.org/press/a2a-protocol-surpasses-150-organizations-lands-in-major-cloud-platforms-and-sees-enterprise-production-use-in-first-year | 2026-04-09 | Read: V |
| S9 | Visa, Payments Forum: intelligent, programmable commerce | https://corporate.visa.com/en/sites/visa-perspectives/company-news/visa-payments-forum-showcases-intelligent-programmable-commerce.html | 2026-06-10 | Read: V |
| S10 | Mastercard, tools for agentic commerce | https://www.mastercard.com/global/en/news-and-trends/press/2025/september/mastercard-unveils-new-tools-and-collaborations-to-power-smarter%2C-safer-agentic-commerce.html | not opened | Dropped: 403 |
| S11 | TechCrunch, Visa and Mastercard unveil AI-powered shopping | https://techcrunch.com/2025/04/30/visa-and-mastercard-unveil-ai-powered-shopping | 2025-04-30 | Read: V |
| S12 | Cloudflare, Securing agentic commerce | https://blog.cloudflare.com/secure-agentic-commerce/ | 2025-10-24 | Read: V |
| S13 | Cloudflare, x402 Foundation with Coinbase | https://blog.cloudflare.com/x402 | 2025-09-23 | Read: V |
| S14 | InfoQ, Cloudflare and AWS x402 micropayments | https://infoq.com/news/2026/07/cloudflare-aws-x402-micropayment/ | 2026-07-06 | Read: V |
| S15 | AAIF, Authorization in MCP (2026-07-28 revision) | https://aaif.io/blog/authorization-in-mcp-2026-07-28-clarifying-trust-relationships-for-agentic-systems | 2026-09-02 | Read: V |
| S16 | The Register, MCP gets an enterprise makeover | https://theregister.com/ai-and-ml/2026/07/29/mcp-gets-an-enterprise-makeover/5280027 | not opened | Dropped: bot gate |
| S17 | Linux Foundation, formation of the Agentic AI Foundation | https://www.linuxfoundation.org/press/linux-foundation-announces-the-formation-of-the-Agentic-ai-Foundation | 2025-12-09 | Read: V |
| S18 | Shippo MCP server docs | https://docs.goshippo.com/docs/guides_general/mcpserver | undated; accessed 2026-12-24 | Read: V |
| S19 | AfterShip Post-Purchase MCP Server | https://www.aftership.com/docs/post-purchase-mcp/overview | not opened | Dropped: 403 |
| S20 | ShippyPro MCP (coming soon) | https://www.shippypro.com/en/shipping-mcp | undated; accessed 2026-12-24 | Read: V |
| S21 | Adobe, holiday shopping season 2025 | https://news.adobe.com/news/2026/01/adobe-holiday-shopping-season | 2026-01-07 | Read: V |
| S22 | Grand View Research, smart parcel locker market | https://www.grandviewresearch.com/industry-analysis/smart-parcel-locker-market-report | Jul 2025 | Read: R |
| S23 | ResearchAndMarkets via Business Wire, smart parcel locker to 2030 | https://www.businesswire.com/news/home/20251125391907/en/Smart-Parcel-Locker-Research-Report-2025-Market-to-Hit-1.53-Billion-by-2030-as-Quadient-InPost-KEBA-Ricoh-and-Pitney-Bowes-Drive-Fragmented-Competitive-Landscape---ResearchAndMarkets.com | Oct 2025 | Read: R |
| S24 | Spherical Insights, smart locker market | https://www.sphericalinsights.com/blogs/top-30-companies-in-global-smart-locker-market-industry-intelligence-report-by-spherical-insights-2026-2035 | Jul 2026 | Read: R |
| S25 | Parcel Pending, lockers showing solid ROI (vendor) | https://www.parcelpending.com/en-us/blog/parcel-pending-lockers-showing-solid-roi/ | 17 Aug 2017, updated 2 Sep 2021 | Read: R; some claims dropped |
| S26 | NAA, Parcel Pending 2025 Resident Preferences Report | https://naahq.org/news/key-findings-parcel-pendings-2025-resident-preferences-report | 2025 (from search result) | U: not re-opened |
| S27 | Software Advice, apartment package management survey | https://www.softwareadvice.com/resources/apartment-package-management-survey | 2019 (from search result) | U: not re-opened |
| S28 | EY, smart storage lockers for hybrid workers | https://www.ey.com/en_us/insights/engineering-construction/case-study-how-smart-storage-lockers-support-hybrid-workers | no date shown, accessed 2026-12-24 | Read: R |
| S29 | CBRE, smart parcel lockers for returning employees | https://www.cbre.co.uk/insights/local-response/smart-parcel-lockers-a-benefit-for-employees-returning-to-the-office | not opened or not confirmed | Dropped: unopenable or claim not found |
| S30 | Spacebring, managing coworking deliveries | https://www.spacebring.com/blog/manage-coworking-deliveries | not opened | U: not re-opened |
| S31 | Bournemouth University, IT SmartServe lockers | https://bournemouth.ac.uk/news/2026-02-06/introducing-new-it-smartserve-lockers | 6 Feb 2026 | Read: V |
| S32 | UNC, smart locker solution option | https://crc.web.unc.edu/smart-locker-solution-option/ | not opened or not confirmed | Dropped: unopenable or claim not found |
| S33 | UCL, intelligent lockers | https://www.ucl.ac.uk/news/2019/aug/improving-student-experience-intelligent-lockers-ucl | not opened or not confirmed | Dropped: unopenable or claim not found |
| S34 | Lock'n'Charge, smart lockers for universities (vendor) | https://www.lockncharge.com/blog/smart-lockers-for-universities | not opened | U: not re-opened |
| S35 | Guy's and St Thomas', medicine collection lockers | https://www.guysandstthomas.nhs.uk/news/guys-pharmacy-launches-medicine-collection-lockers | 15 Sep 2026 | Read: V |
| S36 | Dartmouth Hitchcock, prescription pickup lockers | https://www.dartmouth-hitchcock.org/patients-visitors/prescription-pickup-lockers | no date shown, accessed 2026-12-24 | Read: V |
| S37 | Becker's, Georgia hospital pharmacy smart lockers | https://www.beckershospitalreview.com/pharmacy/georgia-hospital-installs-pharmacy-smart-lockers-for-employees/ | not opened or not confirmed | Dropped: unopenable or claim not found |
| S38 | ITWeb, Western Cape smart e-lockers | https://www.itweb.co.za/office/servicesystems/content/rxP3jMBED847A2ye | 3 Sep 2025 | Read: R |
| S39 | Vending Times, prescription pickup lockers | https://www.vendingtimes.com/articles/prescription-pickup-lockers-offer-practical-solutions/ | 5 Dec 2025 | Read: R |
| S40 | Royal Academy of Engineering, Pelebox | https://africaprize.raeng.org.uk/resources/pelebox-self-service-medication/ | no date shown, accessed 2026-12-24 | Read: V |
| S41 | Daily Maverick, smart lockers and chronic meds | https://www.dailymaverick.co.za/article/2024-09-25-could-smart-lockers-help-s-africans-stay-on-chronic-meds/ | 25 Sep 2024 | Read: R |
| S42 | ITWeb, Right ePharmacy smart lockers | https://www.itweb.co.za/article/right-epharmacy-looks-to-expand-smart-lockers-initiative/4r1ly7Rb48K7pmda | 6 Apr 2022 | Read: R |
| S43 | Becker's ASC, Waterloo controlled-substance platform | https://www.beckersasc.com/asc-news/waterloo-launches-controlled-substance-security-platform-for-ascs/ | not opened | U: not re-opened |
| S44 | UPS Happy Returns | https://www.ups.com/us/en/ups-happyreturns | 21 Apr 2026 | Read: R; some claims dropped |
| S45 | InPost UK returns | https://inpost.co.uk/returns/ | 24 Mar 2021 | Read: R |
| S46 | Supermarket News, Cleveron grocery lockers US | https://www.supermarketnews.com/technology/cleveron-recruits-3-partners-deploy-grocery-lockers-us | not opened | U: not re-opened |
| S47 | Click n Collect, refrigerated and freezer lockers (vendor) | https://www.clickncollect.com/our-lockers/freezer-refrigerated-lockers | no date shown, accessed 2026-12-24 | Read: V |
| S48 | Restaurant Business, food lockers | https://www.restaurantbusinessonline.com/technology/how-food-lockers-make-takeout-more-tempting-delivery | not opened | U: not re-opened |
| S49 | FES, guide to pickup lockers | https://fesmag.com/serviceinsights/20106-a-guide-to-pickup-lockers | not opened or not confirmed | Dropped: unopenable or claim not found |
| S50 | Bloq.it, Vinted Go customer story | https://www.bloq.it/customer-stories/vintedgo-bloqit | no date shown, accessed 2026-12-24 | Read: R |
| S51 | Retail Tech Innovation Hub, Vinted Go lockers milestone | https://retailtechinnovationhub.com/home/2025/5/13/vinted-go-hits-parcel-lockers-milestone-across-france-belgium-and-the-netherlands-with-spain-and-portugal-up-next | 14 May 2025 | Read: R |
| S52 | Jiji Nigeria FAQ (Safe Deal) | https://jiji.ng/faq/41 | not opened or not confirmed | Dropped: unopenable or claim not found |
| S53 | TechCabal, how Jiji became a Nigerian e-commerce leader | https://techcabal.com/?p=147531 | 2024-11 (from search result) | U: not re-opened |
| S54 | Bibliotheca remoteLocker | https://bibliotheca.com/remotelocker | no date shown, accessed 2026-12-24 | Read: R |
| S55 | Emory Libraries, request and recall materials (replaces the revision 1 blog link, which did not show the claim) | https://libraries.emory.edu/using-the-library/borrow/request-recall-materials.html | updated 20 Nov 2026 | Read: V (replacement) |
| S56 | Hong Kong Immigration Dept, passport collection kiosk | https://www.immd.gov.hk/eng/passport_collection_kiosk.html | page stamp 24-12-2026 | Read: V |
| S57 | KEBA, public services solutions | https://www.keba.com/en/public-services/solutions | no date shown, accessed 2026-12-24 | Read: V |
| S58 | Pitney Bowes, tax collectors and smart lockers | https://www.pitneybowes.com/us/blog/tax-collectors-smart-lockers.html | not opened | U: not re-opened |
| S59 | Tribune India, Smartbox bank lockers | https://www.tribuneindia.com/news/business/revolution-at-the-locker-how-smartbox-is-quietly-transforming-customer-deliveries-for-a-leading-private-bank-in-india | 18 Nov 2025 | Read: R |
| S60 | BusinessTech, Nedbank changes (card lockers) | https://businesstech.co.za/news/banking/608982/3-big-changes-nedbank-customers-can-expect-in-the-next-few-months/ | 20 Jul 2022 | Read: R |
| S61 | Parcel and Postal Technology Intl, ICICI self-service delivery | https://www.parcelandpostaltechnologyinternational.com/news/delivery/icici-bank-launches-unique-self-service-delivery-facility.html | 29 Jan 2020 | Read: V |
| S62 | Tide Cleaners, laundry lockers | https://tidecleaners.com/en-us/touchpoints/lockers | no date shown, accessed 2026-12-24 | Read: V |
| S63 | CleanCloud with Highmark Laundry Lockers | https://cleancloudapp.com/blog/cleancloud-partners-with-laundry-lockers-by-highmark-to-offer-flexible-locker-solutions | 11 Aug 2025 (announced 6 Aug) | Read: R, V |
| S64 | KeyNest, key exchange locations | https://keynest.com/blog/how-keynest-make-every-key-exchange-effortless | 2 Jul 2025 | Read: R |
| S65 | Hostaway glossary, key exchange | https://www.hostaway.com/glossary/key-exchange/ | updated 23 Feb 2026 | Read: R |
| S66 | Stasher and Quadient UK locker partnership | https://stasher.com/blog/stasher-and-quadient-partner-to-launch-nationwide-luggage-storage-using-uk-smart-locker-network | 30 May 2025 | Read: V |
| S67 | Which?, luggage storage apps | https://www.which.co.uk/news/article/the-luggage-storage-apps-that-let-you-leave-your-bags-anywhere-aA3Iy9t8g3gA | 30 May 2025 | Read: R; some claims dropped |
| S68 | Fastenal, automated supply technology (PDF, vendor) | https://crafter.fastenal.com/static-assets/pdfs/automated_supply_technology.pdf | not opened | U: not re-opened |
| S69 | SecuraStock, tool crib automation (vendor) | https://securastock.com/use-cases/tool-crib-automation | 11 May 2026 | Read: R |
| S70 | bpost, record locker installations | https://press.bpost.be/bpost-installs-record-number-of-parcel-lockers-in-2024-and-plans-doubling-in-2025 | 27 Dec 2024, updated 30 Dec (file says 2025-01-09) | Read: V |
| S71 | IPC, Royal Mail to double locker rollout | https://www.ipc.be/news-portal/e-commerce/2025/10/15/08/03/royal-mail-to-double-size-of-its-locker-shop-and-parcel-postbox | 14-15 Oct 2025 | Read: R |
| S72 | Posti, year 2025 wrapped | https://www.posti.fi/en/latest-news-at-posti/posti-year-2025-wrapped | 27 Jan 2026 | Read: V |
| S73 | PostNL, investment in lockers | https://newsroom.postnl.nl/en-NL/256747-postnl-invests-millions-in-enhancing-delivery-convenience-for-consumers/ | 3 Mar 2025 | Read: V |
| S74 | Guardian Nigeria, SmartParcel plan | https://guardian.ng/?p=2643339 | 19 Aug 2022 | Read: R |
| S75 | TechCabal, self-service lockers | https://techcabal.com/2022/08/16/self-service-lockers/ | 17 Aug 2022 | Read: R |
| S76 | Condia, Fez SafeLocker at Circle Mall | https://thecondia.com/partners/fez-expands-safe-locker-service | 30 Apr 2025 | Read: R; some claims dropped |
| S77 | The Standard (Kenya), courier sector and Chui lockers | https://standardmedia.co.ke/sports/amp/business/2001551897/kenyas-courier-sector-races-to-keep-pace-with-e-commerce-boom | not opened or not confirmed | Dropped: unopenable or claim not found |
| S78 | TechCabal, Jumia's asset-light network in Kenya | https://techcabal.com/2025/11/18/jumias-asset-light-network-kenya/ | 22 Jan 2025 | Read: V |
| S79 | UPU, rural India kirana delivery | https://www.upu.int/en/news/2025/october/pioneering-access-building-railroads-to-rural-india | 16 Oct 2025 | Read: V |
| S80 | TechCrunch, Serve and Wing robot-to-drone trial | https://techcrunch.com/2024/10/01/serve-robotics-and-wing-to-trial-robot-to-drone-delivery-in-dallas | 2024-10-01 (from search result) | U: not re-opened |
| S81 | Axios, DroneUp locker pilot | https://www.axios.com/2024/03/26/walmart-7-11-chick-fil-a-drone-delivery-pilot-droneup | 2024-03-26 (from search result) | U: not re-opened |
| S82 | Insurance Journal, Wing in San Francisco Bay Area | https://www.insurancejournal.com/news/west/2026/03/24/863117.htm | 2026-03-24 (from search result) | U: not re-opened |
| S83 | FreightWaves, InPost and Bloq.it 20,000 lockers | https://www.freightwaves.com/?p=565375 | 2025 (from search result) | U: not re-opened |
| S84 | InPost, autonomous parcel lockers | https://inpost.eu/news-inpost-launches-autonomous-parcel-lockers | not opened | U: not re-opened |
| S85 | Post&Parcel, Cleveron terminals for Itella | https://postandparcel.info/60478/news/cleveron-deploys-space-saving-parcel-terminals-for-itella | not confirmed | DPD claim dropped; terminal claim U |
| S86 | DHL Freight, Smarcel mobile locker | https://dhl-freight-connections.com/en/solutions/parcel-locker-smarcel/ | not opened | U: not re-opened |
| S87 | Parcel and Postal Tech Intl, OnTrac and BoxBot trial | https://www.parcelandpostaltechnologyinternational.com/news/automation/self-driving-parcel-lockers-and-delivery-vehicles-to-be-trialled-in-northern-california.html | not opened | U: not re-opened |
| S88 | Sailer, Klein, Steinhardt, Dynamic demand management for parcel lockers | https://arxiv.org/abs/2409.05061 | 2024-09 (from search result) | U: not re-opened |
| S89 | Posti, smart parcel lockers (ML availability) | https://www.posti.fi/en/20250509-smart-parcel-lockers-take-logistics-to-the-next-level | 2025-05-09 (from search result) | U: not re-opened |
| S90 | Intel, enabling smart lockers with computer vision | https://www.intel.com/content/www/us/en/content-details/786591/enabling-smart-lockers-with-computer-vision-technical-paper.html | not opened | U: not re-opened |
| S91 | TAMPAR, parcel tamper detection (arXiv) | https://arxiv.org/pdf/2311.03124 | 2023-11 (from search result) | U: not re-opened |
| S92 | InPost, voicebot announcement | https://inpost.pl/en/news-good-morning-its-mat-were-introducing-new-feature-inpost-voicebot | not opened | U: not re-opened |
| S93 | Zowie, logistics (vendor) | https://getzowie.com/logistics | not opened | U: not re-opened |
| S94 | ElevenLabs, Allegro voice agent | https://elevenlabs.io/blog/allegro | not opened | U: not re-opened |
| S95 | DHL Group, HappyRobot AI agents | https://group.dhl.com/en/media-relations/press-releases/2025/dhl-boosts-operational-efficiency-and-customer-communications-with-happyrobots-ai-agents.html | 2025-11 (from search result) | U: not re-opened |
| S96 | InPost UK, can someone else collect my parcel | https://inpost.co.uk/help/can-someone-else-collect-or-drop-off-my-parcel-for-me | not opened | U: not re-opened |
| S97 | Amazon, how to use Amazon Locker | https://aboutamazon.com/news/operations/how-to-use-amazon-locker | not opened | U: not re-opened |
| S98 | bpost, someone else collects my parcel | https://www.bpost.be/en/faq/how-can-someone-else-collect-my-parcel-parcel-locker_old | not opened | U: not re-opened |

### 9.2 Agent specs and pickup interfaces (A)

All accessed 2026-12-24.

| # | Source | URL | Date / version | Tag |
|---|---|---|---|---|
| A1 | ACP JSON schema and RFCs | https://github.com/agentic-commerce-protocol/agentic-commerce-protocol/tree/main/spec/2026-04-17 | 2026-04-17; head 2026-07-17 | V |
| A2 | ACP README, MAINTAINERS | https://github.com/agentic-commerce-protocol/agentic-commerce-protocol | head 2026-07-17 | V |
| A3 | UCP fulfillment schemas and doc | https://github.com/Universal-Commerce-Protocol/ucp/tree/v2026-08-25/source/schemas/shopping | 2026-08-25; main read at 2026-12-22 | V |
| A4 | UCP Location capability and schemas | https://github.com/Universal-Commerce-Protocol/ucp/tree/v2026-08-25/source/schemas/common | 2026-08-25 | V |
| A5 | UCP version list | https://ucp.dev/versions.json | latest 2026-08-25 | V |
| A6 | UCP issue 1138 and PR 1139 | https://github.com/Universal-Commerce-Protocol/ucp/issues/1138 | 2026-11-22; updated 2026-12-09; open | V |
| A7 | UCP food checkout (draft) | https://github.com/Universal-Commerce-Protocol/ucp/blob/main/docs/specification/food/checkout/index.md | 2026-12-22 head | V |
| A8 | AP2 spec docs | https://github.com/google-agentic-commerce/AP2/tree/main/docs/ap2 | v0.2, 2026-04-28/29 | V |
| A9 | FIDO Alliance agent work, AP2 contribution | https://fidoalliance.org/fido-alliance-to-develop-standards-for-trusted-ai-agent-interactions/ | 2026-04-28 | V |
| A10 | MCP key changes and authorization | https://modelcontextprotocol.io/specification/2026-07-28/changelog | 2026-07-28 | V |
| A11 | MCP blog, the 2026-07-28 specification | https://blog.modelcontextprotocol.io/posts/2026-07-28/ | 2026-07-28 | V (feed date) |
| A12 | MCP authorization, previous revision | https://modelcontextprotocol.io/specification/2025-06-18/basic/authorization | 2025-06-18 | V |
| A13 | Linux Foundation, A2A one year (S8) | https://linuxfoundation.org/press/a2a-protocol-surpasses-150-organizations-lands-in-major-cloud-platforms-and-sees-enterprise-production-use-in-first-year | 2026-04-09 | V |
| A14 | AAIF, A2A joins | https://aaif.io/blog/a2a-joins-aaif | 2026-08-17 | V |
| A15 | Stripe blog (S1) | https://stripe.com/gb/blog/developing-an-open-standard-for-agentic-commerce | 2025-09-29 | V |
| A16 | Stripe newsroom (S2) | https://stripe.com/newsroom/news/stripe-openai-instant-checkout | 2025-09-29 | V |
| A17 | OpenAI, Powering product discovery; CNBC | https://openai.com/index/powering-product-discovery-in-chatgpt/ ; https://www.cnbc.com/2026/03/24/openai-revamps-shopping-experience-in-chatgpt-after-instant-checkout.html | 2026-03-24 | V |
| A18 | OpenAI, ChatGPT Wallet | https://openai.com/index/introducing-chatgpt-wallet/ | 2026-11-13 | V |
| A19 | OpenAI commerce, accept payments | https://developers.openai.com/commerce/guides/accept-payments.md | undated | V |
| A20 | OpenAI commerce index | https://developers.openai.com/commerce/ | undated | V |
| A21 | Google Merchant Center, UCP checkout | https://support.google.com/merchants/answer/16837055?hl=en | undated | V |
| A22 | Universal Cart launch coverage | https://www.relevantaudience.com/ecommerce-marketing/google-universal-cart-launch-us-search-gemini/ | reports 2026-10-15 | R |
| A23 | TechCrunch (S11) | https://techcrunch.com/2025/04/30/visa-and-mastercard-unveil-ai-powered-shopping | 2025-04-30 | V (press) |
| A24 | Visa Payments Forum (S9) | https://corporate.visa.com/en/sites/visa-perspectives/company-news/visa-payments-forum-showcases-intelligent-programmable-commerce.html | 2026-06-10 | V |
| A25 | Visa Intelligent Commerce Connect | https://corporate.visa.com/en/sites/visa-perspectives/press-releases/visa-intelligent-commerce-connect-ai-shopping-for-businesses.html | April 2026 | R |
| A26 | Mastercard newsroom and coverage of Agent Pay | https://www.digitalcommerce360.com/2025/10/31/mastercard-agentic-commerce-is-here/ ; https://www.mastercard.com/am/en/news-and-trends/press/2026/june/mastercard-launches-agent-pay-for-machines.html | 2025-10 to 2026-06 | R |
| A27 | Adyen ACP integration (S4) | https://docs.adyen.com/online-payments/agentic-commerce/agent-platform/ai-agent-integration-acp.md | undated | V (partial) |
| A28 | Google food ordering UCP (S5) | https://developers.google.com/actions-center/verticals/ordering/ucp | undated | V |
| A29 | Shopify UCP page (S6) | https://www.shopify.com/au/ucp | undated; samples use 2026-01-11 | V |
| A30 | O'Reilly (S7) | https://www.oreilly.com/radar/the-agentic-commerce-revolution/ | 2026-02-05 | V |
| A31 | Cloudflare agentic commerce (S12) | https://blog.cloudflare.com/secure-agentic-commerce/ | 2025-10-24; modified 2026-07-15 | V |
| A32 | Cloudflare x402 (S13) | https://blog.cloudflare.com/x402 | 2025-09-23 | V |
| A33 | InfoQ x402 (S14) | https://infoq.com/news/2026/07/cloudflare-aws-x402-micropayment/ | 2026-07-06 | V (press) |
| A34 | Adobe holiday 2025 (S21) | https://news.adobe.com/news/2026/01/adobe-holiday-shopping-season | 2026-01-07 | V |
| A35 | Adobe Cyber Monday 2026 | https://news.adobe.com/news/2026/12/us-cyber-monday-hits-record | 2026-12-01 | V |
| A36 | Shippo MCP (S18) | https://docs.goshippo.com/docs/guides_general/mcpserver | undated | V |
| A37 | ShippyPro MCP (S20) | https://www.shippypro.com/en/shipping-mcp | undated | V |
| A38 | Shopify delivery and shipping | https://shopify.dev/docs/apps/build/checkout/delivery-shipping | undated | V |
| A39 | Shopify pickup-point Function reference | https://shopify.dev/docs/api/functions/unstable/pickup-point-delivery-option-generator | `unstable` | V |
| A40 | Shopify network access; generate pickup points | https://shopify.dev/docs/apps/build/functions/network-access | undated | V |
| A41 | Shopify pickup-point UI targets | https://shopify.dev/docs/api/checkout-ui-extensions/latest/targets/checkout/pickup-points | 2026-10 | V |
| A42 | Shopify Help, pickup points | https://help.shopify.com/en/manual/fulfillment/setup/delivery-methods/pickup-points | undated | V |
| A43 | Shopify Help, Meta agentic storefront | https://help.shopify.com/en/manual/online-sales-channels/agentic-storefronts/meta | undated | V |
| A44 | Community InPost MCP servers | https://github.com/noxlabs-ai/inpost-consumer-mcp ; https://anythingmcp.com/guides/inpost-to-mcp | repo created 2026-08-13 | R |
| A45 | Shopify carts and checkout for agents | https://shopify.dev/docs/agents/carts-and-checkout.md | undated | V |
| A46 | InPost developer index | https://developers.inpost-group.com/llms.txt | undated | V |
| A47 | Packeta WooCommerce plugin | https://wordpress.org/plugins/packeta/ | v2.3.2 | R |
| A48 | InPost Magento integrations | https://scandiweb.com/magento-integrations/inpost ; https://dokumentacja-inpost.atlassian.net/ | undated | R |
| A49 | Packeta Magento 2 module | https://github.com/Zasilkovna/magento2 | pushed 2026-09-29 | V |
| A50 | InPost Points API OpenAPI | https://developers.inpost-group.com/openapi/points-v1.json | v1.0 | V |
| A51 | InPost public points endpoint | https://api-global-points.easypack24.net/v1/points | live data 2026-12-24 | V |
| A52 | InPost Geowidget docs | https://geowidget.inpost.pl/docs/ | undated | R |
| A53 | DHL Location Finder | https://developer.dhl.com/api-reference/location-finder-unified | fetch rejected | R |
| A54 | Packeta PUDO feeds | https://docs.packeta.com/docs/pudo-delivery/packeta-pudos | v5 | V |
| A55 | Packeta widget | https://docs.packeta.com/docs/pudo-delivery/widget | v6 | V |
| A56 | GLS ShipIT ParcelShop docs and portal FAQ | https://shipit.gls-group.eu/webservices/3_2_9/doxygen/WS-REST-API/rest_parcel_shop.html ; https://dev-portal.gls-group.net/faq | old version | R |
| A57 | Pargo API docs and helpdesk | https://docs.pargo.co.za/ ; https://helpdesk.pargo.co.za/portal/en/kb/articles/connecting-my-store-using-the-pargo-api | undated | R |
| A58 | DPD NL and CH developer docs | https://integrations.dpd.nl/ ; https://label-print-docs.dpd.ch/shipment-api/parcel-shops | undated | R |
| A59 | Posti Pickup Point API | https://developer.posti.com/api-catalogue/2026-04/document/pickup-point-api-2026-04 | 2026-04 | R |
| A60 | schema.org DeliveryMethod, LockerDelivery | https://schema.org/LockerDelivery | development view | V |
| A61 | OSM wiki parcel locker tag | https://wiki.openstreetmap.org/wiki/Tag:amenity%3Dparcel_locker | undated | V |
| A62 | eMarketer AI-platform sales estimate (seen via search summary) | no primary URL opened | forecast Dec 2025 | R |
| A63 | Engadget, Ninth Circuit ruling | https://engadget.com/2230471/perplexity-has-successfully-overturned-amazon-injunction-on-its-ai-shopping-bot | 2026-08-04 | V (press) |

Also opened: S15 https://aaif.io/blog/authorization-in-mcp-2026-07-28-clarifying-trust-relationships-for-agentic-systems (2026-09-02, V); S17 https://www.linuxfoundation.org/press/linux-foundation-announces-the-formation-of-the-Agentic-ai-Foundation (2025-12-09, V).

**Refused or unopenable:** S3 (404); S10 mastercard.com (403); S19 aftership.com (403); S16 theregister.com (redirected to a bot toll gate, not followed); developer.dhl.com (request rejected). A62 has no primary page, so treat that input as weak.

### 9.3 Competitors (C)

- C1 https://harborlockers.com/ (nd)
- C2 https://harborlockers.com/pricing/ (nd)
- C3 https://harborlockers.com/developers/ (nd)
- C4 https://docs.harborlockers.com/ (nd, © 2025) ; https://api.harborlockers.com/docs (nd, title only)
- C5 https://bloq.it/solutions/software (nd; cites 2025 figures)
- C6 https://parcelhive.com/blog/smart-locker-pricing-custom-configuration (2025-11-21, updated 2026-12-10)
- C7 https://www.parcelhive.com/blog/hardware-agnostic-locker-software-logistics (2025-10-16, updated 2026-12-10)
- C8 https://www.smiota.com/ (modified 2026-04-22)
- C9 https://www.luxerone.com/ (nd, © 2026)
- C10 https://keba.com/en/logistics-solutions/software (nd)
- C11 https://www.keba.com/en/logistics-solutions/software/loxmate-core (nd)
- C12 https://cleveron.com/blog/the-intelligence-behind-the-innovation-why-our-software-is-the-heart-of-the-cleveron-ecosystem/ (shown as 11.02.2026); https://cleveron.com/products/ (S, nd)
- C13 https://tz.net/ ; https://tz.net/wp-content/uploads/2024/10/TZ-Keyvision-Acquisition-Presentation-October-2024-RELEASE.pdf (2024-10); https://tz.net/wp-content/uploads/2025/09/tz-2025-AnnualReport.pdf (2025) (all S)
- C14 https://www.packageconcierge.com/products/ ; https://aecinfo.com/package-concierge/smart-retail-lockers/product.html (S, nd)
- C15 https://smart.lockerim.co.il/ store page; https://apps.apple.com/us/app/lockerimrb/id6448728030 (S, nd)
- C16 https://www.smartboxlockers.com/software.php (nd, © 2025)
- C17 https://www.parcelpending.com/en-gb/markets/carriers (nd, © 2026)
- C18 https://www.parcelpending.com/en-us/markets/retail-parcel-lockers/ (nd, © 2026)
- C19 https://docs.shipping360.pitneybowes.com/openapi/parcelpoint/overview/ ; https://www.pitneybowes.com/uk/smart-lockers/locker-software.html (S, nd)
- C20 https://www.vecos.com/en/system-integrations/ (nd)
- C21 https://developers.gantner.com/ (gated); https://help.test.gantner.com/enviso/developers/authentication-api/en/index-en.html (S, nd)
- C22 https://www.durolt.com/locker-platform (nd, © 2026)
- C23 https://omnic.net/software (nd, © 2026)
- C24 https://www.chui.africa/ (© 2026); https://www.femmehub.com/2026/07/03/chui-smart-parcel-lockers/ (2026-07-03, S)
- C25 https://parcelpoint.co.ke/ (nd, © 2026)
- C26 https://www.bobbox.co.za/ (nd, © 2026)
- C27 https://guardian.ng/?p=2643339 ; https://techcabal.com/2022/08/16/self-service-lockers/ (2022-08-16) (S)
- C28 https://www.ecommercedevelopment.co.za/pudo-locker-sizes-prices/ ; https://thecourierguy.co.za/wp-content/uploads/2025/08/The-Courier-Guy-Locker-API-docs.pdf (2025-08) ; https://www.shiplogic.com/tcg/api-docs (403) (S)
- C29 https://github.com/Open-Locker/Open-Locker (last push 2026-12-24)
- C30 https://www.luxerone.com/which-package-lockers-work-with-yardi-or-entrata/ (S, nd)
- C31 https://github.com/OpenParcelBox/specs (last push 2026-05-30)
- C32 https://github.com/dimasrahmandaalfarizi/smart-parcel-locker-iot-app ; https://github.com/JingzOoi/parcel-locker-system (GitHub API)
- C33 https://www.winnsen.com/sale-10995669-customizable-parcel-collection-lockers-software-integration-remote-platform-and-cloud-server.html ; https://www.kerongtech.com/electric-lockers-solutions/locker-system-solution (S, nd)

### 9.4 Operators (O)

- O1 https://www.chui.africa/ (2026, undated)
- O2 https://nipashebiz.co.ke/chui-launches-smart-locker-network-to-transform-parcel-delivery-across-nairobi/ (2026-07-02)
- O3 https://briev.ai/story/former-foxpost-founder-launches-digital-parcel-locker-network-in-b998c407 (undated)
- O4 https://www.brightermonday.co.ke/listings/devops-platform-network-infrastructure-administrator-4neeev (2026, about April)
- O5 https://techeconomy.ng/fez-introduces-automated-lockers-network-in-nigeria/ (2024-01-13)
- O6 https://www.fezdelivery.co/ (undated)
- O7 https://www.thisdaylive.com/2023/07/10/adeyemo-how-smartparcel-locker-is-revolutionising-logistics-space-in-nigeria/ (2023-07-10)
- O8 https://smartparcel.ng/ (undated)
- O9 https://thefreezonechannel.com/2022/08/18/logistics-firm-nipost-partner-on-parcel-delivery/ (2022-08-18)
- O10 https://technologytimes.ng/nipost-unveils-smart-parcel-lockers-in-nigeria/ (May 2025)
- O11 https://dev.api-pudo.co.za/ (undated)
- O12 https://postandparcel.info/162400/features/e-commerce-features/how-the-courier-guy-scaled-south-africas-largest-parcel-locker-network/ (2026-07-20)
- O13 https://www.rovenma.com/portfolio/lockersfirst-white-paper-on-rovenma-off-the-grid-by-design-tells-the-story-of-the-courier-guys-2500-locker-network/ (recorded Aug 2026)
- O14 https://htxt.co.za/2025/06/pudo-delivery-service-is-no-more/ (June 2025)
- O15 https://cdn.asp.events/CLIENT_CloserSt_D86EA381_5056_B739_5482D50A1A831DDD/sites/parcel-post-expo-2025/media/libraries/exhibitor-brochures/804089-rovlocker-r7-brochure-2025.pdf (2025)
- O16 https://www.rovenma.com/rovlocker-6/ (undated)
- O17 https://www.cnbcafrica.com/2024/south-african-click-and-collect-firm-pargo-considers-foray-into-rest-of-africa (2024-10)
- O18 https://pargo.co.za/ (undated)
- O19 https://www.snl24.com/drum/advice/local-entrepreneur-creates-self-service-medication-dispensing-system-20190510 (2019-05-10)
- O20 https://www.itweb.co.za/article/pelebox-smart-lockers-solve-chronic-problem/wbrpO7gPQZjMDLZn (2019-08-28)
- O21 https://www.tia.org.za/pelebox/ (undated)
- O22 https://za.linkedin.com/company/technovera (undated)
- O23 https://rightepharmacy.co.za/projects/ (undated)
- O24 https://bbdsoftware.com/article/changing-the-last-mile-dispensing-distribution-and-collection-of-medicine-in-africa/ (2019-11-04)
- O25 https://smartbox.in/smart-locker-solution.php (undated)
- O26 https://news.webindia123.com/news/Articles/Business/20251118/4385087.html (2025-11-18, advertorial)
- O27 https://locqar.com/business (undated)
- O28 https://locqar.com/legal/terms (2026-06-10)
- O29 https://www.itnewsafrica.com/2022/02/jumia-ghana-inks-partnership-with-smart-locker-provider-locqar/ (2022-02)
- O30 https://tracxn.com/d/companies/locqar/__bVhT_SzTJqAC33zUqhLuQ-1PVntKlZd-pIijmp8aQGs (2026-08)
- O31 https://parcelpoint.co.ke/ (undated)
- O32 https://www.linqubox.com/en/solutions/about-linqu-smart-locker-manufacturer (article 2026-07-25)
- O33 https://www.parcelandpostaltechnologyinternational.com/features/exclusive-interview-egypt-post.html (undated)
- O34 https://posta.co.ke/home-3/ (undated)
- O35 https://play.google.com/store/apps/details?id=com.pum_vendor (2026-07)
- O36 https://www.fbj-online.com/aramex-locks-up-north-africa-deal/ (2014) and https://techfinancials.co.za/2025/04/28/pargo-leads-but-banks-and-logistics-giants-enter-sas-smart-locker-race/ (2025-04-28)
- O37 https://www.dsv.com/en-za/about-dsv/press/news/za/2024/04/dsv-locker-discontinuation (2024-04)
- O38 https://www.cep-research.com/2022/02/09/dpd-and-hermes-germany-shut-down-parcel-locker-venture-parcellock/ (2022-02-09)
- O39 https://kernterminal.com/markets/ and https://pudo24.com/ (undated)
- O40 https://techcabal.com/2022/08/16/self-service-lockers/ (2022-08-16)
- O41 https://esppra.co.sz/sppra/documents/tenders/Eswatini%20Posts%20And%20Telecommunications%20Corporation%20(EPTC)/1728629800.pdf (2024)

### 9.5 Procurement (P)

- P1 https://wblib.org/wp-content/uploads/2024/12/202412PACKET.pdf (Dec 2024); policy: https://wblib.org/wp-content/uploads/2025/11/202511PACKET.pdf
- P2 https://cdn-web-main.bibliocms.com/wp-content/uploads/sites/56/2024/10/10_21_2024_Packet_LibraryBoard.pdf (Oct 2024)
- P3 https://www.nols.org/holds-lockers/
- P4 https://media.governmentnavigator.com/media/bid/1711390976_2024-03-25_2412JO.pdf (Mar 2024)
- P5 https://evp.nc.gov/_entity/annotation/82a800f1-70a8-f011-bbd3-001dd803db57/api (Oct 2025)
- P6 https://www.find-tender.service.gov.uk/Notice/065497-2025 (15 Oct 2025)
- P7 https://www.contractsfinder.service.gov.uk/notice/ceec91b2-b205-4b10-8d5c-395695367b64 (Aug 2023)
- P8 https://www.contractsfinder.service.gov.uk/notice/5badf7de-de6d-4a8d-bc11-cee5c96bef3e (Jul 2025)
- P9 https://www.contractsfinder.service.gov.uk/notice/5bb26f79-6807-4079-9235-6a99e4ca7f50 (Mar 2024)
- P10 https://www.contractsfinder.service.gov.uk/notice/1e61589d-d821-41a1-90c4-492b7f97847a (May 2021)
- P11 https://www.contractsfinder.service.gov.uk/notice/e5577e27-ae90-4e90-af80-3fa794e6973a (Mar 2023)
- P12 https://www.contractsfinder.service.gov.uk/notice/bc6676c4-6d43-4ba2-b4a7-c5a913c7e0c4 (Dec 2024)
- P13 TED 549027-2024 https://ted.europa.eu/en/notice/-/detail/549027-2024
- P14 https://www.contractsfinder.service.gov.uk/notice/e9557db9-2cbd-4bf9-96b9-38fa53e89d3e (Sept 2023)
- P15 https://www.contractsfinder.service.gov.uk/notice/b412703b-ef97-4e73-8569-b3d6931c5ad4 (Aug 2024)
- P16 https://www.contractsfinder.service.gov.uk/notice/ece93dd1-9ac2-4c1b-bedb-c5b6a7e88eb4 (Apr 2022)
- P17 https://www.contractsfinder.service.gov.uk/notice/1b1cf3cd-1e1d-4eff-9fa4-15d90e626c59 (Jan 2023)
- P18 https://www.find-tender.service.gov.uk/Notice/076444-2026 (11 Aug 2026)
- P19 https://fetchtenders.co.za/tender/28683/znb-51472025-h-kwazulu-natal-health/ (aggregator, 10 Feb 2026)
- P20 https://easytenders.co.za/tenders/request-for-proposal-hsrc-1990department-96893 (aggregator, Dec 2022)
- P21 TED 274299-2026 https://ted.europa.eu/en/notice/-/detail/274299-2026
- P22 TED 707400-2023 https://ted.europa.eu/en/notice/-/detail/707400-2023
- P23 https://www.contractsfinder.service.gov.uk/notice/45d99c10-527d-4d35-b7ca-942eaa93bc5e (Jul 2022)
- P24 https://www.contractsfinder.service.gov.uk/notice/5e4f4933-231f-4c0f-a9ac-82e6e5ed0996 (Dec 2021)
- P25 https://www.stotles.com/explore/notices/30edbad6-15c8-4b80-a59e-ce5fdbe64792/supply-delivery-installation-maintenance-of-smart-parcel-lockers-2027-30 (aggregator, 24 Aug 2026)
- P26 https://www.find-tender.service.gov.uk/Notice/103495-2026 (31 Oct 2026); https://www.find-tender.service.gov.uk/Notice/039194-2025; https://opencouncil.network/decisions/182187 (9 Dec 2025)
- P27 https://www.wheaton.il.us/AgendaCenter/ViewFile/Item/12003?fileID=17044 (16 Sept 2024)
- P28 https://www.cityofeastpeoria.com/AgendaCenter/ViewFile/Item/8214?fileID=38787
- P29 https://www.scsmi.net/AgendaCenter/ViewFile/Minutes/_09152025-2686 (15 Sept 2025)
- P30 https://www.merx.com/torontopolice/solicitations/Secure-Asset-Locker-Management-System/0000234300 (Oct 2022)
- P31 https://www.stotles.com/explore/notices/af907c95-0c11-4333-920a-4bf978830126/smart-lockers (aggregator, 22 Jun 2026)
- P32 https://www.contractsfinder.service.gov.uk/Notice/c9872835-3f73-4350-913c-0d9fef443620 (Dec 2024)
- P33 TED 225984-2024 https://ted.europa.eu/en/notice/-/detail/225984-2024
- P34 TED 452613-2024 https://ted.europa.eu/en/notice/-/detail/452613-2024
- P35 TED 656316-2024 https://ted.europa.eu/en/notice/-/detail/656316-2024
- P36 TED 902641-2026 https://ted.europa.eu/en/notice/-/detail/902641-2026
- P37 https://achatscanada.canada.ca/sites/default/files/webform/tender_notice/42325/opsu-2024-2025-rfi-%28eng.pdf
- P38 TED 672635-2025 and 790623-2024 https://ted.europa.eu/en/notice/-/detail/672635-2025
- P39 TED 786100-2025 https://ted.europa.eu/en/notice/-/detail/786100-2025
- P40 https://www.merx.com/canadapostcorporation/solicitations/RFP_Doc1119913926_Standard-Equipment_Smart-Locker-and-Device-Management-Solution/0000275243 (Jul 2024)
- P41 TED 168402-2025 https://ted.europa.eu/en/notice/-/detail/168402-2025
- P42 https://kioskforce.com/parcel-lockers/smart-lockers/unattended-retail/2026/10/25/what-do-smart-parcel-lockers-cost-2026/
- P43 https://govelocks.com/prs/smart-locker-solution-pricing/
- P44 https://honestwaves.com/how-smart-lockers-work-and-what-they-really-cost/
- P45 https://forwardpass.io/resources/smart-locker-cost
- P46 https://www.parcelpending.com/en-us/quick-guides/are-smart-package-lockers-worth-the-investment-for-universities/
- P47 https://www.parcelpending.com/en-us/case-studies/malmo-university/
- P48 https://www.parcelpending.com/en-us/case-studies/large-public-university/
- P49 https://www.southwestsolutions.com/divisions/schools/university-smart-lockers/
- P50 https://www.brainerddispatch.com/news/local/brainerd-library-to-install-outdoor-pickup-lockers
- P51 https://www.differentiatedservicedelivery.org/wp-content/uploads/Right-to-care_South-Africa-locker-DSD-adaptation-v1.1-final.pdf (5 Dec 2020)
- P52 https://www.citizen.co.za/lifestyle/health/pics-video-pelebox-provides-a-remedy-for-medication-queues/
- P53 https://pmc.ncbi.nlm.nih.gov/articles/PMC10050995

TED records (P13, P21, P22, P33-P36, P38, P39, P41) were read through the official public search API (api.ted.europa.eu/v3). The URLs shown are the human-readable notice pages, which I did not open. UK records were found with the Contracts Finder public search API.

### 9.6 Pharmacy rules (H)

- H1. PPB Kenya, draft Digital Pharmacy Services guideline 2026 (file "FINAL Draft Nov 2026"; page published 2026-11-16). https://web.pharmacyboardkenya.org/download/draft-guidelines-for-digital-pharmacy-services-in-kenya-2/
- H2. PPB, Internet Pharmacy Services guidelines, April 2023. https://web.pharmacyboardkenya.org/download/guidelines-on-internet-pharmacy-services/
- H3. PPB, Good Pharmacy Practice Standards, 2026. https://web.pharmacyboardkenya.org/download/good-pharmacy-practice-standards/
- H4. Pharmacy and Poisons Act Cap 244, as at 2023-12-11 (FAOLEX copy of Kenya Law). https://faolex.fao.org/docs/pdf/ken64184.pdf
- H5. Data Protection Act No. 24 of 2019. https://www.odpc.go.ke/wp-content/uploads/2024/02/TheDataProtectionAct__No24of2019.pdf
- H6. SAPC BN 50 of 2015, GG 38511, 2015-02-27. https://www.gov.za/sites/default/files/gcis_document/201503/38511bn50.pdf
- H7. SAPC, Good Pharmacy Practice manual, 2017-10-31. https://pharmcouncil.co.za/media/default/documents/Good_Pharmacy_Practice_in_South_Africa_2017_10_31.pdf
- H8. NDoH CCMDD SOP 2, April 2021. https://www.health.gov.za/wp-content/uploads/2021/09/ccmdd-SOP-2.pdf
- H9. National Differentiated Models of Care SOPs, 2023. https://www.differentiatedservicedelivery.org/wp-content/uploads/WEB-VERSION_South-African-National-Differentiated-Models-of-Care-SOPs-2023_FINAL07062023.pdf
- H10. Right ePharmacy, locker adaptation slides, 2020-12-05. https://www.differentiatedservicedelivery.org/wp-content/uploads/Right-to-care_South-Africa-locker-DSD-adaptation-v1.1-final.pdf
- H11. HMR 2012 reg 248 (revised). https://www.legislation.gov.uk/uksi/2012/1916/regulation/248
- H12. HMR reg 220B. https://www.legislation.gov.uk/uksi/2012/1916/regulation/220B
- H13. HMR reg 220A. https://www.legislation.gov.uk/uksi/2012/1916/regulation/220A
- H14. Hub and spoke regulations 2025 (read as the draft, made as SI 2025/758). https://www.legislation.gov.uk/ukdsi/2025/9780348271577
- H15. GPhC distance-services guidance, February 2025. https://assets.pharmacyregulation.org/files/2026-01/gphc-guidance-registered-pharmacies-providing-pharmacy-services-distance-february-2025%20FINALa.pdf
- H16. NHS (Pharmaceutical and Local Pharmaceutical Services) Regulations 2013, Sch 4. https://www.legislation.gov.uk/uksi/2013/349/schedule/4
- H17. Texas State Board of Pharmacy, Board Rules, 2026-12-01. https://www.pharmacy.texas.gov/files_pdf/tsbp%20rules_master%20file.pdf


### 9.7 Demand (D)

- D1. https://tech-ish.com/2026/05/15/posta-kenya-is-closing-125-post-offices-heres-why-it-cant-recover/ (2026-05-15)
- D2. https://radarr.africa/kenyan-e-commerce-shoppers-lose-patience/ (2025-06-24)
- D3. https://www.hellopeter.com/pudocoza (2026-11)
- D4. https://apps.shopify.com/the-courier-guy-locker/reviews (2023-2025)
- D5. https://cdn.website-editor.net/s/9e0075c296864300be7d5ca05076f095/files/uploaded/OOH+Study+Paper+2025+vFinal.pdf (2025; the search link carried an access signature, omitted here)
- D6. https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0294936 (2024-03-07)
- D7. https://www.dailymaverick.co.za/article/2024-09-25-could-smart-lockers-help-s-africans-stay-on-chronic-meds/ (2024-09-25)
- D8. https://pmc.ncbi.nlm.nih.gov/articles/PMC11813671/ (2024-11)
- D9. https://www.guysandstthomas.nhs.uk/news/guys-pharmacy-launches-medicine-collection-lockers (2026-09-15)
- D10. https://www.kingstonandrichmond.nhs.uk/patients-and-families/patient-leaflets/medicine-collection-lockers (2026-03-19)
- D11. https://www.gwh.nhs.uk/news/2026/june/new-medicine-collection-lockers-now-available-at-great-western-hospital-boots-pharmacy/ (2026-06-04)
- D12. https://www.tandfonline.com/doi/full/10.1080/09540121.2026.2765141 (2026)
- D13. https://www.multifamilydive.com/news/manage-holiday-packages-tips-apartment-operators/877228/ (2026-12-14)
- D14. https://theskylinecollection.com/living-in-nairobi-how-to-receive-packages-or-deliveries/ (2026-03-15)
- D15. https://www.multifamilyinsiders.com/apartment-ideas/the-front-lines/17430-package-lockers-love-them-hate-them-tell-me-what-you-think (about 2024)
- D16. https://www.albanystudentpress.com/post/ualbany-spent-half-a-million-on-parcel-lockers-why-do-we-still-need-more (2025-11-17)
- D17. https://careers.insidehighered.com/job/3553263/sr-residential-mail-coordinator-on-campus-living-/ (undated, expired)
- D18. https://agenda.libraries.rutgers.edu/from-idea-to-reality-rutgers-university-libraries-roll-out-24-7-lockers/ (publication date not shown)
- D19. https://yougov.com/en-gb/articles/56159-from-doorstep-to-drop-box-are-parcel-lockers-changing-the-uks-delivery-habits (2026-12-14)
- D20. https://www.mumsnet.com/talk/_chat/5521039-vinted-locker-dropped-off-parcel-but-no-updates (2026-04-24)
- D21. https://news.resolver.co.uk/vinted-users-speak-out/ (2026-02-05)
- D22. https://en.prothomalo.com/business/local/9x535ci5xk (2026-10-12)
- D23. https://www.pressreader.com/malaysia/the-borneo-post/20161221/281711204299687 (2016-12-21)
- D24. https://www.kornferry.com/insights/briefings-magazine/issue-66/the-workplace-response-to-porch-piracy (2025-11-24)
- D25. https://internetretailing.net/?p=58996 (2015-08-12)
- D26. https://www.hrgrapevine.com/content/article/2015-08-13-employers-ban-parcels-at-work-as-online-shopping-soars (2015-08-13)
- D27. https://www.chapelhillpubliclibrary.org/library-news/service-lockers-university-place-end-december-1 (2025)
- D28. https://www.utah.gov/pmn/files/1322925.docx (year not shown)
- D29. https://www2.ljworld.com/news/2025/jul/05/as-lawrence-public-library-leaders-hope-to-ensure-it-has-an-equitable-reach-expanded-book-locker-program-looks-to-increase-equity-across-all-corners-of-city (2025-07-05)
- D30. https://k24.digital/entertainment/alex-mwakideu-warns-kenyans-over-rising-pay-on-delivery-scams-targeting-online-shoppers (2026-05-05; URL slug holds a public figure's name)
- D31. https://www.gsma.com/solutions-and-impact/connectivity-for-good/mobile-for-development/blog/what-challenges-do-african-msmes-face-in-adopting-e-commerce/ (2023)
- D32. https://tech-ish.com/11/kenya-fraud-losses-seller-scams-transunion/ (2026)
- D33. https://nairobinews.nation.africa/dci-warn-public-over-online-shopping-scams/ (undated)
- D34. https://techcabal.com/2022/09/26/what-will-it-take-for-nigerians-to-trust-social-commerce/ (2022-09-26)
- D35. https://www.trussvilletribune.com/2026/07/15/trussville-approves-upgrades-to-police-evidence-lockers/ (2026-07-15)
- D36. https://www.dailymaverick.co.za/article/2022-05-28-evidence-from-crime-scenes-vanishing-from-police-exhibit-storerooms-prompts-audit/ (2022-05-28)
- D37. https://www.governmentjobs.com/careers/sanmarcostx/jobs/newprint/5530110 (2026-10-27)
- D38. https://norfolkdailynews.com/select/norfolk-city-council-approves-429-673-purchase-for-police-evidence-storage/article_44e9f00c-913d-4758-bee2-cf00d21d37dd.html (2026-06)
- D39. https://twistcms-shared.s3.us-west-2.amazonaws.com/meetings/104/agendas/5540.pdf (2026-01; URL matched to the Dixon item by date only, confirm before citing)
- D40. https://home.iape.org/features/headline-evidence-news/articles-evidence-news/entry/audit-utah-courts-don-t-adequately-secure-guns-drugs-other-evidence.html (date not shown)

---

## Appendix A: re-check ledger

### A.1 Numbers and top-15 sources

| S# | Claim | Old | Result | New | What the page says |
|---|---|---|---|---|---|
| S22 | Market about $1.08B in 2024 | R | CONFIRMED | R | "estimated at USD 1.08 billion in 2024" |
| S22 | Grows 11.9% a year to 2033 | R | CONFIRMED | R | "CAGR of 11.9% from 2025 to 2033" |
| S22 | Commercial/corporate offices largest segment 2024 (also s.1 row 2, s.4) | R | CONFIRMED | R | "commercial/corporate offices segment dominated the market in 2024" |
| - (Knowledge Sourcing) | $0.94B 2025 to $1.43B 2030 at 8.8% (file: not opened) | R | CONFIRMED | R | "from USD 940.555 million in 2025" / "USD 1,433.932 million in 2030" |
| S23 | $0.99B 2024 to $1.53B 2030 at 7.5%. Cited page HTTP 403, GlobeNewswire 403; read report publisher Arizton | R | CONFIRMED (via alternative) | R | Arizton: USD 990.49m (2024), USD 1.52 billion (2030), 7.50%. Search summary gives 1,528.9m |
| S24 | Smart locker $2.41B 2025 to $7.58B 2035 | R | CONFIRMED | R | "USD 2.41 Billion In 2025 To USD 7.58 Billion By 2035" (CAGR 12.14%) |
| S25 | Payback "within eight months" (s.1 row 1, top15 #3) | R | CONFIRMED (2017 page; example of 400 units, 20 parcels a day) | R | "a return on their investment within 8 months" |
| S25 | Renewal uplift up to 40% | R | NOT FOUND | DROP | No 40% or renewal figure on page |
| S25 | 2023 survey: 82% say a secure package matters | R | CHANGED | R | Undated "recent survey" on a 2017 page: 82% "very satisfied" or "extremely satisfied" |
| S28 | EY case: lockers reserved per day near desk | R | CONFIRMED | R | "reserve a locker wherever their workspace is for that day" |
| S29 | CBRE: cost-effective amenity (top15 #9). HTTP 403; regional mirrors not tried (same publisher); search summary only | R | NOT FOUND (unopenable) | DROP | Search summary places the cost wording on CBRE's Indonesia copy |
| S31 | Bournemouth IT SmartServe lockers, three sites, Feb 2026 | V | CONFIRMED | V | "collect and drop off IT equipment"; Talbot Campus, Gateway Building, Studland House |
| S32 | UNC student-union laptop locker, installed 2020. Cited page 404; its.unc.edu 403; search summary only | V | NOT FOUND (unopenable) | DROP | Search summary of its.unc.edu supports Aug 2020 install (not read) |
| S33 | UCL ID-card lockers (2019). HTTP 403; Contracts Finder alternative 403; search summary only | V | NOT FOUND (unopenable) | DROP | Search summary supports it (not read) |
| S35 | Guy's and St Thomas' with Boots: 114 lockers (s.1, s.4, top15 #2) | V | CONFIRMED | V | "114 smart lockers" (summary quote); SMS link to patient |
| S35 | Not all medicines suit lockers | V | CONFIRMED | V | "Not all medicines will be suitable for the lockers" |
| S36 | Dartmouth Hitchcock QR plus code lockers by discharge lounge | V | CONFIRMED | V | "down the hall from the discharge lounge" |
| S37 | Phoebe Putney staff pharmacy lockers, Oct 2025. Becker's 403; phoebehealth.com release 403 | R | NOT FOUND (unopenable) | DROP | Search summary: release dated 7 Oct 2025 (not read) |
| S38 | Groote Schuur pilot, Western Cape, Sep 2025. Listed URL did not show the content; /article/ URL of same story did | R | CONFIRMED | R | "At Groote Schuur Hospital and other pilot facilities, e-lockers are used" |
| S39 | 12.5% CAGR for prescription pickup lockers; item has date errors | R | CONFIRMED | R | "12.5% compound annual rate" (cites Market Research Intellect) |
| S39 | Open questions on off-site pharmacy permits and refrigeration | R | CONFIRMED | R | Page asks both questions |
| S40 | Pelebox over 70 communities (s.1 row 19, s.4, top15 #2) | R | CONFIRMED | V | "over 70 communities across southern Africa" |
| S40 | 56,000+ patients a month | R | CONFIRMED | V | "more than 56,000 patients every month" |
| S40 | OTP by SMS (s.1 row 19; s.6) | R | CHANGED | V | Page says phone number and "a one-timepin"; SMS is not stated (S41 does state SMS) |
| S41 | Eastern Cape health department lacked money for lockers (2024) | R | CONFIRMED | R | "doesn't have enough money to install and maintain smart lockers" |
| S42 | Collect & Go: Right ePharmacy with National DoH and Anova; USAID and Global Fund; OTP (s.1 row 19, top15 #2, #14) | R | CONFIRMED | R | "a one-time PIN" (funders and partners as claimed) |
| S44 | Happy Returns about 8,000 drop-off locations (s.1 row 5, s.4, top15 #8). ups.com "Access Denied" | R | CHANGED | R | 10,000 (FreightWaves, 21 Apr 2026; Supply Chain Dive, 22 Apr 2026) |
| S44 | 86% of shoppers choose drop-off (vendor claim). Cited page unopenable; alternatives do not state it | R | NOT FOUND | DROP | Search summary of UPS page shows 86% (not read) |
| S45 | InPost label-free locker returns (top15 #8). inpost.co.uk 403; read trade press | R | CONFIRMED (via alternative) | R | "scan their QR code at the locker and put the parcel inside" |
| S47 | Refrigerated lockers hold 2-4°C (vendor) | R | CONFIRMED (page uses °F; 36-40°F = 2.2-4.4°C) | V | "Refrigerated lockers hold 36 to 40°F" |
| S49 | $5,000 heated shelf to $15,000+ heated locker (s.1 row 7, s.4). Cited page has no prices; PMQ alternative 403 | R | NOT FOUND | DROP | Search summary attributes the figures to pmq.com/?p=66303 (not read) |
| S50 | "zero to 4000 lockers in two years" | R | CONFIRMED | R | "From zero to 4000 lockers on the ground in just 2 years" |
| S50 | 7,500+ lockers (vendor) (s.1 row 8, s.4, top15 #5) | R | CONFIRMED (conflicts with S51 ±10,000) | R | "7,500+" active lockers |
| S51 | France, Belgium, Netherlands; Spain and Portugal next, May 2025 | R | CONFIRMED; page also gives a larger count | R | "±10,000 locations across France, Belgium, and the Netherlands" |
| S52 | Jiji Safe Deal: payment held, seller arranges delivery, no locker option (s.1 row 8, s.4, top15 #5). jiji.ng 403; App Store listing does not mention Safe Deal | V | NOT FOUND (unopenable) | DROP | Search summary of Jiji FAQ supports payment hold and seller delivery (not read) |
| S54 | One library: 24/7 pickup rose 30% (vendor case) (s.1 row 9, s.4) | R | CHANGED | R | Carmel Clay Public Library: 30% increase in holds (not "24/7 pickup") after first locker |
| S55 | Emory Woodruff self-service holds 2024 as locker deployment (top15 #11). Cited blog returned empty | V | NOT FOUND on cited page. Search summary says the 2024 change is an open SHELF, not lockers | DROP (cite replacement) | not readable |
| S55 alt | Emory has 24/7 outdoor hold lockers (replacement source) | - | CONFIRMED | V | "A self-service locker kiosk" with "24/7 outdoor access" |
| S56 | HK ImmD passport/ID collection kiosks | V | CONFIRMED for travel documents; ID card is used to authenticate, collection of ID cards not shown | V | "Collect your new travel document" |
| S57 | KEBA KeCity Point ID handover terminal | R | CHANGED | V | KeCity Point is the all-round administration solution; the pick-up terminal is KeCity H10 |
| S59 | Smartbox lockers at a private Indian bank, OTP and log, Nov 2025 | R | CONFIRMED (paid press release; bank unnamed) | R | "Every pickup is logged in real time for compliance." |
| S60 | Nedbank 92,060 card parcels Jan-May 2022 (s.1, s.4, top15 #6). BusinessTech 403; read SA Today | R | CONFIRMED (via alternative) | R | "Nedbank delivered 92 060 card parcels via its locker facilities." |
| S61 | ICICI iBox self-service terminals. Cited page timed out; read the bank's own release | R | CONFIRMED (via alternative) | V | "Debit Card, Credit Card, cheque book and returned-cheques" |
| S62 | Tide Cleaners laundry lockers | R | CONFIRMED | V | "24 hour laundry drop-off and pick-up" |
| S63 | Highmark lockers integrated with CleanCloud POS, Aug 2025 (s.1 row 13, top15 #13) | R | CHANGED | V | "This non-integrated partnership enables operators to manage locker orders" |
| S63 set | About $575 per locker for 1-9 units (s.1 row 13, s.4) | R | CHANGED | R | ~$575 is for 5-9 lockers; form does not clearly name Highmark; crating extra |
| S64 | KeyNest 1,500+ locations (vendor) (s.1, s.4, top15 #10) | R | CONFIRMED (page also says 7,000+) | R | "Over 1500 key exchange locations nationwide"; also "over 7,000 public KeyNest Points" |
| S65 | Lockbox, key drop, concierge options (top15 #10) | R | CONFIRMED | R | "key drop at a nearby business, or concierge service" |
| S66 | Stasher with Quadient/Parcel Pending UK lockers, May 2025 (s.1 row 15, top15 #15) | V | CONFIRMED | V | "more than 1,640 Parcel Pending by Quadient smart lockers" |
| S66/S67 | Stasher 8,200-10,000+ points (s.4) | R | NOT FOUND; S67 gives another figure | DROP (use 6,300+) | Which?: "more than 6,300 'stashpoints' worldwide." |
| S67 set | Bounce from $6 per item per day | R | NOT FOUND | DROP | Which? shows €7.55 (£6.50) in Paris; Bounce blog shows small bags from £3.91 |
| S67 set | Stasher London from £1.49 per bag per day | R | CONFIRMED on a competitor's blog (not on S67); plus £0.99 fee | R | "base rate starts from £1.49, plus a £0.99 service fee" (summary wording) |
| S69 | Manned crib $65-80K a year (s.1 row 16, s.4) | R | CONFIRMED with variance | R | ROI table $65K-$80K; text says "$55K to $80K a year fully loaded" |
| S69 | Payback inside 9 months | R | CHANGED | R | "pay back inside 6 to 12 months on labor alone" |
| S70 | bpost 1,260+ lockers installed in 2024 | V | CHANGED | V | 365 installed in 2024; active base 1,260: "drove the active installed parcel locker base up to 1260" |
| S70 | 1,200 more planned for 2025 (s.4 words it as done: "+1,200 lockers in 2025") | V | CONFIRMED as a plan only | V | More than 1,200 new installations planned, to about 2,500 |
| S71 | Royal Mail about 45,000 out-of-home points by 2030 | R | CONFIRMED | R | "to 45,000 locations by 2030" (lockers, shops and postboxes together) |
| S71 | Doubling its locker rollout | R | CHANGED | R | Near-doubling applies to all out-of-home points; lockers: "Accelerating the rollout of parcel lockers" |
| S72 | Posti about 2,200 lockers | V | CONFIRMED | V | "around 1,100 service points and almost 2,200 parcel lockers" |
| S72 | +500 in 2025 | V | CHANGED (minor) | V | "nearly 500 new or expanded parcel lockers" |
| S73 | PostNL about 1,600 in 2025 | V | CHANGED | V | About 1,100 operating, plan to add 500+ in 2025: "More than 500 additional parcel lockers" |
| S74 | NIPOST with SmartParcel (s.1 row 17, s.4, top15 #1). Guardian 403; read IT Edge News | R | CONFIRMED (partnership, via alternative; current status unknown) | R | "SmartParcel currently has location partnership with NIPOST" |
| S74 set | Courier Guy about 2,200-2,500 lockers (LinkedIn) | R | CONFIRMED (better source; sum is derived) | R | About 1,200 battery plus about 1,200 grid lockers |
| S75 | Nigerian lockers may cluster in gentrified areas. TechCabal 403; read BrandSpur copy | R | CONFIRMED (via alternative) | R | "deployed in mostly-gentrified areas" |
| S76 | Fez Safe Lockers in Lagos, site update Apr 2025 | R | CONFIRMED | R | Circle Mall, Lekki; "Last updated: April 30, 2025" |
| S76 | Fez lockers launched Jan 2024 | R | NOT FOUND | DROP | Page gives no launch month |
| S77 | Kenya: 28.7% of online shoppers collect from pickup points (s.1 row 20, s.4). Article cut off by paywall on both Standard domains | R | NOT FOUND on readable page | DROP | Search snippet shows 28.7% on this article (not read) |
| S77 | Chui locker network in Nairobi (s.1 row 20, top15 #1) | R | NOT FOUND on readable page | DROP | Search snippet mentions Chui lockers (not read) |
| S78 | Jumia JForce agents and rural pickup stations (top15 #14). TechCabal 403; read Jumia Group | R | CONFIRMED (via alternative) | V | Network grew "from 220 to 300 stations" by Dec 2024; about 25,000 agents |
| S79 | India kirana shops as delivery nodes (UPU) | R | CONFIRMED (via ElasticRun model) | V | "nodes of a tech-enabled, hyperlocal delivery network" |
| S85 | DPD joined Cleveron Collect.Net (s.1 row 18, top15 #1). Cleveron page 404; PPTI 403 | R | NOT FOUND on cited page | DROP | Search summary says DPD joined in Dec 2017 (not read; stale) |

### A.2 Agent claims

| S# | Claim | Old | New | Result |
|---|---|---|---|---|
| S1 | Stripe and OpenAI co-developed ACP | untagged | V | CONFIRMED (Meta now also listed as maintainer) [A2] |
| S2 | Instant Checkout in ChatGPT is deployed | untagged (Deployed) | V | CHANGED: launched 2025-09-29, de-emphasised 2026-03-24 |
| S3 | Session has items, fulfilment, payment; `fulfillment_options` with costs; chosen `fulfillment_option_id` | V/R | V | CHANGED: URL 404; now `selected_fulfillment_options[]` with `option_id` [A1] |
| S3, S4 | ACP models a single shipping address and one selected option | V/R | V | CHANGED: wrong for 2026-01-30 onward |
| S4 | Adyen describes the same ACP fulfilment model | V/R | V | NOT FOUND in the portion read |
| none | Locker option needs place id and slot that an address lacks | I | V/I | CHANGED: ACP has `location` and `pickup_type:"locker"` but no place id in the option; `location_id` sits on the group |
| S5 | UCP "coming soon" in some pages | untagged (Announced/early) | V | CONFIRMED for the food page only; UCP itself released [A5] |
| S6 | Capability declaration and negotiation | untagged | V | CONFIRMED |
| S5, S7 | REST and MCP bindings; food ordering with pickup and delivery | untagged | V | Bindings CONFIRMED in spec repo (S7 does not say it); food capability is draft, not in 2026-08-25 |
| none | UCP fulfilment extensible, so a locker extension is possible | I | V | CONFIRMED: an open proposal does exactly that [A6] |
| S8 | A2A 150+ organisations, April 2026 | untagged (Deployed) | V | CONFIRMED |
| S8 | AP2 60+ financial organisations; announced/early | untagged | V | CONFIRMED count; CHANGED status context: v0.2 released, moved to FIDO [A8, A9] |
| S8 | UCP works with the AP2 mandates extension (consent evidence) | untagged | V | CONFIRMED |
| none | Mandate pattern is the model for delegated pickup | I | I | NOT FOUND in AP2: no pickup or proxy scope |
| S9 | Visa announced April 2025, extended with Agent Score, Agentic Directory | untagged | V | CONFIRMED; extension dated 2026-06-10, availability not stated |
| S10 | Mastercard US holiday 2025, global to follow | untagged | R | unopenable (403); R sources support the plan, completion NOT FOUND |
| S11 | Visa and Mastercard April 2025 announcements | untagged | V | CONFIRMED |
| S12 | Both networks use Web Bot Auth | untagged | V | CONFIRMED (Cloudflare's statement) |
| S13 | x402 Foundation Sept 2025, Cloudflare and Coinbase | untagged | V | CONFIRMED |
| S14 | Under Linux Foundation April 2026; Coinbase usage claims | untagged | V (press) | CONFIRMED as reported |
| S15 | 2026-07-28 revision: OAuth 2.1 resource servers, RFC 9728; date unclear | untagged | V | CHANGED: date is 2026-07-28; requirement predates it; authorization optional |
| S16 | MCP enterprise changes | untagged | - | unopenable (bot gate) |
| S17 | MCP moved to AAIF Dec 2025 | untagged | V | CONFIRMED (2025-12-09) |
| S18 | Shippo MCP: rates, labels, tracking | untagged | V | CONFIRMED |
| S19 | AfterShip MCP: tracking, returns | untagged | - | unopenable (403) |
| S20 | ShippyPro MCP coming soon | untagged | V | CONFIRMED |
| none | ParcelsApp and community logistics servers | untagged | - | not re-checked |
| S21 | AI traffic up 693%, clicks not purchases | untagged | V | CONFIRMED (693.4%); newer: +91% Cyber Monday 2026 |
| none | No agent-facing locker API or MCP found | limits note | R | CHANGED: unofficial InPost MCP servers exist; no official one found |
| none | Nothing exposes live availability to agents (implied by "what an agent needs") | I | V/R | CHANGED in part: InPost public data has coarse per-size availability; DHL reportedly too; no protocol carries it |
| none | UCP `Location` mirrors "declare and negotiate" for `/.well-known/` discovery (S6) | I | V | CONFIRMED that ACP and UCP both use well-known discovery |
