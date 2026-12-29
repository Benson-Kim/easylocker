# Holds: design

A hold stops parcels until people let them go. No clock ends one, and nothing goes home, runs out or is disposed of under it.

## What can be held

| Scope | What stops | Begins |
|---|---|---|
| `parcel` | One parcel | At once, by one person of support or operations. A second person agrees within `holds.agree_within_hours` (4), or operations are told |
| `seller` | All of a seller's parcels, and new bookings | When somebody of operations agrees to what another person asked for |
| `place` | What lies there now, and what arrives | The same |
| `everything` | Every parcel, and new bookings | The same |

Several can cover one parcel. It moves again when the last one ends.

## The life of a hold

| From | Step | Who | To |
|---|---|---|---|
| — | `place` | Support, operations | `placed` for a parcel, else `asked` |
| `asked`, `placed` | `agree` | Somebody else. For more than one parcel: of operations, signed in just now | `agreed` |
| `asked` | `decline` | Anybody of them | `declined` |
| `placed` | `decline` | Somebody else than who placed it | `lifted` |
| `agreed`, `handed_over` | `review` | Anybody of them, every `holds.review_every_hours` (24) | same, with a new time |
| `agreed` | `ask-to-lift`, `ask-to-hand-over`, `take-back` | Anybody of them | same |
| `agreed` | `agree-way-out` | Somebody of operations who did not ask, signed in just now | `lifted`, or `closed`, or `handed_over` when nobody may be told yet |
| `handed_over` | `tell` | Operations | `closed` |

Nobody lets a parcel go that is for them, that they carry, or whose seller they work or worked for (`own_parcel`).

A request that nobody agrees to ends after `approvals.valid_hours`. A hold that nobody agreed to or looked at in time stays, and operations get a message. Who carries a parcel decides nothing about it.

Every step keeps what was typed in `hold_note`, which is append-only. The audit trail has the step and neither text nor names of officers.

## Giving a parcel to an authority

Only out of a hold on that one parcel, and only when we have it. Needed: the officer's name, number and station, a paper and its number, who at the station confirmed it when we called, and where the signed list of goods is kept. Without a paper or without the call it is refused (`paper_needed`, `station_not_asked`). A uniform or a badge is no proof.

When goods are taken all the same, nobody has to stand in the way: `taken_against_our_will` records it as that, with what is known.

The parcel becomes `SEIZED`. While `may_tell` is false it stays as it was, on hold, and both sides see no difference.

## What others see

Sellers, recipients, shops and riders are never told why. A parcel has `on_hold`, and every refusal says `parcel_on_hold` with the same words. A recipient whose parcel waits at a place hears the same as when that place is out of order, and again when they can come. A seller on hold books nothing and hears `seller_not_active`.

## One question for everybody

`parcels.queries.hold_on(session, parcel_id)` says whether a parcel is on hold, since when, and by which kind of hold (`by`). None means that it may go on.

| Where a parcel moves or somebody is told to come | How it asks |
|---|---|
| Every command on `Parcel`: cancel, return, send back a refused one, assign, redirect, more time, run out, resolve a dispute, decide a claim, dispose | By itself. `ParcelRepository` loads each parcel with its hold, and the aggregate refuses |
| A code is made for a rider or a colleague, sent again or replaced | `require_no_hold` in access grants |
| A code goes out, whoever asked for it | `Delivering.message_for`. It is sent after the hold |
| A device fetches codes | `Supplying`. It is told to forget the ones it has. They work again after the hold |
| A hand-over reaches us from a device | It stands, because the record says where a parcel is. When it left us, support gets `released_on_hold`, with whether that was before or after the hold began |
| Support corrects who has it, or accepts a refused hand-over | The aggregate refuses to let it go by the word of a person |
| A message asks somebody to come or says what happens next | `NOT_DURING_A_HOLD` in `messages/domain/kinds.py`, asked again when it is sent. Every other kind stands in `MAY_GO_OUT_DURING_A_HOLD` with the reason |
| Late parcels are announced | Those on hold are left out |
| The page or the phone menu gives more time, or sends the code again | Both answer `parcel_on_hold`, with no reason |
| The page asks for the money of pay on delivery | "Not yet", as for a parcel that is in doubt |
| One code for several parcels | It waits while one of them is on hold |
| A booking | `Sellers.status` |
| A parcel that stands still | Left out of the watch. The hold has a time of its own |

`test_every_change_of_a_parcel_asks_or_says_why_not` fails for a new method on `Parcel` until it asks. `test_a_parcel_is_loaded_and_saved_in_one_place_that_asks_about_holds` fails when code goes round the repository, and `test_whoever_sends_a_code_asks_about_holds` for a new way to send a code.

## Time

A recipient loses no time. When a hold is lifted, `parcels.hold_changed` gives each parcel that waits the whole of it back, some parcels at a time. Until a parcel was given it, it cannot run out. Days under two holds count once.

## Left for later

- A phone in the field learns only that a code is gone, not that the parcel must stay. Telling it needs a new part of what devices fetch.
- A place on hold is still offered to sellers. Put it out of service as well.
- Online checking of a code by the server is not used yet. Whoever adds it asks `hold_on`.
