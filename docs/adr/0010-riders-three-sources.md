# ADR 0010: D10 Riders: sellers' own, partner couriers, freelance and employed

Status: accepted, 2026-12-24

## Context

Research 09 advised against recruiting or employing riders at launch: salaried fleets and advanced cash sank several operators. The owner chose all three sources.

## Decision

Jobs can go to a seller's own rider, a partner carrier's rider, a freelance rider signed by the platform, or a rider the platform employs. Pay per job is shown before acceptance for the first three; employed riders have shifts. No rider carries cash. System faults never count against a rider.

## Consequences

Onboarding, vetting, rider registration and insurance duties for freelance riders. Fixed wage cost, vehicles and fuel for employed riders: the README's fleet module returns (P46) and employment status is recorded, with payroll outside the platform and salary data kept out of operations tables (H14).

## What would make us revisit

Employed riders averaging fewer deliveries a day than their wage needs to break even, measured monthly.
