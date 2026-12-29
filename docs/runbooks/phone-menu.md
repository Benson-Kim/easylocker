# Runbook: the menu for basic phones

Design: ADR 0022. The code is in `apps/ussd`; the state of a call is `app/features/phone_menu`.

## Setting it up

1. Set `USSD_SECRET` (32 or more random characters, for example from `openssl rand -hex 24`) in the environment of this server only.
2. It also needs `DATABASE_URL`, `REDIS_URL`, `ENVIRONMENT`, `LOGIN_CODE_KEYS` and `GRANT_CODE_KEYS`, with the values of the API.
3. Run `uvicorn --factory ussd_gateway.app:create_app --port 8010` with `--no-access-log`: the access log would hold the secret. The proxy in front must not log the path of `/ussd/` either.
4. At the gateway, set the callback of the short code to `https://<host>/ussd/africastalking/<USSD_SECRET>`.
5. Ask the gateway which addresses its calls come from and set `USSD_FROM`, for example `203.0.113.0/28,198.51.100.7/32`.

Outside development the server does not start without a random secret and `USSD_FROM`, and not when `USSD_FROM` holds more than a /16 (IPv6: a /32).

## The two switches

Refusing a parcel cannot be undone, and "the money came" lets goods go. Both are off, and the menu says where to do it instead. Before two people switch them on at `/setting-requests`, a real short code must have shown that nobody can set the number that calls (ADR 0022).

| Setting | Allows |
|---|---|
| `phone_menu.takes_refusals` | "I do not want it" |
| `phone_menu.takes_payment_answers` | "A buyer says they paid" |

One person switches them off, with `PUT /settings/{name}`, and it works at once, also in calls that are open.

## When staff get "the phone menu has very many calls or answers"

It comes at most once an hour, to operations and the administrators: more than 1,200 calls in 10 minutes, or more than 30 refusals and payment answers in an hour, by everybody together. Nothing is closed by itself. Look whether something explains it, such as a campaign or a network that repeats calls. If not, switch both off, then change the secret.

To change the secret: set the new one, restart, change the callback. Calls in between fail with the gateway's own words.

## Trying it without a short code

```
python -m ussd_gateway.simulator http://127.0.0.1:8010/ussd/africastalking/<USSD_SECRET> 0712345678
```

## What people can do

| Item | Who | What it does |
|---|---|---|
| Where is my parcel? | The recipient | Where it is, today's hours of the shop, the last day, whether the seller still has to be paid, and what is not certain. Never what is in it, an amount or an address. What has ended is told only when nothing else is there |
| Send my code again | The recipient | The same code by SMS to the phone on the parcel, never on the screen. Counted together with the page for buyers: 3 in an hour, 6 in a day. A locked code needs a person |
| More time to collect | The recipient of a parcel that waits | Moves the last day once, as on the page for buyers, and an SMS confirms it. When it is not possible the screen says why |
| I do not want it (a switch) | The recipient | Cancels it before it has left the seller, or sends it back from the shop. The screen says before that it cannot be undone, the reason is the yes, and an SMS confirms it. On the road it says where to refuse |
| Is this SMS real? | Anybody | When we last wrote to this phone, and what sort of message it was. Never what it said |
| A buyer says they paid (a switch) | People who may answer for a seller | "It has come" or "It has not come", as on the web. Everybody who may answer hears of it by SMS |
| Kiswahili, English | Anybody | Also for later messages to this phone |

## When somebody complains

- **"I never refused it."** The audit entry `parcel.refused_by_recipient` says `proved_by = own_phone` when it came from this menu. Look at `ussd_session` for the phone and the time. A borrowed phone or a changed SIM is likelier than a mistake of ours.
- **"I never answered that."** The payment says `confirmed_by_kind = seller_ussd`. Look at `ussd_session` for the phone and the time: rows are kept for three days. A call that the phone's owner did not make means a borrowed phone, a changed SIM or a leaked secret. For a leaked secret there are calls from many phones that nobody made: switch both answers off and change it at once.
- **"It says something went wrong."** They have a reference. Look for it in the log: `ussd.failed`.
- **"The network shows its own error."** We did not answer in time or not at all. Look at `duration_ms` of `/ussd/` in the log.

`ussd.step` in the log has the step and which question it came from, so the share of calls that end at each question can be counted. It has no phone and nothing that was typed.
