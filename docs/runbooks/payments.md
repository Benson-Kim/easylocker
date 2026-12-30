# Runbook: what sellers pay us

Design: ADR 0023, ADR 0024 and `app/features/payments/DESIGN.md`. Nothing here is about what buyers pay sellers: that never passes through us.

## Setting it up

1. The owner gets a PayBill in the company's name, an app at Safaricom's developer portal and its keys. Keys go into the environment of the API and the worker, never into the repository, a message or a ticket.
2. Set `PAYMENT_PROVIDER=mpesa`, `MPESA_SHORTCODE`, `MPESA_CONSUMER_KEY`, `MPESA_CONSUMER_SECRET`, `MPESA_PASSKEY`, `PUBLIC_API_URL`, `PAYMENT_REPORT_SECRET` (for example from `openssl rand -hex 24`) and `PAYMENT_REPORTS_FROM` (Safaricom's published addresses, research 11 section 1.7). `MPESA_IS_LIVE=true` leaves the sandbox.
3. M-Pesa refuses callback addresses with words such as `mpesa` or `query`. The worker says so when it starts.
4. Register the address for payments by hand at Safaricom: `https://<host>/payment-reports/<PAYMENT_REPORT_SECRET>/transfer`, with `ResponseType` `Completed`. The one for prompts, `…/prompt`, goes out with each prompt.
5. Ask Safaricom to switch on Pull Transactions for the PayBill, and register it once with their "Register Pull" call (short code, `Pull`, a number of ours, a callback address). Without it nobody can check a payment by hand. The list has only money that came in, and reaches back 48 hours.
6. The proxy must not log paths under `/payment-reports/`, nor what follows the `?` in any address.

Without a provider the web server starts, logs `payments.nobody_can_pay` and answers `no_provider`. The worker does not start outside development.

## Without an account

Nothing travels unpaid. For a test without an account two people set `payment.sellers_pay_first` to off at `/setting-requests`: from then on new bookings cost nothing. Set it on again before the first seller pays.

In development the pretend till takes no money. The last two digits of the phone say how it ends: `01` cancelled, `02` wrong PIN, `03` not enough money, `04` phone not reached, `05` never said, `06` M-Pesa down, `07` no reply. Anything else is paid after 8 seconds.

## When somebody complains

- **"I paid and it says not paid."** Find the bill, then its rows in `payment` and `payment_event`. `checking` means that we ask M-Pesa again by ourselves, up to a day. Never mark anything paid: no route and no command can, and a message on a phone proves nothing.
- **"I was told of a refund that I did not get", or did not expect.** Find it at `GET /finance/refunds?is_open=false`. Look its receipt up in the portal. Somebody else than the one who recorded it should look.
- **"I paid twice."** `finance_case` has `paid_twice`, `paid_after_closing` or `paid_for_nothing` for the second payment. Finance gives it back with `POST /finance/cases/{id}/give-back`.
- **"I typed the wrong account."** `GET /finance/received` has it, with what was typed, and with the parcel if they typed its number. Compare receipt, amount and time with what the person shows. Finance gives it to the bill with `POST /finance/received/{id}/assign`. That works only when M-Pesa's list has it and the amount is the same.
- **Everything stays `checking`.** Look for `payment.asked_about` with `undecided`. M-Pesa is down, or the list cannot be read.

## Every day

`GET /finance/summary` says how many cases are open and late, how much money belongs to nobody, and until when M-Pesa's list was read. `list_known_until` older than half an hour means that the list cannot be read: look for `payments.list_unavailable`. `list_has_a_gap` means that it stood still for more than 47 hours, longer than the list reaches back. Then compare those days with M-Pesa's portal by hand.

`GET /finance/differences/summary` says what differs between M-Pesa's list and our records, in the order in which to look. Start with `refund_by_hand`: look for the receipt in the portal, with the amount and the payer. If it is there, `explained`. If not, `wrong`, and call the owner the same day: somebody wrote down a return that was never made. `only_ours` is as serious: we carried a parcel for money that M-Pesa does not have. A day with `is_whole` false has to be compared with the portal by hand.

Once a week export the statement of the PayBill in the portal as CSV, for the month so far, and hand it in (`POST /finance/portal-statements`). Take turns: a file closes a colleague's return and never your own. Then look at `gone_without_us` first: money left, and nobody wrote it down. A transfer to our bank is `explained`. A reversal is not, until its refund is written down with that receipt, which closes it. A return with `in_portal` false was written down and never made: call the owner the same day.

`is_unbroken` false means that a row is missing or was changed, or that the export has no balances. Export it again yourself.

A receipt that somebody shows you: `GET /finance/receipts?receipt=…` says everything that is known about it. For the accountant: `GET /finance/ledger/{month}` is a CSV file of every movement. What went out is below zero. It has no phone numbers, is no invoice, and does not say whose money a part is.

A case `unresolved` can be asked about again (`…/ask-again`). A case `paid_after_closing` for the right amount can pay its bill after all (`…/accept`).

## Giving money back

`GET /finance/refunds` has everything that still has to go back. `steps` says what a person can do.

- `record`: return it in M-Pesa's portal, looking it up by `paid_receipt`. Then write down the receipt that M-Pesa made for the return with `POST /finance/refunds/{id}/returned`. Record it at once: until then a colleague could return it again.
- If the portal cannot return a part of a payment, send the amount from our account to the number that `GET /finance/refunds/{id}/payer` shows, and to no other. Reading it leaves a record. For a payment by hand there is no whole number: ask M-Pesa's business support, and never take a number that somebody tells you.
- `approve` and `decline`: above KES 1,000 for one payment, or KES 5,000 a day for one person, somebody else than the one who asked. Look at `given_before` first: what that person gave back to this seller in 30 days.
- No steps: M-Pesa is returning it. After an hour of silence `record` appears. Look in the portal first: when it was reversed there, record that receipt.

`MPESA_INITIATOR` and `MPESA_SECURITY_CREDENTIAL` let M-Pesa return whole payments by itself. The initiator needs the role for reversals and nothing more. Without them everything is returned by hand. Before you switch it on, reverse one small payment of your own, and look at what the result says.

## Paying a claim

`POST /finance/claims/{id}/payouts` with `goods` or `price`, right after signing in, by somebody who had no part in the claim. `price` is then among the refunds.

- `waits_for_second`: the seller's number is newer than the claim. Call an administrator of the seller on a number that you knew before, never on the new one. Ask whether they changed it. If not, decline, and tell the owner: the account may be in other hands.
- By hand: `GET /finance/payouts/{id}/payee` shows the number and the name. Compare the name with what M-Pesa shows before you send. When it differs, stop and call the seller. Write the receipt down at once.
- `payout_number_too_new`: nothing can be done before that day. Do not send it another way.

`MPESA_PAYOUT_SHORTCODE` lets M-Pesa send by itself, with the initiator of the refunds. Without it everything goes by hand.

## In the log

`payment.prompted` (reply and why), `payment.asked_about` (verdict), `payments.matched` (day, whether it is whole, how many differences), `payment.payout_sent` (reply), `payment.refund_sent` (reply), `payments.swept` (how many lines, how many new), `payments.list_unavailable`, `payments.nobody_can_pay`. None has a phone, a receipt or a key.
