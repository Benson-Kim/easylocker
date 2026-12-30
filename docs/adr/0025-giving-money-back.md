# ADR 0025: Money goes back the way it came, once, and by two people above a limit

Status: accepted, 2026-12-29. Tried against a simulator only. No M-Pesa account exists yet.

## Context

A seller pays before a parcel travels (ADR 0023, 0024). So money has to go back when a parcel is cancelled, when somebody pays twice or the wrong amount, and when our service fails. Whoever can send money out can also steal it. M-Pesa's reversal goes to whoever paid, by the receipt, and answers later with a callback that nobody signs. For a payment by hand M-Pesa shows us only a part of the number.

## Decision

- **Only back to who paid.** No route and no command takes a phone number. A reversal goes by the receipt. The database refuses a refund with another number than its payment has.
- **Never more than came.** The amount counts as gone from the moment it is asked for. The payment refuses more, and so does a trigger that locks it.
- **The system** returns what was cancelled before anybody collected the parcel, whole, whatever it comes to. Nobody has to ask.
- **A person of finance** asks for anything else: money that came twice, too late or as another amount, money that fits no bill, and up to the price of a parcel when our service failed. Above `payment.refund_alone_up_to` (KES 1,000, owner decision 35) a second person agrees first. What one person sent back of the same payment before is counted, so that nobody splits it. One person alone also sends back at most `payment.refund_alone_in_a_day` (KES 5,000, row 49) in 24 hours. Whoever agrees sees what the other one gave back to the same seller in the 30 days before. Nobody decides about their own parcel.
- **By M-Pesa itself** goes a whole payment that came from our prompt. The request leaves once and is never repeated. Its result names the request by an id that only M-Pesa and we have seen, so it counts as an answer. When M-Pesa was down, and the request surely never left, it is asked once more an hour later. After any other refusal a person returns it. After silence a person looks in the portal.
- **By hand in M-Pesa's portal** goes everything else: a payment by hand, one parcel of several on a bill, money without a bill. Finance records the receipt of the return. It is refused when it is the receipt of the payment itself, or counts elsewhere.
- **The seller is told** how much went back, for which parcel, to which number by its last two digits, and when. That is also how a wrong refund is noticed.
- **Money that only a callback told us of** is never returned. Somebody could make up a payment and be paid for it.

## Not built, on purpose

Taking the money off the seller's next bill. It would be convenient where only one of several parcels was cancelled. But then we owe the seller money and keep it: that is the balance of ADR 0023 under another name, with the same open questions about tax and licence. If the owner builds that balance, this becomes a choice of the seller.

## Confirmed in documents, and only assumed

| What | Where from | To confirm |
|---|---|---|
| The fields of `/mpesa/reversal/v1/request` and its result; codes 0, 1, 11, 21, 2001, 2006, 2028, 8006, R000001 (reversed before) and R000002 (no such payment) | A copy of Safaricom's page, read 2026-12-29 | One reversal in the sandbox |
| Only a whole payment can be reversed | A public client library says so. Safaricom's page is silent | A real PayBill, before one parcel of several is returned |
| The initiator needs the role for reversals, and money on the account | The same | The person who sets up the account |
| A second reversal of one receipt is refused | The meaning of R000001 | A real account. Until then nothing is sent twice |
| What became of a reversal without a result, and whether a receipt written down by hand is real | The page on transaction status says that it can be asked about reversals too, and answers by callback | The sandbox. Not built: until then a person looks |

## What would make us revisit

A part of a payment can be reversed: then one parcel of several goes back by itself. Finance spends more time on returns by hand than on anything else.
