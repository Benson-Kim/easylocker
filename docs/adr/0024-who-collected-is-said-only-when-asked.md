# ADR 0024: Who collected a parcel is on record only where the staff were asked

Status: accepted, 2026-12-29. Adds to `docs/domain/custody.md`, section 3.

## Context

A buyer can let somebody else collect. Later the buyer, the seller or whoever settles a claim asks who came and whether they showed an ID. The phone signs the hand-over, so what it says about this has to be in the record from the start.

The right code opens the parcel, whoever brings it. A name is no proof: people use short names and married names, and many have no ID with them. A shop that refuses the right person for a name does harm.

## Decision

The hand-over can carry `taken_by`:

- `who`: `RECIPIENT`, `NAMED` or `OTHER`;
- `named_since_ms`: for `NAMED`, when the recipient had named them. A shop without network may have read an earlier name, and this shows it. The name itself is in no record;
- `id_seen`: yes, no, or nothing. Never a number, a kind or a name.

None of it refuses anybody.

**`RECIPIENT` is written only where somebody else could have been chosen by name on the same page.** Everywhere else `taken_by` is left out. Most parcels go to their buyer, and staff who are asked each time press without looking. A record that always says `RECIPIENT` would claim something nobody checked. Left out means that nobody was asked.

**The shop is not asked for an ID because a parcel is worth much.** That question alone would show everybody at the counter which parcels to steal. The shop's list leaves out the declared value for the same reason.

## Consequences

For most hand-overs nobody can say from the record who came, only that the right digits and the right code were typed. A claim about such a parcel rests on that.

The recipient gets an SMS when somebody else came, with a name only when it is the one in force. They get none when the record says `RECIPIENT` or nothing.

A phone that is told nothing about this form in `accepts` leaves `taken_by` out.
