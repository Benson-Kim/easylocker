# ADR 0002: D2 Business model: all three lines, launched together

Status: accepted, 2026-12-24. Line (c) opens with staffed points only; see ADR 0019

## Context

Research 09 recommended a merchant shipping layer first, with courier software and an owned locker and point network later. Research 06 found a stand-alone Nairobi locker fleet does not pay at believable volumes. The owner chose all three, at once.

## Decision

The first launch serves three lines on one platform: (a) a shipping layer for sellers, (b) software for couriers, rider groups and bus desks, (c) an operated network of staffed points and locally built lockers. Code is still built in the order of the plan's phases; 'at once' means one go-live, not parallel construction.

## Consequences

Largest scope and capital need before revenue. Three sales motions and three kinds of support from day one. Owned lockers carry fixed cost that research says needs an anchor customer. The plan adds locker controller firmware, a fleet module and a courier workspace (P45 to P47), and the pilot can no longer start early without lockers.

## What would make us revisit

Cash runway under six months; any line with no paying customer eight weeks after launch; locker doors averaging under 0.3 parcels a day after eight weeks. Any of these should trigger pausing that line, not the platform.
