# ADR 0020: SMS through Africa's Talking first and Infobip second

Status: accepted, 2026-12-27. Which company comes first is one line in the environment.

## Context

ADR 0013 asks for two SMS providers with failover on the delivery report. A code that does not arrive stops a hand-over. In Kenya a sender name has to be registered by a licensed company, and on Safaricom one name cannot be registered with two of them at once.

## Decision

- Africa's Talking is asked first: it registers names with Safaricom and Airtel itself and its interface is a plain form. Infobip is second: another company with its own interface, signed reports, our own name for each message and a log that can be asked for two days.
- Both are adapters of one port (`SmsProvider`). The domain knows neither.
- Two sender names, one for each provider. Service messages only: no advertising under these names.
- The second provider sends when the first refuses, does not answer, or has sent no report in time. It sends the same code. Two copies of one code do no harm, two different codes do.
- The worker does not start without a provider outside development, and never with the console. The API does start: it sends nothing, and phones that check codes, shops and trackers need it also when no SMS leaves. It logs an error and the summary says `has_a_provider: false`.
- Retries happen in the worker's outbox only. The adapters try once, follow no redirect and have one timeout for the whole call.
- A report comes to an address with a secret in it, because Africa's Talking signs nothing. Infobip's signature is checked when its secret is set. The reports are written so that a forged one is harmless: it can end the wait for one message, or cause the same message once more. Whoever forges one also has to know the provider's name for that message.
- Texts are in the code, with a version, and tested to have one part. A letter outside the GSM alphabet cuts a part from 160 to 70 letters, so names that people typed are put into plain letters first, and cannot carry a link or a number.
- An SMS proves that somebody has the number, not who they are. NIST calls the telephone network a restricted way to send a secret and asks to look at signs such as a changed SIM. No such sign is available to us yet. Until then: codes end after use, wrong tries are counted, the shop asks for the end of the phone number as well, and goods of value need a second person when something looks wrong.

## Assumptions to confirm with each provider

| What | Taken from | Confirm |
|---|---|---|
| Africa's Talking: address, form fields and status codes | Its help pages and its public libraries; its reference pages could not be opened | One message in the sandbox and one live message on each network |
| Its report: `id`, `status`, `failureReason`; final are `Success`, `Failed`, `Rejected`, `Expired`, `AbsentSubscriber` | Its help pages | Reports of a phone that is off, of a number that does not exist and of a delivered message |
| It does not send the same report under another `id` | Assumed | The same |
| Infobip: `POST /sms/3/messages`, `messageId` chosen by us, `GET /sms/3/logs` | Its documents | One message, and one looked up after its answer was dropped |
| Infobip's signature is the hexadecimal HMAC of the body in `X-Hub-Signature` | Its documents, which leave the form open | One signed report |

## Consequences

Two contracts, two names and two balances to keep filled. An empty balance is a fault of the provider: the other takes over, and the summary shows `no_credit`.

A provider that says "delivered" and did not deliver is not noticed. Only messages to phones of our own show it.

## What would make us revisit

Delivery below 95% in two minutes over a week, a direct contract with a network, or a check for changed SIMs that we may use.
