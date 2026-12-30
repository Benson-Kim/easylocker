# Answers to the design handover questions

The design canvas is copied in `docs/design/canvas/` (one `.dc.html` file per board; `canvas.json` lists pages and titles). These answers are binding for the frontend and are obligations on the API where marked **API**.

| # | Question | Answer |
|---|---|---|
| 1 | Does every list and record carry the time its data was true? | Yes. **API**: every read response carries `as_of`, the server time the data was read. On a field device the time shown is the last successful sync. `AsOf` uses these; it never uses the fetch time on the client. |
| 2 | Does every error carry a short reference? | Yes. **API**: every error body carries `reference`: 8 characters shown as two groups of four, from the alphabet `23456789ABCDEFGHJKMNPQRSTVWXYZ` (no 0, 1, I, L, O, U). It maps to the request id in the logs. |
| 3 | Do records carry a version, and what does a clash return? | Yes. A stale write returns 409. **API**: the 409 body carries the current version, the current values, when it was saved and who saved it (see 4). |
| 4 | May we show the other person's name when they work for another organisation? | No. Same organisation: show the name. Another organisation: show the organisation name and role only ("Operations at …"). |
| 5 | Is there an "unknown" delivery result? | Yes, two sources. A hand-off recorded by one side only is `unconfirmed` until the other device's event arrives. A server-sent door command with no answer is `OUTCOME_UNKNOWN` until the door-state query answers. Both show the Unknown tag and both resolve without the user. |
| 6 | Do Failed, Cancelled and Timed out guarantee no money moved? | `FAILED` and `CANCELLED` are final and set only by the server after the provider's status query: no money moved. `EXPIRED` means the provider reported the prompt expired: no money moved, paying again is offered. No answer from the provider in time is `UNKNOWN` ("Checking payment"), never Failed. |
| 7 | Who can cancel a payment? | The payer, by dismissing the prompt (the provider reports it), or the system when the booking is cancelled before the prompt completes. A seller cannot cancel a payment. |
| 8 | How old may a location's last report be before it is Unknown, not Offline? | There is no Unknown state for a location. Missed heartbeats make it `OFFLINE`; show Offline with the time of the last report. Unknown is shown only for a location that has never reported. The threshold is a server setting; the frontend never computes it. |
| 9 | Does Suspended mean someone must act? | Yes. It is a compliance lapse: no new parcels, existing ones can be collected. Attention (amber) is right; red is `FAULT`. |
| 10 | Does the backend refuse a second payment while the first is Unknown? | Yes, enforced by the server. "Do not pay again" is a fact. |
| 11 | Can the portal take a booking offline? | It saves a draft only. No price, no code and no parcel exists until the server accepts it. The price is fixed when it is sent. |
| 12 | Can saved bookings be sent when the page is closed? | No. Sending happens only while the page is open. |
| 13 | Can the same booking be sent twice safely? | Yes. Every write carries an idempotency key created on the client and stored with the draft; a repeat returns the first result. |
| 14 | Can one person have different roles in different organisations, or two in one? | Both. Membership is unique on organisation, person and role. The switcher lists each organisation with all the roles held there; menus are the union of those roles' permissions. |
| 15 | Which permissions control each menu entry? | Menus are driven by a permission list in the session response, never by role names. The permission registry arrives with identity; until then the frontend keeps one map from menu entry to permission key in `apps/web/lib/navigation`. |
| 16 | Can a refusal say who is able to give access? | It names the role that can ("an administrator of your organisation"), never a person. |

Roles in the model: `system_admin`, `operations`, `support`, `finance`, `maintenance`, `seller_admin`, `seller_staff`, `carrier_dispatcher`, `rider`, `point_staff`.
