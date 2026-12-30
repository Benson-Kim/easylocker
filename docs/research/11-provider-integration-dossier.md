# Research 11: provider integration dossier

Compiled 2026-12-24 for the authors of the payment, SMS, USSD and identifier adapters. Desk research on public pages; no API was called and nothing was tested. Not legal advice.

**Every source below was read on 2026-12-24.** Source ids (P1, S1...) resolve to URLs in section 8.

| Confidence | Meaning |
|---|---|
| **Confirmed** | Read on the provider's or regulator's own page or document |
| **Snapshot** | Read in a public third-party copy of the provider's page (repository last updated 2025-12-28). The table was not on the live page today |
| **Secondary** | Third party, or a search-engine summary of a page not opened (marked "summary") |
| **Not found** | Searched, no source located |

## 0. What changes the build

1. **A missed M-Pesa callback is lost.** Safaricom says that if your server is unavailable the gateway logs a 503 and discards the result. Reconciliation is a core feature, not a safety net. [P1, Confirmed]
2. **Safaricom publishes its callback IP addresses** (12 of them, section 1.7). The callbacks shown in its documentation carry no signature. [P1, Confirmed]
3. **One sender ID cannot be registered through two SMS providers at once on Safaricom.** Primary and fallback need two different names, both registered in advance and both told to users. [S1, Confirmed by Infobip]
4. **The same Safaricom sender ID cannot carry both promotional and transactional messages.** [S1, Confirmed by Infobip]
5. **A phone prefix does not prove the network.** Kenya has number portability. Prefixes separate mobile from landline; they must not decide whether a number can pay by M-Pesa. [N1, S2]
6. **A recipient whose number came from a seller must be told within 14 days.** [R2 reg. 6(3), Confirmed]
7. **KRA publishes no check-letter rule.** Validate the shape only.
8. **M-Pesa refunds of customer payments can go through the Reversal API; B2C payouts cannot be reversed by API.** [P6, Confirmed]

## 1. M-Pesa (Safaricom Daraja)

The documentation at developer.safaricom.co.ke opened without an account today, in a browser that runs scripts. It sometimes answers HTTP 408; the terms and Authorization pages did so and were not read. The simulator and Postman collection need a login.

### 1.1 Hosts and authentication

| Fact | Source | Confidence |
|---|---|---|
| Sandbox `https://sandbox.safaricom.co.ke`; production `https://api.safaricom.co.ke`. Token: GET `/oauth/v1/generate?grant_type=client_credentials` | P2 | Confirmed |
| Token expires hourly | P2 | Confirmed |
| Only the sandbox URL is printed for each API. That production uses the same paths is an inference: production endpoints are emailed after go-live | P2 | Inferred |

### 1.2 STK push request

POST `/mpesa/stkpush/v1/processrequest` [P2, Confirmed]

| Field | Rule |
|---|---|
| `BusinessShortCode` | 5 to 6 digits. For a till: the head-office or store number used at go-live |
| `Password` | base64(Shortcode + Passkey + Timestamp) |
| `Timestamp` | `YYYYMMDDHHmmss`. Must equal the one inside `Password`. Time zone: not found |
| `TransactionType` | `CustomerPayBillOnline` or `CustomerBuyGoodsOnline` |
| `Amount` | Numeric, minimum KES 1. Whole shillings: stated for C2B only |
| `PartyA` | Payer, documented as `2547XXXXXXXX`. **`2541...` is not mentioned**, though Safaricom holds 01 ranges (section 4.4) |
| `PartyB` | PayBill number, or the till number for Buy Goods |
| `PhoneNumber` | Number that gets the prompt; may equal `PartyA` |
| `CallBackURL` | Public URL |
| `AccountReference` | Max 12 characters; shown to the customer |
| `TransactionDesc` | Max 13 characters; the only optional field |

Synchronous reply: `MerchantRequestID`, `CheckoutRequestID`, `ResponseCode` ("0" = accepted, **not paid**), `ResponseDescription`, `CustomerMessage`. [P2, Confirmed]

### 1.3 STK push callback

Path: `Body.stkCallback`. Always present: `MerchantRequestID`, `CheckoutRequestID`, `ResultCode`, `ResultDesc`. [P2, Confirmed]

On success only, `CallbackMetadata.Item[]` holds name/value pairs: `Amount` (decimal), `MpesaReceiptNumber`, `TransactionDate` (number, `YYYYMMDDHHmmss`), `PhoneNumber` (number), and optionally `Balance`. [P2, Confirmed]

- Look items up by name, never by position; `Balance` is listed but missing from the sample.
- `ResultCode` is a number in the STK callback, a string in the STK query sample, and either in reversal results (`0`, `"R000002"`). Normalise to a string.
- The callback does not repeat `AccountReference`. Store the order against `CheckoutRequestID` when the request is accepted.

### 1.4 STK result codes

Only 0 and 1032 appear on the live page today. The other rows are from a copy of the same page. [P3, Snapshot; 0 and 1032 also P2, Confirmed]

| Code | Meaning | Suggested handling (our judgement) |
|---|---|---|
| 0 | Success | Paid, after checking amount and request id |
| 1 | Insufficient balance | Failed; customer can retry |
| 2 | Below the C2B minimum | Our bug |
| 3 | Above the transaction maximum | Failed |
| 4 | Exceeds customer's daily limit (KES 500,000) | Failed; retry another day |
| 8 | Would exceed the PayBill or till balance limit | Alert operations |
| 17 | Same amount to same customer within 2 minutes | Wait 2 minutes |
| 1019 | Transaction expired | Failed; query before any new charge |
| 1025 | Error sending the push; prompt text over 182 characters | Our bug; shorten the reference |
| 1032 | Cancelled by the user | Failed; offer retry |
| 1037 | Phone could not be reached (offline, busy, other session) | Query, then offer retry |
| 2001 | Wrong M-PESA PIN, for STK | Failed; offer retry |
| 2028 | Wrong `TransactionType` or `PartyB` | Configuration error |
| 8006 | Security credential locked; customer calls 100 or 200 | Failed; show help |
| `SFC_IC0003` | Operator does not exist; wrong type or `PartyB` | Configuration error |
| 9999 | Not found | Treat as unknown |

**The same code means different things in different APIs.** For B2C and reversal, 2001 means bad API-user credentials, and 1 means *our* balance is short [P6, P7, Confirmed]. Keep one mapping per API. Treat any unlisted code as "unknown, query", not as failed.

Request errors [P2, Confirmed]:

| Code | Meaning |
|---|---|
| `400.002.02` | Invalid field |
| `404.001.03` | Invalid access token (HTTP 404, not 401) |
| `500.001.1001` | One code, several messages: merchant does not exist; wrong credentials; or "unable to lock subscriber", for which Safaricom says wait at least 1 minute. Read the message too |
| `500.003.02` | "System is busy" or "Spike Arrest Violation" |
| `500.003.03` | Quota violation |

### 1.5 Finding out what happened

| Call | Facts | Confidence |
|---|---|---|
| **STK query**: POST `/mpesa/stkpushquery/v1/query` | Sends `BusinessShortCode`, `Password`, `Timestamp`, `CheckoutRequestID`. Answers synchronously with `ResponseCode`, `ResultCode`, `ResultDesc`. No receipt number in the documented reply [P4] | Confirmed |
| When an STK query result becomes available; what it says while pending; how long it is kept | - | **Not found** |
| **Transaction Status**: POST `/mpesa/transactionstatus/v1/query` | Asynchronous. Needs a receipt number **or** the original `OriginatorConversationID`. Uses `Initiator`, `SecurityCredential`, `CommandID=TransactionStatusQuery`, `PartyA`, `IdentifierType=4`, `ResultURL`, `QueueTimeOutURL`. Covers C2B, B2B, B2C, reversals. The result has `TransactionStatus`, `ReceiptNo`, `Amount`, `FinalisedTime` [P5] | Confirmed |
| Final states: Completed, Cancelled, Declined, Expired. Earlier: Initiated, Authorized / Pending Authorized [P5] | - | Confirmed |
| How far back Transaction Status looks | Page says "recent" only | **Not found** |
| **Pull Transactions**: register once at `/pulltransactions/v1/register`, then query by date range and offset | Returns C2B transactions of the **last 48 hours**, including ones whose callback failed. Needs a live shortcode with C2B. On a query, 1000 = success and 1001 = no transactions; on registration, 1000 = registered and 1001 = already registered [P8]. The path of the query call was not visible | Confirmed |
| Requests-per-second and quota figures for any call | Errors are documented, numbers are not | **Not found** |

Consequence: with no callback there is no receipt number, so Transaction Status cannot be the first recovery step for STK. Use STK query, then Pull Transactions to recover the receipt.

### 1.6 Timeouts

| Fact | Source | Confidence |
|---|---|---|
| How long the customer has to enter the PIN | Third parties say 30, 60 or 90 seconds, up to 3 minutes | **Not found** officially |
| Maximum callback delay | - | **Not found** |
| Callback discarded if our server is down | P1 | Confirmed |
| Any callback retry policy | Nothing beyond the "discards" statement | **Not found** |
| C2B validation must be answered within about 8 seconds | P9 | Confirmed |

A payment must therefore stay "pending" on our own configurable timer, and may still succeed after we stop waiting. Late success must be accepted or refunded, never ignored.

### 1.7 Callback addresses and URL rules

Allow-list published by Safaricom [P1, Confirmed]:

`196.201.214.200`, `196.201.214.206`, `196.201.213.114`, `196.201.214.207`, `196.201.214.208`, `196.201.213.44`, `196.201.212.127`, `196.201.212.138`, `196.201.212.129`, `196.201.212.136`, `196.201.212.74`, `196.201.212.69`

Keep it in configuration; how changes are announced was not found. Whether sandbox callbacks use the same addresses: not found.

Production callback URLs must be HTTPS and public. They must not contain words such as `mpesa`, `safaricom`, `exe`, `exec`, `cmd`, `sql` or `query`. Public testing tunnels are usually blocked in production. [P9, P10, Confirmed]

### 1.8 C2B PayBill: validation and confirmation

| Fact | Source | Confidence |
|---|---|---|
| Register at POST `/mpesa/c2b/v2/registerurl` with `ShortCode`, `ResponseType`, `ConfirmationURL`, `ValidationURL` | P9 | Confirmed (older copies show `v1`) |
| `ResponseType` is exactly `Completed` or `Cancelled`; it applies when the validation URL cannot be reached | P9 | Confirmed |
| Validation is **off by default**; the shortcode owner asks for it by email. Safaricom says 24 working hours | P9, P10 | Confirmed |
| Payload: `TransactionType`, `TransID`, `TransTime`, `TransAmount`, `BusinessShortCode`, `BillRefNumber` (up to 20 characters), `InvoiceNumber`, `OrgAccountBalance`, `ThirdPartyTransID`, `MSISDN`, `FirstName`, `MiddleName`, `LastName` | P9 | Confirmed |
| `MSISDN` is **masked** (`2547 ***** 126`); names may be empty. A C2B payer cannot be matched by phone | P9 | Confirmed |
| Accept with `{"ResultCode":"0","ResultDesc":"Accepted"}`. Reject with `C2B00011` MSISDN, `12` account number, `13` amount, `14` KYC, `15` shortcode, `16` other | P9 | Confirmed |
| `ThirdPartyTransID` returned at validation comes back in the confirmation | P9 | Confirmed |
| Production registration is one-time; to change it, delete it in the portal's URL management and register again | P9 | Confirmed (the FAQ page still describes a signed letter) |

### 1.9 Reversals and refunds

| Fact | Source | Confidence |
|---|---|---|
| Reversal: POST `/mpesa/reversal/v1/request`, `CommandID=TransactionReversal`, receipt number, amount, `ReceiverParty`, `RecieverIdentifierType=11` (**misspelt in the API**). Asynchronous | P6 | Confirmed |
| Works on C2B, including STK push payments | P2, P6 | Confirmed |
| Caller: an API user with the **Org Reversals Initiator** role on our own shortcode, which must hold enough money | P6 | Confirmed |
| `R000001` already reversed; `R000002` unknown receipt; 21 missing role; 1 insufficient balance | P6 | Confirmed |
| B2C payments cannot be reversed by API; done manually in the portal | P6 | Confirmed |
| Time limit for a reversal; whether partial amounts are allowed; whether fees come back | - | **Not found** |
| B2C: POST `/mpesa/b2c/v3/paymentrequest`. We supply `OriginatorConversationID`, which prevents double payment (`500.002.1001` = duplicate) | P7 | Confirmed |
| B2C needs a bulk-disbursement shortcode, or a PayBill/till converted to a "one account", plus the **ORG B2C API Initiator** role | P7 | Confirmed |
| One app can hold B2C **or** C2B, not both | P10 | Confirmed, but the FAQ looks older than the "one account" text; ask Safaricom |
| API-user password lasts 90 days; repeated bad attempts lock it (8006) | P5, P6 | Confirmed |

Recommendation: refund with Reversal. Leave B2C out of the first release. Alert before the 90-day password expiry.

### 1.10 Sandbox versus production

| Topic | Sandbox | Production | Source |
|---|---|---|---|
| Shortcode | 174379 for STK | Own shortcode | P2, P10 |
| Passkey | In the simulator's test data | Emailed after go-live | P2 |
| Callback URL | HTTP allowed | HTTPS only | P9 |
| C2B URLs | Re-register freely | One-time | P9 |
| C2B simulate call | Available | Not available | P9 |
| Certificate for `SecurityCredential` | Its own | Its own | P1 |
| Test money | Auto-reversed at 6 am next day | Real | P10 |

All Confirmed. Which failure codes the sandbox can produce: not found, so the fake gateway must simulate them.

### 1.11 Onboarding

1. Get a live PayBill, till or B2C account (`M-PESABusiness@Safaricom.co.ke`). 2. Set settlement to bank through a Head Office application, which leads to a Business Administrator login. 3. Create a Business Manager and an API user in the portal. 4. Test in sandbox. 5. Go live with shortcode, organisation name and administrator username; the one-time code goes to that user's Safaricom line. [P2, Confirmed]

| Time | Value | Confidence |
|---|---|---|
| App approval | 24 working hours, Monday to Friday 8 am to 5 pm [P10] | Confirmed |
| Enabling C2B validation | 24 working hours [P10] | Confirmed |
| Getting the PayBill or till, and the Head Office step | - | **Not found** |

A second app with an already-approved shortcode is revoked as a duplicate. [P10, Confirmed]

### 1.12 Limits and fees

| Fact | Source | Confidence |
|---|---|---|
| KES 250,000 per transaction; KES 500,000 per day; KES 500,000 maximum balance; minimum KES 1 | P2 | Confirmed |
| Buy Goods, merchant pays: free to KES 500; 0.55% from 501 to 36,363; KES 200 above. In force from 7 Aug 2026, no end date. Customer pays nothing, except at some fuel stations | F1, F2 | Secondary, two sources |
| PayBill **collection** fees: KES 5 (101-500), 10 (501-1,000), 15 (1,001-1,500), 20 (1,501-2,500), payer set by the plan chosen | Report 06, R4.1 | Secondary; current status not established |
| The August 2026 "halved" PayBill figures are for a till **paying out** to a PayBill, not for collections | F1 | Secondary |
| Separate fee for STK push, or for Reversal | - | **Not found** |

Safaricom's own tariff page refused access in earlier work and was not retried. For a small platform fee a till looks cheapest: nothing on amounts up to KES 500. Confirm with Safaricom.

## 2. SMS

### 2.1 Two suitable providers

| | **Africa's Talking** (suggested primary) | **Infobip** (suggested fallback) |
|---|---|---|
| Why | Local price; also offers USSD | Open, precise documentation; local Kenyan registration |
| Price per SMS to Kenya | KES 0.8, falling to 0.6-0.7 with volume [S5, dated Oct 2025; KES 0.8 also in a sample in S4] | USD 0.20048 list price [S3, Confirmed]. A local-traffic rate may differ: not found |
| Own site readable | **No, it refused access (403)**; facts here are Secondary | Yes |

At list price Infobip costs roughly 30 times more per message. That may be acceptable for a rarely used fallback, but not for bulk use. Celcom Africa is a cheaper local candidate: it advertises KES 0.50 on a Kenyan tier and EUR 0.0060 for international traffic [S6, Confirmed]; its report format was not researched.

Checked and not preferred: **Twilio** charges USD 0.3134 and does not offer *domestic* sender registration, though it lets domestic senders register as international [S7, S8, Confirmed]. **AWS** does not register sender IDs for local Kenyan companies [S9, Confirmed].

### 2.2 Delivery reports

**Accepted is not delivered.**

| Provider | Facts | Confidence |
|---|---|---|
| Africa's Talking, sending | POST `/version1/messaging/bulk`. Per-recipient `statusCode`: 100 processed, 101 sent, 102 queued, 401 risk hold, 402 invalid sender, 403 invalid number, 406 blacklisted, 407 no route, 500-502 gateway errors [S4] | Secondary |
| Africa's Talking, reports | Form-encoded POST. `Success` = delivered; `Failed`, `Rejected`, `AbsentSubscriber`, `Expired` = failed; others are intermediate. Unsigned, so projects add a secret to the URL [S10] | Secondary; another source shows JSON |
| Africa's Talking, exact field names (`failureReason`, `networkCode`, `retryCount`) | - | **Not found** in a readable source |
| Africa's Talking, "Sent" means handed to the network, final status still awaited | S11 (summary) | Secondary |
| Infobip | Groups PENDING, UNDELIVERABLE, DELIVERED, EXPIRED, REJECTED. `DELIVERED_TO_OPERATOR` (2) is **not** the handset; `DELIVERED_TO_HANDSET` (5) is. `EXPIRED_DLR_UNKNOWN` (29) means the outcome is unknown. `error.permanent` says whether a resend can help [S12, S13] | Confirmed |
| Infobip flood filter | Default 20 different or 6 identical messages per number per hour, then `REJECTED_FLOODING_FILTER` [S12] | Confirmed |

**Delays:** no published figure for Kenya was found. Africa's Talking logged degraded delivery to Safaricom numbers from 6 July 2026, marked resolved on 27 August 2026 [S14, Confirmed]. So fall back on a timer when no handset receipt arrives, not only on a reported failure. Both messages may then arrive: send the **same** pickup code in both.

### 2.3 Sender ID registration

| Fact | Source | Confidence |
|---|---|---|
| Required for local senders. Company certificate plus a signed, stamped letter on letterhead | S1, S2 | Confirmed (Infobip) |
| No special characters or generic names; the name must relate to the company, or a trademark certificate is needed | S1 | Confirmed (Infobip) |
| Maximum 11 characters | S9 | Confirmed (AWS) |
| Time: Infobip local "+20" days, international 12; Twilio 4 weeks; LINK Mobility 4-8 weeks | S2, S7, S15 | Confirmed per provider |
| Time via Africa's Talking: "1-3 business days"; another source says Safaricom decides twice a week and other networks take 7-14 working days | S4, S16 | Secondary |
| Fee: KES 8,700 once (7,500 + VAT), Safaricom and Airtel, via Africa's Talking | S5 | Secondary |

Plan for **four to eight weeks**, two names, two providers. Moving a name between providers needs the first one to deregister it with Safaricom. [S1]

### 2.4 Promotional versus transactional; opt-out

| Rule | Source | Confidence |
|---|---|---|
| Separate sender IDs for the two types on Safaricom | S1 | Confirmed (Infobip) |
| Send window 08:00-18:00 every day | S2 lists it without naming a traffic type; S16 says promotional only, transactional any time | Secondary for the exemption. **Get it in writing for pickup codes** |
| Subscribers can block all promotional messages, or one sender; these then fail | S7 | Confirmed (Twilio) |
| On Safaricom they do so with `*456#`; Africa's Talking returns 406 | S4 | Secondary |
| Marketing needs notice, consent, and a free or nominal-cost opt-out in each message, such as a one-word reply | R2 regs 15-17 | Confirmed |
| Alphanumeric senders cannot receive replies on every route (Twilio says no two-way in Kenya; Infobip says yes) | S2, S7 | Confirmed, conflicting |
| Regulator's own rule on SMS hours | - | **Not found** |

A pickup code must contain no marketing; adding an offer can turn it into promotional traffic. Infobip also lists "delivery phishing" as prohibited content [S2], so parcel texts with links may be filtered. Avoid links and agree sample texts when registering.

## 3. USSD

### 3.1 Getting a code

The Communications Authority assigns numbers to licensees. A business gets a code through a mobile operator or a licensed service provider. [N2, Confirmed for short codes generally; a USSD-specific procedure was not found]

| Item | Value | Confidence |
|---|---|---|
| Shared code, Africa's Talking | About KES 3,000 a month, KES 5,000 setup, about KES 10,000 deposit [U1, summary] | Secondary |
| Dedicated code, Africa's Talking | KES 28,500 deposit, one-off; testbed KES 17,400. Monthly fee not shown [U2, summary] | Secondary |
| Dedicated code, others | From KES 10,000 a month to 80,000-150,000 a month **per network** [U1, U3] | Secondary; range too wide to budget on |
| Session charge | KES 0.50-1.50 [U3] | Secondary |
| Lead time | 2-6 weeks through an aggregator; 8-16 weeks direct with an operator [U3, U4] | Secondary |

Get two written quotes. Ask whether one code covers Safaricom, Airtel and Telkom.

### 3.2 Session and text limits

| Network | Session | Time for the user to reply | Source | Confidence |
|---|---|---|---|---|
| Safaricom | 180 s | 30 s | U5 (summary) | Secondary |
| Airtel | 180 s | 60 s; our application gets 10-15 s | U5 (summary) | Secondary |
| Telkom, Equitel | - | - | - | **Not found** |

Maximum text: **182 characters** in developer guides [U6, Secondary]. Safaricom's documents give 182 as the limit of its own payment prompt [P3, Snapshot]. Design to 160 so both cases fit; whether `CON ` counts towards the limit was not found.

### 3.3 Callback shape (Africa's Talking)

From a public developer-community guide [U7, Secondary].

- Form-encoded POST: `sessionId`, `serviceCode`, `phoneNumber` (`+254...`), `networkCode`, `text`.
- `text` is **cumulative**, joined by `*`: empty at first dial, then `1`, then `1*2`.
- Reply in plain text starting `CON ` (continue) or `END ` (finish).
- An end-of-session notice also exists; its fields could not be confirmed.
- No signature is documented. Use a secret in the URL, and never treat `phoneNumber` as strong proof of identity.
- Sandbox: at most 2 channels, with a phone simulator.

Key state on `sessionId` and make each step safe to repeat. User input can itself contain `*`, so do not trust simple splitting for free text.

## 4. Identifier formats

### 4.1 KRA PIN

| Fact | Source | Confidence |
|---|---|---|
| 11 characters: `A` (individual or sole proprietor) or `P` (company), 9 digits, 1 letter. Pattern `^[AP][0-9]{9}[A-Z]$` | I1 | Confirmed (KRA) |
| Capitals, no hyphens | I2 | Confirmed (KRA's sheet at the OECD) |
| Public check algorithm: **none found**. KRA describes the pattern, then a lookup in its own database | I1, I3 | Confirmed absence in the KRA texts read |

Remove spaces and raise to capitals before checking. A sole trader has an `A` PIN, so `P` must not be required of every business. A match does not prove the PIN exists.

### 4.2 Business registration numbers

No format specification from the Business Registration Service was found. All rows Secondary.

| Type | Reported form | Note |
|---|---|---|
| Private company, current | `PVT-` + 8 letters or digits [I4] | A public certificate appears to show **7** (summary) |
| Business name, current | `BN-` + 8 letters or digits [I4] | |
| Older company | `CPR/2009/12345` or `C.12345` [I4] | Some guides call `CPR/YYYY/NNNNNN` the current form |
| Older business name, LLP | `BN/YYYY/NNNNNN`, `LLP/YYYY/NNNNNN` (summary) | LLP has one source |

Store as entered, in capitals, up to about 30 characters. Warn on an unknown shape; never reject. Do not derive the legal form from the prefix.

### 4.3 National ID number

| Fact | Source | Confidence |
|---|---|---|
| 8 digits, or 9 for the newer Maisha Namba | I5 | Secondary |
| Older numbers with 7 or fewer digits | - | **Not found** in a source, but plausible |
| Official length rule or check digit | - | **Not found** |

Accept 6 to 9 digits as text (our choice), keep leading zeros, and collect it only where a rule requires it.

### 4.4 Phone numbers

Communications Authority numbering plan, **April 2026** [N1, Confirmed]. Country code 254; national number is 7 to 9 digits. Every mobile number has **exactly 9 digits** after 254.

| Assigned to | Mobile ranges (after 254 or 0) |
|---|---|
| Safaricom | 110-119, 140-146, 700-709, 710-719, 720-729, 740-743, 745-746, 748, 757-759, 768-769, 790-799 |
| Airtel | 100-108, 730-739, 750-756, 762, 780-789 |
| Telkom | 770-779 |
| Finserve (Equitel) | 763-766 |
| Jamii Telecoms | 747 |
| Smaller holders | 120 Jambo, 124 Infura, 126 Hidiga, 128 Webtribe, 130 NRG Media, 744 Homelands, 760 Mobile Pay, 761 Eferio |
| Not for customers | 749 electoral commission devices; 199 shared testing |
| Not listed in the plan | 109, 121-123, 125, 127, 129, 131-139, 147-198, 767 |

| Kind | Starts with (after 254 or 0) |
|---|---|
| Mobile | `1` or `7` |
| Landline | `20`, `40`-`46`, `50`-`62`, `64`, `66`-`69`; 7 to 9 digits |
| Machine to machine | `30` |
| Toll-free / premium | `8` / `9` |

**Normalise:** strip spaces, dashes, dots and brackets; turn a leading `+254`, `00254` or `0` into `254`; accept 9 bare digits starting 1 or 7. The result must match `^254[17][0-9]{8}$`. (`000` is Kenya's international access code, so `00254` is a courtesy, not a local dialling form.)

- Do not reject unlisted ranges; the plan is revised often. Warn at most.
- Numbers can move between networks [S2], so a range names the original holder only.
- Network codes: 63902 Safaricom, 63903 Airtel, 63907 Telkom [S15].
- SMS to a landline fails; Twilio rejects it outright [S7].

## 5. Addressing

| Fact | Source | Confidence |
|---|---|---|
| Plus Codes convert to and from coordinates **entirely offline**, with no tables or service, so coverage includes all of Kenya | A1 | Confirmed |
| Alphabet `23456789CFGHJMPQRVWX`; `+` after 8 digits; default 10 digits, maximum 15 | A2 | Confirmed |
| Size: 10 digits about 13.7 m square; 11 digits about 2.7 x 3.5 m | A3 | Confirmed |
| Short codes drop 2 to 6 leading digits and need a nearby reference place. Resolving a place **name** needs a geocoder | A2 | Confirmed; the geocoder point is inferred |
| Plus Codes were piloted with Kisumu and Vihiga counties | A4 (summary) | Secondary |
| No Kenyan national addressing scheme with a public API | A5, A6 | **Not found.** The addressing Bill (No. 31 of 2025) was reported at second reading in 2026; the standard KS 3016 was a 2024 draft |
| Nairobi's street-addressing pilot covers the CBD and Muthaiga | A7 (summary) | Secondary |

Store latitude, longitude, GPS accuracy, the full code and a free-text landmark. A code has no floor or door, so the landmark stays necessary. Use the open-source library rather than writing one.

## 6. Regulation

### 6.1 Courier licence (Communications Authority)

KES; every class also pays a 0.5% universal service levy on audited gross turnover. [R1, Confirmed]

| Class | Term | Application | Initial | Annual |
|---|---|---|---|---|
| Public Postal | 15 y | 5,000 | 1,500,000 | 500,000 |
| International Courier (includes National) | 10 y | 5,000 | 100,000 | higher of 100,000 or 0.4% of turnover |
| National Courier | 10 y | 5,000 | 30,000 | higher of 30,000 or 0.4% |
| **Courier Hailing** (platform linking consumers with licensed couriers) | 10 y | 5,000 | 100,000 | higher of 100,000 or 0.4% |

| Fact | Source | Confidence |
|---|---|---|
| The Hailing description closely fits a booking platform that uses other couriers. Which class applies is a question for counsel | R1 | Text Confirmed; application inferred |
| Process includes a Gazette notice with **30 days** for objections, then board approval. Needs a Kenyan registered office, tax PIN and tax compliance certificate | R4 | Confirmed (Feb 2024 document) |
| Total time: "at least five to six weeks" | R5 | Secondary |
| Hailing class effective 29 July 2026; new regulations reported effective **20 September 2026**, replacing the 2010 ones, with fines up to KES 1 million or six months' prison | R6, R7 | Secondary |
| New regulations reportedly require an electronic record of **both sender and recipient**, and contents | R7 | Secondary |
| Legal notice number and final gazetted text | - | **Not found**; the ministry's copies failed a security-certificate check and were not opened |

### 6.2 Data protection registration (ODPC)

| Fact | Source | Confidence |
|---|---|---|
| Exempt only with turnover or revenue under KES 5 million **and** fewer than 10 employees | R3 reg. 13(2) | Confirmed |
| Exemption is lost for listed purposes. These include **transport services firms**, security CCTV, telecommunications providers, and businesses mainly in direct marketing | R3 reg. 13(4), Third Schedule | Confirmed |
| That a parcel platform is a "transport services firm" | - | Inferred; register anyway |
| Fees, per controller or processor: 4,000 (1-50 staff, up to KES 5m), 16,000 (51-99, up to 50m), 40,000 (over 99, over 50m). Renewal every 2 years: 2,000 / 9,000 / 25,000 | R3, Second Schedule | Confirmed for 2021; later amendment not found |
| Mixed cases, such as 5 staff with KES 20m turnover | - | **Not found** |

### 6.3 A recipient whose number came from a seller

| Duty | Source | Confidence |
|---|---|---|
| Collecting from someone else is allowed only on listed grounds, such as the person's consent, or where it would not prejudice their interests | R8 s. 28(2) | Confirmed |
| Tell the person **within 14 days** that data was collected indirectly | R2 reg. 6(3) | Confirmed |
| Notice covers: their rights; that data is collected; the purpose; third parties who receive it and safeguards; our contact details; security measures; whether supply is required by law or voluntary; consequences of not providing it | R8 s. 29 | Confirmed ("so far as practicable", before collection) |
| Use only what the person permitted; keep it accurate and not excessive | R2 reg. 6(2) | Confirmed |
| Delivery grounds may be contract or legitimate interests. The recipient is often not the contracting party | R8 s. 30 | Text Confirmed; choice of ground is for counsel |
| No marketing to a seller-supplied number without the recipient's own consent | R8 s. 37; R2 regs 14-15 | Confirmed |

Build: name the seller and the platform in the first message; publish a short notice page, also reachable by USSD; record when notice was given; keep a "not me / stop" path; store marketing consent separately, defaulting to no. Whether a brief SMS pointing to a notice satisfies section 29 was not found.

## 7. Corrections to earlier reports

Applied to reports 04 and 06 on 2026-12-24. "Said" is the earlier wording.

### Report 04

| Place | Said | Now |
|---|---|---|
| 7.2, M-Pesa row | API documents need a login | **Wrong.** They are publicly readable; only the simulator and Postman collection need one |
| 7.2, same row | Callbacks "reportedly not retried" | Stronger: Safaricom says results are **discarded** if the server is unavailable |
| 6.2, IP whitelisting | Guides conflict | **Settled:** we allow-list Safaricom's 12 addresses |
| 6.2, go-live | Signed letter with company registration | Not in the current steps, which are online with a one-time code |
| 6.2 and 8, prompt timeout | About 60 s | Still unverified; no official figure |
| 6.2, result codes | Five codes | Fifteen, from a copy of the official page |
| 7.2, charges | Till about 0.5%, free to KES 200 | **Out of date:** 0.55%, free to KES 500 since 7 Aug 2026 (secondary) |
| 7.2, limits | KES 250,000 and 500,000 "reportedly" | Confirmed by Safaricom |
| 7.2, B2C reversal | "Reportedly" not available | Confirmed |

### Report 06

| Place | Said | Now |
|---|---|---|
| R4.2 | Daraja has a reversal request for C2B **or B2C** | **Wrong for B2C** |
| R4.1, till | Free band conflicts, 500 or 200 | Two sources agree on 500 since 7 Aug 2026 |
| R4.3 | Up to KES 0.8 per parcel by till | 0 for a fee of KES 50-150 |
| R4.2, limit | 150,000 to 250,000, unconfirmed | 250,000 confirmed |
| 7.4 | Reversal amount must equal the original | Not stated on Safaricom's page; unverified |
| 7.4 and D9 | Refunds through Reversal only | Supported. The time window is still not found |
| 7.4, S64 | C2B known from third-party notes | Confirmed from Safaricom, with an 8-second limit and masked phone numbers |
| R1, licences | Hailing licence from 29 July 2026 | Still reported; new regulations are separately reported from 20 September 2026 |

## 8. Sources (all read 2026-12-24)

"Summary" means only a search engine's summary was seen.

**M-Pesa**
- P1 https://developer.safaricom.co.ke/apis/GettingStarted
- P2 https://developer.safaricom.co.ke/apis/MpesaExpressSimulate
- P3 https://github.com/JacksCodeVault/mpesa-daraja-mcp/blob/main/daraja_docs_v3/docs/MpesaExpressSimulate.md (third-party copy)
- P4 https://developer.safaricom.co.ke/apis/MpesaExpressQuery
- P5 https://developer.safaricom.co.ke/apis/TransactionStatus
- P6 https://developer.safaricom.co.ke/apis/Reversal
- P7 https://developer.safaricom.co.ke/apis/BusinessToCustomer
- P8 https://developer.safaricom.co.ke/apis/PullTransaction
- P9 https://developer.safaricom.co.ke/apis/CustomerToBusiness
- P10 https://developer.safaricom.co.ke/faqs
- F1 https://tech-ish.com/2026/08/01/mpesa-pochi-buy-goods-tariff-cuts-2026/
- F2 https://businessradar.co.ke/mpesa-bank-fees-tracker/ (says it captured Safaricom's own page on 1 December 2026)

**SMS**
- S1 https://www.infobip.com/docs/essentials/africa-registration/kenya-letter-of-authorization-loa-guidelines.md
- S2 https://www.infobip.com/docs/sms/sms-coverage-and-connectivity.md (Kenya section)
- S3 https://www.infobip.com/sms/pricing
- S4 https://raw.githubusercontent.com/AI-ML-Community/africastalking-api-skills/main/sms.md (community)
- S5 https://www.sent.dm/resources/kenya-sms-pricing
- S6 https://celcomafrica.com/pricing
- S7 https://www.twilio.com/en-us/guidelines/ke/sms
- S8 https://www.twilio.com/en-us/sms/pricing/ke
- S9 https://docs.aws.amazon.com/end-user-messaging/latest/userguide/nx-country-reg-ke.md
- S10 https://github.com/esiaso/pharm-track/pull/13 (one project's experience)
- S11 https://help.africastalking.com/en/articles/742491-why-did-my-messages-fail (summary)
- S12 https://www.infobip.com/docs/essentials/api-essentials/response-status-and-error-codes.md
- S13 https://www.infobip.com/docs/developer-resources/api-fundamentals/handling-errors
- S14 https://status.africastalking.com/incidents/sgp2jj1z1rr9
- S15 https://docs.linkmobility.com/regulatory-guidelines/sender-id/kenya
- S16 https://www.telerivet.com/blog/kenya-sms-sender-id-compliance-safaricom

**USSD and numbering**
- U1 https://mctaba.com/kb/ussd-app-development-kenya and https://celcomafrica.com/blog/?p=3382 (prices from summaries)
- U2 https://help.africastalking.com/en/articles/1163556-how-much-is-a-dedicated-ussd-code (summary)
- U3 https://helloduty.com/blogs/ussd-providers-kenya (a vendor)
- U4 https://mctaba.com/kb/ussd-app-development-kenya
- U5 https://help.africastalking.com/en/articles/1284071-what-is-the-duration-of-a-ussd-session-for-kenyan-telcos (summary)
- U6 https://skills.lc/AfricanDigitalAssetFramework/africa-stack-skills/africandigitalassetframework-africa-stack-skills-east-africa-africastalking-skill-md
- U7 https://raw.githubusercontent.com/AI-ML-Community/africastalking-api-skills/main/ussd.md (community)
- N1 https://www.ca.go.ke/sites/default/files/2026-04/Numbering%20Plan%20Kenya%20April%202026.pdf
- N2 https://www.ca.go.ke/sites/default/files/CA/Numbering%20Forms/Application-Procedure-for-all-Numbers.pdf

**Identifiers**
- I1 https://www.kra.go.ke/business/etims-electronic-tax-invoice-management-system/learn-about-etims/buyer-initiated-invoicing
- I2 https://www.oecd.org/content/dam/oecd/en/topics/policy-issue-focus/aeoi/kenya-tin.pdf
- I3 https://lookuptax.com/docs/tax-identification-number/kenya-tax-id-guide
- I4 https://docs.aiprise.com/docs/kyb-kenya
- I5 https://docs.trinsic.id/docs/kenya-nid-lookup-3

**Addressing**
- A1 https://raw.githubusercontent.com/google/open-location-code/main/README.md
- A2 https://raw.githubusercontent.com/google/open-location-code/main/Documentation/Specification/specification.md
- A3 https://raw.githubusercontent.com/google/open-location-code/main/Documentation/FAQ.md
- A4 https://www.pulselive.co.ke/business/domestic/google-plus-codes-provides-addresses-across-africa/16jcwbf and related results (summary)
- A5 https://www.the-star.co.ke/news/2026-06-12-parliament-advances-bill-to-fix-kenyas-fragmented-addressing-system (summary)
- A6 https://kebs.org/wp-content/uploads/2024/10/Public-review-Draft-_KS-3016_2024_National-Addressing.pdf (summary)
- A7 https://thekenyatimes.com/latest-kenya-times-news/nairobi-cbd-and-muthaiga-estate-selected-as-pilot-zones-for-nairobis-new-physical-addressing-system/ (summary)

**Regulation**
- R1 https://www.ca.go.ke/sites/default/files/2026-05/Revised%20Postal%20and%20Courier%20Market%20Structure%5B22%5D.pdf
- R2 https://www.odpc.go.ke/wp-content/uploads/2024/03/THE-DATA-PROTECTION-GENERAL-REGULATIONS-2021-1.pdf
- R3 https://www.odpc.go.ke/wp-content/uploads/2024/03/THE-DATA-PROTECTION-REGISTRATION-OF-DATA-CONTROLLERS-AND-DATA-PROCESSORS-REGULATIONS-2021.pdf
- R4 https://www.ca.go.ke/sites/default/files/CA/Market%20Structure/Compliance%20%26%20Enforcement%20Framework%20for%20Postal%20and%20Courier%20Operators.pdf
- R5 https://businessradar.co.ke/courier-licence-kenya/ (still quotes an older 15-year term)
- R6 https://www.kenyans.co.ke/news/124940-communications-authority-introduces-new-licence-courier-apps-kenya
- R7 https://www.kenyans.co.ke/news/126504-app-based-delivery-services-face-new-licensing-rules-september-20
- R8 https://www.odpc.go.ke/wp-content/uploads/2024/02/TheDataProtectionAct__No24of2019.pdf

**Refused or unreachable, not worked around:** africastalking.com, its help and developer sites (403); arthurdejong.org (bot block); paybillke.com (403); thekenyatimes.com (403); Vonage support (403); Safaricom's reversal terms (403); Africa's Talking's GitBook (401); ict.go.ke and kebs.org (certificate failure).

## 9. Facts the build must treat as unverified

Put each behind configuration or a tolerant parser, and settle it by the route shown.

| # | Fact | Status | Safe default | How to settle |
|---|---|---|---|---|
| 1 | STK codes other than 0 and 1032 | Snapshot | Map known codes; unknown means "query" | Sandbox and live test |
| 2 | STK prompt lifetime | Not found | Configurable; start at 90 s, keep reconciling after | Live test |
| 3 | When STK query gives a final answer, and its "pending" reply | Not found | Back off and retry; never fail on an error reply | Live test |
| 4 | Look-back of STK query and Transaction Status | Not found | Reconcile within 48 h by Pull Transactions | Ask Safaricom |
| 5 | Rate and quota limits | Not found | Client-side throttle, configurable | Ask Safaricom |
| 6 | Callback retries | Not found beyond "discards" | Assume none; still accept duplicates | Live test |
| 7 | `2541...` numbers accepted by STK push | Not documented | Allow them; handle rejection | Live test |
| 8 | `Timestamp` time zone | Not found | East Africa Time, configurable | Sandbox |
| 9 | Production paths equal sandbox paths | Inferred | Base URL and paths in configuration | Go-live email |
| 10 | Callback IP list stays current; sandbox uses it | Not found | Configuration, with an alert on unknown sources | Ask Safaricom |
| 11 | Reversal time limit, partial amounts, fee return | Not found | Full amount, promptly; manual queue on failure | Ask Safaricom |
| 12 | B2C and C2B on one app | Old FAQ, may be outdated | Separate credentials per product | Ask Safaricom |
| 13 | Time to get a PayBill or till | Not found | Start now | Ask Safaricom |
| 14 | All M-Pesa fees | Secondary | Fee table with effective dates | Merchant agreement |
| 15 | Africa's Talking report encoding, field names, statuses | Secondary, conflicting | Tolerant parser; keep the raw payload | Account documentation, sandbox |
| 16 | Africa's Talking price, sender fee and time | Secondary | Configuration | Written quote |
| 17 | Infobip price for local Kenyan traffic | Not found | Assume list price | Written quote |
| 18 | Typical SMS report delay in Kenya | Not found | Fallback timer, configurable; measure it | Pilot |
| 19 | Pickup codes exempt from the 08:00-18:00 window | Secondary | Test at night before relying on it | Provider, in writing |
| 20 | USSD prices and lead times | Secondary, wide range | Do not budget on them | Two quotes |
| 21 | USSD session limits | Secondary; Telkom and Equitel not found | Finish in 5 screens; resume by phone number | Aggregator |
| 22 | USSD text limit of 182 | Secondary | Design to 160 | Aggregator |
| 23 | USSD callback fields and end-of-session notice | Secondary | Tolerant parser | Sandbox |
| 24 | BRS number formats | Secondary, conflicting | Store as text; warn only | Real certificates |
| 25 | National ID length | Secondary | Accept 6-9 digits | Registration bureau |
| 26 | KRA check letter | None published | Shape check only | KRA lookup |
| 27 | Network inferred from a prefix | Unreliable by design | Never gate payment on it | - |
| 28 | Numbering plan after April 2026 | May have changed | Accept any `1` or `7` range | Check the Authority yearly |
| 29 | Courier class for this platform | Inferred | Budget for Hailing | Counsel, Authority |
| 30 | New courier regulations: date, number, final text | Secondary | Record sender, recipient and contents | Gazette |
| 31 | "Transport services firm" covers this platform; 2021 fees still current | Inferred / 2021 text | Register regardless of size | ODPC |
| 32 | A short SMS plus link or USSD satisfies the notice duty | Not found | Notice in the first message, page behind it | Counsel, ODPC |
