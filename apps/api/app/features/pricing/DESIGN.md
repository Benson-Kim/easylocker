# Pricing: design

Rate cards say what each organisation charges for a leg. A quote puts legs together into options and names everyone who is paid.

## Rate cards

`RateCard` moves `draft → published → retired`. Only a draft can be edited, and an edit replaces the whole set of rules under a new `rules_version`. A rule id and its version therefore always lead to the price that was quoted.

- An organisation has one open-ended published card of each kind. Publishing the next one ends the current one at the new start, in one transaction. A partial unique index settles two publications at once.
- A card cannot start in the past, and cannot be published before one that is already planned.
- Retiring stops a card now. Nothing takes its place, so routes only it could price are no longer offered. Retiring a planned card does not reopen the one it was to replace.
- The payee of a rule is the card's organisation. A composite foreign key holds this.
- `platform` cards hold the platform's fee and need `platform_rates.manage` in every organisation.

## Quotes

`compose` is pure. For each destination and service it finds these legs:

| Destination | Same area | Another area, one hub for both | Another area, two hubs |
|---|---|---|---|
| Door | door | collect, door | collect, line haul, door |
| Point or desk | collect, point handling | collect, point handling | collect, line haul, point handling |
| Locker | collect, locker handling | collect, locker handling | collect, line haul, locker handling |

One hub for both areas means no trip between hubs, so none is charged. To a point, the collecting carrier then goes to the destination itself, and its rate must cover that area. When an area has no hub, the option is left out with `no_route`.

Both areas must be on the fixed list in `app/shared/areas.py`. Another one is refused with `unknown_area`.

The platform fee is added to each. Point handling is the commission in the point's terms. Locker handling comes from the card of the locker's host.

The cards of a suspended or closed organisation price nothing. They price again once it is reinstated.

Each card offers its most exact matching rule, and the cheapest card wins. A rule that names both zones beats one that names one, and "from" beats "to". Ids settle ties, so the same rules give the same answer. A weight band is over its lower end and up to its upper end.

If any leg has no rate, the option is left out with a reason. It is never priced as if the leg were free.

The same goes for the way back (`no_way_back`): there must be a `return` rate from each area of the route to the area of the seller. It is not part of the price. It only keeps a parcel from being sold a trip it cannot come home from.

Only a carrier whose courier licence is in force is offered, for any part of the way there or back. When the price exists but its carrier has no licence, the reason is `no_licensed_carrier`, and a booking of such an option answers 409 with the same code. Each option names its `carriers` with their licence numbers.

## The booking port

`ParcelQuotes.chosen(option_id)` (SQL: `SqlParcelQuotes`; fake: `InMemoryQuotes`) prices the same request again. It returns the option as it is now, whether it still stands, and the total that was quoted. An expired option is returned with its end time, and the parcel refuses it.

A quote is not stored. The option id carries the request that was priced, its end time and a fingerprint of the rules and amounts. It is not a secret and it is not trusted: the price always comes from the rules in force. A client that alters the id gets a refusal or a new price to confirm. A quote shows a price and does not lock it.

`quote_id` is a random number that a parcel keeps, so that one quote books one parcel. The server does not remember it.

## Invariants

| # | Held by |
|---|---|
| I13, C38 | The destination comes from capacity's "can take a parcel now" query |
| I38 | No request has a price except the rules of the owner's own card. `chosen` recalculates |
| I41, I43 | Policy scope on every load; `version` |

## Limits on purpose

- `point_handling` is not a rule on a card, although `model.md` lists it. The point terms already hold that price, and two sources could disagree.
- What a return will cost is not shown with a quote. It is priced on the day it is planned.
- Every rate in force for the areas is read to price one parcel. That is fine for tens of carriers. Move the choice into SQL if it becomes hundreds.
- Zones on a rate card are not checked against the fixed list of areas. A mistyped zone prices nothing.
- Weight only. Size decides whether a parcel fits, not what it costs.
