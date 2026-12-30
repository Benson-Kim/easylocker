# ADR 0016: H40 Launch scale: city

Status: accepted, 2026-12-24. The 50 lockers are held; see ADR 0019

## Context

The spec gives no volumes. The owner chose city scale.

## Decision

Size the launch for 1,000 sellers, 200 points, 50 lockers and 5,000 parcels a day. Load-test to 100,000 parcels a day. Service objectives are those in plan section 4 until measured.

## Consequences

Fifty locally built lockers is roughly KES 22 to 30 million installed at research 06's estimates, before any site cost. 5,000 parcels a day is about 9% of the mid estimate for all of Nairobi.

## What would make us revisit

Measured demand in the first eight weeks far from this in either direction.
