# ADR 0023: Taking our fee: one bill, one prompt at a time, and only M-Pesa's own answer settles

Status: accepted, 2026-12-29. No M-Pesa account exists yet. Everything was tried against a simulator (`devdb/daraja.py`).

## Context

ADR 0003 and 0018 say that we collect our own fee and nothing else, first by M-Pesa. Its callbacks carry no signature, are sent once, and can be lost, repeated, late or made up. A prompt is not recognised as a repeat. The query for a prompt names no receipt, and developers have seen it call a paid prompt failed in the sandbox. A seller can also pay by hand and type a wrong account or amount.

## Decision

- **A bill** holds our fee for 1 to 50 parcels and never changes. A parcel is on one open or paid bill at a time, by a unique index.
- **What is due** is `parcel.platform_fee`. Whether the seller owes us the whole price instead is the owner's decision; it is changed in one place, `unpaid_fees` in `parcels/queries.py`, together with `Parcel.confirm_fee`.
- **One prompt at a time.** It is written down before M-Pesa is called and never sent twice. After "no answer" we ask what became of it.
- **A callback only makes us ask.** Money counts when M-Pesa's answer to our own question says so: the query for the prompt, or the list of money that came in, with our account reference and a receipt that counts nowhere else.
- **A no never beats a receipt.** When the query says no and a callback had named a receipt, the payment stays unknown until the list has that receipt or, after an hour, does not have it. Otherwise the seller could be asked twice.
- **By hand** is the second way, with a reference of 10 digits and a check digit. The page offers it only when no prompt can be paid any more or nobody knows where it is. A prompt that was paid is reported a second time like this, with the same receipt: that is one payment.
- **Money that comes late** still pays when the bill waits for exactly that amount. Everything else that does not fit is held, becomes a case with a last day, and is never moved by itself.
- **The callback address** holds a secret, and `PAYMENT_REPORTS_FROM` names the networks. Outside development the worker does not start without both. Whoever had both could make us ask, delay one bill by an hour, and pay nothing.
- **A balance paid in advance** is not built: the questions about tax and licence are open. `SubjectKind.FEE_TOPUP` and `FeeSettlement.source` leave room for it.

## Confirmed in documents, and only assumed

| What | Where from | To confirm |
|---|---|---|
| Prompt, its reply, callback fields, `stkpushquery`, codes 0 and 1032 | Safaricom's pages, read 2026-12-24 (research 11) | One prompt in the sandbox |
| The other codes (1, 4, 17, 1019, 1037, 2001) | Copies of the same page | Each one with a real phone. A code we do not know ends nothing |
| 4999 and `500.001.1001` mean "ask later" | Developers' measurements | The sandbox |
| `/pulltransactions/v1/query`, its fields and paging | Public client libraries; the page did not show the path | **Before anything else**: payments by hand depend on it. It needs a real PayBill |
| A paid prompt also comes as a payment to the PayBill, with our reference | Developers' reports | A real PayBill |
| How soon the list has a payment. We take an hour as enough to call one unknown | Assumed | Compare a week of payments |
| A payer can still pay three minutes after "not reached" | Assumed | Real phones |
| `api.safaricom.co.ke` has the paths of the sandbox | Inferred | The letter after going live |

## Consequences

A lost callback costs the seller up to `payment.callback_wait_seconds` (90) of waiting. While M-Pesa cannot be asked, a bill can stay unknown for `payment.unknown_deadline_hours` (24) and then waits for a person.

## What would make us revisit

Signed callbacks. A list that turns out to be late or incomplete. A decision that sellers pay the whole price to us.
