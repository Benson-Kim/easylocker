# Design prompt: the rider's screens

Paste everything below the line into the design session that holds the canvas. It continues the existing canvas; it does not restart it.

---

Design the complete set of screens a rider uses in the field app. Add them to the existing canvas as new pages. Use what the canvas already has: the tokens, the phone shell and its states, the status tags, and the components `BottomNav`, `RecordCard`, `StatusTag`, `SyncBanner`, `AsOf`, `Reference` and `ConflictField`. Do not redraw or restyle them. If a screen needs something they cannot do, add a new component and say why.

## Who the rider is

A person on a motorcycle, bicycle, van or on foot in Kenya, carrying parcels between sellers, hubs, pickup points, lockers and doors. The rider may work for a seller, for a carrier, for us, or freelance. They use a cheap Android phone with a small, often cracked screen, in direct sun or rain, with gloves or one hand, and the network drops for minutes or hours. They are paid per job or by shift and are judged on every hand-off, so they need proof that they did what they did.

## What makes this app different

**It works with no network.** Every action is written to the phone first as a signed, numbered record and sent later. The design must never pretend otherwise:

- Work saved on the phone but not yet sent is shown as **saved on this phone, waiting to send**. It is never shown as finished or confirmed.
- The count of records waiting and the time of the last successful sync are always one glance away.
- A hand-off the other side has not yet confirmed is **unconfirmed** and uses the Unknown tag. It resolves by itself when the other record arrives.
- The server can later refuse a record (wrong holder, code already used). The rider must see that, per parcel, with what to do.
- The app must show success only after the record is safely stored on the phone.

**One holder at a time.** Every parcel is held by exactly one party. The rider's list of "parcels I am holding" is the most important fact in the app, because the rider is liable for each one until a hand-off is recorded.

**The rider never handles money.** There is no screen for taking cash or marking anything paid. Pay-on-delivery goes from the recipient to the seller's till; the rider can see that it is expected and nothing more.

## Rules for every screen

1. One size: 360 px wide. Design for the smallest common height too, with the main action reachable by the thumb.
2. One main action per screen, as a large button at the bottom. Touch targets at least 48 px here, body text at least 16 px, key numbers (codes, counts) much larger.
3. Readable in direct sun: contrast at least 7 to 1 for anything the rider must read while moving. No meaning by colour alone; every status has an icon and a word.
4. As little typing as possible. Scan first, type as the fallback. Number pads for codes.
5. English copy written so Swahili (about 30% longer) fits. Mark strings for Swahili review.
6. Every error shows a `Reference`. Every screen fed by the server shows the time of the last sync through `AsOf`.
7. An unknown result is its own state, never failed and never done.
8. An action that cannot be undone states its consequence first.
9. Confirm success with more than a picture: a clear word, and say that sound and vibration accompany it.
10. Light on data and battery: no maps that must load to do the job, no images that carry meaning.

## States to draw for every screen

Loading, empty, error with reference, no permission, **offline**, **saved and waiting to send**, **refused by the server later**, and stale (last sync long ago, with its time). Draw each on the screen itself.

## The screens

Draw group A first. It is what the build wires first.

### A. First to be built

**A1. Sign in and pair this phone.** Phone number and a one-time code. Then pairing: this phone becomes the rider's device and gets its own key. States: wrong code, code expired, locked until a time, this rider is already paired to another phone (what to do), this phone was revoked, the app is too old and must update. Sign-in needs the network; say so when there is none. Never reveal whether a number is registered.

**A2. Today.** The home screen. Top: sync state, count waiting to send, last sync time. Then: parcels I am holding (count, opens A3), jobs for me (next first), and anything needing attention (a refused record, a parcel past its time). Main action: scan a parcel.

**A3. Parcels I am holding.** Every parcel the rider is liable for now: tracking number, where it goes next, size, and how long the rider has had it. A parcel whose hand-off is unconfirmed is marked. Empty state is good news: "You are holding nothing."

**A4. Collect from a seller.** Scan the label or pick the job, check the parcel against what was booked (size, count), enter the seller's collect code, done. States: wrong code, attempts left, locked, code expired, parcel is not the one booked, seller has nothing ready (record a failed attempt with a reason). Offline: the code is checked on the phone and the collect is saved, waiting to send.

**A5. Hand over to a recipient at a door.** Steps: arrive, confirm the last four digits of the recipient's phone, the recipient gives their one-time code, enter it, result. States: wrong digits, wrong code with attempts left, locked out, code already used, code expired, and success with the time. Also: the recipient is flagged as must-prepay and the fee is unpaid (cannot hand over; say who to call); pay-on-delivery expected (remind the rider not to take money). Offline works the same and is saved, waiting to send.

**A6. Could not deliver.** Reason, one tap: not found, not answering, refused, unsafe, closed. Before "not answering" is allowed, show the calls made. What happens next for the parcel, and where to take it. The rider still holds it.

### B. Jobs

**B1. Job offer.** Collect or deliver, from where to where, size, pay offered, time to answer. Accept or decline. States: taken by someone else, expired, offered while offline and seen late.

**B2. Job detail.** The place (address text, landmark, map pin if confirmed, who confirmed it), the parcel, the contact button (calls go through a masked number; never show the recipient's full number), the steps, and the main action for the current step. Distance and directions open the phone's own map app.

**B3. Arrived.** Mark arrival at a place. If the phone's position is far from the place, record it and say so without blocking.

**B4. Route for today.** The suggested order of jobs as a list. The rider can reorder. A list first; a map only as an optional view.

### C. Hand-offs with other parties

**C1. Hand in or collect at a pickup point or hub.** Both phones record the same hand-off. Show: scan each parcel, the count, and the confirmation that both sides agree. When the other phone is offline, the rider's record is saved as **unconfirmed** and the rider stays liable until the other side's record arrives; say this plainly. Or enter the other party's code.

**C2. Rider to rider.** Always needs the receiving rider's code. Scan, code, result.

**C3. Manifest.** A batch of parcels between two places: create by scanning, close with a count, and on receiving, tick each parcel as fine, missing, extra or damaged. A difference in count must be acknowledged before closing.

**C4. Deposit in a locker.** At the locker: choose or scan the parcel, the app shows the deposit code to type on the locker keypad (or the locker scans the phone), the door opens, place the parcel, close the door. The locker, not the phone, records the deposit. States: no compartment of the right size free; door did not open; door left open; parcel does not fit (choose another size or take it away); locker offline (it still accepts the code); locker out of service. After a failed door, say whether the rider still holds the parcel.

**C5. Collect from a locker.** Expired or returning parcels to take out: the list for this locker, the code for each door, confirm each is in hand.

**C6. Return to the seller.** The seller gives the return code; enter it; done. States as for A4.

**C7. Paper fallback.** When the phone is dead or broken, the rider works from a printed manifest. Design the screen where those entries are keyed in later: the per-parcel paper code, the time written on the paper, who is keying. Entries are marked as keyed from paper everywhere they appear.

### D. Problems and proof

**D1. Report damage or a problem with a parcel.** Photo, short reason, at any step. A damaged parcel at collection can be refused before the rider takes it.

**D2. Recipient disputes at the door.** The recipient says it is wrong, empty or damaged after hand-over. What the rider records, and that support takes it from there.

**D3. My record.** Every action this phone recorded, newest first: what, which parcel, when, and its state (waiting to send, sent, confirmed, unconfirmed, refused with reason). This is the rider's proof. Filter to "needs attention".

**D4. A refused record.** What the server refused and why, in plain words (someone else already holds this parcel; this code was already used; this phone's time looks wrong), whether the rider still holds the parcel, and who to call. The reference to quote.

**D5. Sync.** Count waiting, last sync, send now, and what to do when it has not synced for a long time. If the server says this phone's log conflicts with what it holds, the app stops recording and tells the rider to contact support; the log is kept. Draw that stop screen.

**D6. Phone clock wrong.** The phone's time is far from the server's. Say what to fix and that work is still saved.

### E. The rider's own things

**E1. Shift.** Start and end a shift, today's hours. No overlap allowed.

**E2. Vehicle.** For riders using a fleet vehicle: pick the vehicle, odometer at start and end, fuel, a note. Service reminder shown when due.

**E3. Earnings.** Jobs done and what each paid, by day and week, for riders paid per job. An amount still being worked out is shown as pending, not as zero.

**E4. Profile and documents.** Name, photo, vehicle type, who the rider works for, licence and insurance with expiry dates and review status. A lapsed document suspends the rider: say what is blocked and how to fix it.

**E5. Notifications.** List, each linking to the job or parcel.

**E6. Settings and help.** Language (English, Swahili), sound and vibration, app version, call support, sign out. Signing out with records waiting to send is blocked or warned: those records would be at risk. Say the consequence.

## What to hand back

For each screen:

- Frames at 360 with every state above that applies.
- The components used and any token overrides. Say where the field app's sizes differ from the web tokens.
- Any new component with its properties and states, and why an existing one would not do.
- The English copy, with strings marked for Swahili review.
- Questions for the backend: any field or answer the screen needs that this prompt does not give.

Finish with one page showing how the screens connect, and one page showing a full day with no network: collect, hand in, deliver, fail a delivery, then sync, with what each screen shows at each point.
