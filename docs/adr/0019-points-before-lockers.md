# ADR 0019: Open with staffed points; lockers wait for an anchor customer

Status: accepted, 2026-12-25. Changes ADR 0002 and ADR 0016 for the first launch.

## Context

ADR 0016 planned 50 lockers and 200 points. Research 06 puts one installed locker at KES 450,000 to 630,000 and its running cost at KES 21,150 a month. At a KES 100 handling fee a locker needs about 14 parcels a day to earn that back in 48 months; 7 to 12 is realistic for a new network. A staffed point costs about KES 15,000 to set up and needs 1 to 2 a day. These figures leave out transport and company overhead, and several inputs are assumptions. Another operator already lists 134 locker sites. Equipment approval for a locker may take six months.

## Decision

The first launch opens with staffed points and door delivery. The planned 50 lockers are held. Locker design, firmware and simulation work may continue; buying, building in number and installing do not.

A locker is approved for a site when an anchor customer commits in writing to a volume that covers it, about 14 parcels a day at present costs.

## Consequences

KES 22 to 31 million is not spent before demand is known. Pay on delivery, which is only offered at staffed points and doors, has to work before launch. The code keeps lockers as a destination, closed until a location is active. The engineering targets of ADR 0016 stand.

## What would make us revisit

A written volume commitment for a site. A cheaper installed unit. Points that average 14 or more parcels a day and run out of shelf space.
