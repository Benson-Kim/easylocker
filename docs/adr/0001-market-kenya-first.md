# ADR 0001: D1 First market: Kenya

Status: accepted, 2026-12-24

## Context

The spec uses Romanian identifiers and names no country. The owner is in Kenya and research 06 covers that market.

## Decision

Kenya first: KES, English and Swahili, Data Protection Act 2019, M-Pesa. Identifiers, tax, retention, unclaimed-goods rules and message templates are per-country data. Romania's CNP and CUI stay as a second validator to prove the registry.

## Consequences

Card payments and GDPR-specific work are deferred. Every Kenyan rule taken from third-party sources (payment tariffs, Cap 38) needs confirmation.

## What would make us revisit

A paying anchor customer in another country, or legal advice that blocks the Kenyan model.
