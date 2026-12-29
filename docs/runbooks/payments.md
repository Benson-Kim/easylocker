# Runbook: what sellers pay us

Design: ADR 0023, ADR 0024 and `app/features/payments/DESIGN.md`. Nothing here is about what buyers pay sellers: that never passes through us.

## Setting it up

1. The owner gets a PayBill in the company's name, an app at Safaricom's developer portal and its keys. Keys go into the environment of the API and the worker, never into the repository, a message or a ticket.
2. Set `PAYMENT_PROVIDER=mpesa`, `MPESA_SHORTCODE`, `MPESA_CONSUMER_KEY`, `MPESA_CONSUMER_SECRET`, `MPESA_PASSKEY`, `PUBLIC_API_URL`, `PAYMENT_REPORT_SECRET` (for example from `openssl rand -hex 24`) and `PAYMENT_REPORTS_FROM` (Safaricom's published addresses, research 11 section 1.7). `MPESA_IS_LIVE=true` leaves the sandbox.
3. M-Pesa refuses callback addresses with words such as `mpesa` or `query`. The worker says so when it starts.
4. Register the address for payments by hand at Safaricom: `https://<host>/payment-reports/<PAYMENT_REPORT_SECRET>/transfer`, with `ResponseType` `Completed`. The one for prompts, `…/prompt`, goes out with each prompt.
5. Ask Safaricom to switch on Pull Transactions for the PayBill. Without it nobody can check a payment by hand.
6. The proxy must not log paths under `/payment-reports/`.

Without a provider the web server starts, logs `payments.nobody_can_pay` and answers `no_provider`. The worker does not start outside development.

## Without an account

Nothing travels unpaid. For a test without an account two people set `payment.sellers_pay_first` to off at `/setting-requests`: from then on new bookings cost nothing. Set it on again before the first seller pays.

In development the pretend till takes no money. The last two digits of the phone say how it ends: `01` cancelled, `02` wrong PIN, `03` not enough money, `04` phone not reached, `05` never said, `06` M-Pesa down, `07` no reply. Anything else is paid after 8 seconds.

## When somebody complains

- **"I paid and it says not paid."** Find the bill, then its rows in `payment` and `payment_event`. `checking` means that we ask M-Pesa again by ourselves, up to a day. Never mark anything paid: no route and no command can, and a message on a phone proves nothing.
- **"I paid twice."** `finance_case` has `paid_twice`, `paid_after_closing` or `paid_for_nothing` for the second payment. Refunds are not built yet: finance returns it in M-Pesa's own portal and writes the receipt down.
- **"I typed the wrong account."** `payment_event` without a payment, with what was typed. Compare receipt, amount and time with what the person shows, then return it.
- **Everything stays `checking`.** Look for `payment.asked_about` with `undecided`. M-Pesa is down, or the list cannot be read.

## In the log

`payment.prompted` (reply and why), `payment.asked_about` (verdict), `payments.nobody_can_pay`. None has a phone, a receipt or a key.
