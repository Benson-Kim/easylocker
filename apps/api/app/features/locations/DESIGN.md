# Locations: design

Points, desks, hubs and lockers: where they are, when they are open, what their host agreed to and whether they take parcels.

## Aggregates

`Location` owns the state machine in `docs/domain/state-machines.md` section 10. `PointTerms` is the agreement of one location. `Schedule` is a value: the usual week plus exceptions for single dates.

| Command | Permission | Status |
|---|---|---|
| `register`, `change`, `set_opening_hours` | `locations.manage` | `register` gives `planned` |
| `set_terms` | `point_terms.manage` | none |
| `activate` | `locations.activate` | `active` |
| `ask`, `approve`, `decline` (interim activation) | `locations.activate` | `approve` gives `active` |
| `drain` | `locations.operate` | `draining` |
| `report_fault`, `clear_fault` | `locations.maintain` | `fault`, `active` |
| `lose_contact`, `regain_contact`, `suspend` | jobs, as the system | `offline`, `active`, `suspended` |

Point staff hold `locations.operate` for their own host, and operations hold it everywhere. Only operations hold `locations.activate`, so point staff can drain a point and cannot reopen it.

### Interim activation

Devices of a location are not asked for yet, and a hosting agreement can still be on its way. Until everything is on file, one person asks to open a location with a reason, and a different person approves.

- Both need `locations.activate`. The aggregate and a CHECK refuse the same person twice.
- A request holds for one version of the location. After any change, approval answers 409 and a new request replaces the old one, which becomes `lapsed`.
- The request names the records that are missing (`waived`). A record that goes missing later is not covered. Opening hours, point terms and the business permit are never waived (`cannot_be_waived`).
- It opens a `planned` or `inactive` location. A suspended one needs its records.
- The setting `locations.interim_activation` turns the path off, for open requests too. Declining still works, and `activate` never changes.
- Each step writes an audit entry.

Draining is offered by the capacity feature, which knows whether anything is inside. Every command locks the location row.

## Ports for other features

`LocationsForBooking` (SQL: `SqlLocationsForBooking`; fake: `InMemoryLocationsForBooking`):

- `find(location_id, at)` returns a `BookableLocation`, or None for an unknown location and for a hub. It says whether the location accepts parcels, not whether it has room.
- `pickup_deadline(location_id, arrived_at, open_for)` counts opening hours only, in the location's time zone.

`directory(session, ids, at)` describes many locations at once, hubs too. `hubs_for(session, areas)` gives the hub of each area until the routing unit decides: the oldest active one in the area, else the oldest in the same town, else none.

`LocationSpaces` lets capacity lock a location inside its own transaction. `offerable` is the one SQL rule for "may be offered": active, a destination kind, terms and a business permit in force. The permit has to cover today and the day `papers.must_last_days` from now.

`ActivationRequirements` asks what is missing. `PapersOnFile` answers from the [papers](../compliance/DESIGN.md). Tests use `NothingMissing`.

## Invariants

| # | Held by |
|---|---|
| I13 | `offerable`; `Space.admit` checks again when a place is reserved |
| I16 | `close_when_empty`, called with the count of everything inside: unreleased holds and parcels on their way through |
| I41 | Every load is limited to the policy's scope. Another organisation's location is reported as missing |
| I43 | `version`; the 409 carries the current record |
| I50 | `activate` refuses while anything is missing. `offerable`, `hubs_for` and `Space.admit` ask for the permit each time, so no job is needed |
| I56 | `ActivationRequest.approve`, CHECK `two_people`, a partial unique index on the open request |

## Choices where the documents differ or are silent

- A suspended location becomes active through `activate`, with every check repeated. The table has no way out of `suspended`.
- A permit that ends changes no status. The location takes nothing new until another one is checked.
- "Closed" in "a closed location is never offered" means not active. A location that is shut for the night can be booked. `open_now` is a filter.
- Opening hours and exceptions are never edited. A new set gets the next `schedule_version`.
- Terms may start in the future only while no terms are in force. A location without terms in force is neither offered nor reserved.
- Areas are compared without regard to case or spacing (`area_key`). `GET /areas` lists the fixed ones. A location's own area is not checked against the list, and one that is not listed gets no quotes.
- The largest parcel's sides are stored longest first, so SQL can compare them. A test runs the shared parcel-fit vectors through SQL.
- Every step that ends in `offline`, `fault` or `suspended` opens a `location_outage`, and every other one closes it. `location.back_in_service` asks parcels to give the time back. Parcels does it in one transaction for the whole location and marks the outage, so a repeat gives nothing. An old API server that is still running during a release opens none: finish the release before anybody reports a fault, or the time of that one is not given back.
