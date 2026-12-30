# Research 16: seller verification dossier

Compiled 2026-12-24 for the authors of the seller approval step. Desk research on public pages; no account was created and no interface was called. Not legal advice.

**Every source was read on 2026-12-24.** Ids such as L1 resolve to addresses in section 13. "R04", "R06" and "R11" are earlier reports in this folder; their findings are cited, not repeated.

| Grade | Meaning |
|---|---|
| **P** | Primary: law, regulator, or the provider's own page or document, read directly |
| **S** | Secondary: news, guide, vendor claim about someone else |
| **Summary** | Seen only in a search engine's summary; the page was not opened. Weaker than S |
| **Inferred** | Our reasoning from the sources named |
| **Proposal** | A design choice or number of ours. No source sets it |
| **Not found** | Searched, no source located |

## 0. What changes the build

1. **No anti-money-laundering identity duty was found for a platform that takes only its own fee.** Couriers and marketplaces are not on the statutory list. Moving money or value for others would change that. [L1 P; Inferred]
2. **The courier licence is what requires checking sellers.** The licensee must register customers, capture and verify sender and recipient details, have contents declared before acceptance, and verify contents. [C1, C2 P]
3. **One number can replace a document upload for most sellers.** Safaricom's interface says whether a phone number is registered to a given ID number, for KES 4.50 or less. KRA's interface returns the tax PIN and name for an ID number, currently free to approved developers. [V1, V3, V5 P] Both need approval first.
4. **Sellers who trade online need a KRA PIN by law.** No duty on the platform to collect or report it was found. [T1 P]
5. **An M-Pesa payment does not prove who the payer is.** The payment prompt returns no name, and the name lookup hides all but the first name. [R11 s. 1.3; V2 P]
6. **Approval does not replace checking the goods.** Contents must be verified at acceptance, and sealed parcels may be opened only in listed cases. An unattended locker drop does neither. [C1 cond. 8, 9 P; Inferred]
7. **The new courier regulations were still a draft on 15 September 2026.** This contradicts press reports of a 20 September start, repeated in R06 and R11. [C3 P]
8. **Two repository documents disagree.** `docs/domain/state-machines.md` section 15 makes a seller active on phone verification alone; the brief for this work says only an approved seller may book. Section 8 offers one rule that serves both.

## 1. Legal duties on the platform

### 1.1 Anti-money-laundering law

| Fact | Source | Grade |
|---|---|---|
| Identity checks and suspicious-transaction reports are duties of a "reporting institution": a financial institution or a designated non-financial business or profession | L1 ss. 2, 44, 45 (2023 revision) | P |
| The designated list is: casinos, real estate agencies, dealers in precious metals and stones, accountants, non-governmental organisations, trust and company service providers, and independent lawyers and notaries | L1 s. 2 | P |
| The Cabinet Secretary may add other businesses | L1 s. 2 | P |
| The Financial Reporting Centre now also lists virtual asset providers. Its pages name no courier, delivery or marketplace business | L2 | P |
| "Financial institution" includes anyone whose business is "transferring of funds or value, by any means" | L1 s. 2 | P |
| A 2025 amendment Act changed the section 2 definitions; the change listed for this section concerns dealers in precious stones and metals | L3 | Summary |
| Handling property that one "ought reasonably to have known" is proceeds of crime is an offence for **any** person. A company faces a fine of up to KES 25 million or the property's value, whichever is higher | L1 ss. 3, 4, 16 | P |

**Reading [Inferred]:** collecting only our own fee keeps the platform outside the list. Holding pay-on-delivery money, or knowingly carrying cash for others, moves towards "transferring of funds or value". That supports ADR 0003 and a total ban on cash in parcels. The offences in the last row still apply, so warnings must be acted on and recorded.

### 1.2 Courier licence conditions

The Authority's July 2026 licence templates for National Courier and Courier Hailing match on the points below except where noted.

| Duty | Condition | Grade |
|---|---|---|
| Register customers; capture and **verify** sender and recipient details | 2.2 [C1, C2] | P |
| Sender declares contents **before** acceptance; a mechanism verifies them during acceptance | 8.1-8.3 [C1, C2] | P |
| Do not handle prohibited items except as the prescribed schedule allows. Display the schedule at outlets, and on the platform for Hailing | 8.5-8.7 [C1]; 8.5-8.6 [C2] | P |
| Cooperate with revenue, security, aviation and police agencies | 8.5 [C1]; 8.4 [C2] | P |
| Open an item only if it cannot otherwise be delivered or returned, if prohibited goods are suspected, or if revenue officials order it. Two staff present, with a report and a confidential register | 9 [C1] | P |
| Keep records of all articles handled; give them to the Authority or a competent agency on request | 1.3 [C1] | P |
| Keep billing records at least five years | 5.5 [C1] | P |
| Keep information records about operations at least five years from creation, for the Authority or law enforcement | 21.2 [C1, C2] | P |
| Serve anyone who asks, without discrimination | 2.1, 18 [C1] | P |
| Staff and agents comply with the Data Protection Act; send the Authority evidence of data protection procedures within 180 days | 6.2, 6.4 [C1] | P |

- **What "verify" means is not defined** in either template. [C1, C2 P]
- The five-year rule probably covers parcel and sender records, since they are records of operations. The condition does not list them. [Inferred]
- Refusals need a published reason applied equally to everyone, because of the duty to serve. [Inferred]
- These duties bind the **licensee**. Which class this platform needs is still open (R11 s. 6.1).

**Status of the regulations**

| Fact | Source | Grade |
|---|---|---|
| The 2010 regulations require a contents declaration, "where applicable", before acceptance. They contain no identity check | C4 reg. 11 | P |
| The Ministry scheduled a validation meeting on the "revised **draft**" Postal and Courier Regulations, 2026 for 15 September 2026 | C3 | P |
| Press reports said new rules start on 20 September 2026, require both parties' identities to be verified, and carry fines up to KES 1 million or six months in prison | C5, C6 | S |
| The Gazette of 21 August 2026 published licence conditions for the revised market structure | C7 | Summary |
| A gazetted final text or legal notice number for the 2026 regulations | - | Not found |

The press probably described the licence conditions: 21 August plus 30 days is 20 September. [Inferred] Build to the licence conditions and treat the draft as likely to follow.

### 1.3 Consumer protection

| Fact | Source | Grade |
|---|---|---|
| "Supplier" covers anyone in the business of supplying goods or services, and an agent of the supplier | L4 s. 2 | P |
| In an internet agreement the supplier must disclose prescribed information, let the consumer accept or decline and correct errors, and deliver a copy | L4 ss. 31, 32 | P |
| A duty on a delivery platform to verify a seller's identity | L4, by search of the text | Not found |

A platform that looks like the seller risks being treated as the supplier's agent. State the seller's name on the parcel page and in messages. [Inferred]

### 1.4 Tax

| Fact | Source | Grade |
|---|---|---|
| "Carrying out business over the internet or an electronic network including through a digital marketplace" is on the list of transactions needing a PIN | T1 First Schedule item 14 (2026 text) | P |
| A person must state their PIN on documentation required for a listed transaction. Using another person's PIN counts as using a false PIN | T1 ss. 13, 91 | P |
| Registering an M-Pesa pay bill or till also requires a PIN | T1 First Schedule item 13 | P |
| KRA may ask another authority to intervene when a person **providing services** online or through a digital marketplace has not met tax obligations | T1 s. 96A | P |
| A sole proprietor uses their own individual PIN | T2 | P |
| Tax documents are kept five years from the end of the reporting period | T1 s. 23 | P |
| A duty on a domestic platform to verify sellers' PINs, or to file a return listing its sellers | T1, T3 | Not found |

- The PIN duty falls on the seller. Whether our sign-up form is "documentation required" for item 14 is a question for counsel.
- Our own invoice for each fee must be electronic (R04 s. 7.2), which is a separate reason to hold a business seller's PIN.

### 1.5 Data Protection Act 2019 and its regulations

| Topic | Rule | Source | Grade |
|---|---|---|---|
| Lawful basis | Consent, or necessity for a contract or steps before one, a legal obligation, or legitimate interests, among others | D1 s. 30 | P |
| Minimisation | Data must be adequate, relevant and limited to what is necessary | D1 s. 25(d) | P |
| Sensitive data | Includes biometric data, sex, family details, ethnic social origin and property details. **ID numbers and tax numbers are not listed** | D1 s. 2 | P |
| Grounds for sensitive data | Narrower. They include legal claims, and carrying out obligations or exercising rights of the controller or the person | D1 ss. 44, 45 | P |
| Facial checks | Facial geometry counts as biometric. If consent is the ground, it must be separate from general terms, withdrawable, and come with another way to get the service | D3 | P |
| Impact assessment | Required before processing sensitive or biometric data, large-scale processing, or automated decisions with significant effect | D2 reg. 49 | P |
| Automated decisions | Allowed where necessary for a contract, but the person must be told in writing and may ask for reconsideration | D1 s. 35 | P |
| Retention | Only as long as reasonably necessary. A written schedule must state purpose, period, audit and action after audit | D1 s. 39; D2 reg. 19 | P |
| Transfer abroad | Needs safeguards or a listed ground. Sensitive data also needs the person's consent | D1 ss. 48, 49 | P |
| Local storage | Mandatory only for listed state-interest purposes. Private seller checks are not named | D2 reg. 26 | P; application Inferred |
| Breach | Tell the Commissioner within 72 hours where there is a real risk of harm. A processor tells the controller within 48 hours where practicable. Tell the person unless safeguards such as encryption were applied | D1 s. 43 | P |
| What counts as harmful | An identifier together with a listed class. The classes include income from selling goods, bank account numbers and payments received | D2 reg. 37, Second Schedule | P (one line of our copy is partly illegible) |
| Penalties | Up to KES 5 million or 1% of turnover, **whichever is lower**. General offence: up to KES 3 million or ten years | D1 ss. 63, 73 | P |
| Registration as a controller | Register regardless of size | R11 s. 6.2 | see R11 |

**What this means for the design [Inferred]**

- **An ID photo is riskier than an ID number.** The card shows sex and birth details, so storing it probably means storing sensitive data and doing an impact assessment.
- Rely on contract steps and legal obligation for level 1, not consent. Use consent only for an optional facial check.
- Complete an impact assessment before launch: automatic approval and large-scale processing may each require one. [D2 reg. 49 P; application Inferred]
- Keep images in Kenya, or obtain consent and record the safeguards.
- A ruling reported from 2025 found that demanding three months of M-Pesa statements to close an account breached minimisation. [D4 S] Do not ask sellers for statements.
- A ruling on copying ID cards for merchant sign-up: **Not found**.

## 2. Identifiers

| Identifier | Shape to accept | Source | Grade |
|---|---|---|---|
| National ID and Maisha card | `^[0-9]{1,9}$` | V6 | S (vendor's rule) |
| Maisha Namba | Sources conflict: the ID number itself, nine digits, or a separate 14-digit number | V7; V8; V9 | S; S; Summary |
| Alien ID | `^[0-9]{6,9}$` | V6 | S (vendor) |
| Passport | `^[A-Z0-9]{7,9}$` | V6 | S (vendor) |
| KRA PIN | `A` or `P`, nine digits, one letter | V4 | P |
| Company, business name, partnership | `PVT-...`, `BN-...`, older `CPR/...` and others | R11 s. 4.2; V10 | S |
| County business permit | No common number format | - | Not found |

**What the format alone can tell you**

- Whether it was mistyped in an obvious way. No published check digit was found for any of them (R11 s. 4).
- For a PIN, `A` is an individual and `P` a non-individual. Sole traders have `A`, so a business may hold either. [R11 s. 4.1; T2 P]
- Never whether the number exists, is current, or belongs to the person typing it.

**Handling**

- R11 suggested 6 to 9 digits for national IDs. Accept 1 to 9, and warn below 7. [Proposal, from V6]
- If someone types 14 digits, say "use the ID number on the front of your card".
- Card expiry for the Maisha card: **Not found** in a readable official source. Take the date from the card, if it shows one, into `document.expires_on`.
- A permit is issued by a county to trade "from a particular place", usually for one calendar year. [V11 S] It suits a shop, not a person selling from home, so do not require it.
- An individual trading under a name other than their own surname, forenames or initials must register that name. [L5 Summary] Many social sellers will not have done so. Record the trading name and tell them, but do not block the first parcel. [Proposal]

## 3. Verification services

### 3.1 Government and Safaricom interfaces

| Service | What it answers | Who may use it | Cost | Grade |
|---|---|---|---|---|
| **KRA PIN Checker by ID** [V3] | Give an ID number; get the PIN and taxpayer name. Also has a company type | Approved developers and businesses [V5]; KRA vets users and can revoke access at will [V12] | "Currently free"; KRA may add charges [V5] | P |
| **KRA PIN Checker by PIN** [V4] | Name, individual or not, and status: active, suspended, cancelled, stopped | As above | As above | P |
| **Safaricom Mobile Number Validation** [V1] | Whether a phone number is registered to a given national ID, military ID or passport. Answers true or false only | Commercial agreement and a live pay bill or till. Listed audience: finance, fintech, lenders, insurers, gaming, integrators and developers | KES 4.50 a call up to 200,000 a month, falling to 3.15 | P |
| **Safaricom Age on Network** [V13] | SIM registration date, or a message that it is older than a year | Commercial agreement | KES 4.00 a call up to 200,000 a month, before VAT | P |
| **Safaricom B2B Hakikisha** [V14] | Registered name of a till or pay bill | Live pay bill or till | None stated | P |
| **Population registry**, direct [V15] | Record for an ID number | Private-company eligibility not confirmed | KES 50,000 connection plus KES 20 a check | Summary; the site failed its certificate check |
| **Company search (CR12)** [V16] | Official record of a company | Ordered through eCitizen | KES 650 in one row, 600 in another | P (page contradicts itself) |
| **Business name search (CR13)** [V16] | Official record of a business name | As above | KES 250 in one row, 200 in another | P (same) |
| Registry interface or bulk checks | - | - | - | Not found |

- Safaricom's check covers Safaricom numbers only. An equivalent from Airtel or Telkom: **Not found**.
- KRA requires that data be deleted when access ends, breaches be reported to it, and data be used only for approved purposes. [V12 P] Describe seller checks in the application.
- KRA's published sandbox addresses are documented; production access was not tested.

### 3.2 Commercial providers

| Provider | Kenyan checks | Published price | Licensing or source claims | Grade |
|---|---|---|---|---|
| **Smile ID** | National ID, alien ID, passport, PIN by ID, PIN details. ID checks can return name, birth date, gender, address and photo [V6] | None; the price page leads to sales | Says it reaches the population registry, eCitizen and the business registry [V17]. No Kenyan data protection registration stated on pages read | P for its own documents |
| **Dojah** | National ID, passport, PIN status and name, business lookup with partners and shares [V18] | "As low as $0.06" a call, not specific to Kenya [V19] | Says "national database" and "immigration database". No licence stated | P for its own documents |
| **Spinmobile** | National ID through the population registry, alien ID, phone to ID, PIN, face match [V20] | None ("Book a demo") | Claims Data Protection Act compliance; no registration number shown | P for its own documents |
| **Prembly** | Page did not render | - | - | Not read |
| **Metropol** | A licensed credit bureau; no ID lookup listed [V21] | None | Regulated by the Central Bank | P |

A specific licence for identity-verification providers in Kenya: **Not found**. Ask each for its data protection registration certificate, a written statement of its right to query each database, storage location, and retention. Prefer calls that return a match or a name over ones that return a photo and home address.

### 3.3 Recommended route

For a Kenyan with a Safaricom line, in this order [Proposal]:

1. The seller enters a phone code. This proves control of the number.
2. The seller types an ID number. Safaricom confirms that the number is registered to that ID.
3. KRA returns the PIN and name for that ID. The seller confirms the PIN; the name is compared with the one typed.
4. KRA's second check confirms the PIN is active.

The provider charges are about KES 8.50 a seller with the SIM-age check, or KES 4.50 without. For 1,000 sellers that is KES 4,500 to 8,500 before tax. [Inferred from V1, V13, V5] Anyone who cannot pass goes to a person with an ID photo, or shows the ID at a staffed point. They are not refused.

**Limits of this route:** a stolen ID with a SIM registered to it passes. That is why limits start low (section 8).

## 4. Mobile-money names as a signal

| Question | Finding | Source | Grade |
|---|---|---|---|
| Does the payment prompt return the payer's name? | No. The callback has amount, receipt, date and phone number | R11 s. 1.3 | P there |
| Does a pay bill payment? | It has name fields that may be empty, and a masked phone number | R11 s. 1.8 | P there |
| Can we look up a person's name? | "B2C Hakikisha" returns the first name and masks the others | V2 | P |
| For what purpose? | Checking the recipient **before a payout**. It needs Safaricom's approval and a reciprocal contract | V2 | P |
| Is masking increasing? | Person-to-person masking was to start on 24 March 2026, showing two names and a masked number. Merchant masking was to follow | M1 | S |
| What will a merchant see of the name? | Sources conflict; one article contradicts itself | M2 | S |
| Airtel Money: payer's name, or a name check for merchants | Nothing usable for Kenya | - | Not found |
| Is using a payment name for verification permitted? | No term allowing or forbidding it was located. The lookup's stated purpose is payouts, and data law bars use incompatible with the purpose of collection | V2; D1 s. 25(c) | P; conclusion Inferred |

**Recommendation:** do not build verification on payment names. Use Mobile Number Validation, which is sold for onboarding and answers yes or no. A name that arrives with a payment may help a reviewer who already has a doubt; a difference alone proves little, because family and staff often pay. For a seller's own till, B2B Hakikisha can confirm that `default_till` carries the seller's name before it is shown to recipients. [Proposal]

## 5. What comparable platforms ask

| Platform | At sign-up | When more is asked | Grade |
|---|---|---|---|
| **Jumia Kenya** [K1] | Individual: national ID copy, PIN and certificate image. Company: CR12 or CR13, ID, PIN, incorporation certificate. Proof of a payout account in the same name | No tiers published. A guide claims review takes 2 to 5 business days [K2 S] | P |
| **Paystack Kenya** [K3, K4] | Starter: national ID or passport, plus a personal bank or mobile money account. Names must match | **At KES 600,000 collected in total, payments stop** until upgraded. A sole trader then adds the registration certificate and PIN; a company adds CR12 and incorporation certificate | P |
| **Jiji Kenya** [K5, K6] | ID documents "upon the Administrator's request" | The verified badge needs an ID matched to a selfie, and an active paid package | P |
| **Kilimall** [K7] | Phone code, company name, certificate, licence, bank account | Not stated | S, 2021 |
| **Pickup Mtaani** [K8] | Terms name no identity check for senders; packages carry the sender's name and phone. **Receivers** show an ID or passport | Not stated | P |
| **Jumia Uganda** [K9] | National ID and tax card for individuals; verification in 2 to 3 business days | Not stated | Summary |
| **Shiprocket (India)**, the nearest courier platform with a published process [K10, K11] | A one-time check that "enables" shipping. Automatic by code, or two documents by hand in 2 to 3 business days | Not stated | P |
| **US marketplaces, by law** [K12] | - | At 200 sales **and** USD 5,000 in 12 months: collect bank, tax and contact details within 10 days, verify within 10 more, suspend those who do not answer | P |

**What transfers**

- Paystack is the clearest tier model: light entry, one number the seller can see, and a hard stop. Copy the first two, and warn well before the stop.
- No Kenyan courier was found publishing tiers by parcel volume or value.
- Tiers for Tanzania or Rwanda, and rules for SafeBoda business accounts: **Not found**.

**What sellers complain about**

- Direct evidence about verification complaints is thin. No official page or app review we read mentioned it.
- App reviews of Pickup Mtaani are mostly about app faults, late delivery, silence from support and slow payout (R06 s. R9).
- Jiji lists its rejection reasons: ID not in the database, selfie not matching, or a wrong number. [K5 P] Each needs a clear message and a second route here.
- A competitor's blog says marketplace suspensions are often unexplained and take weeks to resolve. [K13 Summary, biased source]

Ask about this in the field interviews in R06 section R8.1.

## 6. Prohibited and restricted goods

### 6.1 The lists

| Goods | Rule found | Source | Grade | Recommended rule |
|---|---|---|---|---|
| Explosives, inflammable, dangerous, noxious or injurious items; unprotected sharp instruments | Prohibited by post | C4 reg. 11(2)(a) | P | Refuse |
| Anything prohibited by another law, or restricted and sent outside that restriction | Prohibited by post | C4 reg. 11(2)(b) | P | Refuse |
| Counterfeits | Prohibited by post | C4 reg. 11(2)(l) | P | Refuse |
| Live creatures except listed insects | Prohibited by post | C4 reg. 11(2)(n) | P | Refuse |
| Animal trophies; indecent material; illegal betting and lottery items | On the regulator's consumer list | C8 | P | Refuse |
| Wildlife products | Possession or dealing without a permit is an offence | G1 | Summary | Refuse |
| Dangerous drugs | Only insured, for medical or scientific purposes | C4 First Schedule | P | Refuse |
| Flammable liquids | Only within a flash-point range, up to one litre | C4 First Schedule | P | Refuse |
| Firearms and illicit drugs | Licensees must take reasonable steps against trafficking | C4 reg. 12 | P | Refuse and report |
| **Cash** | Paper money only by registered or insured post | C4 First Schedule | P | Refuse, also because of section 1.1 |
| Jewellery and valuables | Only registered or insured | C4 First Schedule | P | Refuse until insured service exists |
| **Medicines** | A pharmacy must be licensed, and every digital channel registered with the Board; third-party platforms must show the pharmacy's details. Named prescription medicines may not be displayed publicly | G2 | S | Refuse at launch |
| Antibiotics by motorcycle | Minister announced a **planned** ban in July 2026 | G3 | S | Refuse |
| **Alcohol** | On 9 November 2026 the High Court suspended online sale and delivery in Nairobi unless licensing and age checks are met; delivery staff must check age. Next date was 18 November; outcome Not found | G4 | S | Refuse at launch |
| Alcohol, pending Bill | Would ban sale through online platforms, couriers and home delivery | G4 | S | Same |
| Tobacco and vapes | Summaries conflict on whether online sale is banned | G5 | Summary | Refuse until counsel answers |
| Lithium batteries | Classed as dangerous goods by a courier | G6 | Summary | Allow inside a device by road; refuse loose or damaged ones, and all by air without a specialist carrier |
| Perishables | Allowed only with a written policy filed with the Authority 30 days before use | C1 cond. 10.3-10.4 | P | Refuse at launch |

Pickup Mtaani also refuses food, flowers, bulky goods and electronics such as phones, laptops and televisions. [K8 P] A rule covering dangerous goods in domestic road parcels: **Not found**.

### 6.2 Liability

| Point | Source | Grade |
|---|---|---|
| A sender who posts prohibited items faces a fine up to KES 300,000 or one year in prison | C4 reg. 11(4) | P |
| Compensation may be refused if the item was prohibited or not declared, or the sender lied about it | C1 cond. 13.6 | P |
| Breaking a licence condition can bring penalties. Deliberateness, duration, cooperation and remedial steps are weighed | C1 term 9 | P |
| Drug law provides for forfeiture of conveyances | G7 | Summary |
| Whether an innocent courier has a defence under drug, wildlife or firearms law | - | Not found; ask counsel |

### 6.3 What is expected in practice

1. **At approval:** the seller picks the kinds of goods they sell and accepts the current prohibited list.
2. **At each booking:** a plain contents description, declared value, and confirmation against the list. "Goods", "parcel" and similar words are refused.
3. **At acceptance:** staff see the contents **before** sealing. This satisfies the checking duty without opening a sealed parcel. [Inferred from C1 cond. 8, 9]
4. **First parcels go through a staffed point.** We suggest three. [Proposal] In Siaya in 2024 a sender reportedly abandoned a cannabis parcel when the courier's agent began inspecting it. [G8 Summary]
5. **On suspicion:** hold, do not return it, two staff present, record in a restricted register, call the police.

How a locker drop without staff can meet condition 8.2 is unresolved. Ask the Authority before offering it to new sellers.

## 7. Fraud by fake sellers

| Pattern | Evidence | Grade |
|---|---|---|
| **Stolen identities used to open seller accounts, then goods swapped** | Ruiru, January 2025: a suspect was found with 96 original IDs. Police say he opened online accounts with them, advertised foldable phones and handed over dummies | F1 S |
| Bulk ID and SIM collections | Molo: six suspects, 2,464 ID cards and 3,000 SIM cards | F2 Summary |
| Someone else's valid ID number | A vendor's 2023 Kenyan data: about 55% of fraud cases were a face not matching the ID, 35% photo-of-a-photo selfies, 11% fraudulent IDs | F3 S (vendor sells the remedy) |
| Seller scams | TransUnion, June 2026: third-party seller scams were the leading cause of reported digital fraud losses in Kenya | F4 Summary |
| Empty or wrong parcels | No documented Kenyan case of a seller sending empty parcels through a courier. A Malaysian case involved courier **employees** (R07 notes) | Not found |
| Claims fraud by sellers against Kenyan couriers | - | Not found |
| Short-lived accounts with false documents shipping junk through aggregators | An Indian consumer blog | F5 Summary |

**Controls.** No independent measurement showing that any control works for a delivery platform was found. The table states what supports each one.

| Control | Aimed at | Support |
|---|---|---|
| Phone registered to the ID [V1] | Borrowed ID numbers | Sold for fraud prevention by the provider; P for function, no measured effect |
| Face match with liveness | Stolen ID cards | F3, vendor data |
| One organisation per PIN; one ID number across organisations | Many accounts by one person | Inferred from F1 |
| Low starting limits that rise with delivered parcels | Quick theft and disappearance | Used by Paystack [K3 P]; effect Inferred |
| Contents seen before sealing; weight and photo at acceptance | Empty and swapped parcels, false claims | One guide argues constant weight at each scan shows contents did not change [F6 Summary] |
| Compensation capped, and paid only on proof of value and an undisputed acceptance record | Claims fraud | Pickup Mtaani caps a claim at KES 2,000 and takes notice within 10 days [K8 P] |
| Recipient reports weighted by delivered parcels, not raw count | Swapped goods | Proposal |
| Collection of information then suspension for silence | Untraceable high-volume sellers | K12 P, a legal model |

## 8. Recommended scheme

All numbers are **proposals**, to be held as settings and changed with evidence. They start from the launch plan of 1,000 sellers and 5,000 parcels a day, about five each a day (ADR 0016).

### 8.1 Levels

| `kyc_level` | Name | What is needed | May do | Starting limits |
|---|---|---|---|---|
| **0** | Registered | Phone code, name, individual or business | Prices, address book, draft parcels. **Cannot book** | None |
| **1** | Starter | ID number matched to the phone; KRA PIN active and name matching; goods categories; seller agreement and prohibited list accepted | Book; first three parcels through a staffed point | 10 a day; 100 in 30 days; declared value KES 10,000 each; 20 undelivered at once |
| **2** | Verified | Level 1, plus ID document checked against the person (by staff at a point, or an optional face match), plus 30 days and 30 delivered parcels without a proven serious case | Locker drop, if the Authority accepts it | 50 a day; 1,000 in 30 days; KES 50,000 each |
| **3** | Business | Registration number, official search result, business PIN, proof that the contact may act, ID check of that contact | Agreed volumes, staff accounts, interface access | By agreement |

- **A business starts at level 1 too.** Its contact person passes the ID check and the business's PIN is checked. An unregistered trader is an `individual` with a trading name.
- **Without a Safaricom line, or with an alien ID, passport or failed match:** ID photo to a reviewer, or show the ID at a staffed point. Same limits.
- **Show progress.** Display use against each limit, warn at 80%, and say exactly what raises it. Do not stop parcels already booked.
- **Urgent increase:** a reviewer may raise one limit for 30 days with a reason.

### 8.2 One activation rule

Keep "only an `active` organisation may book" and make level 1 approval quick:

- All checks clean: approve automatically, tell the seller, and sample some for later review.
- Anything unclear: a person decides within one working day.
- **Never refuse automatically.** This stays clear of section 35 disputes. [Inferred from D1]
- Provider down: queue the check and tell the seller. Do not activate on a missing answer.

This changes one sentence in `state-machines.md` section 15, from "active on phone verification" to "active on level 1".

### 8.3 What triggers a new check

| Trigger | Action |
|---|---|
| Phone, PIN, legal name, legal type or payout till changes | Repeat the affected check; hold new bookings only when phone and PIN both change |
| PIN no longer active at a yearly check | 14 days to fix, then back to level 0 rights |
| ID or registration document expires | Ask 30 days before; drop to level 1 limits on expiry |
| No parcels for 12 months | Repeat level 1 |
| Volume three times the 30-day average, or value far above the category | Reviewer looks; the current limit stays |
| Same ID, PIN, device or till on another organisation | Reviewer looks before either gets higher limits |
| Three serious recipient reports, or more than 2% of delivered parcels over at least 50 | Reviewer looks; may suspend with a stated reason |
| Prohibited goods found | Suspend at once, preserve evidence, reviewer decides |

### 8.4 Mapping to the model

| Model element | Use |
|---|---|
| `organisation.status` | `pending` is level 0; `active` is level 1 or higher; `suspended` always carries a reason |
| `organisation.kyc_level` | 0 to 3 as above. Drops only by command, with an audit entry |
| `organisation.limits` | Suggested keys: `parcels_per_day`, `parcels_per_30_days`, `declared_value_max`, `open_parcels_max`, `compensation_max`, `cod_expected_max`. Hold defaults per level in `setting`; keep only exceptions here, with an end date |
| `organisation.tax_id_*` | The KRA PIN |
| `document` | Images only where a person must look. Kind `kyc` |
| `compliance_record` | The outcome of a check and when it lapses |
| `parcel.contents`, `declared_value`, `prohibited_ack_at` | The declaration for each parcel |

**What the model lacks**

| Gap | Suggested field | Why |
|---|---|---|
| Kind of identity document | `document.document_type` (national ID, alien ID, passport, registration certificate, search result, authority letter) | `kyc` is too coarse to check completeness |
| Why a document was refused | `document.rejection_reason`, `reviewed_at` | The seller must be told; reviews must be auditable |
| When to delete an image | `document.delete_after`, `deleted_at` | Retention schedule, D2 reg. 19 |
| Check outcomes for sellers | `compliance_record.kind` values: `identity`, `phone_identity_match`, `tax_pin`, `business_registration`, `trade_licence` | Current kinds suit carriers, sites and devices |
| How a check was made | `compliance_record.method` (person, provider), `provider_name`, `provider_reference`, `checked_at`, `checked_by`, `result_code` | Evidence without keeping the document |
| Which **person** was checked | `subject_kind` value `user` | For a business, the identity check belongs to a person |
| ID number, for duplicates | `identity_number_blind_index` and last three digits, on the check | Finds one ID across organisations without storing the number in the clear |
| Agreement and list versions | An append-only `acceptance` (organisation, user, kind, version, time) | `prohibited_ack_at` does not say which list was accepted |
| Trading name and what is sold | `seller_profile.trading_name`, `goods_categories` | Screening, and recipients' recognition |
| Decision and review dates | `organisation.level_decided_at`, `level_decided_by`, `suspension_reason`, `next_review_on` | Appeals and re-checks |

**Two existing rules to look at**

- The unique rule on the tax id includes `legal_type`. A sole trader uses the same `A` PIN as an individual [T2 P], so the same person could register once as `individual` and once as `business`. Decide whether that is intended.
- ADR 0015 suspends a party when a record lapses. That suits carriers. For a seller, a lapsed document should lower the level, not stop trade.

## 9. Reviewer's checklist

**Before opening documents**
- [ ] The phone code was completed, and the number is not on another seller account.
- [ ] The ID-to-phone result is a match, or the seller is on the manual route.
- [ ] The PIN is active, and its type fits: `A` for an individual or sole trader, `P` for a company.
- [ ] The names agree across the form, KRA and any document. Allow for order, initials and spelling; a changed surname needs an explanation, not refusal.
- [ ] No other organisation has the same PIN, ID or till. If one does, read its history first.

**If there is an ID image**
- [ ] It is a photo of a real card: all edges visible, no screen glare or signs of editing.
- [ ] The number, name and birth date match the form, and the person is 18 or older.
- [ ] Any expiry date is in the future.
- [ ] The person was seen with the card, or passed the face check they chose.

**If it is a business**
- [ ] The official search result came from the registry, not only from the seller, and is under 90 days old. [Proposal]
- [ ] The registered name and PIN match, and the contact is a listed director or owner, or has a signed authority.

**Goods and conduct**
- [ ] The goods categories are specific and allowed, and the seller's public page, if given, agrees with them.
- [ ] The current agreement and prohibited list were accepted.

**Decision**
- [ ] Approve, ask for one named thing, or refuse with a reason from the published list.
- [ ] Do not write ID numbers in notes, download images, or ask for bank or M-Pesa statements.
- [ ] A second reviewer decides refusals, suspensions and level 3 above an agreed volume.
- [ ] Do not review anyone you know.

## 10. Retention periods to configure

The law sets few numbers. "Basis" shows which periods have one. Confirm all with counsel.

| Data | Period | Basis |
|---|---|---|
| Selfie or face template | Delete on result; 7 days at most | Proposal; D3 requires a defined period |
| ID image, approved | 30 days after decision, then keep only the outcome | Proposal; D1 s. 39 |
| ID image, refused or abandoned | 30 days | Proposal |
| Application details, refused or abandoned | 12 months, for repeat attempts and appeals | Proposal |
| Check outcomes and ID blind index | Closure plus 24 months, and never less than five years from the check | C1, C2 cond. 21.2 P for the five years, if it applies; the rest Proposal |
| KRA PIN on invoices and tax records | Five years from the end of the reporting period | T1 s. 23 P |
| Billing records | At least five years | C1 cond. 5.5 P |
| Agreements and accepted versions | Closure plus six years | Contract claims last six years [L6 Summary] |
| Parcel sender, recipient and contents | Five years from creation. After 24 months, restrict access to named staff | C1, C2 cond. 21.2 P, application Inferred; the restriction is a Proposal |
| Claims and disputes | Closure plus six years | L6 Summary |
| Prohibited-goods register | At least five years; if there are proceedings, six years after they end | C1, C2 cond. 21.2 P for the five years; the rest Proposal |
| Fraud blocks | 24 months, then review | Proposal |
| Seven-year money-laundering records | Do not apply | L1 s. 46 binds reporting institutions; Inferred |

A legal hold must be able to pause deletion, with a named owner and a review date.

## 11. Questions for a lawyer

1. Does fee-only collection keep us outside the money-laundering reporting duties after the 2025 amendments? Does recording `cod_expected` change that?
2. Which licence conditions bind us while licensed partners carry the parcels, and before our own licence is granted?
3. What satisfies "capture and verify the details" of the sender: a phone and ID match, an ID document, or seeing the person?
4. How must recipients be verified? Is a one-time code enough?
5. Can an unattended locker drop meet the duty to verify contents at acceptance?
6. What is the status and text of the 2026 Postal and Courier Regulations, and does the five-year record rule in licence condition 21.2 require names and phone numbers to stay identifiable, including for refused applicants?
7. Must we demand a KRA PIN from online sellers, or only allow them to state it? What if a seller has none?
8. What is the lawful basis for checking an ID number with Safaricom and KRA, and what must the notice say?
9. Is a stored ID card image sensitive personal data because it shows sex and birth details?
10. May images or checks be processed outside Kenya, and what must be filed first?
11. What defence does a platform or rider have when a seller hides drugs, wildlife products or weapons?
12. May we pass a suspected seller's details to police without a court order, and may we share fraud warnings with partner couriers?
13. How should refusals and suspensions be worded, given the duty to serve without discrimination?
14. What is the present position on alcohol, tobacco and medicine delivery?

## 12. What could not be verified

| Item | Why | How to settle |
|---|---|---|
| Final 2026 courier regulations | Draft sits on a site that fails its certificate check; the Gazette did not load | Ask the Authority |
| 2025 changes to the money-laundering Act | Kenya Law returned an empty page; the law-firm digest refused access | Counsel |
| Whether Safaricom will sell number validation to a courier platform | Its audience list does not name couriers | Ask Safaricom |
| Whether KRA will approve seller checks, its rate limits and time to approve | Not published on pages read | Apply |
| Population registry access and price for private firms | Certificate failure; figures from a summary | Ask the registry |
| Registry search price | The official page shows two figures for each | See the price at payment |
| Kenyan prices for identity providers | Not published | Written quotes |
| ID, alien ID and passport formats | From a vendor's validation rules | Test with real documents |
| Maisha number length and card expiry | Sources conflict or are silent | Registration bureau |
| What names merchants will see in M-Pesa | Press reports conflict | Live test |
| Current penalties for wildlife and drug offences | Current Acts not readable | Counsel |
| Sellers' complaints about verification | Almost no public evidence | Field interviews |
| Whether any fraud control works, in numbers | No independent study found | Measure from launch |

**Refused or unreachable, not worked around:** kenyalaw.org and new.kenyalaw.org (empty reply); pwc.com, centralbank.go.ke, nation.africa, thekenyatimes.com, faolex.fao.org, sherloc.unodc.org, support.yaga.co.ke and support2.paystack.com (403); ict.go.ke and usajili.go.ke (certificate failure); kra.go.ke/online-services (timeout); prembly.com and peopledaily.digital (title only).

**Corrections to earlier reports**

- R06 (section R1.2) and R11 (sections 6.1 and 9, row 30) report the new courier regulations as effective on 20 September 2026. The Ministry still called them a draft on 15 September. [C3 P]
- R11 section 4.3 suggests 6 to 9 digits for national IDs. A provider that checks them accepts 1 to 9. [V6 S]

## 13. Sources (all read 2026-12-24)

Dates are the document's own; "n.d." means none shown. Entries marked "summary" were not opened.

**Law**
- L1 Proceeds of Crime and Anti-Money Laundering Act, revised 2023: https://www.frc.go.ke/sites/default/files/documents/Revised-2023-Proceeds-of-Crime-and-Anti-Money-Laundering-Act-9-of-2009.pdf (2023-10)
- L2 https://www.frc.go.ke/ and https://www.frc.go.ke/compliance/ (n.d.)
- L3 https://www.pwc.com/ke/en/assets/pdf/aml-cft-laws-amendment-act-2025.pdf (2025, summary)
- L4 Consumer Protection Act 2012: https://www.parliament.go.ke/sites/default/files/2017-05/ConsumerProtectionActNo46of2012.pdf (2012)
- L5 Registration of Business Names Act: https://new.kenyalaw.org/akn/ke/act/1951/48/eng@2022-12-31 (summary)
- L6 Limitation of Actions Act: https://new.kenyalaw.org/akn/ke/act/1968/21 (summary)

**Courier regulation**
- C1 Courier Hailing licence template: http://www.ca.go.ke/sites/default/files/2026-07/COURIER%20HAILING%20SERVICE%20PROVIDER%20LICENCE.pdf (2026-07-30)
- C2 National Courier licence template: http://www.ca.go.ke/sites/default/files/2026-07/NATIONAL%20COURIER%20OPERATOR%20LICENCE.pdf (2026-07-30)
- C3 Ministry notice on draft regulations: https://gaa.go.ke/sites/default/files/2026-09/Ministry%20Of%20Information%2C%20Communications%20And%20The%20Digital%20Economy%20%20Public%20Notice%20on%20Stakeholder%20Validation%20Forum%20On%20The%20Draft%20Kenya%20Information%20And%20Communication%20Regulations%2C%202026.pdf (2026-09)
- C4 Postal and Courier Services Regulations 2010, text copy: https://ictpolicyafrica.org/api/documents/download?_id=5eb968587c7814001bc4bbea (2010-04-14)
- C5 https://www.kenyans.co.ke/news/126504-app-based-delivery-services-face-new-licensing-rules-september-20 (2026-08-26)
- C6 https://streamlinefeed.co.ke/news/new-courier-rules-require-id-checks-for-every-kenyan-parcel (2026-08-26)
- C7 https://kenyalaw.org/akn/ke/officialGazette/2026-08-21/145/eng@2026-08-21/source.pdf (2026-08-21, summary)
- C8 Regulator's brochure: https://www.ca.go.ke/sites/default/files/CA/Brochures/Safe%20Handling%20of%20Postal%20Articles.pdf (file dated 2023-07)

**Tax**
- T1 Tax Procedures Act, Cap. 469B, 2026 text: https://www.kra.go.ke/images/publications/Tax-Procedures-Act--2026.pdf (2026)
- T2 https://www.kra.go.ke/individual/individual-pin-registration/learn-about-pin/about-pin (n.d.)
- T3 Finance Act 2026 analysis: https://www.ey.com/content/dam/ey-unified-site/ey-com/en-ke/documents/ey-kenya-finance-act-2026.pdf (2026, S)

**Data protection**
- D1 Data Protection Act 2019: https://www.odpc.go.ke/wp-content/uploads/2024/02/TheDataProtectionAct__No24of2019.pdf (2019)
- D2 General Regulations 2021: https://www.odpc.go.ke/wp-content/uploads/2024/03/THE-DATA-PROTECTION-GENERAL-REGULATIONS-2021-1.pdf (2021-12-31)
- D3 Guidance note on biometric data: https://www.odpc.go.ke/wp-content/uploads/2025/11/ODPC-%E2%80%93-Guidance-Note-on-Biometric-Data.pdf (2025)
- D4 Review of 2025 determinations: https://www.dataprivacyke.africa/wp-content/uploads/2026/08/ODPC-Determinations-Report-2026.pdf (2026-01)

**Verification**
- V1 https://developer.safaricom.co.ke/apis/MobileNumberValidation (n.d.)
- V2 https://developer.safaricom.co.ke/apis/B2CHakikisha (n.d.)
- V3 https://developer.go.ke/apis/DTD_PINChecker (n.d.)
- V4 https://developer.go.ke/apis/PIN_Validation_by_PIN (n.d.)
- V5 https://www.kra.go.ke/helping-tax-payers/facts-about-kra/category/13 (2026 footer)
- V6 https://docs.usesmileid.com/id-coverage/verify-with-id-number/kenya.md (n.d.)
- V7 https://www.kictanet.or.ke/understanding-maisha-namba-kenyas-new-digital-identity-system/ (2023-11-10)
- V8 https://startwithidentity.com/digital-ids/kenya/kenya-maisha-card/ (2026-12-01)
- V9 https://www.aratek.co/news/the-new-kenyan-id-card-maisha-namba-explained and related results (summary)
- V10 https://docs.dojah.io/api-reference/business-verification/lookup-kenya-business.md (n.d.)
- V11 https://businessradar.co.ke/how-to-apply-single-business-permit-kenya/ (2026-10-15)
- V12 https://developer.go.ke/termsandconditions (n.d.)
- V13 https://developer.safaricom.co.ke/apis/AgeOnNetwork (n.d.)
- V14 https://developer.safaricom.co.ke/apis/QueryOrgInfo (n.d.)
- V15 https://usajili.go.ke/national-population-data-management-npdm-formerly-iprs (summary)
- V16 https://brs.go.ke/fee-schedule-companies-registry/ (2025 footer)
- V17 https://smile.id/countries/kenya (n.d.)
- V18 https://docs.dojah.io/llms.txt and the Kenya pages it lists (n.d.)
- V19 https://dojah.io/pricing (n.d.)
- V20 https://www.spinmobile.co/products/kyc (n.d.)
- V21 https://metropol.co.ke/ (n.d.)

**Mobile money**
- M1 https://www.businessdailyafrica.com/bd/corporate/technology/safaricom-rolls-out-m-pesa-number-masking-in-data-privacy-push-5395650 (2026-03-18)
- M2 https://www.techinkenya.com/articles/m-pesa-is-hiding-your-phone-number-from-merchants-here-is-everything-that-c (2026-03-04)

**Platforms**
- K1 https://vendorhub.jumia.co.ke/kyc-documents-mandatory/ (n.d.)
- K2 https://everycent.co.ke/how-to-sell-on-jumia-kenya/ (2026-06-27)
- K3 https://support.paystack.com/en/articles/2128898 (n.d.)
- K4 https://support.paystack.com/en/articles/2123906 (n.d.)
- K5 https://jiji.co.ke/faq/153 (n.d.)
- K6 https://jiji.co.ke/rules.html (2024-01-04)
- K7 https://wikitionary254.com/how-to-sell-on-kilimall-kenya/ (2021-11-08)
- K8 https://new.pickupmtaani.com/terms (n.d.)
- K9 https://vendorhub.jumia.ug/ (summary)
- K10 https://support.shiprocket.in/support/solutions/articles/43000662578-shiprocket-what-documents-are-required-for-kyc-verification- (2025-01-06)
- K11 https://www.shiprocket.in/faq/ (n.d.)
- K12 https://www.ftc.gov/business-guidance/resources/INFORMAct (2023-06, edited 2025-01)
- K13 https://sell.ke/blog/own-store-vs-marketplace-kenya (summary)

**Goods**
- G1 https://new.kenyalaw.org/akn/ke/act/2013/47/eng@2022-12-31 (summary)
- G2 https://businessradar.co.ke/ppb-digital-pharmacy-guidelines-2026/ (2026-11-30)
- G3 https://citizen.digital/article/health-cs-duale-announces-plan-to-ban-antibiotic-deliveries-by-boda-boda-riders-n385741 (2026-07-03)
- G4 https://www.kenyans.co.ke/news/129263-high-court-suspends-online-alcohol-sales-over-age-verification-rules (2026-11-10)
- G5 https://www.tobaccocontrollaws.org/legislation/kenya and https://www.generationsanstabac.org/en/actualites/kenya-internet-pour-contourner-la-legislation-antitabac-et-promouvoir-de-nouveaux-produits/ (summary)
- G6 https://www.dhl.com/discover/en-ke/logistics-advice/essential-guides/kenya-shipping-rules and other DHL Kenya results (summary)
- G7 https://new.kenyalaw.org/akn/ke/act/1994/4 (summary)
- G8 https://www.the-star.co.ke/news/2024-09-08-hunt-on-for-suspect-as-police-seize-175kg-bhang-in-siaya/ (2024-09-08, summary)

**Fraud**
- F1 https://www.the-star.co.ke/news/2025-01-10-kiambu-man-nabbed-with-96-original-id-cards-10-dummy-phones (2025-01-10)
- F2 https://eastleighvoice.co.ke/city-affairs/192333/fraud-suspects-found-with-dozens-of-id-cards-sim-cards-and-electronic-gadgets-detained and related results (summary)
- F3 https://www.the-star.co.ke/business/2023-07-27-kenyas-identification-fraud-up-7-in-2023-h1-report (2023-07-27)
- F4 https://peopledaily.digital/news/how-fake-online-shops-and-investment-groups-are-emptying-kenyans-bank-accounts (summary)
- F5 https://meshworld.in/blog/privacy/doorstep-cod-parcel-scam/ (summary)
- F6 https://supervint.com/guides/vinted-empty-box-scam (summary)
