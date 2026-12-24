# ADR 0005: D5 Locker hardware: local build on RS-485 lock boards

Status: accepted, 2026-12-24

## Context

No vendor or protocol is given. Research 04 found a 24-door local build costs about USD 1,150 to 3,510 in parts and is the only route found where offline pickup is under our control.

## Decision

One `LockerGateway` port with capability flags. The simulator comes first; the first real adapter is a locally built unit: a controller, RS-485 lock boards, keypad and screen, battery, two SIMs. Keypad pickup works offline from pre-synced verifiers. The bench in `prototype/locker-bench/` is the behavioural spec.

## Consequences

Production controller firmware is now in scope (P45), with its own update, security and certification work. The parts figure excludes shipping, duty, cabinet, assembly and type approval. Lock and controller failure rates are unknown.

## What would make us revisit

A turnkey vendor that allows third-party control of offline behaviour at a lower landed cost, or local build failing type approval.
