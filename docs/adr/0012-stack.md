# ADR 0012: D12 Stack

Status: accepted, 2026-12-24

## Context

Not stated in the spec.

## Decision

FastAPI, SQLAlchemy 2, Alembic, PostgreSQL; Next.js with a BFF; Expo for Android with an encrypted SQLite event store; one monorepo. PostgreSQL is the only store of record; no broker.

## Consequences

The Android app targets 2 GB devices on Android 11. Locker firmware is a separate codebase under `firmware/` sharing only test vectors.

## What would make us revisit

The field app missing its size or cold-start budget on target devices.
