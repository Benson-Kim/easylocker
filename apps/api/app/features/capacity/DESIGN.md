# Capacity: design

One hold is one parcel's place at one location, from the reservation until the parcel leaves.

## Commands

`ParcelCapacity` is the port the parcel feature calls, in its own transaction. `CapacityCommands` implements it and `InMemoryCapacity` is the fake. One test runs both through the same story.

| Command | Refused when | Notes |
|---|---|---|
| `reserve` | not accepting, does not fit, full, or the parcel has a place elsewhere | Repeating it for the same place changes nothing |
| `occupy` | never, for a location that exists | An arrival is a fact. The answer says when it was unexpected or over the limit |
| `keep_as_evidence` | the parcel is not there yet | The place stays taken |
| `vacate` | never | The parcel left. Returns False, and keeps the place, when it was only reserved |
| `release` | never | Returns False when there was nothing to release |

`DrainLocations` stops new parcels. The location becomes inactive in the transaction that releases its last hold.

Whoever calls `ParcelCapacity` has already been authorised for the parcel. The port checks no permission.

## Concurrency

Every command locks the location row before it counts. Two locations are locked in the order of their ids. The partial unique indexes on `parcel_id` and `compartment_id` are the last line. If a parcel moved between the look and the lock, the caller gets a conflict and tries again.

## Expiry

A reservation past `expires_at` stops counting at once. The job `capacity.release_expired` releases it in the next minute, in one transaction for each location. Two workers may run it together.

Each release of this kind writes `capacity.reservation_expired` for the parcel to the outbox. The parcels feature tells the seller. Calling `reserve` again takes a new place, or is refused when the location is full or closed.

## Invariants

| # | Held by |
|---|---|
| I11 | Partial unique index on `parcel_id` |
| I12, I55 | Count under the location's lock, against the limit in the point terms |
| I13 | `Space.admit`; `/destinations` counts the same way |
| I16 | `close_if_drained` in the releasing transaction |

## What a seller sees

`GET /destinations` lists only places that can take a parcel now. It leaves out the host organisation, the terms, how full a place is and when it was last heard from.

## Left for later

- Every location counts under one size class, `any`. Lockers need a class for each compartment type and a `compartment_id`, which arrive with the locker tables.
- `compartment_id` has no foreign key until that table exists. The one on `parcel_id` does not check rows older than revision 0006 until a later migration validates it.
- The expiry job stops at the first location that fails and tries again a minute later. A location that always fails would hold up the ones after it; `job.failed` in the log is the sign.
- Extending a reservation is not needed yet.
