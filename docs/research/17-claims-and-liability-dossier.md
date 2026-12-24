# Research 17: claims and liability dossier

Compiled 2026-12-25 for the authors of disputes, claims, compensation and insurance. Desk research on public pages; no account was created and no interface was called. Not legal advice.

**Every source was read on 2026-12-25.** Ids such as L1 resolve to addresses in section 16, with each document's own date or "n.d.". "R04", "R06", "R07", "R11" and "R16" are earlier reports in this folder; their findings are cited, not repeated.

| Grade | Meaning |
|---|---|
| **P** | Primary: law, regulator, or the provider's own page or document, read directly |
| **S** | Secondary: news, guide, vendor claim about someone else |
| **Summary** | Seen only in a search engine's or third party's summary; the source itself was not opened. Weaker than S |
| **Inferred** | Our reasoning from the sources named |
| **Proposal** | A design choice or number of ours. No source sets it |
| **Not found** | Searched, no source located |

All Kenyan judgments are graded Summary unless stated: the official law site refuses automated access. Counsel must read them before anyone relies on them.

## 0. What changes the build

1. **The licence sets one hard deadline: pay within 90 days of being told of loss or damage**, under a compensation policy filed with the regulator and shown at every outlet and on the website. Delay needs a claims procedure, but the 90-day duty does not mention it. [C1, C2 cond. 13 P]
2. **A cap helps, but it can fail.** Kenyan courts have enforced a KES 1,000 cap that was prominent on a signed form, and refused caps that were buried, ambiguous, or would protect deliberate wrongdoing. A refused cap means paying the full proven loss. [J1, J3, J4 Summary/S]
3. **The recipient has rights without being our customer.** The Consumer Protection Act counts a recipient or beneficiary of a service as a consumer, whether or not that person was a party to the contract. [L1 s. 2 P]
4. **A claim can arrive after `DELIVERED`, and the model cannot act on it.** `decide_claim` starts only from non-terminal states. Concealed damage and wrong contents are usually found at home. The claim needs its own life, separate from the parcel's state. [Inferred from `docs/domain/state-machines.md`]
5. **The payment model cannot pay a claim.** It has no compensation kind, no claim subject, no payout method and no payee. [Inferred from `docs/domain/model.md`]
6. **Ordinary goods-in-transit cover misses our main risks.** Published wordings exclude staff dishonesty, unexplained shortage and theft from an unattended vehicle, and one limits storage in transit to three days. [I1, I2 P]
7. **Selling "insurance" needs a licence.** Offer a higher contractual limit only if counsel agrees it is not insurance; otherwise use a licensed insurer. [L4 P; Inferred]
8. **Do not deduct losses from riders automatically.** An employer may deduct for loss or damage only where the employee's wilful default caused it. Whether platform riders are employees is undecided. [L3 s. 19 P; E1 S]
9. **Compensation can carry VAT.** A VAT-registered seller who deducted input tax must treat compensation for lost taxable supplies as a taxable supply. The claim must say whether the amount includes VAT. [T1 s. 17(9) P]
10. **A correct code proves who opened the door, not what was in the box.** At a locker the code is entered before the recipient can see the parcel, so it should not count as accepting its condition. [Inferred; ADR 0006]

## 1. The law

### 1.1 Courier licence conditions

The July 2026 templates for National Courier [C1] and Courier Hailing [C2] use the same condition numbers.

| Condition | Duty | Grade |
|---|---|---|
| 13.1 | Keep procedures to track, investigate and resolve claims for loss, **delay** or damage | P |
| 13.2, 13.3 | File compensation policies covering insured **and uninsured** items; give customers current copies at all outlets and on the website | P |
| 13.4 | Compensate **within 90 days of notification of loss or damage**, as the filed policy says | P |
| 13.5 | Have a way to verify the state of articles **at acceptance and at delivery** | P |
| 13.6 | Compensation "may not be made" if the article is prohibited; was not declared at acceptance; the service clearly states no compensation applies; the addressee signed for it; sender or addressee gave false contents; or it was wrongly addressed | P |
| 4.1 | File tariffs, charges **and terms** for approval before offering or changing them | P |
| 11 | File the complaint procedure at least 7 days before operations, then yearly | P |
| 10.1, 10.2 | Undeliverable items: written procedure, minimum contact attempts, retention period. Valuables are kept safely, with a record, for **six months**, then disposed of under Cap 38 | P |
| 3.3 (National) | Agreements with other licensees must cover undeliverables and compensation for loss and damage | P |
| 30 | Force majeure excuses only a licensee that took reasonable steps | P |

**Press conflict.** One article says 90 days also covers delay [N1 S]; another reads 90 days as the customer's time to complain [N2 S]. The licence text supports neither.

### 1.2 Regulations and consumer law

| Fact | Source | Grade |
|---|---|---|
| Compensation for an insured article is limited to **market value**, even if it was over-insured | C3 reg. 13(2) | P |
| No compensation for an insured article where contents were falsely stated or the addressee signed without objection. One further ground, a seal bearing "traces of theft or damage", reads as if it helps the carrier when tampering is visible; it may be a drafting error | C3 reg. 13(3) | P; Inferred |
| New 2026 courier regulations were still a draft on 15 September 2026 | R16 | see R16 |
| A "customer" is anyone who **uses** a licensee's services | C4 | P |
| A complaint to the regulator is made in writing **within six months** of the incident | C4 reg. 7 | P |
| The licensee must acknowledge, say how long it will take, give the outcome, offer internal escalation, and charge nothing. Retrieving records over 12 months old may cost an agreed fee | C4 reg. 7 | P |
| Draft guidance defines "loss" as not delivered **within 15 working days** of the due day | C5 (draft, 2024) | P |
| The same draft wants incidents reported quarterly, and serious ones within 48 hours | C5 | P |
| "Consumer" includes a recipient or beneficiary of services, even one who is not a party to the transaction | L1 s. 2 | P |
| Services carry a deemed warranty of reasonably merchantable quality; a term negating or varying it is **void** | L1 s. 5 | P |
| Ambiguous terms are read in the consumer's favour | L1 s. 7 | P |
| Using custody of a consumer's goods to force a renegotiation is an unfair practice | L1 s. 14 | P |
| A consumer may cancel a future performance agreement when delivery is more than 30 days late | L1 s. 21 | P |
| A term cannot stop a consumer joining a class proceeding | L1 s. 4 | P |

**Reading [Inferred]:** whether section 5 strikes down a cap, rather than only an exclusion, is not settled by any source found. This is the first question for counsel.

### 1.3 When courts enforce or refuse a limit

| Case | Outcome | What decided it | Grade |
|---|---|---|---|
| *Securicor Courier v Onyango* [2008] KECA 349 [J1] | **Cap enforced.** Parcel released to an impostor after a phone call; about KES 76,000 cut to KES 2,000 (KES 1,000 per item) | The front of the signed sheet pointed in bold to the conditions on the back | S (automated case summary read) |
| *Securicor Security v Tecrite* [2015] KEHC 551 [J2] | **Cap enforced**: KES 1,000 a claim, 20,000 a year | Agreed contract term | Summary |
| *Securicor v Consolidated Bank*, Civil Appeal 114 of 2015, 22 June 2018 [J3] | **Refused.** KES 18.5 million consignment | Terms onerous and ambiguous; crew complicit; route changed; no escort. A 15-day notice clause failed because the carrier already knew | S (third-party copy read) |
| *Explorer Parcel Handlers v Mukabane* [2024] KEHC 4774 [J4] | **KES 5,000 cap refused**; KES 201,930 upheld | Clause was oppressive and would shield deliberate wrongdoing. The carrier held the goods for reward | Summary |
| *Surgipharm v Express Kenya* [2015] KEHC 7613 [J5] | **Liable**, KES 3.2 million | A bailee may limit, not wholly exclude. The duty continues after passing goods to a sub-carrier | Summary |
| *Chania Executive Cool v Ahmed* [2022] KECMAT 666 [J6] | **Courier's appeal dismissed** | The regulator had ordered compensation under the courier's own approved policy within 30 days | Summary |
| *Musaji v Tawakal* [2024] SCC 8 [J7] | **Claim failed** | No proof of what was inside | Summary |

**A cap is more likely to hold when [Inferred from the cases above]:**

- it is on the booking screen itself, in plain words, and accepted before payment;
- the customer could buy more protection at a stated price;
- it does not apply to theft by our people, wilful misconduct, or release without a valid code;
- the claim window does not defeat a loss we already knew about.

### 1.4 Common carrier rules, time limits and who may sue

| Fact | Source | Grade |
|---|---|---|
| English common law and statutes of general application in force on 12 August 1897 apply where circumstances permit | L5 s. 3 | P |
| The UK Carriers Act 1830 required valuables over £10 to be declared, let carriers charge more for them, and gave no protection against theft by the carrier's servants | L6 | P (UK text) |
| Whether that Act applies in Kenya | — | Not found |
| A person who holds goods must show they were lost without its fault | J8 | Summary |
| The right to sue lies with whoever owned the goods or bore the transit risk; authority on recipients is mixed | J9 | Summary |
| Six years to sue in contract, three in tort | L7 | S |

**Reading [Inferred]:** the seller normally has the contract claim and the recipient may have a separate consumer or negligence claim. Both can be real for one parcel, so the platform needs a rule against paying twice.

## 2. What operators publish

### 2.1 Kenya

| Operator | Cap | Claim window | Notable terms | Source |
|---|---|---|---|---|
| **Pickup Mtaani** | KES 2,000 a claim | 10 days | Tampering reported with a photo **while still at the agent**; wants M-Pesa statements from seller and buyer; fragile at sender's risk | O1 P, n.d. |
| **Easy Coach** | KES 5,000 or 100 times the carriage charge | 15 days | Disclaims even its own negligence; damage stated before signing | O2 P, n.d. |
| **Speedaf Kenya** | KES 1,000 a waybill | 7 days (visible damage); 30 days (route interruption) | Optional cover at 1% of declared value, stated minimum "1000 shillings", paid by an insurer; delay excluded | O3 P, n.d. |
| **Chui** | Declared value or an **unstated** cap, whichever is lower | — | A cap nobody can read is a weak cap [Inferred] | O4 P, n.d. |
| **Bolt Send** | Says it is **not responsible** for loss, theft or damage | — | Goods over KES 15,000 not allowed | O5 P, n.d. |
| **Freight Forwarders Kenya** | Lesser of documented value or value declared for insurance | See O6 | Liable only for its own negligence | O6 P, 2021 file |
| Fargo, Wells Fargo, G4S, Posta, Glovo, Uber | — | — | Terms refused or not found | Not found |

None of the terms read states a time to decide or pay. [Inferred from O1 to O6]

### 2.2 Elsewhere

| Operator | Default | Extra cover | Process | Source |
|---|---|---|---|---|
| **InPost Poland** (lockers) | Up to normal value of the goods; delay capped at twice the fee where a date was guaranteed | Recommended above PLN 200 | Visible damage at collection; hidden damage within **7 days**; complaint within 12 months; answer in 30 days; pay within 30 more; appeal 14 days | O7 P, 2023 terms; O8 S, 2026 |
| **Evri** (UK) | £20 | Optional higher cover | Proof of value, cost price, photos, repair estimate; list of non-compensated items | O9 P, n.d. |
| **AAJ** (Nigeria) | Free up to ₦70,000 | 1.5% of declared value above that | Insurer's excess deducted | O10 P, n.d. |
| **Konga Kxpress** (Nigeria) | ₦15,000 | ₦2,000 fee; 2% above ₦100,000; ceiling ₦2 million | — | O11 P, n.d. |
| **Pargo** (South Africa, points) | Up to R1,000 | Higher on request | Uncollected after 8 days: returned or destroyed | O12 P, n.d. |
| **TamTrak** | Lesser of declared value or €3/kg, up to €50 | Before acceptance only | Report in 7 days; acknowledge in 3 business days; decide in 21; pay in 10 | O13 P, n.d. |

### 2.3 Marketplaces

- **Jiji Safe Deal, Jumia, Kilimall:** see R06. They can refund a buyer because they, or a bank, hold the money. This platform does not (ADR 0003), so it can compensate for carriage but cannot promise a buyer a refund. [R06; Inferred]
- **Vinted** tells the buyer when a parcel seems lost and gives 2 days to claim. The order is suspended while it is reviewed, and refunded in full if the loss is confirmed. [O14 P, n.d.]

## 3. Insurance in Kenya

### 3.1 What is sold

| Product | What it covers | Source |
|---|---|---|
| **Goods in transit** (GA, Old Mutual, SanlamAllianz, Madison, Kenya Orient) | Loss or damage to goods while being moved | I1, I3 to I6 P |
| **Carriers' liability** (GA, Madison) | **Our legal liability** for goods in our custody, including loading. GA includes temporary storage in transit. This fits a courier better than cover for one's own goods [Inferred] | I7, I8 P |

| Exclusion or condition in published wordings | Why it matters here [Inferred] | Source |
|---|---|---|
| Dishonesty of employees **or persons entrusted with the goods** | Riders and shop hosts are exactly those persons | I8 P; I2 P |
| Disappearance or shortage | "It was scanned in and is not there" is unexplained loss | I2 P |
| Theft from an open-sided or unattended vehicle without forced entry to a locked compartment | Motorcycles; needs a locked box | I2 P |
| Temporary storage limited to 3 days | Points and lockers hold parcels for days | I2 P |
| Defective packaging, delay, consequential loss | Matches our own exclusions | I2 P |
| **No admission or promise to pay without the insurer's consent** | Fast payouts could void cover unless a self-insured layer is agreed | I2 P |
| Under-insurance reduces the payout proportionately | Declared values must be honest and complete | I6 P |

I2 is a **Rwandan** wording from a group that also operates in Kenya. No full Kenyan wording was found.

### 3.2 What insurers ask for

| Ask | Source |
|---|---|
| Vehicles and mode, territory, limit per consignment and per period, estimated annual carry, three years of losses, precautions taken | I1 P |
| Periodic declaration of the value actually carried, with premium adjusted | I3, I6 P |
| Claim form, police abstract, driver's licence, goods records | I5 P |
| Police abstract for theft | I6 P |
| Care in choosing employees and contracted carriers; roadworthy vehicles | I2 P |

### 3.3 Price and per-parcel cover

| Fact | Source | Grade |
|---|---|---|
| Indicative goods-in-transit rate 0.1% to 0.5% of value | I9, broker | S |
| Speedaf's retail price is 1% of declared value | O3 | P |
| In Nigeria, an aggregator sells insurer-backed cover per parcel through an interface: from 0.20% plus ₦1,650, up to ₦500,000 | I10, vendor case study | S |
| A Kenyan equivalent with a published price; per-parcel or per-rider limits; courier loss ratios | — | Not found |
| A failed insurer's policyholders are compensated up to KES 500,000 a claim | I11 | S |

### 3.4 Can the platform sell cover itself?

"Insurance business" is undertaking liability, by way of insurance, for loss dependent on an event. Only licensed persons may carry it on. Procuring insurance for commission makes one an agent. [L4 P]

| Structure | Assessment [Inferred] |
|---|---|
| Our cap rises when the customer pays a higher carriage fee | Common in courier terms and close to the 1830 Act's declared-value charge. **Needs counsel's written view** |
| Licensed insurer underwrites; we hold a master policy or act as agent | Cleanest. Slower to arrange |
| We sell "insurance" and pay from our own pocket | Do not do this |

## 4. Who bears the loss

### 4.1 Between businesses

| Fact | Source | Grade |
|---|---|---|
| The licensee answers for its agents' and franchisees' compliance | C1, C2 | P |
| A bailee stays liable after giving goods to a sub-carrier | J5 | Summary |
| Shopee's Malaysian service points owe the **value of the goods** for a lost or damaged parcel, but only for negligence, wilful misconduct or default | O15 cl. 6.1, 6.2 | P |
| Those points have 2 days to report a parcel that arrived damaged, then are presumed responsible; 7 working days to answer a claim; unpaid sums are set off with written notice | O15 cl. 6.4 to 6.6 | P |
| Those points must keep CCTV for 45 days | O15 sch. 1 | P |
| TamTrak limits a drop-off point's liability to €150 a parcel | O13 | P |

### 4.2 Riders

| Fact | Source | Grade |
|---|---|---|
| An employer may deduct a reasonable amount for loss or damage caused by the employee's **wilful default** | L3 s. 19(1)(b) | P |
| Shortage through negligence is deductible only for **money**, where the contract entrusts it | L3 s. 19(1)(d) | P |
| Total deductions may not exceed two-thirds of wages | L3 s. 19(3) | P |
| No Kenyan court has ruled on ride-hailing drivers' status; courts look at substance over label | E1 (2026) | S |

**Reading [Inferred]:** a freelance contract that lets us deduct at will is also evidence of control. Use one fair process for every rider and keep section 19 as the floor.

### 4.3 What a signed custody chain changes

| Question | Without the chain | With it [Inferred] |
|---|---|---|
| Who had it last? | One word against another | The last accepted transfer names one holder |
| Was it damaged on arrival? | Argued later | The receiver recorded `ok` or `damaged`; silence means accepted in good outward condition |
| Was the box empty? | Unknown | Still unknown without weight and seal at each hand-over |
| Is the record honest? | Editable | Signed, sequenced and hash-chained; it shows which **device** signed, not whose hand held it |

**Rule [Proposal]:** loss falls on the last holder who accepted without an exception. The platform pays the customer first and recovers afterwards. Loss while the platform's own system was at fault stays with the platform (ADR 0010).

## 5. Disputes at and after hand-over

### 5.1 Inspection

- The licence expects the state of an article to be verified at delivery. [C1 cond. 13.5 P]
- Kenyan and Polish operators both want visible damage raised **at collection**. [O1, O2, O7 P]
- Pay-on-delivery and opening before paying are covered in R04 section 6.5 and R06.

| Place | Rule [Proposal] |
|---|---|
| Door or staffed point | Recipient may check the **outside** before giving the code. Opening before acceptance only if the seller allowed it at booking |
| Locker | "Something is wrong" stays on screen after the door opens. Putting it back opens a dispute and keeps the compartment held |
| Any place | Accepting confirms outward condition only, never contents |

### 5.2 Evidence for "empty box" and "wrong item"

| Evidence | Strength | Source or basis |
|---|---|---|
| Weight at acceptance compared with weight at delivery or return | Strong and neutral, not conclusive | S1 S |
| Tamper-evident seal number at booking and at hand-over | Strong if checked at each transfer | Proposal |
| Photos of outer packaging, inner packaging and label | Useful to both sides | S1 S |
| Compartment record: who opened, when, door closed, occupancy | Shows access, not contents | Inferred |
| Seller's packing photo or video | Weak alone: it can show another parcel | Inferred |
| Recipient's unboxing video | Weak alone, for the same reason | Inferred |
| Invoice, listing, M-Pesa record | Proves value and purchase, not contents | O1 P; Inferred |

A guide to Vinted lockers attributes most mix-ups to label or compartment errors, not fraud. [S2 S] **Check the neighbouring compartments before accusing anyone.** [Proposal]

### 5.3 Returning disputed goods

- Keep packaging and goods until the decision; the platform collects them at no cost if it needs to inspect. [Proposal]
- Paying the full value entitles the platform to the damaged item. State this in the terms. [Proposal; question for counsel]
- A found parcel after payment: offer the seller the goods against repayment, within a fixed time. [Proposal]

## 6. Fraud

| Pattern | Evidence | Control [Proposal unless cited] |
|---|---|---|
| **Recipient:** "never arrived", "box was empty" | Among the most common refund frauds in a UK study [S3 S] | Code and custody record; weight; repeated-claim check across phone, address and device |
| **Seller:** ships a dummy, then claims | Fake sellers sending dummies, Ruiru 2025 [R16] | Weight and declared contents at acceptance; cover starts only after staffed acceptance |
| **Seller:** inflates value | Market value rule [C3 reg. 13(2) P] | Pay the lowest of proven, declared and cap |
| **Seller:** buys cover after trouble starts | TamTrak sells cover only before acceptance [O13 P] | Lock cover at acceptance |
| **Rider or staff:** removes contents | Empty parcels by a courier employee in Malaysia [R07] | Weight and seal at each transfer; loss rate per holder against similar routes |
| **Impostor** collects at a counter | Parcel worth KES 1.9 million taken from a Nairobi courier office, February 2025; CCTV identified a suspect, who was arrested [N3 S]. Impersonation by phone [J1] | No release on a call or message. Code only |
| **Fake payment message** | R07 | Payment only from the provider's own event |
| **Collusion:** seller and recipient, or staff and claimant | No Kenyan data found | Shared phone, payout number or device; approver never the submitter; random second review |
| **Both sides claim** | Follows from section 1.4 | One claim per parcel; one payee |

**Limits of the evidence.** No Kenyan claims-fraud figure and no independent measurement of any control was found. Use warnings to send a claim to a person, **never to reject it automatically**. [Proposal]

## 7. Unclaimed and undeliverable goods

| Fact | Source | Grade |
|---|---|---|
| Valuables found in undeliverable items: six months, then disposal under Cap 38 | C1 cond. 10.2; C3 reg. 9 | P |
| Other opened undeliverable items: at least 3 months | C3 reg. 9 | P |
| Items must be marked with date, period, contents and manner of disposal | C3 reg. 9(5) | P |
| A return the sender refuses falls under the same 3-month rule | C3 reg. 9(6) | P |
| Cap 38 works in two steps: notice to take delivery, then notice of intention to sell. A dispute over the charge blocks the sale. Proceeds must be accounted for | L8 | S |
| The minimum periods in Cap 38 | R04 reports at least 30 days; not confirmed here | Not found |
| Pickup Mtaani disposes after 30 days; Easy Coach charges storage after 14 | O1, O2 | P |
| Speedaf may sell 30 days after pickup if charges are unpaid | O3 | P |

**Reading [Inferred]:** a competitor's 30-day disposal does not show that 30 days is lawful; for valuables it conflicts with six months. The person who deposited the goods is the seller, so notices go to the seller first. Keep ADR 0017's block on disposal until counsel confirms.

## 8. Paying compensation

### 8.1 How

| Fact | Source | Grade |
|---|---|---|
| M-Pesa business payment costs the sender KES 5 to 13; the recipient pays nothing to receive it; ceiling KES 250,000 | M1 | S |
| The sender may also cover the withdrawal fee (KES 78 on 3,501 to 5,000) | M1 | S |
| These payments cannot be reversed through the interface | R11 | see R11 |

**Payee [Proposal]:** the seller, by M-Pesa to the number verified at approval. Fee credit only if the seller chooses it. Never to a number supplied inside the claim.

### 8.2 Payment services law

A law firm reports that the High Court reads "payment service provider" widely, reaching anyone engaged in any process of a payment system. [M2 Summary] Paying **our own debt from our own money** looks different from moving other people's money, and no source was found treating a merchant's compensation as a payment service. [Inferred; Not found] Three limits keep it that way: never hold a buyer's price, never pay a buyer on a seller's behalf, and never let compensation become a balance that can be withdrawn or transferred. [Proposal; ADR 0003]

### 8.3 Tax

| Fact | Source | Grade |
|---|---|---|
| Where an owner who deducted input tax is compensated for the loss of taxable supplies, the compensation is itself **a taxable supply**; VAT is due whether or not the sum included it | T1 s. 17(9) | P |
| A credit note may reduce a supply's value, normally within **six months** of the tax invoice | T1 s. 16 | P |
| Business expenses are deductible if wholly and exclusively incurred to produce income | T2 s. 15(1) | P |
| No deduction for a loss **recoverable** under insurance, contract or indemnity | T2 s. 16(2)(b) | P |
| Compensation for loss of **profits** is taxed as income | T2 s. 4(c) | P |
| A 2025 High Court ruling made a delivery platform liable for VAT on the full customer price, not only its commission | T3 | Summary |

**Reading [Inferred]:**
- Refunding our fee is a credit note. Compensating for goods is not. Record them as two payments.
- Pay VAT-registered sellers on an agreed basis, stated on the claim.
- Our cost is deductible only to the extent it is not recoverable from a carrier or insurer.
- T3 affects pricing far beyond claims and deserves its own advice.

## 9. Escalation and records

### 9.1 Route

| Step | Limit | Source | Grade |
|---|---|---|---|
| 1. Platform, then a more senior review | Reasonable time; free | C4 reg. 7 | P |
| 2. Communications Authority, in writing, with proof of step 1 | Within 6 months of the incident | C4 reg. 7; C6 | P; S |
| — its handling | Acknowledges within 3 days; substantive reply in 10; usually resolved in 1 to 30 | C6 | S |
| 3. Communications tribunal, which hears claims against a licensee as well as appeals against the regulator | 60 days from the event or decision | L2 s. 102F(2) | P |
| 4. Small Claims Court | Up to KES 1 million; filing fee KES 200 to 1,000; decision within 60 days; appeal on law only | L9 | S |

The regulator received 479 escalated complaints across all its sectors in July to September 2026 and resolved 422. [C6 S]

### 9.2 What to keep

| Record | Keep for | Basis |
|---|---|---|
| Custody events, scans, codes used (as hashes), device records | 5 years | R16 (licence) |
| **Exact terms and cap shown, with time of acceptance** | 5 years; with a claim, until 6 years after closure | L7 S; Inferred |
| Claim file: evidence, reasons, approvers, payment receipt | 6 years after closure | L7 S; Inferred |
| Photos with no dispute | 90 days | Proposal |
| CCTV at points | 45 days, frozen when a case opens | O15 P (Malaysia); Proposal |
| Notices sent: what, when, to whom, delivery result | With the claim file | Inferred |

Photos and CCTV are personal data; see R04 and R16 for the duties.

## 10. Recommended scheme for launch

All numbers are **Proposals** unless cited.

### 10.1 What is owed

| Event | Owed |
|---|---|
| **Lost, or released without a valid code** | Goods, plus delivery fee |
| **Damaged or part missing** | Repair cost or fall in value, plus delivery fee if the goods are unusable |
| **Tampered with** | As damaged; if contents are intact, delivery fee only |
| **Late** | Delivery fee once past the promised date by a set time. Nothing for lost sales |
| **Late by 15 working days** | Treated as lost. This borrows the draft definition in C5 |

**Goods amount** = the lowest of proven market value, declared value, and the limit.

### 10.2 The limit

| Item | Recommendation | Reason |
|---|---|---|
| Default limit | **KES 5,000**, the existing `liability.cap_amount` default | Top of the published Kenyan range of KES 1,000 to 5,000 |
| Shown | On the booking screen, beside the declared value, before payment | *Onyango* |
| **Never applied to** | Theft or fraud by our people or contractors; wilful misconduct; gross negligence; release without a valid code | *Explorer*, *Consolidated Bank* |
| Higher protection | Declared value up to KES 10,000 for new sellers (the existing limit), more for proven sellers | Aligns with the owner's seller limits |
| Price | 1% of declared value, minimum KES 50 | Speedaf's rate; minimum is ours |
| Switched on | **Only** after counsel or an insurer confirms the structure | Section 3.4 |

**The gap to disclose:** a new seller may declare KES 10,000 but, until higher protection exists, is protected to KES 5,000. The booking screen must say so in figures.

**A cap of KES 5,000 is not safe by itself.** The same figure was refused in *Explorer*. The carve-outs are what give it a chance. [J4 Summary; Inferred]

### 10.3 Exclusions

- Prohibited or falsely described goods, incorrect address supplied by the seller. [C1 cond. 13.6 P]
- Poor packaging, **if recorded at acceptance** or shown by inspection.
- Ordinary wear, and natural spoilage of goods refused at launch anyway.
- Indirect loss, such as a missed sale.
- Events outside our control, only where reasonable steps were taken. [C1 cond. 30 P]

Do not use "owner's risk" or "not liable for our negligence". A reported Kenyan decision holds that owner's-risk wording does not excuse negligence. [J10 Summary]

### 10.4 Windows and deadlines

| Step | Target | Outer limit |
|---|---|---|
| Visible damage | At hand-over | 48 hours |
| Wrong, empty or hidden damage | 48 hours | 7 days |
| Not received | Case opens itself 72 hours after the promised time with no custody event | Customer may report for 30 days |
| Late reports | Reviewed on evidence, **not refused only for lateness**, for 6 months | Matches the regulator's window [C4] |
| Acknowledge | At once, by message with a reference | 1 working day |
| Decide | 7 days from complete evidence | 14 days |
| Pay | 3 working days from approval | — |
| Warning to a manager | Day 30 from notification | Day 60 |
| Legal limit | — | **Day 90 from notification**, not from complete evidence [C1 cond. 13.4 P] |

### 10.5 Evidence

| Always | When relevant |
|---|---|
| Parcel number and what went wrong | Photos of goods, inner and outer packaging, label |
| Proof of value: receipt, invoice or listing with payment record | Weight and seal number |
| — | Police abstract for theft, obtained by **us** if it was in our custody |

The platform attaches its own custody, scan, door and photo records itself. A small seller without an invoice may use a listing plus an M-Pesa record. The recipient's own statement is always accepted as evidence, never as proof alone.

### 10.6 Who bears it

| Where it was lost | Customer paid by | Recovery |
|---|---|---|
| Platform system fault, or cause unknown | Platform | None |
| Partner carrier | Platform | Carrier repays what we paid, up to its contract limit; 7 working days to object |
| Pickup point | Platform | Host, for negligence or dishonesty, up to a contract limit; 24 hours to report damage on arrival |
| Freelance rider | Platform | Only for **proven** fault, after reply and appeal; limited per event; in instalments |
| Employed rider | Platform | Only wilful default, within section 19 |
| Seller's own rider | Seller | Not our carriage |
| Seller's packing or false declaration | Not owed | — |

**Never:** hold a rider's or host's whole pay, deduct before a decision, or make one party's recovery a condition of paying the customer.

### 10.7 Self-insurance

Pay the default limit from a budget; insure larger and accumulated losses. The insurance contract should say we may settle claims below an agreed amount without consent. Example only: if 3 in 1,000 parcels each cost the full KES 5,000, the budget is KES 15 a parcel. The loss rate is an assumption; replace it with pilot data.

## 11. Mapping to the model

### 11.1 What already fits

- `case` holds the conversation; its states need no change.
- `claim` states `SUBMITTED → UNDER_REVIEW → APPROVED | REJECTED → PAID` and the two-approver check.
- `cap_applied`, `declared_value`, `parcel_photo.stage = dispute`, `manifest_line.received_state`, `job.fault_attribution`, and `capacity_hold.kind = evidence`.

### 11.2 Gaps

| Record | Missing | Why |
|---|---|---|
| **claim** | `kind` beyond `lost`, `damaged`: add `wrong_contents`, `misdelivered`, `tampered`, `late` | Section 10.1 |
| **claim** | `claimant_kind`, `claimant_id`, `payee_organisation_id` | Seller and recipient may both complain; one is paid |
| **claim** | `notified_at`, `evidence_complete_at`, `decide_by`, `pay_by` | The 90 days run from notification |
| **claim** | `proven_value`, `fee_refund_amount`, `vat_treatment`, `limit_waived_reason?` | Sections 8.3, 10.2 |
| **claim** | `decision_reason`, `decision_code`, `submitted_by`, `appeal_of?` | Reasons and escalation are required; the approver check needs a stored submitter |
| **claim states** | `WAITING_ON_EVIDENCE`, `WITHDRAWN`, `PAYING`, `PAYMENT_FAILED` | A payout can stay unknown. `PAID` must follow a confirmed payment, never an approval |
| **claim_evidence** (new) | kind, object key, hash, supplied by, time | Evidence is now only text in `case_entry` |
| **claim_recovery** (new) | liable party, basis, amount, status (`PROPOSED`, `OBJECTED`, `AGREED`, `WAIVED`, `RECOVERED`), insurer reference | Keeps recovery separate from paying the customer |
| **parcel** | `terms_version`, `limit_shown`, `terms_accepted_at`, `protection_amount?`, `protection_price?` | Proof of what was shown |
| **parcel command** | `decide_claim` cannot follow `DELIVERED` | Leave the parcel `DELIVERED`; let the claim stand alone. Do not reopen the parcel |
| **custody_event** | `weight_g?`, `seal_number?`, `condition` | Only booking weight exists |
| **payment.kind** | `compensation`, `protection_fee`, `loss_recovery` | None fits. `refund` must keep meaning our own fee |
| **payment.subject_kind** | `claim` | — |
| **payment.method** | `mpesa_b2c` | Only incoming M-Pesa methods exist |
| **payment** | payee reference; unique outgoing payment per claim | Stops paying twice; the payout cannot be reversed |
| **case.kind** | `late`, `tampered` | Now falls into `other` |
| **disposal** | notices served, sale price, amount owed to depositor | Cap 38 accounting |

### 11.3 Rules to enforce in the domain

1. One open claim per parcel, and at most one compensation payment per claim.
2. Approved amount never exceeds the limit unless `limit_waived_reason` is set, which always needs two approvers.
3. The payee's number comes from the verified seller record. A number changed in the last 7 days needs a second approver.
4. An unknown payout is queried, never resent (R11).
5. Opening a dispute freezes the photos, CCTV request and custody records.
6. No fraud score rejects a claim.

## 12. Settings

Only `liability.cap_amount` exists today. Suggested names and defaults, all Proposals:

| Setting | Default |
|---|---|
| `liability.cap_amount` | KES 5,000 (exists) |
| `protection.enabled` | off |
| `protection.rate_percent` / `protection.minimum_fee` | 1.0 / KES 50 |
| `protection.max_declared_value` | KES 10,000 |
| `claims.visible_damage_hours` | 48 |
| `claims.hidden_damage_days` | 7 |
| `claims.not_received_days` | 30 |
| `claims.late_review_months` | 6 |
| `claims.auto_open_after_hours` | 72 |
| `claims.presumed_lost_working_days` | 15 |
| `claims.acknowledge_hours` | 24 |
| `claims.decide_days` / `claims.decide_max_days` | 7 / 14 |
| `claims.pay_working_days` | 3 |
| `claims.warn_day` / `claims.escalate_day` | 30 / 60 |
| `claims.legal_limit_days` | 90; may be lowered, never raised |
| `claims.second_approver_above` | KES 3,000 |
| `claims.appeal_days` | 14 (InPost uses 14 [O7 P]) |
| `claims.review_after_count` | 2 claims in 90 days from one party sends the next to manual review |
| `claims.late_fee_refund_hours` | 48 |
| `evidence.photo_days` / `evidence.cctv_days` | 90 / 45 |
| `recovery.object_working_days` | 7 |
| `recovery.freelance_max_per_event` | KES 1,000 |
| `recovery.freelance_max_share_percent` | 20% of a payout |

A claim uses the settings in force **at booking**, for the limit and windows. Otherwise a change alters a promise already made. [Proposal]

## 13. Terms to show

**At booking, before payment** (short text on the screen, not only a link):

1. "If we lose or damage this parcel we pay its proven value, up to KES 5,000, and refund delivery."
2. "You declared KES 8,000. You are protected for KES 5,000." Show the offer to raise it once available.
3. What we do not carry, and that false contents end the protection.
4. That the limit does not apply if our people steal the parcel or act deliberately.
5. How long there is to report, and how long we take to decide and pay.
6. Whether the recipient may open the parcel before accepting.

**At hand-over:**

1. "Check the outside before you accept. You can still report wrong or damaged contents for 7 days."
2. At a locker, after the door opens: "Something wrong? Put it back and tap here."
3. The recipient's own reference and how to report, by link, USSD or phone.
4. For goods: "Your seller handles refunds of the price. We handle loss and damage in delivery."

**On the website and at every point:** the full compensation policy, the complaint steps, and the regulator's contact. [C1 cond. 13.3 P; Inferred]

## 14. Questions

### 14.1 For a lawyer

1. Does Consumer Protection Act section 5 void a cap, or only an exclusion? Does a cap bind a recipient who never agreed to it?
2. Will the carve-outs in 10.2 keep a KES 5,000 cap enforceable after *Explorer*?
3. Is a higher limit for a higher fee "insurance business"?
4. Does entering a code count as having "signed for receipt" under condition 13.6.4? We propose saying it does not.
5. Are we a common carrier, and does the Carriers Act 1830 apply?
6. May our reporting windows be shorter than the regulator's six months?
7. Must the seller, the recipient or the owner be paid, and does paying one discharge us to the other?
8. What may we recover from a freelance rider, and does recovery affect their status?
9. What notice periods does Cap 38 set, and how do they fit with six months?
10. Is paying compensation by mobile money outside the National Payment System Act?
11. How should VAT section 17(9) be applied to a seller's claim, and what follows from the 2025 ruling on platforms' VAT?
12. What does regulation 13(3)'s "traces of theft or damage" ground mean?

### 14.2 For an insurer or broker

1. Carriers' liability, goods in transit, or both? Can recipients' claims be covered?
2. Can dishonesty of riders and hosts, and unexplained shortage, be bought back or covered by a fidelity policy?
3. Is a motorcycle with a locked box "a securely locked vehicle"?
4. How long may goods stay in a point or locker? Is an unattended locker acceptable?
5. What are the limits per parcel, per rider, per locker and per year?
6. May we settle below an agreed amount without consent? What excess?
7. Are signed custody records enough, or is a police abstract needed for every theft?
8. Will you underwrite optional per-parcel protection, at what rate, and with an interface?
9. What minimum premium and declarations apply to a business with no loss history?

## 15. What could not be verified

| Item | Why | How to settle it |
|---|---|---|
| Full text of every judgment in section 1.3 except J3, which was read as a third-party copy | Official site refuses automated access | Counsel |
| Whether any Kenyan statute now controls exemption clauses generally | J3 says none did for its facts; nothing newer found | Counsel |
| Final 2026 courier regulations | Draft in September 2026 (R16) | Ask the regulator |
| Cap 38 minimum periods | Only commentary was read | Counsel |
| Terms of Fargo, Wells Fargo, G4S, Posta, Glovo and Uber | Refused, missing or empty pages | Ask, or read a paper waybill |
| Whether Speedaf's "1000 shillings" minimum is the fee or the cover | Wording is unclear | Ask Speedaf |
| Kenyan policy wording, rates, minimum premium and per-parcel limits | Not published | Broker quotes |
| Claims frequency, fraud rates and control effectiveness in Kenya | Not found | Pilot data |
| Tribunal decision and tax ruling details [J6, T3] | Summaries only | Counsel, tax adviser |

**Refused or unreachable, not worked around:** kenyalaw.org and new.kenyalaw.org; bowmanslaw.com; safaricom.co.ke; inpost.co.uk; thecourierguy.co.za; express-g4s.com; uber.com; insurance.co-opbank.co.ke; innovation-village.com; fedex.com. Missing, empty or timed out: Fargo, Wells Fargo and Posta terms; g4s.com; dhl.com; centralbank.go.ke documents; sendyit.com.

**Refinements to earlier reports**
- R04 says compensation is paid within 90 days. That is right for **loss and damage**; delay is not included.
- R06 records Chui's unstated cap; its terms still state no figure.

## 16. Sources (all read 2026-12-25)

**Regulator**
- C1 National Courier licence template, 2026-07-30: http://www.ca.go.ke/sites/default/files/2026-07/NATIONAL%20COURIER%20OPERATOR%20LICENCE.pdf
- C2 Courier Hailing licence template, 2026-07-30: http://www.ca.go.ke/sites/default/files/2026-07/COURIER%20HAILING%20SERVICE%20PROVIDER%20LICENCE.pdf
- C3 Postal and Courier Services Regulations 2010 (text copy): https://ictpolicyafrica.org/api/documents/download?_id=5eb968587c7814001bc4bbea
- C4 Consumer Protection Regulations 2010: https://www.ca.go.ke/sites/default/files/2023-06/Consumer-Protection-Regulations-2010-1.pdf
- C5 Draft Security Guidelines for the Postal Sub-sector, 2024-04: https://www.ca.go.ke/sites/default/files/2024-04/Draft%20Security%20Guidelines%20for%20the%20Postal%20Sub-sector%20in%20Kenya.pdf
- C6 Guide to complaining to the Authority, 2026: https://businessradar.co.ke/communications-authority-consumer-complaint/

**Statutes**
- L1 Consumer Protection Act, No. 46 of 2012: https://www.parliament.go.ke/sites/default/files/2017-05/ConsumerProtectionActNo46of2012.pdf
- L2 Kenya Information and Communications Act, rev. 2020: https://ca.go.ke/sites/default/files/CA/Statutes%20and%20Regulations/Kenya-Information-and-Communication-Act-1998.pdf
- L3 Employment Act 2007, 2012 revision copy: https://www.asi.it/wp-content/uploads/2022/11/1_EmploymentAct.pdf
- L4 Insurance Act, 2023 edition: https://eprocedures.investkenya.go.ke/media/InsuranceAct.pdf
- L5 Judicature Act: https://lawguide.co.ke/wp-content/uploads/Judicature-Act.pdf
- L6 Carriers Act 1830 (UK): https://www.legislation.gov.uk/ukpga/Geo4and1Will4/11/68
- L7 Guide to limitation of actions, n.d.: https://businessradar.co.ke/limitation-of-actions-kenya/
- L8 Commentary on the Disposal of Uncollected Goods Act, Cap 38, n.d.: https://www.linkedin.com/pulse/disposal-uncollected-goods-under-assets-act-cap-38-laws-bonventure
- L9 Small Claims Court guide, 2026-12-05: https://businessradar.co.ke/small-claims-court-kenya-how-to-file/

**Judgments**
- J1 Onyango, 2008-05-30: https://new.kenyalaw.org/akn/ke/judgment/keca/2008/349/eng@2008-05-30; summary read: https://www.jibudocs.com/public/summaries/5530e453-ca18-a558-9620-c34ed96d8cd8
- J2 Tecrite [2015] KEHC 551, 2015-12-08, search summary; not opened
- J3 Consolidated Bank, 2018-06-22: https://www.sheriaplex.com/case-summaries/372-securicor-security-services-kenya-limited-v-consolidated-bank-of-kenya-limited-2015-eklr
- J4 Explorer, 2024-05-08: https://new.kenyalaw.org/akn/ke/judgment/kehc/2024/4774/eng@2024-05-08
- J5 Surgipharm, 2015-07-07: https://new.kenyalaw.org/akn/ke/judgment/kehc/2015/7613/eng@2015-07-07
- J6 Chania, 2022-08-19: https://new.kenyalaw.org/akn/ke/judgment/kecmat/2022/666/eng@2022-08-19
- J7 Musaji, 2024-03-04: https://new.kenyalaw.org/akn/ke/judgment/scc/2024/8/eng@2024-03-04
- J8 Case index on bailment, judy.legal, search summary; not opened
- J9 Big Road Enterprises v DHL [2017] KEHC 9918, search summary; not opened
- J10 Civil Suit 828 of 2009: http://kenyalaw.org/caselaw/cases/view/112766

**Operators**
- O1 Pickup Mtaani: https://new.pickupmtaani.com/terms
- O2 Easy Coach: https://easycoachkenya.com/EC_Terms_Conditions_Courier_Service.pdf
- O3 Speedaf Kenya: https://speedaf.com/ke-en/service-rule
- O4 Chui: https://www.chui.africa/en/terms
- O5 Bolt Send Kenya: https://bolt.eu/en-ke/support/articles/46797/
- O6 Freight Forwarders Kenya, 2021-09 file: https://freightforwarders.co.ke/wp-content/uploads/2021/09/FFK-TERMS-AND-CONDITIONS-OF-TRADING-STANDARD-TERMS-AND-CONDITIONS.pdf
- O7 InPost Paczkomat terms, valid from 2023-03-01: https://inpost.pl/sites/default/files/docs/regulaminy/terms-and-conditions-paczkomat-247-services-valid-01032023-864119.pdf
- O8 Dispatchly on InPost's courier terms, 2026: https://dispatch.ly/sla/inpost-pl
- O9 Evri: https://www.evri.com/terms-and-conditions
- O10 AAJ Express: https://aajexpress.org/terms-condition
- O11 Konga Kxpress: https://logistics.konga.com/terms
- O12 Pargo: https://pargo.co.za/terms-and-conditions/
- O13 TamTrak: https://tamtrak.com/shipment-liability-compensation-policy/
- O14 Vinted: https://www.vinted.co.uk/help/1127
- O15 SPX service point terms, Malaysia: https://spx.com.my/downloads/resource/SPX%20Service%20Point%20T&C.pdf

**Insurance**
- I1 GA proposal form, 2021-03 file: https://www.gainsuranceltd.com/ke/wp-content/uploads/2021/03/GOODS-IN-TRANSIT-PROPOSAL-FORM.pdf
- I2 Britam **Rwanda** goods-in-transit wording: https://rw.britam.com/images/FormsAndDownloads/Good-In-Transit-Insurance-Contract.pdf
- I3 Old Mutual: https://www.oldmutual.co.ke/business/employer-needs/goods-in-transit/
- I4 SanlamAllianz: https://ke.sanlamallianz.com/general-insurance/corporate/goods-in-transit
- I5 Kenya Orient: https://korient.co.ke/Products/Details/0603
- I6 Madison, goods in transit: https://www.madison.co.ke/protect-your-business/goods-in-transit/
- I7 GA, carriers' legal liability: https://www.gainsuranceltd.com/ke/insurance/carriers-legal-liability-insurance/
- I8 Madison, carriers' liability: https://www.madison.co.ke/protect-your-business/carriers-liability/
- I9 Broker guide to cost: https://bowman.co.ke/goods-in-transit-insurance-cost/
- I10 Curacel case study: https://www.curacel.co/post/blog-shipbubble-6x-growth-shipping-insurance
- I11 Business Daily on policyholder compensation, 2026: https://www.businessdailyafrica.com/bd/corporate/companies/no-extra-cost-for-insurers-policyholders-as-compensation-rises-5407624

**Labour, evidence and fraud**
- E1 Clay & Associates on driver status, 2026: https://clay-law.com/ride-hailing-drivers-employees-or-contractors-kenya/
- S1 Parcelproof on empty-parcel disputes: https://parcelproof.co.uk/guides/vinted-buyer-says-parcel-empty
- S2 Supervint on locker mix-ups: https://supervint.com/guides/vinted-wrong-parcel-from-locker
- S3 nShift on return fraud: https://nshift.com/blog/what-is-return-fraud
- N1 Techish, 2026-08-26: https://tech-ish.com/2026/08/26/from-20-september-uber-bolt-and-glovo-must-record-what-is-inside-your-parcel/
- N2 Nairobi Law Monthly, 2026-08: https://nairobilawmonthly.com/delivery-apps-to-record-parcel-contents-under-new-ca-rules/
- N3 Eastleigh Voice, 2025-06: https://eastleighvoice.co.ke/national/160694/kitui-mca-arrested-over-theft-of-mobile-accessories-worth-sh19-million

**Payments and tax**
- M1 M-Pesa bulk payment guide, checked by its author 2026-11-08: https://businessradar.co.ke/m-pesa-bulk-payments-guide/
- M2 Bowmans on payment service providers, search summary; page refused access: https://bowmanslaw.com/insights/kenya-the-high-court-upholds-wide-interpretation-of-payment-service-providers/
- T1 Value Added Tax Act, Cap 476, 2026: https://www.kra.go.ke/images/publications/Value-Added-Tax-Act-2026.pdf
- T2 Income Tax Act, Cap 470, 2026: https://www.kra.go.ke/images/publications/Income-Tax-Act-2026.pdf
- T3 Sendy v Kenya Revenue Authority [2025] KEHC 14814, 2025-10-23, search summary; not opened
