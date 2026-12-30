# ADR 0013: D13 Providers: ports, two SMS providers, two payment paths

Status: accepted, 2026-12-24

## Context

One provider or one path stopping everything is the top-ranked culprit in research 07.

## Decision

Ports for SMS, USSD, payments, object storage, routing, telephony and signing, each with a fake or console adapter. Two SMS providers with failover on delivery report. M-Pesa STK push plus a PayBill reference for the same intent.

## Consequences

Sender IDs registered with each provider. Provider behaviour confirmed in sandbox is recorded separately from assumptions.

## What would make us revisit

A provider that cannot give delivery reports or a status query.
