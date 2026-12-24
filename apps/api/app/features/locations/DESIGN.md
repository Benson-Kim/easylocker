# Locations: design

Points, desks, hubs and lockers: where they are, when they are open, what their host agreed to and whether they take parcels.

## Aggregates

`Location` owns the state machine in `docs/domain/state-machines.md` section 10. `PointTerms` is the agreement of one location. `Schedule` is a value: the usual week plus exceptions for single dates.

| Command | Permission | Status |
|---|---|---|
| `register`, `change`, `set_opening_hours` | `locations.manage` | `register` gives `planned` |
| `set_terms` | `point_terms.manage` | none |
| `activate`, `drain` | `locations.operate` | `active`, `draining` |
| `report_fault`, `clear_fault` | `locations.maintain` | `fault`, `active` |
| `lose_contact`, `regain_contact`, `suspend` | jobs, as the system | `offline`, `active`, `suspended` |

Point staff hold `locations.operate` for their own host, and operations hold it everywhere. Point staff can therefore reopen a point that operations drained. `activate` repeats every check, and nothing passes those checks until the records exist. Decide on this again before `NothingOnRecord` is replaced.

Draining is offered by the capacity feature, which knows whether anything is inside. Every command locks the location row.

## Ports for other features

`LocationsForBooking` (SQL: `SqlLocationsForBooking`; fake: `InMemoryLocationsForBooking`):

- `find(location_id, at)` returns a `BookableLocation`, or None for an unknown location and for a hub. It says whether the location accepts parcels, not whether it has room.
- `pickup_deadline(location_id, arrived_at, open_for)` counts opening hours only, in the location's time zone.

`directory(session, ids, at)` describes many locations at once, hubs too. `hub_for(session, area)` is the hub a route goes through until the routing unit decides.

`LocationSpaces` lets capacity lock a location inside its own transaction. `offerable` is the one SQL rule for "may be offered": active, a destination kind, terms in force.

`ActivationRequirements` asks whether the contract, the compliance records and the device are in order. Until those features exist, `NothingOnRecord` says they are not. **No location can be activated in a running system before that adapter is replaced.** Tests use `NothingMissing`.

## Invariants

| # | Held by |
|---|---|
| I13 | `offerable`; `Space.admit` checks again when a place is reserved |
| I16 | `close_when_empty`, called with the count of unreleased holds |
| I41 | Every load is limited to the policy's scope. Another organisation's location is reported as missing |
| I43 | `version`; the 409 carries the current record |
| I50 | `activate` refuses while anything is missing. The daily job is still to come |

## Choices where the documents differ or are silent

- A suspended location becomes active through `activate`, with every check repeated. The table has no way out of `suspended`.
- An offline location whose compliance lapses is not suspended, because the table allows it only from `active`. The job must look again when contact returns.
- "Closed" in "a closed location is never offered" means not active. A location that is shut for the night can be booked. `open_now` is a filter.
- Opening hours and exceptions are never edited. A new set gets the next `schedule_version`.
- Terms may start in the future only while no terms are in force. A location without terms in force is neither offered nor reserved.
- Areas are compared without regard to case or spacing (`area_key`).
- The largest parcel's sides are stored longest first, so SQL can compare them. A test runs the shared parcel-fit vectors through SQL.
- The pickup deadline does not know about `offline` or `fault`. That pause belongs to the parcel (`deadline_paused_seconds`).
