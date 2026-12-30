# Design prompt: the carrier dispatcher's screens

Paste everything below the line into the design session that holds the canvas. It continues the existing canvas; it does not restart it.

---

Design the complete set of screens a carrier's dispatcher uses in the web portal. Add them to the existing canvas as new pages. Use what the canvas already has: the tokens, the Ant theme, the phone and wide shells, the status tags, and the components `BottomNav`, `RecordCard`, `StatusTag`, `SyncBanner`, `AsOf`, `Reference`, `ConflictField` and `OrgSwitcher`. Do not redraw or restyle any of them. If a screen needs something they cannot do, add a new component and say why.

The canvas already gives the dispatcher this menu: Manifests, Parcels, Riders, and under More: Vehicles, Notifications. This prompt adds Jobs, Problems, Rates and Statements. Show where they go.

## Who the dispatcher is

A person at a courier company, a rider group or a bus company's parcel office. They decide which rider takes which parcel, and they answer the phone when something is late. A small carrier has one dispatcher with a phone at a noisy stage. A larger one has several at laptops, working on the same list at the same time.

They are judged on two things: nothing sits still, and nothing is lost. They need to see at once what has nobody on it, what is late, and what they are being held responsible for.

A dispatcher sees only their own carrier's work: their riders, their vehicles, their prices, and parcels on a stage their carrier carries.

## What makes this surface different

**The dispatcher plans; the scans decide.** A dispatcher can offer or give a job to a rider. Only a recorded hand-off changes who holds the parcel. The screens keep the two apart: "given to Brian" is a plan, "held by Brian since 09:14" is a fact.

**No silent rider change.** When the rider on a job changes, the old rider, the new rider and the record all know: who changed it, when and why. The recipient is told before the new rider arrives. There is no screen where a name quietly becomes another name.

**A rider who holds the parcel cannot be swapped on screen.** The parcel must first be handed to a place or to the new rider, with a scan and a code.

**Other companies stay nameless.** A person from another organisation is shown as organisation and role only, for example "Staff at Mama Njeri Shop".

**System faults never count against a rider.** Every failed attempt says whose fault it was: rider, recipient, seller, platform or location. Only the first is the rider's.

**No money passes through riders.** Pay-on-delivery is shown as "expected", with nothing to collect.

## Rules for every screen

1. Phone first at 360 px, then 1280 px. A table on the wide layout becomes stacked `RecordCard`s on the phone. No sideways scrolling for a main task.
2. One main action per screen. Touch targets at least 44 px, body text at least 16 px.
3. Ant Design 6 components, changed through tokens. List the Ant components each screen uses.
4. English copy, written so Swahili (about 30% longer) still fits. Mark strings that need Swahili review. No meaning carried by colour alone.
5. Money as people say it: KES 1,500. Counts as "3 parcels".
6. Every screen that reads data shows `AsOf`. Riders work offline, so also show "last heard from this rider" wherever a rider's work is shown.
7. Every error shows a `Reference`.
8. An unknown result is its own state, never failed and never done. An unconfirmed hand-off uses the Unknown tag.
9. An action that cannot be undone states its consequence before it runs.
10. Menus are driven by permissions, not role names.
11. Lists are paged and never endless. Two dispatchers work at once: a row that someone else has just changed says so.

## New status tags

The canvas has tags for parcels, payments, pay-on-delivery, locations and custody exceptions. Add these sets in the same style (colour, icon, short word, and Swahili for review):

| Set | States |
|---|---|
| Job | Offered, Accepted, In progress, Done, Nobody took it (`UNFILLED`), Cancelled |
| Stage of the journey (leg) | Planned, Assigned, In progress, Done, Failed, Replaced (`SUPERSEDED`) |
| Manifest | Open, Closed by sender, Receiving, Difference found, Received |
| Rider | Applied, Vetted, Active, Suspended, Left |
| Document | Waiting for review, Accepted, Rejected; and Expired from its date |
| Compliance record | Valid, Expired, Revoked, Pending |
| Rate card | Draft, Published, Retired |
| Statement | Open, Closed |

## States to draw for every screen

Loading, empty, error with reference, no permission, offline, stale (with its time), and, on any screen that edits a record, edited by someone else (keep what the user typed, show the current values, offer reload). Draw each one on the screen itself.

## The screens

Draw group A first. It is what the build wires first.

### A. First to be built: today's work

**A1. Dispatch board.** The dispatcher's home. Columns on the wide layout, a segmented list on the phone: needs a rider, offered, accepted, in progress, done today. Each card: collect, deliver or return; from and to; size; due time; rider; and why it needs attention. On top, four counts that filter the board: nobody took it, late, failed today, hand-offs not confirmed for a long time. Main action: assign the selected jobs. States: a job taken by a rider while the dispatcher was choosing; hundreds of jobs (paged per column, with counts); all done (say so).

**A2. Jobs list.** The same jobs as rows, for searching and for many at once. Search by tracking number, rider or place. Filter by status, kind, area, date and rider. Select several and assign them to one rider.

**A3. Job detail.** The job and its stage: from, to, address with landmark and pin state (confirmed by the recipient, by the seller, or by nobody), size and weight, pay offered, who has it now and since when, and every step so far (offered, accepted, arrived, completed, each with its time). Failed attempts: the reason (not found, not answering, refused, unsafe, closed), calls made, how far from the place, and whose fault. Actions shown only when allowed: assign, change rider, take back from the rider, mark this stage as failed. After "refused", the parcel does not go out again until the recipient agrees: show that it waits for the recipient, not for the dispatcher.

**A4. Assign a rider.** Choose from riders who can take it: active, documents in order, vehicle fits, how many parcels they hold now, area of their last hand-off, last heard from. A rider who cannot be chosen is shown greyed with the reason (suspended, licence expired, not heard from). For a carrier's riders paid per job, show the pay before sending the offer; the rider accepts or declines. Main action: offer to [name]. States: declined (with the reason if given), no answer in time (offer the next rider or go back to "needs a rider"), nobody took it, taken by another dispatcher's choice, rider became suspended meanwhile.

**A5. Change the rider.** Opened from A3. Two cases, clearly different:

1. **The rider does not hold the parcel yet.** Choose the new rider and a reason. Before it runs, say what happens: "Brian will be told he no longer has this job. Peter will get it. Your name, the time and the reason are kept. The recipient is told the rider has changed."
2. **The rider holds the parcel.** The change is blocked. Offer what works: ask Brian to hand it to Peter (code needed), or to a hub or point nearby. The rider stays responsible until that hand-off is recorded. If the rider cannot be reached, go to D1.

Then show the history of riders on this job: who, from when to when, changed by whom, why. States: the rider picked it up while this was open (case 1 becomes case 2); the rider's phone is offline and does not know yet (say so; if they collect it anyway, it will show here as a problem).

**A6. Parcel, as the carrier sees it.** From the Parcels list. Tracking number, status, size, contents, the stages with ours marked, who holds it now, the chain of hand-offs with place, time and proof. The recipient's name and address are shown only for a stage we carry; the full phone number never (calls go through a masked number). Not shown: the seller's prices, the collection code, other carriers' names of people. Pay-on-delivery: expected or not, nothing more.

### B. Manifests

**B1. Manifests list.** Leaving, arriving and past. Number, from, to, count, status, age. Those with a difference first. Filter by place, date and status.

**B2. Make a manifest.** Choose from and to, add parcels by scanning, by typing or by picking from the list of parcels waiting there. Close with a count typed by hand. After closing it cannot be changed: say so. States: a parcel already on another open manifest; a parcel we do not hold; the typed count differs; empty manifest.

**B3. Manifest detail and differences.** Each line: fine, missing, extra or damaged. A difference must be resolved or passed to a case before the manifest can be finished. For each such line: who sent it, who received it, last scan, what to do. States: receiving has started but stopped; keyed in from paper (marked on the line, with the time on the paper); all fine.

**B4. Print.** The manifest on paper, with the code per parcel used when phones fail. Black and white, A4. Recipient phone numbers are never on it.

**B5. In and out by day.** For each hub or desk of the carrier: received, sent on, still there, and how long. A row that does not add up opens the parcels behind it. State: a place whose device has not synced (the numbers are not complete; say since when).

### C. Riders and vehicles

**C1. Riders.** Name, status, vehicle, parcels held now, jobs today, documents (in order, expiring within 30 days, lapsed), last heard from. Filter by each. Main action: add a rider.

**C2. Rider detail.** Profile (name, photo, phone, vehicle kind, how they work for us, start date), documents, parcels they hold now, jobs, and their numbers: done, failed by cause, first-attempt success. Faults of the platform, a place, a seller or a recipient are listed apart and do not count. Actions: suspend, make active again, mark as left. Suspending says what it blocks and what happens to the parcels they hold: "Peter holds 4 parcels. He stays responsible for them until each is handed over." No salary anywhere.

**C3. Add a rider.** Name, phone, vehicle kind, how they work for us, photo, documents. Then waiting for vetting. States: the phone number already belongs to a person here; the rider works for another carrier too; documents missing; not yet allowed to take jobs, with what is left to do.

**C4. Rider documents.** Each document and record: kind (licence, insurance, rider registration), number, valid from and to, file, review status. Upload a new one before the old one runs out. States: rejected with the reason; expires in 14 days; expired and the rider was suspended by the system today; new document waiting for review while the old one is still valid.

**C5. Vehicles.** Registration number, make and model, kind of fuel, who has it now, last service, next service due. Add and edit. Service due soon, overdue. A vehicle in use cannot be given to a second rider at the same time. States: registration or chassis number already used; edited by someone else; out of use.

**C6. Vehicle use.** For one vehicle or one rider: each period with rider, start and end, odometer at start and end, distance, fuel, note. Average use over time. Flag readings that make no sense (end lower than start, impossible distance) and let the dispatcher add a correction note. States: still out; never ended (ask the rider); overlapping entry refused, with who has it.

### D. Problems

**D1. Problems.** Everything on this carrier's parcels that needs a person, oldest first, in plain groups:

- **Hand-off not confirmed:** our rider says it was given, the other side has not said so. Our rider is still responsible. After 24 hours it goes to support by itself.
- **Records that disagree:** a custody exception that support is checking.
- **Manifest differences.**
- **Not delivered:** by reason, and what the parcel waits for (a new job, the recipient's answer, a return).
- **Rider not heard from** while holding parcels.
- **Damaged, wrong or empty** reports on parcels we carried.

Each row: parcel, what, since when, who holds it, what we can do.

**D2. Problem detail.** For a custody exception: what each side recorded, side by side, with place, time, device kind and proof; what it means in one sentence; status (Open, Being checked, Passed up, Resolved). The carrier cannot decide it, because it is a party to it. They can add what they know: a note, a photo, "our rider confirms". When resolved: the decision, the reason and who holds the parcel. Nothing old is erased; the correction is shown as a new line.

**D3. Cases about our parcels.** Reference, parcel, kind, status, what is asked of us. Answer with a note or file. States: waiting for us, with since when; answered; closed with the outcome.

### E. Prices and money

**E1. Rate cards.** The carrier's published prices. List with name, status, valid from and to. One is in force now: mark it. Main action: new rate card, or copy one.

**E2. Edit a rate card.** Rows: stage (collect, between towns, to the door, return), service (same day, next day, standard), from zone, to zone, weight from and to, price. As a table on the wide layout and as grouped cards on the phone. Check before publishing: gaps between weights, two rows for the same case, a zone with no price. Try it: enter a parcel, see the price and the row it came from.

**E3. Publish or retire.** Choose the date it starts. State what happens: "New bookings from 1 February use these prices. Parcels already booked keep their price." A published card is not edited; copy it and publish the new one. States: another card is already planned for that date; retiring the only card means nobody can book with this carrier; edited by someone else before publishing.

**E4. Statements.** One per period: stages carried, by kind and rate, total owed to the carrier, and corrections. Open one to see every parcel behind the total. Download. States: period still open (amounts may change); closed; a line the carrier disagrees with (report it, with a reference); no permission. Say plainly that payment happens outside this portal.

### F. The carrier itself

**F1. Our company.** Legal details, contacts, status (Pending, Active, Suspended, Closed) and what each means for work. The compliance records: courier licence, data protection registration, insurance, each with its dates. A lapse suspends the carrier: say what stops (new jobs) and what continues (parcels already with us must be handed on). One switch: accept jobs from the platform, on or off, with what each means. Edited-by-someone-else state.

**F2. Book for a walk-in.** For a carrier that takes parcels at its own desk from people with no account. The seller's booking form (seller prompt, A4) with a sender's name and phone, and our own prices. Offline: a draft only; it is not a booking until sent.

**F3. Notifications.** A list, each linking to the job, parcel, rider or problem. Which ones also come by SMS or email.

**F4. My account.** As in the seller prompt, E4.

## What to hand back

For each screen:

- Frames at 360 and 1280 with every state above that applies.
- The Ant components used and any token overrides.
- Any new component with its properties and states, and why an existing one would not do.
- The English copy, with strings marked for Swahili review.
- Questions for the backend: any field or answer the screen needs that this prompt does not give.

Finish with one page that shows how the screens connect, and one page that follows a single parcel through a rider change: before collection, and again after the first rider already holds it.

## Assumptions to confirm

These are not settled by the domain documents. Each is drawn as written until the owner says otherwise.

1. **One role does everything.** The model has `carrier_dispatcher` and no carrier administrator. Prices, statements, suspending riders and company details may need a second role. This prompt relies on permissions to hide them.
2. **Who vets a carrier's riders.** The carrier adds the rider and uploads documents; the platform's staff review the documents and the system suspends on a lapse. Whether the carrier or the platform moves a rider from Applied to Active is not said.
3. **The recipient is told when the rider changes.** The record of who changed it is required. Telling the recipient, and whether their code changes, is added here.
4. **A dispatcher cannot take a job back from a rider who holds the parcel** without a hand-off. The job table allows a release "if handed to a location or another rider"; this prompt draws exactly that and nothing looser.
5. **What the carrier may see of a custody exception.** Only support resolves it. That the carrier may see both records and add a note is added here.
6. **The recipient's name and address** are shown to a carrier only for a stage it carries.
7. **How the carrier chooses offer or direct assignment.** Employed riders of the platform are assigned directly within a shift. Whether a carrier's own riders can be assigned without accepting is not said; an offer is drawn.
8. **Late** needs a due time per stage, which the model does not hold. It is drawn as the service's promise (same day, next day, standard).
9. **Vehicle status and next service date** have no defined values. In use, available, in service and out of use are drawn; the next date comes from the last service plus a setting.
10. **Retiring or replacing a rate card.** Draft, published and retired exist. That a published card is never edited is added here.
11. **Disagreeing with a statement** opens a case of kind "payment question".
12. **Zones** are named in rate cards but not defined anywhere. The dispatcher picks from a list we keep.
13. **Expiry warnings** at 30 and 14 days are placeholders for a setting.
