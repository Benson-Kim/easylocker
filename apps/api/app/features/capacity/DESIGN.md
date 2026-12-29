# Capacity: design

One hold is one parcel's place at one location, from the reservation until the parcel leaves.

A parcel can also be at a location on its way through: dropped off at a shop that is not its destination, waiting at a hub, or on its way back to the seller. `passing_parcel` counts it there until it leaves. It has a table of its own because the same parcel keeps its reservation at its destination, and a parcel has one hold only.

## Commands

`ParcelCapacity` is the port the parcel feature calls, in its own transaction. `CapacityCommands` implements it and `InMemoryCapacity` is the fake. One test runs both through the same story.

| Command | Refused when | Notes |
|---|---|---|
| `reserve` | not accepting, does not fit, full, or the parcel has a place elsewhere | Repeating it for the same place changes nothing |
| `keep_until_arrival` | never. Returns False when there is no room | A carrier has the parcel. Its reservation loses its end. One that ran out before is taken again |
| `occupy` | never, for a location that exists | An arrival is a fact. The answer says when it was unexpected or over the limit |
| `pass_through` | never, for a location that exists | The parcel leaves where it was. Its reservation stays while it still goes to its destination. The audit entry says when the location is over its limit |
| `keep_as_evidence` | the parcel is not there yet | The place stays taken |
| `vacate` | never | The parcel left. Returns False, and keeps the place, when it was only reserved. Ends a stay on the way through |
| `release` | never | Returns False when there was nothing to release |

`DrainLocations` stops new parcels. The location becomes inactive in the transaction in which its last parcel leaves or its last reservation ends. Parcels on their way through count like any other.

Whoever calls `ParcelCapacity` has already been authorised for the parcel. The port checks no permission.

## Concurrency

Every command locks each location that counts the parcel, before it counts. Several are locked in the order of their ids. The partial unique indexes on `parcel_id` and `compartment_id` are the last line. If a parcel moved between the look and the lock, the caller gets a conflict and tries again.

## Expiry

A reservation past `expires_at` stops counting at once. The job `capacity.release_expired` releases it in the next minute, in one transaction for each location. Two workers may run it together.

While a carrier has the parcel the reservation does not run out: `expires_at` is empty from the collection until the arrival. If the reservation had run out before the collection, a new one is taken, also at a location whose business permit has ended since. Without room for it the parcel travels on without a place, and the seller is told.

Each release of this kind, and a collection that found no room, writes `capacity.reservation_expired` for the parcel to the outbox. The parcels feature tells the seller. Calling `reserve` again takes a new place, or is refused when the location is full or closed.

## Invariants

| # | Held by |
|---|---|
| I11 | Partial unique index on `parcel_id` |
| I12, I55 | Count under the location's lock, against the limit in the point terms, with the parcels on their way through |
| I13 | `Space.admit`; `/destinations` counts the same way |
| I16 | `close_if_drained` in the transaction in which a parcel leaves |

## What the host and support see

`occupied` in `GET /locations/{id}/occupancy` has the parcels on their way through as well, and `/holds` lists them as `occupied`.

## What a seller sees

`GET /destinations` lists only places that can take a parcel now. It leaves out the host organisation, the terms, how full a place is and when it was last heard from.

## Left for later

- A reservation without an end is given back when the parcel arrives, starts its way back or is cancelled. The command that closes a claim, and the one that sends a parcel to another place, have to release it as well when they are built.
- A parcel in the platform's own custody counts nowhere. Its holder is the operator, and no record says at which location it lies.
- A worker of the release before `passing_parcel` moves parcels without counting them. Stop the workers and the API while revision 0011 runs, or a parcel moved in between is counted wrongly.
- Every location counts under one size class, `any`. Lockers need a class for each compartment type and a `compartment_id`, which arrive with the locker tables.
- `compartment_id` has no foreign key until that table exists. The one on `parcel_id` does not check rows older than revision 0006 until a later migration validates it.
- The expiry job stops at the first location that fails and tries again a minute later. A location that always fails would hold up the ones after it; `job.failed` in the log is the sign.
- Extending a reservation is not needed yet.
