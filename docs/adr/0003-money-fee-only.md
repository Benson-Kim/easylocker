# ADR 0003: D3 Money: the platform collects only its own fee

Status: accepted, 2026-12-24. Changed by ADR 0024: the seller pays the whole price, not only our fee. What it says about pay-on-delivery stands

## Context

`refundable_value` in the spec reads as cash on delivery. Safaricom's terms reportedly bar handling third parties' money without consent, and holding it probably needs Central Bank authorisation. African delivery failures were largely cash failures.

## Decision

Prepaid by default. The platform collects only its own fee. The methods are in ADR 0018. Pay-on-delivery is paid by the recipient to the seller's own till, recorded as `cod_expected` and reconciled; it is never held by the platform or carried by a rider. No field device can mark anything paid.

## Consequences

Sellers who rely on cash on delivery get reconciliation, not collection. Pay-on-delivery is offered only at staffed points and by riders, never at unattended lockers. With employed riders (ADR 0010) the no-cash rule matters more, not less.

## What would make us revisit

A signed agreement with a licensed payment partner, or written legal advice that fee-only collection is itself restricted.
