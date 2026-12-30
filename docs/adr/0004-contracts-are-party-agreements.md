# ADR 0004: D4 Contracts: an agreement with a party in a role

Status: accepted, 2026-12-24

## Context

The spec's purchase and lease details mix buying a site with a client buying a locker. The wider model has site hosts, carriers, point hosts, seller plans and employed riders.

## Decision

A contract is an agreement with a party in a role, with a kind-specific detail row and an explicit direction on every payment. Penalty and billing formulas are settings with effective dates (closes H31), filled in when the first real contract of each kind is drafted.

## Consequences

No formula is hard-coded. Employment contracts for riders are recorded as a kind but payroll stays outside the platform.

## What would make us revisit

A contract kind whose terms cannot be expressed as effective-dated settings.
