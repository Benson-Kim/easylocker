# ADR 0021: An exact position lies beside the signed record and is deleted after 90 days

Status: accepted as a default for the owner, 2026-12-29. Adds to ADR 0007.

## Context

A phone writes where it was into the events it signs. Events are chained by their hashes and never changed, so an exact position in one could never be deleted. Where riders and buyers were is personal data, and nobody needs it to the metre for years. A rider's pay or a dispute needs it for weeks.

There are no real records yet. Afterwards the change would mean rewriting signed history.

## Decision

The signed event holds only a hash of the position: SHA-256 over a fixed domain line and the position with 16 random bytes, the salt. The position and its salt travel in the same batch, outside the event. The server keeps them in a table of their own, `event_position`, and only when they match the hash.

This holds for every event with a position: all hand-offs and every visit.

After `custody.position_days` (90) a job deletes the position and the salt. What stays:

- the time;
- the area, which is the position rounded to a hundredth of a degree, about a kilometre, on the chain of custody;
- the distance to the place, which the phone signed;
- the hash. Without the salt nobody can try out positions against it.

The chain is proven by the events alone, before and after.

**A phone of the last release** signs the exact position itself. It is still read. The server takes the position out of what it stores, puts it into the same table and deletes it with the others. The hash that links the chain was made before that and stays. Until the deletion the server can put the event together again and check its signature. Afterwards the chain still links, but the signature of that one event can no longer be checked by anybody. Its outcome says that it was checked when it arrived. The server tells phones in `accepts` that it reads the new form.

An event of the last release that still waits to be judged keeps its position until it is, because its signature could not be checked without.

**What is no event of a known form, or cannot take its number** loses its positions at once, wherever they stand in it.

## Consequences

A dispute after 90 days has the area and the distance, not the spot. A position that is needed for longer has to be looked at in time; there is no way to hold one back yet.

A position that the phone never sent, or one that does not match, is missing. It is never held against the rider, as before.

A copy of the database holds what was deleted until the copy is gone. So the time that backups are kept adds to the 90 days. No backups run yet. Before launch they get a fixed life, and the privacy notice says the sum.

Records of test databases from before this change are not converted.

## For the lawyer

- Whether 90 days fits, and how long backups may live on top of it. The Data Commissioner's guidance for transport names no general period.
- Whether the area beside a rider's id may stay as long as the chain.
- Whether a dispute or a court order must be able to keep a position longer.

## What would make us revisit

A lawyer's answer to the above. Disputes that are regularly raised after three months.
