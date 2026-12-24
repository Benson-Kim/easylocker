# Decisions taken by the integrator for the owner

The owner said "take the best decisions" on 2026-12-25. Each is built as one rule or setting so it can be changed. Say so to reverse any of them.

| # | Question | Decision | Why |
|---|---|---|---|
| 1 | Interim way to activate a location before contract and compliance records exist | Yes. Operations may activate with a written reason and a second approver; every use is audited; a setting turns it off | Without it nothing can be booked outside tests |
| 2 | Charge the hub-to-hub leg when one hub serves both areas | No | No such trip happens |
| 3 | Booking limits | Kept at 30 a minute per person and 120 per seller as defaults, moved to settings per seller | Large sellers need higher limits without a release |
| 4 | Session length | Staff 12 hours, sellers 7 days, riders and point staff 30 days | Staff hold the widest access; field devices must survive days offline |
| 5 | Who may register a seller | Any signed-in person, at most 5 a day | Low friction; approval is the gate |
| 6 | Operations managing members of carriers and hosts | Yes, never themselves, with an audited reason, until those organisations have their own administrator role | From the identity security review |
| 7 | Sign-in limit per network address | Raised to 300 in 5 minutes; the per-account limits do the real work | Mobile networks share addresses |
| 8 | Staff inside a seller | Staff are never members of a seller, carrier or host | Identity security review, SEC-01 |
| 9 | Staff sign-in | Password and one-time code together | Identity security review, SEC-03 |
| 10 | Support and operations reading sellers' recipients | Allowed, each read audited | Support cannot work without it |
| 11 | Seller approval | Automatic when phone, ID-to-phone match and tax number checks are clean; a person decides anything unclear; never refused automatically. Until those checks are connected, operations approves | Seller verification research |
| 12 | New seller limits | 10 parcels a day and KES 10,000 declared value each, raised after 30 clean days and 30 delivered parcels; first three parcels through a staffed point | Seller verification research; the courier licence expects contents to be verified at acceptance |
| 13 | Goods refused at launch | Cash, medicines, alcohol, tobacco, perishables | Seller verification research |
| 14 | Crypto payments | Decided, switched off until a licensed provider exists (ADR 0018) | Payment research |
| 15 | Reservation expires after 24 hours with the parcel still booked | The parcel stays booked, the seller is told, and dropping it off or collecting it reserves again; if no place is free the seller chooses another | No parcel should be cancelled silently |

Still the owner's alone: questions for a lawyer (courier licence and locker drops, data protection impact assessment 60 days before storing learned locations, crypto), who reviews the Swahili, first sellers and sites, and access to the Safaricom and tax authority checks.
