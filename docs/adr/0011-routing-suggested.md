# ADR 0011: D11 Routing: suggested, never forced

Status: accepted, 2026-12-24

## Context

Couriers followed an optimiser's next stop 47% of the time in the one measured study. Small Nairobi runs are 8 to 12 parcels.

## Decision

A `RoutePlanner` port with a naive adapter and one external engine. The app shows a suggested order the rider may ignore; deviations are logged as data.

## Consequences

No optimiser is built. Stops per hour come from our own timestamps.

## What would make us revisit

Runs growing past the size where a suggestion is enough.
