# Holding parcels

How it works is in [the design](../../apps/api/app/features/holds/DESIGN.md). This page is for the people who do it.

## Something is wrong with one parcel

1. Leave it closed and do not carry it further. If it could hurt somebody, step away and call the emergency number first.
2. `POST /holds` with `scope: parcel`. It stops at once. Write what was seen, without phone or identity numbers.
3. Ask a colleague to agree. If nobody does within four hours, operations get a message.
4. Look at it again every day and say why it has to stay (`review`).

A phone that was offline may still have given it out. Then support finds a task `released_on_hold`: call the person who has it.

## A seller, a place, or everything

One person asks and somebody of operations agrees. Hold a seller when their goods are suspected. To stop only new bookings, suspend the seller instead. For a place, report the fault as well, or it goes on being offered.

`everything` is for the day when codes or records cannot be trusted. Tell the shops by phone.

## Somebody says that they are from an authority

People pose as officers to rob couriers. So:

1. Ask for name, number and station, and for a paper. Be polite and give nothing yet.
2. Look up the number of that station yourself and call it. Never call a number that they give you.
3. Hold the parcel, if it is not on hold. Make a list of the goods that both sides sign.
4. `ask-to-hand-over` with all of that. Somebody of operations agrees, and then the parcel is given.
5. Ask whether seller and recipient may be told. If not, send `may_tell: false`, and `tell` them later.

If they take it by force, let them. Nobody risks harm for a parcel. Write it down with `taken_against_our_will`.

## What to say to a seller or a recipient

"This parcel cannot move for now. We are looking at it and it goes on as soon as we are done." Nothing more, also when they guess right.
