# ADR 0018: Payment methods for the platform fee

Status: accepted, 2026-12-24. What is collected: see ADR 0024

## Context

ADR 0003 says the platform collects its own fee by M-Pesa. The owner wants payers to use whatever they already have. Not every seller or recipient uses M-Pesa, and larger sellers pay from a bank account.

## Decision

The fee can be paid by M-Pesa, Airtel Money, any bank or PesaLink, or crypto. Each method is an adapter behind the payment port of ADR 0013. All of them use the one payment state machine: a provider message is evidence only, a status query settles, and no answer in time is `UNKNOWN` with an owner and a deadline. The server lists the methods open to a payer; no client hard-codes them. ADR 0003 stands otherwise: only the platform's own fee is collected, and pay-on-delivery never passes through the platform.

Crypto is taken through a licensed provider that quotes a rate for a fixed time and settles to us in KES. The platform holds no coins and no keys. A payment is `PAID` only when the provider confirms the KES amount. Underpaid, overpaid, late and wrong-network payments each become a finance case.

M-Pesa is built first. Airtel Money follows, then PesaLink and bank transfer on the same aggregator adapter. Crypto is decided but switched off: research on 2026-12-24 (`docs/research/13-payment-methods-dossier.md`) found that licensing of virtual asset providers became compulsory in Kenya on 4 November 2026 and found no published licensee, and no provider that documents a fixed KES quote, KES settlement and a Kenyan licence together. It is switched on when such a provider exists and a lawyer has confirmed our position.

## Consequences

More adapters, each with its own reconciliation and fake. Bank transfers and crypto can stay pending for hours, so screens show "waiting" with a reference and the last check. An unattended locker releases a parcel only on a method whose confirmation arrives in seconds. Refunds go back by the method that paid.

## What would make us revisit

Legal advice that taking crypto, even through a provider, needs our own licence under Kenya's virtual asset rules. A provider that cannot settle in KES or cannot answer a status query.
