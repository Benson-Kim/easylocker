# ADR 0009: D9 Tenancy: one operator, parties as organisations

Status: accepted, 2026-12-24

## Context

Full multi-organisation tenancy was withdrawn in research 05. With courier software now a launch line (ADR 0002), carriers need their own workspace.

## Decision

One operator deployment. Sellers, carriers, point hosts and site hosts are organisations with users; `organisation_id` on root records; business codes unique per organisation; every read and write checks the actor's organisation. A carrier's workspace (own riders, own customers, own rate cards) is isolation by policy, not separate schemas.

## Consequences

Cross-organisation tests are mandatory on every route. Row-level policies are added before any customer needs a contractual isolation guarantee.

## What would make us revisit

A customer that requires its own instance or in-country hosting.
