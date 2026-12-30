# ADR 0006: D6 Proof of handover: a code the receiver holds

Status: accepted, 2026-12-24

## Context

'Marked delivered, not received' is the most common complaint found. Photos are reused, location is spoofed or missing.

## Decision

Every handover is proven by a one-time code held by the receiving party, verified on the device without network. Photo, signature and location are supporting evidence and never sufficient alone.

## Consequences

Recipients need the code by a channel that reaches them; a named proxy and an operator-assisted path are required. A handover without a code can never read as delivered.

## What would make us revisit

Pilot data showing codes fail to arrive or be used in more than a few percent of handovers.
