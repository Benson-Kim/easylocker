# ADR 0017: H61 Unclaimed goods: hold, then dispose on legal advice

Status: accepted, 2026-12-24

## Context

Parcels nobody collects and the seller will not take back accumulate.

## Decision

A parcel that fails return moves to `IN_CUSTODY` with a custody record. Storage period and disposal rule are per-country settings; disposal needs manual approval. Kenya's rule is set after a lawyer confirms it.

## Consequences

Disposal is blocked in Kenya until the advice arrives. Storage space is needed meanwhile.

## What would make us revisit

Advice that requires a process the custody record does not capture.
