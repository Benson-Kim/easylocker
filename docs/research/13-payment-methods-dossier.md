# Research 13: payment methods dossier (Airtel Money, bank and PesaLink, crypto)

Compiled 2026-12-24 for the authors of the payment adapters. Desk research on public pages; no account was opened, no API was called and nothing was tested. Not legal advice.

M-Pesa is covered by [research 11](11-provider-integration-dossier.md) and is mentioned here only where another method differs. The rules this must fit are ADR 0003, 0013 and 0018 and [state machine section 8](../domain/state-machines.md).

**Every source below was read on 2026-12-24.** Source ids (A1, K1...) resolve to URLs in section 9. Dates given with a source are the page's own.

| Grade | Meaning |
|---|---|
| **Primary** | Read on the provider's or regulator's own page |
| **Secondary** | Third party: law firm, press, developer guide, open-source library |
| **Summary** | Only a search-engine summary was seen; the page was not opened |
| **Inferred** | Our reasoning from the facts cited; no source says it |
| **Not found** | Searched, no source located |

## 0. What changes the build

1. **One aggregator covers Airtel Money and PesaLink.** Paystack documents both for Kenyan businesses, with a status query, signed webhooks and three days of webhook retries. Airtel's own Kenyan documentation needs a login. [K1-K6, Primary]
2. **PesaLink cannot be integrated directly by an ordinary merchant.** It asks for a CBK licence, a sponsor bank and ISO 27001 or equivalent. Go through a bank or an aggregator. [B3, Primary]
3. **Only Airtel Money suits a payment made at the locker.** The bank method makes the payer type an account number and a reference in another app; crypto depends on a network, a quote and a licence. [Inferred from K2, K3, section 5]
4. **"A licensed crypto provider that settles in KES" cannot be shown to exist today.** Licensing became compulsory on 4 November 2026. On 17 November neither regulator had published a list of licensees, and we found none since. Keep crypto switched off. [L1, L6, L7, Secondary]
5. **No crypto provider we read documents a fixed KES quote, KES settlement and a Kenyan licence together.** [Section 4.3]
6. **Provider fees now carry VAT.** Fees for payment processing, settlement, gateway and aggregation are not exempt; the Act's key date is 1 July 2026. Ask whether each quoted rate includes it. [T1, Primary; T2, Secondary]
7. **One callback timer for all methods will not work.** An Airtel prompt lives 180 seconds, a PesaLink account 25 minutes, a crypto session about 30 minutes. [K2, K3, C5, C8, Primary]
8. **Paid is not refunded cleanly by every route.** A bank refund can stall until the customer supplies bank details, and a crypto refund is a new transfer. Refunds need their own waiting state and owner. [K7, C6, Primary]

## 1. Airtel Money

### 1.1 Ways to collect

| Route | Direct contract? | Finding | Grade |
|---|---|---|---|
| Merchant-initiated prompt through Airtel's Collection API | Yes, with Airtel Kenya | The developer portal is now managed per country. Choosing Kenya leads to a login page, so no Airtel document could be read [A1] | Primary (for the login) |
| Merchant-initiated prompt through an aggregator | No | Paystack [K2], HoneyCoin [H2]; EBANX lists it too, for cross-border merchants [E1] | Primary |
| Customer-initiated push to our M-Pesa PayBill or till from an Airtel wallet | No new contract | Reported to work: tills free, PayBills with a standard fee [A5] | Summary |
| Customer-initiated push to an Airtel merchant number | Yes | How to obtain one, and its notification interface: not found | Not found |

The third route matters: some Airtel users may already be able to pay our existing PayBill by hand. Whether such a payment appears in the M-Pesa C2B notification like any other is **not found**. Test it before relying on it.

### 1.2 Direct interface

Everything here is **Secondary**: a developer guide updated 20 July 2026 [A2], an open-source Laravel library [A3], and a Tanzanian Python library [A4]. Treat names as provisional until the portal is read.

| Topic | Reported behaviour | Source |
|---|---|---|
| Hosts | UAT `https://openapiuat.airtel.africa`; production `https://openapi.airtel.africa` | A2 |
| Authentication | POST `/auth/oauth2/token`, client credentials; token lasts 3600 s | A2 |
| Start collection | POST `/merchant/v2/payments/`, headers `X-Country: KE`, `X-Currency: KES`; phone without the country code; `reference` and `transaction.id` are ours | A2 |
| Synchronous reply | `ESB000010` means accepted, **not paid** | A2 |
| Callback | Sent to the URL set in the portal; identified by our `transaction.id`; carries `transaction.status_code` | A2 |
| Callback authentication | Optional; must be enabled | A3 |
| Status query | GET by our transaction id | A2, A3 |
| Status codes | `TS` success, `TF` failed, `TA` ambiguous, `TIP` in progress | A2, A4 |
| Failure codes | `ESB000001` general, `04` unavailable, `08` invalid, `11` subscriber not found, `14` insufficient funds, `33` transaction limit, `36` daily limit, `39` timed out, `41` PIN locked, `45` duplicate transaction id | A4 (Tanzania) |
| Duplicates | Our `transaction.id` must be new; a repeat gives `ESB000045` | A4 |
| Refund | By `airtel_money_id`. **Conflict:** A3 says partial or full, A4 shows full only | A3, A4 |
| Network rule | Requests from an IP address not on the allow-list are declined | A3 |
| Approval | Each product needs approval; "Partially Approved" is test, "Approved" is production | A3 |

`TA`, `TIP`, `ESB000001`, `ESB000004` and `ESB000039` must not fail a payment: query first. A billing vendor's documentation says the same: re-check the status before advising a retry, because a retry can charge the payer twice [A6, Secondary].

### 1.3 Settlement, limits, fees

| Fact | Source | Grade |
|---|---|---|
| Limits: KES 250,000 per transaction, KES 500,000 per day and maximum balance (7 Dec 2026) | A7 | Secondary |
| Sending to another Airtel user has been charged since 26 Nov 2026 above KES 100 (KES 7 for 101-500, KES 13 for 501-1,000). These are person-to-person charges | A7 | Secondary |
| Merchant collection fee, who bears it, settlement time, statement file for a direct contract | - | Not found |
| Airtel had 11.1% of mobile money subscriptions in June 2026; M-Pesa 88.8% | A7 | Secondary |

### 1.4 What goes wrong

- **Late or missing callback.** Airtel's retry rule was not found. Assume none, as with M-Pesa, and query. [Not found]
- **Unattended duplicate prompts.** Never send a second prompt while the first is unresolved. [Inferred from A6]
- **Wrong reference or name mismatch** hardly arises: we supply the reference and the phone number in the prompt. The payer can still be someone other than the sender. [Inferred]
- **Wrong network.** A prefix does not prove the network (research 11, section 4). Ask the payer to choose; never infer it.
- **Downtime.** An aggregator logged short Airtel Kenya incidents on 5 and 6 November 2026, each cleared in about an hour; a tracker's last acknowledged outage was 20 February 2026. [A8, Summary]

### 1.5 Onboarding

Business registration documents before production; "a few days" [A2, Secondary]. A named lead time from Airtel Kenya: not found.

## 2. Bank transfer and PesaLink

### 2.1 Ways to collect

| Route | Who can use it | Finding | Grade |
|---|---|---|---|
| PesaLink push to our ordinary bank account | Anyone | The payer enters account or phone and amount, and confirms the name. **The reference is optional** [B1] | Primary |
| PesaLink direct API | Licensed institutions | CBK licence, sponsor bank, National Payment System compliance, ISO 27001 or equivalent [B3] | Primary |
| Temporary account per payment | Aggregator customers | Paystack [K3], HoneyCoin [H3] | Primary |
| Permanent customer number on a shared account | Aggregator customers | IntaSend gives one account number for bank transfer or M-Pesa PayBill [I1] | Primary |
| Bank notification of credits on our own account | Bank customers | KCB Buni posts each credit to our URL [B5]. KCB and Equity developer sites refused access | Secondary |

PesaLink announced wider API access for fintechs and microfinance lenders on 2 December 2026, without price, date or scope, and said Airtel Money is joining the network [B4, Secondary]. If so, an Airtel wallet may later pay a bank account number too; not confirmed.

### 2.2 The interface

**Paystack, `bank_transfer` charge** [K3, Primary]

- Support must enable it; registered Kenyan businesses only.
- POST `https://api.paystack.co/charge` returns a temporary `account_number` at DTB in Paystack's name, a `transaction_reference` for the payer to type as the narration, and `account_expires_at`, at most **25 minutes** ahead.
- A matched payment sends `charge.success`. A wrong amount is rejected with `bank.transfer.rejected` and refunded automatically.
- Without the reference the payment may not reconcile.
- **Customers who bank with DTB cannot pay this way.**

**HoneyCoin, bank deposit** [H3, Primary]

- POST `/api/b2b/fiat/deposit/bank-transfer` returns a temporary virtual account for an exact amount. The sample expiry is two hours.
- A late or different amount "may fail automatic reconciliation".
- Errors to handle: `409 DUPLICATE_EXTERNAL_REFERENCE`, `503 VIRTUAL_ACCOUNT_CREATION_FAILED`.

**KCB instant notification** [B5, Secondary; January 2025, edited August]

- POST to our HTTPS URL for each successful credit, with a `Signature` header. We must acknowledge with a set JSON body.
- Fields include `transactionReference`, `requestId`, `transactionAmount`, `currency`, `customerReference`, `customerName`, `customerMobileNumber`, `narration`, `creditAccountIdentifier`.
- A status query for a missed credit: not found. Without one, this route fails ADR 0013's test.

### 2.3 Settlement, limits, fees

| Fact | Source | Grade |
|---|---|---|
| PesaLink carries up to KES 999,999 per transaction; a bank may set less; it runs day and night | B1, B2 | Primary |
| A daily PesaLink limit | - | Not found |
| Payer's fee: recommended as free below KES 1,000 and KES 20 above. KCB, Co-op, NCBA, Absa and Stanbic adopted it; Equity, Standard Chartered and I&M had not | B4 | Secondary |
| Paystack's own fee for PesaLink | - | Not found |
| Settlement by Paystack: T+2 working days to a bank account or M-Pesa wallet | K8 | Primary |

### 2.4 What goes wrong

- **Missing or mistyped reference.** The most likely fault, because the payer types it. The money sits with the aggregator or in our account, unmatched. Needs a finance queue keyed by amount, time and payer name. [Inferred from B1, K3]
- **Name mismatch.** The payer's bank shows "Paystack Payments Kenya Limited", not us [K3, Primary]. Say so on the payment screen, or careful payers will stop. [Inferred]
- **Wrong amount.** Rejected and refunded at Paystack; uncertain at HoneyCoin; simply credited in our own account.
- **Paid after expiry.** Treat as money received without a payment. A closed payment moves to `PAID` only when finance accepts it.
- **Paid twice.** One reference can receive two transfers. [Inferred]
- **Downtime.** PesaLink's 99.99% uptime is its own claim [B2]. Time to return a failed transfer: not found.

### 2.5 Onboarding

PesaLink directly: not open to us [B3]. A bank notification service needs an account at that bank and is not self-service [B5, Secondary]. Lead time: not found.

## 3. Aggregators

### 3.1 Who offers several methods through one interface

| Provider | Airtel | PesaLink or bank | Crypto | M-Pesa | On the CBK payment provider register? |
|---|---|---|---|---|---|
| **Paystack** | Yes [K2] | Yes [K3] | No [K1] | Yes [K1] | Yes, 8 Nov 2022 [R1] |
| **HoneyCoin** | Yes [H1, H2] | Yes [H3] | Yes [H5] | Yes [H1] | Not in either copy we read [R1, R2] |
| **IntaSend** | **Not documented for Kenya** [I2]; its FAQ claims it [I4] | Yes [I1, I2] | Yes, at checkout [I3] | Yes [I2] | Not in either copy we read [R1, R2] |
| **Pesapal** | Not verified | Not verified | No mention | Mobile money [P1] | Yes, 1 June 2021 [R1] |
| **Kopo Kopo** | No | No | No | M-Pesa only [O1] | Yes, 10 April 2026 [R1] |
| **dLocal, EBANX** | Yes [E1, E2] | - | - | Yes | dLocal yes [R1]; EBANX not checked |

Provider cells are Primary except dLocal's (Summary). R1 is a copy of the register as at 10 August 2026, last checked 1 December; R2 a copy as at 17 June 2026. The regulator's own file could not be opened. A name missing from a copy proves nothing: a firm may be listed under another company name or work under a partner's licence. IntaSend says only that funds are held by "licensed banking partners" [I5, Primary]. HoneyCoin's own list of licences names the Czech Republic, Canada and Rwanda, not Kenya [H8, Primary].

### 3.2 Interface compared

| | Paystack | HoneyCoin | IntaSend | Pesapal |
|---|---|---|---|---|
| Authentication | Secret key as bearer token | API key plus public key exchanged for a short-lived bearer token [H1] | Secret key as bearer token [I1] | Token from consumer key and secret [P1] |
| Our reference | `reference`; a repeat is refused [K9] | `externalReference`, unique per account [H4] | `api_ref` [I2]; uniqueness not found | `id` / `MerchantReference` [P1] |
| Safe retry of a start request | Refused as duplicate; then verify | `X-Idempotency-Key`: the same reply for one hour. Do not change key or reference after a timeout [H4] | Not found for collections | Not found |
| Status query | `/transaction/verify/:reference`; `/charge/:reference` while pending; wait 10 s or more before checking [K4, K5] | GET `/api/b2b/transactions/{id or our reference}` [H2] | POST `/payment/status/` [I6] | `GetTransactionStatus`, "only reliable way" [P2] |
| Callback proof | HMAC-SHA512 over timestamp and raw body, 300 s window [K6] | HMAC-SHA256 over timestamp and raw body [H6] | **No signature.** A fixed secret is sent in the body [I7] | None described; carries no result [P3] |
| Callback retries | Every 3 minutes for 4 tries, then hourly for 72 h [K6] | **3 attempts only**; a resend call exists [H6] | Not found | May repeat [P3] |
| Failure callback | No: only successful transactions [K4] | Yes [H6] | Yes [I7] | Notification only [P3] |
| Refund | API. Up to 10 business days after `processed`. `needs-attention` waits for bank details [K7] | Mobile money only, full amount only [H7] | API, partial allowed above KES 10, within 120 days [I8] | One per payment; mobile money full only; the merchant account must approve [P4] |
| Sandbox | Test keys; a test number for M-Pesa only was found [K10] | Full, with success and failure numbers, for `KES` [H9] | Yes [I6] | Yes [P1] |

All Primary. Two traps: Pesapal returns most errors with HTTP 200 [P1], and IntaSend has a `PARTIAL` state for a PayBill payment below the amount due and `ON-HOLD` for one under risk review: neither is paid [I6].

HoneyCoin refuses an identical payment sent again within two minutes [H15, Primary].

**Airtel through Paystack** [K2, Primary]: POST `/charge` with `mobile_money: {phone, provider: "atl"}`, `KES` and an email address. The reply is `pay_offline`. The customer has **180 seconds**; then call Verify. The email field needs a decision: many payers will have none, and we must not invent personal data. A fixed address of ours is the likely answer; confirm it with Paystack.

A third-party guide says Paystack has no separate Airtel channel [K11, Secondary]. Paystack's own page contradicts it and is followed here.

### 3.3 Settlement, fees, limits

| Fact | Source | Grade |
|---|---|---|
| Paystack: M-Pesa 1.5%; cards 2.9% local, 3.8% international; no setup or monthly fee; **Airtel and PesaLink rates are not on the page** | K8 | Primary |
| Paystack settles T+2 working days; an API lists settlements and the transactions in each | K8, K12 | Primary |
| Paystack's Kenya group showed 99.87% (October), 100% (November), 99.99% (December to date) | K13 | Primary |
| HoneyCoin limits: mobile money KES 5 to 250,000; bank KES 10 to 10,000,000 on collections. Your account may have less | H10 | Primary |
| HoneyCoin settles on request from a ledger balance to bank or mobile money; its staff process it; the feature is enabled per account | H11 | Primary |
| HoneyCoin fees | - | Not found |
| IntaSend: 3% on local M-Pesa collections | I4 | Primary |

HoneyCoin's bank limit exceeds PesaLink's 999,999, so its bank route is not only PesaLink. [Inferred]

### 3.4 Onboarding

Paystack Kenya: certificate of incorporation or CR12, director's ID, Kenyan bank account [K11, Secondary]. Lead time for any aggregator: not found.

## 4. Crypto settling in KES

### 4.1 The law as of 24 December 2026

The Act and Regulations could not be opened on the official site. **Everything here is Secondary** unless marked. Counsel must read the text.

| Point | Source |
|---|---|
| Virtual Asset Service Providers Act, No. 20 of 2025. Assent 15 October 2025, in force 4 November 2025; one-year transition ended **4 November 2026** | L1, L2 |
| Regulations: Legal Notice 134 of 2026, gazetted 22 July 2026 | L1, L2 |
| Central Bank licenses custodial wallets, **payment processors** and stablecoin issuers; Capital Markets Authority licenses exchanges, brokers and others | L2, L3 |
| Payment processor licence covers arranging transactions between virtual assets and fiat money. Paid-up capital KES 10 million | L2, L4 |
| Offshore firms that serve or earn from Kenyans are covered, with or without a presence here | L3 |
| Unlicensed operation: a company up to KES 25 million; a person up to KES 10 million, five years, or both | L3, L6 |
| Joint notice of 13 November 2026: anyone providing or intending to provide services must apply; lists of licensees will be published | L7 |
| On 17 November 2026 neither regulator had published a list. Pending applicants have no protection | L6 |
| A 2015 Central Bank circular warning banks against virtual currency is not known to be withdrawn | L8 |
| Cryptocurrency is not legal tender | L9 |

**No licensee was found.** That is not proof that none exists; check both regulators' sites by hand before any contract.

### 4.2 Tax, and the merchant's position

| Point | Source | Grade |
|---|---|---|
| The 3% Digital Asset Tax on transfers was repealed from 1 July 2025 | T3 | Secondary |
| It was replaced by **10% excise on the fee** a provider charges, not on the amount moved | T4 | Secondary |
| A 0.05% levy on exchange and token-platform transactions in the draft regulations was dropped from the final text | L8 | Secondary |
| Providers must file information returns on virtual asset transactions (Finance Act 2026) | T1 Primary; T2 | Primary / Secondary |
| Whether a crypto processor's fee also bears VAT | L9 calls the VAT position unclear | Secondary |

A merchant that never holds coins and receives only KES:

| Question | Finding | Grade |
|---|---|---|
| Needs its own licence? | One firm says generally no: accepting virtual assets for one's own goods or services is not itself a virtual asset service. The processor needs the licence (17 Aug 2026) [L4]. Another says a gateway that takes crypto and settles shillings likely needs the processor licence [L5]. **No regulator's statement was found** | Secondary |
| What would change that? | Holding coins or keys, converting for others, taking money that is not our own fee, or promoting the provider's service as ours | Inferred |
| Who screens customers, sanctions and source of funds? | The provider. It is a reporting institution: identity checks, monitoring, suspicious transaction reports, sanctions screening, sender and receiver data, seven-year records [L3, L10] | Secondary |
| What stays with us? | Not dealing in money we know or suspect is criminal, answering the provider's queries, our own tax and accounts in KES, data protection for anything we pass on | Inferred; ask counsel |
| What are we still exposed to? | The provider being refused a licence, freezing funds or failing before it pays us; our bank objecting; refund disputes | Inferred |

### 4.3 Providers

| | HoneyCoin | Minisend | E-Sarif Checkout |
|---|---|---|---|
| Priced in | USDC or USDT [H5] | USDC [C1] | **KES**, with an exact coin amount quoted [C5] |
| KES rate fixed at checkout | Not stated. Fixed quotes exist for later swaps and settlements [H11] | **No**: KES rate is set at settlement [C3] | A quote with an expiry; whether the KES we receive is guaranteed was not confirmed |
| KES settlement | Collect to a coin balance, then settle [H5, H11]; or its off-ramp pays a bank, PayBill, till or mobile wallet directly [H12] | M-Pesa, till, PayBill or bank [C1] | KES over M-Pesa only; the default is USDT [C5] |
| Time allowed | `expiresAt` in the reply; length not stated | 30 minutes [C1] | Sample 1,800 s [C5] |
| Status query | Yes [H5] | Yes, without a key [C1] | Yes [C5] |
| Test mode | Creates addresses; does not simulate the chain. **Real coins sent to a sandbox address can be lost** [H5, H13] | None [C1] | Yes [C5] |
| Kenyan licence claimed | No [H8] | Not seen | Not seen |
| Main objection | We would hold a coin balance on the first route | KES amount unknown until paid | Terms page is a **placeholder**; early access [C6] |

All Primary. HoneyCoin's Crypto Charge breaks ADR 0018, because the balance is in coins. Its off-ramp fits better, but is written for a customer cashing out. Ask whether a merchant may use it to be paid.

IntaSend's checkout lists crypto for KES [I3, Primary]; quote, networks and settlement were not documented on the pages read. Others named in the market (Yellow Card, Kotani Pay, ElementPay, Ivorypay) had no readable evidence of all three needs: hosted checkout, fixed quote, KES settlement.

### 4.4 When the payment is wrong

| Case | HoneyCoin | Minisend | E-Sarif |
|---|---|---|---|
| Underpaid or overpaid | Crypto Charge: `failed`, **no automatic refund** [H5]. Off-ramp: `failed`, automatic refund attempted [H12] | `checkout.completed` **still fires**; `amount_matched` is false when off by more than $0.01 [C4]. Overpayment credited or refunded on request [C2] | Not stated |
| Late | The listener is removed at expiry; do not reuse the address [H12] | Session `expired` | Not stated |
| Wrong network or coin | Fails [H12] | "Aren't detected and can't be returned" [C1]; its marketing FAQ says wrong assets are refunded [C2]. **Conflict** | Not stated |
| Refund | Off-ramp: on-chain, to `refundAddress` or the sending address [H12] | On request [C2] | Full or partial, on-chain or M-Pesa [C5] |

All Primary. Rules for any adapter [Inferred]:

- Settle on the KES amount from the status query, never on an event's name. Minisend shows why.
- Do not send a refund to the sending address by default. It may belong to an exchange, and the coins would not reach the customer. Collect a refund address.
- There is no chargeback. Minisend's terms call on-chain transactions final [C7, Primary]. Every correction is a new transfer that someone must approve.
- State the refund in KES. Who bears the rate change is a decision for the terms of sale.

### 4.5 Confirmation time, and which coins

One large provider's published standard [C8, Primary]. Others may credit sooner or later.

| Network | Confirmations | About |
|---|---|---|
| Solana | 1 | under 1 s |
| Avalanche | 1 | 2 s |
| Stellar | 1 | 5 s |
| Polygon | 2-3 | 8 s |
| Ethereum | 12 | 3 min |
| Base, Optimism | 12 Ethereum blocks | 3-9 min |
| Arbitrum | 12 Ethereum blocks | 4-6 min |
| Bitcoin | 4 | 40 min |

This is chain time only. Conversion and KES payout come after it.

**Use stablecoins only.** A volatile coin adds price movement between quote, confirmation and refund, and Bitcoin is far too slow for a counter. [Inferred from C8] Offer two or three networks, not nine: each one adds a way to send to the wrong place. Solana and Polygon are fast and HoneyCoin supports both [H14]; Tron takes USDT only there [H14].

## 5. Comparison

| | M-Pesa prompt (research 11) | Airtel prompt | PesaLink by temporary account | Bank transfer, own account | Crypto, stablecoin |
|---|---|---|---|---|---|
| Payer's effort | PIN | PIN | Open bank app, type account, amount and reference | Same | Open wallet, choose network, send exact amount |
| Time to confirmation | Seconds | Seconds once the PIN is entered; window 180 s [K2] | Seconds to minutes after sending; window 25 min [K3] | Depends on the bank's notice | Seconds to 9 min on chain [C8], plus the provider's processing |
| Status query | Yes | Yes [K4, A2] | Yes [K4] | Not found | Yes [H5, C1, C5] |
| Refund path | Reversal API | API; partial refunds uncertain direct | API; may need the payer's bank details [K7] | We send a new transfer | New transfer, or none |
| Wrong amount possible | No | No | Yes; rejected and refunded [K3] | Yes; credited | Yes; differs by provider |
| Legal position | Settled | Settled | Settled | Settled | **No licensed provider found** |
| **At an unattended locker** | **Yes** | **Yes**, once a pilot shows query times | **No.** Pay ahead only | **No.** Invoices only | **No** |

Confirmation times in "seconds" for the two prompts and for PesaLink are Inferred from how they work; no provider publishes a figure. Measure them. "Settled" is likewise our reading, not a cited opinion.

## 6. Recommended order and shortlist

1. **Airtel Money through Paystack.** Public documents, a status query by our own reference, the strongest callback retries of the four, and on the register copy we read. It also gives a second route for M-Pesa.
2. **PesaLink through the same adapter**, for payments made ahead and for organisation invoices. Hide it at the locker, and tell DTB customers to choose another method.
3. **Bank notification on our own account**, only if invoices above KES 999,999 or a bank's terms call for it, and only with a way to query a missed credit.
4. **Airtel direct**, later, if volume makes the aggregator's fee matter or Paystack's Airtel route proves unreliable.
5. **Crypto: build the port and the case types, not an adapter.** Start when a provider appears on a regulator's published list and answers section 7.3 in writing. First candidates: HoneyCoin (off-ramp route), then E-Sarif, which prices in KES but is not finished. Minisend fails the fixed-KES test today.

| Role | Choice | Why not the others |
|---|---|---|
| First aggregator | Paystack | Pesapal: which wallets it carries was not verified, and it uses a redirect page. IntaSend: unsigned webhooks, no documented Airtel in Kenya |
| Second, in reserve | HoneyCoin | Widest coverage and best retry rules, but no Kenyan licence shown, three webhook attempts, mobile refunds full only |
| Crypto | None yet | Section 4.1 |

Keep a direct M-Pesa contract as ADR 0018 has it. One aggregator for everything would be one failure for everything.

## 7. Questions for the owner to put

### 7.1 To a lawyer

1. Does a merchant that receives only KES through a processor, for its own service fee, need any licence under the 2025 Act? May we rely on that before a regulator says so?
2. Is the processor's licence enough, or must it hold a foreign-exchange authorisation as well?
3. If the processor is unlicensed or its application is pending, what is our liability, and our directors'?
4. Does the 2015 Central Bank circular let our bank close the account over such receipts?
5. Do we have duties of our own on sanctions, source of funds or suspicious payments?
6. What must our terms say about refunds: KES value, who bears rate changes and network fees, unclaimed money, and payments sent on the wrong network?
7. How long may we hold money we cannot match to a payer, and what then?
8. VAT on provider fees: can we recover it? Does the new withholding rule on card merchant fees apply to us if we ever take cards? [T2]
9. Which payer data may we store (bank name, account, wallet address), and for how long?

### 7.2 To Paystack, Airtel, HoneyCoin and any bank

1. Written fees for Airtel and PesaLink, with VAT shown. Who bears them, and are they returned on a refund?
2. Settlement day for each method, the statement format, and the field that ties a settlement line to our reference.
3. Which Central Bank authorisation covers you for this service, and in which company's name?
4. How soon does the status query give a final answer after the PIN is entered? How long can a payment be looked up?
5. Every status and failure code for Airtel, and which are not final.
6. Partial refunds by method, time limit, and what happens to a closed wallet.
7. A transfer with a missing or wrong reference: who finds it, how long is it held, how is it returned?
8. Can the payer see our trading name?
9. What may we send when the payer has no email address?
10. Test data for Airtel and PesaLink, rate limits, callback addresses, outage notices, and lead time from application to live.
11. To Airtel: does a wallet payment to our M-Pesa PayBill carry our account reference?

### 7.3 To a crypto provider, in addition

1. Your licence number, the regulator, and the published list showing it. If you rely on a partner's, whose?
2. Will you quote in KES, hold the quote until expiry, and pay us that KES amount whatever the market does?
3. Can we be paid without ever holding a coin balance?
4. Underpaid, overpaid, late, wrong coin, wrong network: outcome, time and cost for each?
5. Confirmations you require on each network, and can a payment you confirmed be undone?
6. Does the status query return expected and received amounts, coin, network, transaction hash, rate, KES amount and payout reference?
7. Refunds: who starts them, in what currency, to which address, at whose cost?
8. If screening blocks a payment after the customer has sent it, what do you tell us and what may we tell the customer?
9. Where is our KES held before payout, and what happens to it if you fail?

## 8. Fit with the payment model

### 8.1 States

**No new state is needed.** Provider statuses map as follows. The mapping is ours; the statuses are from the sources in brackets.

| Ours | Paystack [K4] | Airtel direct [A2, A4] | HoneyCoin [H2, H5] | Minisend [C1] |
|---|---|---|---|---|
| `PENDING` | `pending`, `ongoing`, `processing`, `queued`; from the charge call `pay_offline` [K2], `pending_bank_transfer` [K3] | `TIP` | `pending` | `pending`, `deposit_received`, `settling` |
| `PAID` | `success`, amount and currency equal | `TS` | `successful` | `completed` **and** the KES received equals the amount due |
| `FAILED` | `failed` | `TF` | `failed` | `failed` |
| `EXPIRED` | `abandoned`, or past `account_expires_at` with no money | `ESB000039`, only after a query | `failed` with the "no funds received" note | `expired` |
| `UNKNOWN` | no answer from Verify, or amounts disagree | `TA`, no answer | no answer | `amount_matched` false, no answer |
| `REFUNDED` | `reversed`, after a refund of ours; otherwise a finance case | refund `TS` | refund `successful` | manual |

Rules the state machine needs settled:

1. **The wait before `UNKNOWN` must be per method.** `payment.callback_wait_seconds` is one value. Suggested starts: Airtel 200 s, PesaLink 27 min, crypto 35 min.
2. **`EXPIRED` for a bank or crypto payment needs a final query at the deadline.** Paystack sends no failure webhook [K4], so silence is normal there.
3. **"Money seen, not settled" stays `PENDING`** with `first_heard_at` set. The screen should say the money was seen, so nobody pays twice.
4. **A refund waiting on the customer** (Paystack `needs-attention`) keeps the refund payment `UNKNOWN` with an owner, and opens a case that asks for bank details.
5. **A refused wrong amount** (`bank.transfer.rejected`) makes the payment `FAILED`. The provider returns the money, so we hold nothing.
6. **A `reversed` payment that we did not refund** has no transition today: `PAID` moves only through our own refunds. Send it to finance.

### 8.2 What `docs/domain/model.md` lacks

| Need | Suggested addition | Why |
|---|---|---|
| Deadline shown to the payer | `payment.pay_by ts?` | Account, session and quote expiry |
| What to show the payer | `payment.pay_instructions json?` (account, bank, account name, narration, address, network, checkout link) | Must survive a restart. A checkout link is shown in our own app or web page only: our messages never contain payment links |
| Wallet or network chosen by the payer | `payment.payer_network text?` | A prefix must not decide it |
| Payer's name as reported | `payment.payer_name text?` | Matching transfers without a reference; personal data, so set a retention rule |
| Several receipts for one payment | new `payment_receipt` (payment, provider, receipt **U** with provider, amount, currency, received_at, matched) | Double or split transfers; money with no payment at all (payment empty) |
| Provider's fee | `payment.provider_fee num?`, `provider_fee_tax num?` | Net settlement and VAT |
| Settlement to our bank | new `provider_settlement` and lines (provider, settlement id, date, gross, fee, net, bank reference, status) | `settlement_statement` is per organisation, not per provider |
| Refund destination and expected date | `payment.refund_destination json?`, `refund_due_by ts?` | Bank details, refund address, up to 10 business days |
| Crypto evidence, when built | new `payment_crypto` (asset, network, address, expected and received amount, transaction hash, rate, quote expiry) | Kept apart so ordinary payments stay simple |

`method` needs no new value. Record the aggregator in `provider`, so one method can move between providers. `prompt_reference` can hold the provider's id, or our own where the provider queries by it.

`provider_event_id` as "reference plus hash" also works here. HoneyCoin suggests event, transaction id and status as its key [H6].

Bank details, refund addresses and payer names are sensitive: restrict who reads them, mask them on screen and keep them out of logs.

## 9. Sources (all read 2026-12-24)

**Airtel**
- A1 https://developers.airtel.africa and https://developers.airtelkenya.com/user/login (login required)
- A2 https://mctaba.com/learn/mpesa/airtel-money-integration-kenya (updated 20 Jul 2026)
- A3 https://raw.githubusercontent.com/mtvbrianking/laravel-airtel-money/master/README.md
- A4 https://ronaldgosso.github.io/pyairtel
- A5 https://hapakenya.com/2026/04/14/how-airtel-money-is-making-m-pesa-paybill-payments-more-affordable/ (summary)
- A6 https://docs.centipidbilling.com/billing/payment-gateways/airtel-money.md
- A7 https://techweez.com/2026/12/07/airtel-money-fees-no-longer-free-see-new-charges/
- A8 Search summaries of servicealert.ai (dLocal incidents) and StatusGator (Airtel); neither page opened

**Bank and PesaLink**
- B1 https://pesalink.co.ke/resource-center/faqs
- B2 https://pesalink.co.ke/ and https://pesalink.co.ke/our-products
- B3 https://pesalink.co.ke/contact-overview/integration-inquiries
- B4 https://thecondia.com/pesalink-fintechs-api-takes-mpesa/ (2 Dec 2026); also https://streamlinefeed.co.ke/news/kenyas-pesalink-pledges-wider-api-access-for-fintechs-and-microfinance-lenders
- B5 https://dev.to/msnmongare/instant-payment-notification-ipn-api-integration-with-kcb-bank-buni-api-gateway-4pdc

**Paystack**
- K1 https://paystack.com/docs/v2/raw/ke/payments.md
- K2 https://paystack.com/docs/v2/raw/ke/payments/channels/mobile-money.md
- K3 https://paystack.com/docs/v2/raw/ke/payments/channels/pesalink.md
- K4 https://paystack.com/docs/payments/verify-payments/
- K5 https://paystack.com/docs/api/charge/
- K6 https://paystack.com/docs/payments/webhooks/
- K7 https://paystack.com/docs/payments/refunds/
- K8 https://paystack.com/ke/pricing
- K9 https://paystack.com/docs/api/errors/transaction/
- K10 https://paystack.com/docs/payments/test-payments/
- K11 https://mctaba.com/learn/paystack/paystack-in-kenya-what-it-supports-and-what-it-does-not (Secondary)
- K12 https://paystack.com/docs/api/settlement/
- K13 https://status.paystack.com/history/1

**HoneyCoin**
- H1 https://docs.honeycoin.app/docs/what-is-honeycoin.md and https://docs.honeycoin.app/docs/mobile-money-operators.md
- H2 https://docs.honeycoin.app/docs/mobile-money-collections.md and https://docs.honeycoin.app/reference/get-transaction.md
- H3 https://docs.honeycoin.app/docs/bank-transfer-collections.md
- H4 https://docs.honeycoin.app/docs/idempotency.md
- H5 https://docs.honeycoin.app/reference/crypto-charge.md (updated 13 Dec 2026)
- H6 https://docs.honeycoin.app/docs/webhooks-overview.md
- H7 https://docs.honeycoin.app/reference/refund-deposit.md
- H8 https://honeycoin.app/blog/remittance-africa-business-guide
- H9 https://docs.honeycoin.app/docs/testing-direct-collections.md
- H10 https://docs.honeycoin.app/docs/supported-countries-limits.md
- H11 https://docs.honeycoin.app/docs/settlement-requests-overview.md
- H12 https://docs.honeycoin.app/docs/offramps.md
- H13 https://docs.honeycoin.app/docs/testing-offramps.md
- H14 https://docs.honeycoin.app/docs/supported-blockchains-features.md
- H15 https://docs.honeycoin.app/docs/transaction-error-codes.md

**IntaSend, Pesapal, others**
- I1 https://developers.intasend.com/guides/collections/bank-deposits/
- I2 https://developers.intasend.com/countries/kenya.md
- I3 https://developers.intasend.com/guides/collections/checkout/
- I4 https://intasend.com/pricing/
- I5 https://intasend.com/
- I6 https://developers.intasend.com/guides/collections/overview/
- I7 https://developers.intasend.com/guides/webhooks/
- I8 https://developers.intasend.com/guides/chargebacks.md
- P1 https://developer.pesapal.com/overview/
- P2 https://developer.pesapal.com/api/transaction-status/
- P3 https://developer.pesapal.com/guides/ipn/
- P4 https://developer.pesapal.com/api/refund/
- O1 https://api-docs.kopokopo.com/
- E1 https://docs.ebanx.com/docs/pay-in/processing/payment-methods/country-specific/kenya/mobile-money-ke
- E2 dLocal's Kenya mobile money: search summary only
- R1 https://tech.africa/fintech/kenya/ (copy of the Central Bank register as at 10 Aug 2026, checked 1 Dec 2026)
- R2 https://paybillke.com/cbk-licensed-psps (copy as at 17 Jun 2026)

**Crypto providers**
- C1 https://docs.minisend.xyz/payments/checkout-sessions.md, https://docs.minisend.xyz/payments/supported-currencies.md and https://docs.minisend.xyz/how-it-works.md
- C2 https://docs.minisend.xyz/help/faq.md and https://minisend.xyz/business
- C3 https://minisend.xyz/pricing
- C4 https://docs.minisend.xyz/webhooks/events.md
- C5 https://e-sarif.com/checkout/api and https://e-sarif.com/checkout
- C6 https://e-sarif.com/terms
- C7 https://minisend.xyz/terms (25 Mar 2026)
- C8 https://developers.circle.com/circle-mint/references/blockchain-confirmations.md

**Law**
- L1 https://www.spencer-west.com/news/kenyas-virtual-asset-service-providers-regulations-2026-regulatory-framework-now-operational/ (28 Jul 2026)
- L2 https://tmmadvocates.ke/understanding-kenyas-virtual-asset-service-providers-vasp-regulations-2026-a-complete-overview/ and https://www.pmlaw.co.ke/insights/crypto-licence-kenya-vasp-act
- L3 https://cmadvocates.com/blog/the-virtual-asset-service-providers-regulations-2026/ (20 Aug 2026)
- L4 https://njauadvocates.com/insights/virtual-asset-payment-processor-licence-kenya/ (17 Aug 2026)
- L5 https://www.cryptoverselawyers.io/do-you-need-crypto-licence-kenya/
- L6 https://tech-ish.com/2026/11/17/crypto-firms-kenya-cbk-cma-licence-fines/ (17 Nov 2026)
- L7 https://saccoreview.co.ke/crypto-firms-must-get-licences-under-new-cbk-cma-rules/ (quotes the joint notice)
- L8 https://codemwangi.substack.com/p/kenyas-vasp-act-one-year-on-what
- L9 https://chambers.com/practice-guides/guides/blockchain-crypto-assets/kenya/law-and-practice
- L10 https://muthomimutiga.co/vasp-license-kenya/

**Tax**
- T1 https://www.kra.go.ke/finance-act-2026-what-it-means-for-you
- T2 https://assets.kpmg.com/content/dam/kpmgsites/ke/pdf/thought_leaderships/tax/2026/Finance-Act-2026_KPMG-Analysis.pdf
- T3 https://university.heavnn.io/cryptocurrency-taxes-in-kenya/
- T4 https://www.ey.com/content/dam/ey-unified-site/ey-com/en-ke/documents/ey-kenya-finance-act-2026.pdf

**Refused or unreachable, not worked around:** Kenya Law (bot challenge); Central Bank of Kenya site (bot check; its register files returned 404); Airtel Kenya's documentation (login); Equity's Jenga (403); KCB and Buni (403); PesaLink's developer portal (blank) and integration guide (500); Bowmans, ALN, Medium, CryptoSlate, TechCabal, Serrari (403); servicealert.ai (timeout); Yellow Card and Onafriq documentation (404).

## 10. Facts the build must treat as unverified

Put each behind configuration or a tolerant parser, and settle it by the route shown.

| # | Fact | Status | Safe default | How to settle |
|---|---|---|---|---|
| 1 | Every direct Airtel endpoint, field and code | Secondary | Do not build on it | Portal account, opened by the owner |
| 2 | Airtel callback retries and signature | Not found | Assume none; query | Airtel |
| 3 | Airtel partial refunds | Conflicting | Full only | Airtel, Paystack |
| 4 | Airtel wallet to our M-Pesa PayBill carries our reference | Not found | Do not advertise it | Live test |
| 5 | Merchant fees for Airtel and PesaLink | Not found | Fee table with dates; do not budget | Written quote |
| 6 | Real confirmation times | Inferred | Measure; no promise on screen | Pilot |
| 7 | Paystack failure messages for Airtel | Not found | Unknown message means query | Sandbox, live test |
| 8 | Test data for Airtel and PesaLink at Paystack | Not found | Simulate in our own tests | Paystack |
| 9 | Email address when the payer has none | Not found | One fixed address of ours | Paystack |
| 10 | PesaLink daily limit, return time of a failed transfer | Not found | Allow 999,999 at most; case after a day | Bank, Paystack |
| 11 | Lead times, all providers | Not found, or a vendor's claim | Apply early | Each provider |
| 12 | HoneyCoin's and IntaSend's Kenyan authorisation | Not found | Do not contract | Written answer, regulator |
| 13 | Pesapal carries Airtel | Not verified | Assume no | Pesapal |
| 14 | Text of the 2025 Act and 2026 Regulations | Secondary only | Crypto off | Counsel |
| 15 | Any licensed crypto provider | None found | Crypto off | Both regulators' lists |
| 16 | A KES-only merchant needs no licence | Secondary; two firms, no regulator | Crypto off | Counsel |
| 17 | HoneyCoin's off-ramp may pay a merchant; KES rate held | Not found | Assume no | HoneyCoin |
| 18 | E-Sarif's KES guarantee and wrong-amount handling | Not found | Assume none | E-Sarif |
| 19 | VAT and excise on a crypto processor's fee | Unclear | Budget for both | Tax adviser |
