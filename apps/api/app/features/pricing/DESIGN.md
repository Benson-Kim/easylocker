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

| Destination | Same area | Another area |
|---|---|---|
| Door | door | collect, line haul, door |
| Point or desk | collect, point handling | collect, line haul, point handling |
| Locker | collect, locker handling | collect, line haul, locker handling |

The platform fee is added to each. Point handling is the commission in the point's terms. Locker handling comes from the card of the locker's host.

Each card offers its most exact matching rule, and the cheapest card wins. A rule that names both zones beats one that names one, and "from" beats "to". Ids settle ties, so the same rules give the same answer. A weight band is over its lower end and up to its upper end.

If any leg has no rate, the option is left out with a reason. It is never priced as if the leg were free.

## The booking port

`ParcelQuotes.chosen(request, option_id)` (SQL: `SqlParcelQuotes`; fake: `InMemoryQuotes`) prices the request again and returns the option with its breakdown, which the parcel stores. It refuses with `quote_expired`, or with `quote_changed` when a price, a rule or the location is no longer what was quoted.

A quote is not stored. The option id is a fingerprint of the inputs, the rules and the amounts, with its end time. It is not a secret: a client that alters it gets a refusal, not a better price. A quote shows a price and does not lock it.

## Invariants

| # | Held by |
|---|---|
| I13, C38 | The destination comes from capacity's "can take a parcel now" query |
| I38 | No request has a price except the rules of the owner's own card. `chosen` recalculates |
| I41, I43 | Policy scope on every load; `version` |

## Limits on purpose

- `point_handling` is not a rule on a card, although `model.md` lists it. The point terms already hold that price, and two sources could disagree.
- `return` rules can be entered and are not used by quotes. The return flow will read them.
- Every rate in force for the areas is read to price one parcel. That is fine for tens of carriers. Move the choice into SQL if it becomes hundreds.
- A suspended organisation's cards still price until identity can tell pricing about it.
- Weight only. Size decides whether a parcel fits, not what it costs.
