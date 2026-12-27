# Papers of places, carriers and riders

How the rule works is in [the design](../../apps/api/app/features/compliance/DESIGN.md). This page is for whoever releases it and whoever keeps the papers.

## Before the release that brings it (revisions 0034 and 0035)

From that release on, nothing is quoted, booked, offered or dispatched without papers that a second person has checked. There are none on file at first. Plan for it:

1. Have two people with the role `operations`. One adds, the other checks. Neither can do both for the same paper.
2. Have these at hand: the courier licence of every carrier, the platform's own included; the business permit of every location, hubs included; the licence and the insurance of every rider.
3. Choose an hour without bookings. After the release, add and check the courier licences first, then hubs, then shops, then riders.

Parcels that are already on their way are not held up. They can be received, handed over and returned without any paper. Giving one to another rider needs that rider's papers.

## Checking a paper

Say how it was checked: `issuers_list`, `asked_issuer` or `original_seen`. A courier licence is always looked up with its issuer. `number_used_elsewhere` means that somebody else has a checked paper with the same number: ask the issuer whose it is before you do anything else, and withdraw the wrong one.

`other_name` means that the paper is not in the name we have on record. Never change our record to make a paper fit without asking why they differ.

Type the last day exactly as the paper says it. Do not work it out from the day of issue.

Never put a link, a scan or an identity number into `file_reference` or into a reason.

## Each week

- `GET /compliance-papers?state=ending` and `GET /compliance-papers?state=waiting`.
- `GET /compliance-papers?state=unconfirmed`: look each courier licence up again and confirm it.
- `GET /compliance-needs/{subject_kind}/{subject_id}` says in `stopped_by` why one place, carrier or rider gets nothing.

## A licence that is revoked

Withdraw it at once; one person can. New quotes and bookings with that carrier stop with the next request. Then decide with support about the parcels it is carrying: the server lets them arrive.
