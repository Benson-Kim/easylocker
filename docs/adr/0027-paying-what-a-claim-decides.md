# ADR 0027: A claim is paid by somebody who decided nothing, to a number that was there before

Status: accepted, 2026-12-29. Tried against a simulator only, with a stand-in for claims. No M-Pesa account exists yet.

## Context

A claim can be worth many times the price of a parcel. A payout to a phone cannot be reversed. The usual way to steal it is to take over the seller's account, change the number, and wait. The other is one person who decides and pays.

## Decision

- **The seller sets one number** for payouts, with the name M-Pesa shows for it. It takes an administrator who signed in within 15 minutes. Every administrator is told on their own phone. No page and no route reads the whole number back to the seller.
- **Every number is kept** with its dates and who set it.
- **A new number waits** `payment.payout_number_wait_days` (7; two people change this) before anything is paid on it.
- **A number that is newer than the claim** takes a second person of finance, who calls an administrator on a number that was known before. It counts from when the claim was first opened. A claim that is opened again does not make a new number older.
- **Who pays** is none of those who prepared or decided the claim, and has signed in within 15 minutes. It is a permission of its own (`payouts.send`), today with finance.
- **The price** of the parcel goes back as a refund (ADR 0025), without the limits of one person, because several people decided it.
- **M-Pesa sends** what it can send exactly. An amount with cents, below 10 or above 250,000 is never rounded: a person sends it by hand and writes the receipt down. The daily match gives that to a second person.
- **What M-Pesa refuses** can be paid anew by a person. Nothing is tried again by itself.

## Confirmed in documents, and only assumed

| What | Where from | To confirm |
|---|---|---|
| `/mpesa/b2c/v3/paymentrequest`, its fields and codes, the limits of 10 and 250,000 | Developers' guides, read 2026-12-29 | One payout in the sandbox |
| A reference that was used before is refused | The same | The sandbox. We do not rely on it |
| A payout needs a short code of its own, or one that can do both | The same | Safaricom, when the account is opened |

## What would make us revisit

Claims are decided without people. A seller asks for a till or a bank account instead of a phone. M-Pesa can tell the name of a number before we send: then it is compared by the system.
