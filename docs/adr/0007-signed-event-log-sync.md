# ADR 0007: D7 Sync: a signed event log per device, server as judge

Status: accepted, 2026-12-24

## Context

Any device may be offline for a day. Last-writer-wins silently loses custody.

## Decision

Each device appends numbered, signed events and uploads when it can. The server applies each once and is the judge. An event from a party that does not hold the parcel becomes a custody exception with both events kept.

## Consequences

Conflicts need people to resolve them. The rule must be identical in the server, the Android app and the locker firmware, so it lives in shared test vectors.

## What would make us revisit

A measured conflict rate too high for manual resolution.
