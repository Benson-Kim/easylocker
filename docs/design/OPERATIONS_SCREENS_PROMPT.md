# Design prompt: the platform staff's screens

Paste everything below the line into the design session that holds the canvas. It continues the existing canvas; it does not restart it.

---

Design the complete set of screens our own staff use in the web portal. Add them to the existing canvas as new pages. Use what the canvas already has: the tokens, the Ant theme, the phone and wide shells, the status tags, and the components `BottomNav`, `RecordCard`, `StatusTag`, `SyncBanner`, `AsOf`, `Reference`, `ConflictField` and `OrgSwitcher`. Do not redraw or restyle any of them. If a screen needs something they cannot do, add a new component and say why.

## Who the staff are

Five roles. One person may hold several; the menu is then all of them together.

| Role | Their day | Menu already on the canvas |
|---|---|---|
| **Operations** | Keep places, parcels and partners working. Decide about held goods and releases without a code | Problems, Parcels, Places; under More: Dashboard, Manifests, Notifications |
| **Support** | Answer the phone. Find out what really happened to one parcel and put it right | Cases, Parcels, Claims; under More: Notifications |
| **Finance** | Settle payments nobody is sure about, refunds, statements, invoices | Payments, Refunds, Invoices; under More: Statements, Claims, Contracts and rates, Notifications |
| **Maintenance** | Fix lockers, doors and devices | None yet: propose Tickets, Lockers, Devices; under More: Releases, Notifications |
| **System administrator** | People, access, rules, records | Users, Compliance, Audit log; under More: Settings, Notifications |

They work mostly at a laptop, often with a caller waiting. Maintenance staff stand in front of a locker with a phone. Operations are woken at night and open the portal on a phone. So: design the wide layout for speed and the phone layout for doing one thing well.

## What makes this surface different

**History is never edited.** Staff do not change what happened. They add a new record that says what is true, with a reason and their name. The old record stays visible. No screen has "edit event" or "delete event".

**Evidence, not opinion.** Every decision screen shows what each device recorded, when, and how strong it is: a code checked, a door that opened, a photo, a time written on paper. Position and photos support; they never decide alone.

**Some decisions need two people.** The person who asks can never approve. A second approver sees the same evidence and the first person's reason, and gives their own answer.

**A decision-maker must not be a party.** Someone involved in a record cannot decide about it. Say why the button is off.

**There is no shortcut for the dangerous things.** No "mark as delivered", no "mark as paid", no "open all doors", no "close all gaps". Do not design them, not even for administrators.

**Codes are never shown.** The screens show that a code was made, sent, used, refused or locked, never the digits. The one exception is B4, for one caller, and it is recorded.

**Unknown is a queue with an owner.** Every payment, door or hand-off with no answer has someone responsible and a time by which it must be settled.

## Rules for every screen

1. Design at 1280 px and 360 px. Tables become stacked `RecordCard`s on the phone. No sideways scrolling for a main task.
2. One main action per screen. Touch targets at least 44 px, body text at least 16 px. Dense tables may use smaller rows on the wide layout only.
3. Ant Design 6 components, changed through tokens. List the Ant components each screen uses.
4. English copy, written so Swahili (about 30% longer) still fits. Mark strings that need Swahili review. No meaning by colour alone.
5. Every list is paged, sorted by what is most urgent, and can be filtered. The filter is kept in the address, so a colleague can open the same list.
6. Every screen that reads data shows `AsOf`. Every device also shows when it was last heard from, because its records may still be on it.
7. Every error shows a `Reference`. Staff can search by a reference a customer reads out.
8. Unknown is its own state, never failed and never done.
9. An action that cannot be undone, or that reaches outside (sends an SMS, moves money, opens a door), says so before it runs.
10. Every decision asks for a reason. Offer the closed list first, then a note. Warn that a note must not hold codes or ID numbers.
11. Personal data is masked by default: phone numbers show only what the task needs, tax numbers show the last characters. Showing more is one tap and is recorded.
12. Menus are driven by permissions, not role names. A refused page names the role that can give access, never a person.

## New status tags

The canvas has tags for parcels, payments, pay-on-delivery, locations and custody exceptions (add "Passed up" for `ESCALATED`). Add these sets in the same style (colour, icon, short word, and Swahili for review):

| Set | States |
|---|---|
| Case | Open, In progress, Waiting on customer, Resolved, Closed |
| Claim | Submitted, Under review, Approved, Rejected, Paid |
| Device record | Received, Applied, Duplicate, Waiting for an earlier one (`PENDING`), Conflict, Set aside (`QUARANTINED`), Resolved |
| Device | Registered, Active, Suspended, Revoked |
| Door (compartment) | In service, Out of service, Door fault |
| Door order (unlock command) | Requested, Sent, Received by the locker, Door opened, Door closed, Failed, Checking the door (`OUTCOME_UNKNOWN`), Timed out |
| Code (access grant) | Made, Sent to device, Ready on device (`ARMED`), Used, Replaced or stopped (`REVOKED`), Run out, Locked |
| Message | Queued, Sent, Delivered, Failed, No report yet (`UNCONFIRMED`) |
| Organisation | Pending, Active, Suspended, Closed |
| Contract | Draft, Waiting for signature, Active, Ending, Ended, Void |
| Invoice | Draft, Issued, Paid, Overdue, Void |
| Compliance record | Valid, Expired, Revoked, Pending |

Leg, job, manifest, rider, document, rate card and statement tags are in the carrier prompt. Use those.

## States to draw for every screen

Loading, empty, error with reference, no permission, offline (reading only: no decision can be sent offline), stale (with its time), and, on any screen that edits a record, edited by someone else (keep what the user typed, show the current values, offer reload). Draw each on the screen itself. On every decision screen also draw: **someone else decided this while you were reading**.

## The screens

Draw group A first. It is what the build wires first.

### A. First to be built: one parcel, and records that disagree (operations and support)

**A1. Find anything.** One search box on every page: tracking number, case number, error reference, phone number, place, device. A phone number search shows how many parcels match and asks for a reason before listing them. States: nothing found; many found; the number is mistyped (its check digit is wrong).

**A2. Parcel, the whole story.** The most used screen for operations and support. Header: tracking number, status, who holds it now and since when, last day to collect, as-of. Then one timeline with everything in order, each kind with its own icon and a filter: hand-offs, codes (made, sent, used, refused, locked; never the digits), doors, messages with delivery reports, payments, pay-on-delivery, cases, decisions. Each hand-off shows from, to, place, time, proof, distance from the place, and marks: unconfirmed, from paper (with the time on the paper), known risk (a stopped code still worked on a phone with no network), clock looked wrong, after a gap. Records not applied are shown in place, clearly apart from what counts. Beside it: recipient, seller, stages of the journey, price, pay-on-delivery. Actions, only those allowed now: open a case, assisted action (B5), plan a return, start a claim (B7).

**A3. Custody exceptions.** The Problems list. One row per exception: what disagrees, parcel, places, age, status, owner. Groups, in plain words:

| Kind | In plain words |
|---|---|
| `NOT_HOLDER` | Someone handed over a parcel that our record says they did not hold |
| `GRANT_REUSED` | One code was used twice |
| `BAD_GRANT` | The code was not valid for this parcel or this time |
| `REVOKED_DEVICE` | Record from a phone reported lost |
| `WRONG_DEVICE` | This device may not record this kind of hand-off |
| `AFTER_TERMINAL` | Record for a parcel already finished |
| `WRONG_STATE` | Hand-off of a disputed or unpaid parcel |
| `BAD_TIME` | The device's clock was ahead |
| `DEVICE_NOT_ACTIVE` | The device was suspended or not yet active |
| Set aside (`QUARANTINED`) | The record is damaged or its signature is wrong |
| Unconfirmed too long | One side said it, the other side never did (after 24 hours) |
| Contents unknown (`CONTENTS_UNKNOWN`) | The locker cannot say whether the parcel is inside |

Main action: take the oldest. States: taken by someone else; passed up to a senior; you are a party to this one.

**A4. Exception workspace.** One exception. Left to right on the wide layout, top to bottom on the phone:

1. **The question** in one sentence: "Shop X and shop Y both say they received this parcel. Who has it?"
2. **What each side recorded**, side by side: device, person's role and place, time on the device, time we received it, code or not, photo, distance, marks.
3. **The chain so far**, with the last hand-off that counts, and where the disputed ones would fit.
4. **Who to ask**, with call buttons, and notes from the calls.
5. **Decide** (A5).

Actions: take it, add a note or photo, ask the other party, pass it up, decide. The parcel stays with its last known holder until decided: say so at the top.

**A5. Decide who is right.** Choose one of the outcomes this kind allows: accept this record, with a reason; do not accept it, with a reason; choose the true chain from the records; correct the time from the evidence. Then the consequence in full: "The parcel will be held by Shop Y from 14:10. Shop X is no longer responsible. Both records stay. The seller is not told automatically." Offer to open a case or a claim for the losing side. Main action: write the correction. Result: the new entry on the timeline with your name. States: blocked until the payment or dispute is settled first; someone decided already; a newer record arrived while you were reading (reload, keep the note).

**A6. Missing numbers from a device.** Every device numbers its records with no gaps. When some are missing, the ones behind them wait. Show the device, the place or rider, the missing numbers (for example 212 to 214), since when, how many records wait behind them and which parcels are affected. First actions: ask the person to open the app with a network; call them. Last resort: **close the gap**. Before it runs: "Records 212 to 214 will be treated as lost. The 9 records behind them will be judged now. If the missing ones arrive later they are kept and sent for review. This cannot be undone." Needs a reason. The decision is recorded with the device, the numbers, the reason and your name. We never close a gap by ourselves. States: the missing records arrived while you were reading (nothing to do); closed, with what happened to the 9; a late record arrived after closing (review it in A4).

**A7. A record we could not read.** For a record set aside. What is wrong in plain words (damaged, signature does not match, does not follow the one before, same number as a different record). What the device is and whether it has been flagged. The raw content, folded away, with no code in it. Actions: resolve with a correction (A5), suspend the device (F4), ask for help from maintenance. Say what a wrong signature may mean: a fault, a copied phone, or tampering.

### B. Support

**B1. Cases.** Mine, nobody's, all. Reference, kind (not received, wrong or empty, damaged, cannot collect, payment question, custody exception, other), parcel, status, owner, age, who is waiting for whom. Main action: open a case. Sort: longest waiting first.

**B2. Case.** Header: reference in large type to read to the caller, kind, status, owner. The entries in order: notes, calls, assisted actions, status changes. Beside it the parcel's story (A2) folded in, so nobody has to switch. Actions: add a note, record a call, assisted action (B5), ask the customer, start a claim, resolve with an outcome, close. States: waiting on the customer, with since when; two cases about the same parcel; resolved but opened again by a new message.

**B3. Open a case on a call.** One short screen: find the parcel, choose the kind, one sentence. The reference appears at once, before anything else is filled in, so the caller has it. It is sent by SMS.

**B4. Who is calling.** Before any assisted action. The questions to ask, chosen by the system, with what counts as right; the answers are never shown before the caller speaks. Result: enough, or not enough. If not: what can still be done (take a report, say nothing about the parcel). After enough: "Read the code to the caller" is possible once, for this caller. It is shown for a short time and recorded with your name. State: too many failed checks on this parcel today.

**B5. Do it for the caller.** Every step a recipient can do, done by support, each with a reason and a full record. One screen per action or one pattern with these forms:

- Send the code again, or make a new one (the old one stops, but may still work for a while on a device with no network: say so).
- Correct the recipient's phone number: only before the last stage starts. The new number is confirmed by a message to it.
- Send it to another place, with the recipient's consent recorded. Only while on its way.
- Try the door again after a refusal, with the consent recorded.
- Give more time, if the place has space and the limit allows.
- Name someone to collect.
- Refuse before it leaves.

Each states what will be sent and to whom, and what changes. States: not possible now, and why; the parcel moved on while you were talking.

**B6. Settle a dispute.** For a parcel held after "wrong, empty or damaged". The report, the photos at each stage, the weight or occupancy where a locker can tell, the door events, where the parcel is kept as evidence. Attach the case first if there is none. Outcomes: continue (back to waiting for the recipient, or on its way), or return to the seller. The days it waited in dispute are given back. It can never be settled as "delivered": say why. A door that opened proves nothing about what was inside.

**B7. Start a claim.** For a lost or damaged parcel, from a case. Kind, amount asked, declared value, the most we can pay under the price list, evidence. Shows who must approve and whether two approvers are needed. The person who starts it cannot approve it. Then follow it: status, what is missing.

### C. Operations: releases, held goods and overview

**C1. Dashboard.** What needs a person now, then how we are doing. Now: exceptions, gaps, payments with no answer, places offline or in fault, parcels with nobody moving them, records past the paper limit. Each opens its list. Then the promises we measure: valid codes that worked first time, codes that arrived within 2 minutes, records on the server within 15 minutes of a device reconnecting, payments settled within 5 minutes, unknowns settled within 24 hours. Each with its target, the figure now, and how much room is left. Plain numbers first, small charts second. States: a figure we cannot compute (say why, never show 0).

**C2. Release without a code.** For the rare case where a code cannot be checked and the person's identity has been confirmed. Fields: the parcel, the place or the one door, who will receive it, how they were identified, the reason, how long the permission lasts. Shows whether a second approver is needed. Main action: ask for approval. One door at a time; there is no way to choose more. States: a payment is still due (cannot release); parcel disputed; asked and waiting; approved until 14:30; used; time ran out unused; refused.

**C3. Approve a request.** What a second approver sees: who asks, what, why, the parcel's story, and what will happen. Two equal buttons: approve, refuse, both with a reason. Used for releases (C2), taking goods into our care (C5), disposal (C6) and claims (E5). States: you asked for this yourself (cannot approve); time ran out; the facts changed since it was asked (show what); already answered by someone else.

**C4. Releases report.** One per day: every release without a code and every door opened by staff, with who asked, who approved, reason, place, result. A row with a problem is marked: no approver, never used, door opened but no parcel record. Export.

**C5. Take goods into our care.** For a parcel whose return failed or whose seller cannot be reached. Reason, where it will be kept, two approvers. It is recorded by the device at a hub. Then the list of goods we hold: since when, why, where, how long they must be kept. Actions: give back to the seller (plan a return), dispose (C6).

**C6. Dispose.** Only when the storage time for the country has passed, the country's rule is set, and a second person approves. In Kenya the rule is not set: draw that state first, "Disposal is not possible in Kenya until the legal rule is recorded", with who can record it. Otherwise: what, why, how, and "This ends the parcel. It cannot be undone."

**C7. Manifests.** As the carrier prompt's B1 and B3, for all carriers and places, to look up and to chase differences. Filter by carrier. Operations do not make manifests here.

**C8. Our own riders and shifts.** Riders we employ or sign as freelance use the carrier prompt's C1 to C6. Add: shifts by day and week, no overlap; deliveries per rider. A band across the top while our courier licence is not valid: "Our own riders cannot be given parcels." No pay and no salary anywhere.

### D. Places and lockers (operations, maintenance)

**D1. Places.** Pickup points, desks, hubs and lockers. Name, code, kind, area, host, status, how full, last heard from. Filter by each. A list first; the map is an optional view. Main action: add a place.

**D2. Place.** Status, what it means now (takes parcels, hands over, days paused), hours and special days, what it can do (take payment at the counter, check IDs, print, let people open before paying), biggest parcel, agreed limits and commission, contract, documents, devices paired to it, parcels here now, history. Actions by status: activate (D3), drain (D4), report a fault, clear a fault (needs the ticket closed).

**D3. Add and activate a place.** Kind, host, name, address, landmark, pin, time zone, hours, limits, what it can do. It starts as Planned. Then a checklist that must be complete before "Activate" works: active contract; documents valid; for a locker, its controller active. Each missing item says what to do and links there. State: a document runs out within 30 days (may activate, with a warning).

**D4. Close a place down.** "No new parcels from now. 14 parcels are here. Each can still be collected or returned. The place closes by itself when the last one leaves." Reserved places: 3 parcels are on their way; their recipients will be asked for another place. Then the progress: how many are left and why each is still there. It can never be closed with parcels inside.

**D5. Locker health.** One locker: online or not and since when, mains or battery and how much, both SIM lines, version, records waiting, last alarm (opened by force, opened without an order), wrong-code lockouts. What it can sense: door, contents, camera. Which ways of paying it accepts. A history of when it was off. Main action: open a ticket. Offline is not a fault: people can still collect. Say so.

**D6. Door map.** The locker's doors drawn as they stand in the cabinet, each with number, size (S, M, L), and two separate facts that must not be mixed: **the door** (in service, out of service, door fault) and **what is in it** (free, reserved, holding a parcel, kept as evidence). Also: low door, open now, open too long, contents not known. On the phone: a list by number, with the same facts. Tap a door: the parcel's tracking number, since when, last day, last opening. Actions for one door: take out of service (says what happens to a reservation in it), put back in service, open for service (F6). A door kept as evidence cannot be opened without a case. There is no way to select several doors.

**D7. Open one door.** Shown after any order to open a door from here. The order's progress: requested, sent, received by the locker, door opened, door closed; or failed: the lock did not move; or **checking the door**: no answer yet, we are asking the locker, do not send another order. A second order for the same door is refused until the first is settled. State: the limit of orders for this locker was reached (this also raises an alarm).

### E. Finance

**E1. Payments.** Every fee in and refund out. Amount, what for (delivery fee, extra storage, top-up, plan, site rent, penalty), way of paying, status, our reference, the provider's receipt, age. Filters by each. First tab: needs a person. Never design a way to mark a payment paid.

**E2. Payment detail.** Asked for, reported by the provider, confirmed by the provider: three amounts in a row, so a difference is seen at once. Then every step: prompt sent, provider's message, each time we asked and the answer, settled. Status Unknown: since when, the next time we ask, and the deadline. Actions when allowed: ask the provider again; refund (E4). State: we have asked as often as allowed for now (when we may ask again).

**E3. Finance case.** A payment that needs a decision. The reason, in plain words:

| Reason | Meaning | What can be done |
|---|---|---|
| Not settled in time (`unresolved`) | The provider still gives no answer | Ask again, contact the provider, keep waiting |
| Amount not confirmed (`amount_not_confirmed`) | What arrived does not match what we asked for | Ask again; send the money back |
| Paid after closing (`paid_after_closing`) | We had closed it, then the money came | Accept it, or send it back |
| Paid twice (`paid_twice`) | Two payments for one thing | Refund the later one |
| Receipts disagree (`receipt_conflict`) | Two receipts for one payment | Check with the provider |
| Refunded too much (`over_refunded`) | More went back than came in | Record, and follow up |

For crypto add: too little, too much, too late, wrong network. "Accept" is possible only when the provider has confirmed the right amount; otherwise the button is off and says why. Show what it does for the parcel: "The fee is settled. The parcel can be released once."

**E4. Refunds.** The list, and the form: from a paid payment only, up to what is left, full or part, reason. "KES 250 goes back by M-Pesa to the number that paid." A refund is a payment too: it can be waiting, paid, failed or unknown, and is never sent twice. States: no receipt (cannot refund yet); more than what is left; another refund is being sent.

**E5. Claims to decide.** The case, the evidence, the declared value, the most we can pay, amount asked. Approve an amount or reject, with a reason. Above the limit two people approve, neither being the one who started it: show who has and who has not. "Approving marks the parcel as Lost (or Damaged). This ends the parcel." Then paid or not yet paid.

**E6. Statements.** Per organisation and period: sellers (parcels, fees, refunds, pay-on-delivery expected against confirmed, with shortfalls marked), carriers and places (what they are owed). Open or closed. Download. A period is made once; making it again changes nothing. Pay-on-delivery is shown for information, clearly apart from our money.

**E7. Invoices.** For plans and site agreements. Draft, issued, paid, overdue, void. Lines, due date, penalty with how it was worked out. Issue and void state their consequence.

**E8. Contracts and rates.** Contracts by kind (site purchase, site lease, point hosting, carrier service, seller plan, rider employment): details, signed file, status, places linked. Ending one is not possible while its places still hold parcels: show which, and offer to schedule it. Rates: every published rate card, read only, and our own markup as a rate card we edit (carrier prompt, E1 to E3).

### F. Maintenance and devices

**F1. Tickets.** Place, door, device or vehicle; what is wrong; opened by the system or a person; who has it; age. The system opens one for: door fault, no contact, low battery, records waiting too long, many wrong codes. On the phone: near me first. Main action: take it.

**F2. Ticket.** What happened, since when, what the system already did (door taken out of service, reservations moved), parcels affected, notes and photos, related tickets. Actions: take, add a note, open for service (F6), close with what was done. Closing the ticket is what allows the fault to be cleared. State: closed, but the fault came back.

**F3. Devices.** Phones, desk devices, locker controllers and our own operations devices. Kind, who or where, status, version, release ring, last heard from, battery, records waiting, clock problems. Filters for: silent too long, old version, flagged.

**F4. Device.** All of the above, plus its recent records and any gap (A6). Pair a new device: a one-time code to type on it. Actions: suspend (records it sends will wait for a person), make active again, revoke. **Revoke** is for a lost or stolen phone and cannot be undone: "Records after number 210 will not count until a person checks each one. Codes on this phone stop working when their time runs out." Show how many codes are on it and which parcels its holder has. State: the lost phone sent records afterwards: list them for review (A4).

**F5. Releases by ring.** Each ring: how many devices, target version, how many have it, how many work well, problems since the update. Move the next ring to a version. **Stop** is the largest button on the page: "Devices that have not updated stay on their version. Devices that have updated keep working." States: stopped, by whom and why; a ring half done; devices too old to update; one device held on its version.

**F6. Open for service.** A technician's own code or order for one door, tied to a ticket, for a limited time. Shows whether a parcel is inside: if so, a second person must approve. When the locker cannot reach us, two people use the service way at the locker; afterwards their entries are matched here: matched, or not explained.

### G. Organisations, people and rules (system administrator, operations)

**G1. Organisations.** Sellers, carriers, place hosts, site hosts. Name, code, kind, status, level of checking, documents. Filter. Open one: details (tax number masked), people, contracts, documents, limits, history. Actions: suspend, make active again, close, each saying what stops and what continues.

**G2. Review a seller's registration.** The queue, oldest first, then one seller: what they typed beside the document they sent. For each document: accept, or reject with a reason the seller will read. Then the decision: raise their limits, ask for more, or suspend. A new seller can already ship a little after confirming their phone; the review raises the limits. Say what the limits are before and after. States: tax number already used by another seller of that kind (the seller is given a neutral message; staff see more here); document cannot be opened; document still being checked for safety; someone else is reviewing.

**G3. Compliance.** Every licence, registration, site permit, type approval and insurance, for organisations, places, devices and riders. Subject, kind, number, valid until, status. Tabs: lapsed, within 30 days, waiting for review, all. Our own courier licence is always at the top. Main action: add a record.

**G4. Compliance record.** Kind, number, from, to, file, history. Renew by adding the new one beside the old. A lapse suspends the subject by itself: show what is blocked today (no new parcels here; this carrier gets no jobs) and what becomes possible when a new record is accepted. State: revoked by the authority before its date.

**G5. Users.** Name, phone or email, organisations and roles, status (active, locked until, disabled), last sign-in. Invite, disable, unlock. State: the last system administrator cannot be removed or disabled: say so on the button.

**G6. User and roles.** Roles per organisation; what each role can do, in plain words. Changing a role signs the person out everywhere: say so. Signed-in devices, sign out of one or all. A person cannot give themselves a role.

**G7. Settings.** Grouped in plain words: time to collect, codes, offline limits, payments, approvals, messages, storage. Each: what it does, the value now, where it applies (everywhere, one kind of place, one organisation), since when. Search. Only known settings appear.

**G8. Change a setting.** The new value, where it applies, the date it starts, the reason. Shows the old value, the allowed range, and what it touches: "This changes the last day to collect for parcels that arrive after 1 February. Parcels already waiting keep theirs." History below: each value, from when, who. Going back is a new change with the old value. States: out of range; a later change is already planned; edited by someone else.

**G9. Audit log.** Who did what to what, when, from which organisation, with the request's reference. Filters: person, action, subject, organisation, time. Open one: what the record looked like after it. Read only. Two more tabs: door and code history (by place, door, parcel, person or device), and hand-offs. Export needs its own permission and is itself recorded; it is made in the background and the link stops working after a while.

**G10. Connections.** Each outside service (M-Pesa, Airtel Money, bank and PesaLink, crypto provider, both SMS providers, USSD, calls, file storage, maps): working or not, last success, last error, test. Never shows a key. States: one SMS provider is down and the other carries everything; test running; test failed with a reference.

**G11. Personal data requests.** A person asks what we hold, or to be forgotten. Find by phone, confirm who they are, prepare the file or remove the person. "Names and numbers are removed. The hand-off records stay, without the person." Cannot be undone. State: a parcel is still on its way (wait until it is finished).

**G12. Notifications and my account.** Notifications: a list, each linking to its record; which ones also come by SMS or email; operations alerts that cannot be turned off. Account: as in the seller prompt, E4.

## What to hand back

For each screen:

- Frames at 1280 and 360 with every state above that applies.
- The Ant components used and any token overrides.
- Any new component with its properties and states, and why an existing one would not do. We expect at least: the parcel timeline, two records side by side, the door map and the approval panel.
- The English copy, with strings marked for Swahili review.
- Questions for the backend: any field or answer the screen needs that this prompt does not give.

Finish with three pages: the menu per role on phone and laptop, how the screens connect, and one worked example from start to end: two shops claim one parcel, support decides, a claim is opened, two people approve it.

## Assumptions to confirm

These are not settled by the domain documents. Each is drawn as written until the owner says otherwise.

1. **Paying a claim.** A claim ends as Paid, but no kind of payment exists for compensation: only refunds go out, and never more than the fee that was paid. This prompt shows "paid" as a record of a payment made elsewhere. How is a claim really paid?
2. **Who approves what.** The documents ask for a second approver on releases, claims, taking goods into our care and disposal, but not which role. Drawn: operations for releases, goods and disposal; finance with operations for claims. The amounts above which two are needed are settings with no value yet. Refunds have no second approver.
3. **Who may resolve custody exceptions.** The state table says a support user with the permission. The canvas gives Problems to operations. Both are drawn; the permission decides. "Passed up" goes to operations.
4. **A disputed parcel cannot be taken into our care.** The custody rule says from any holder; the state table says only from Expired or Returning. The state table is followed. This was already waiting for the owner.
5. **Reading a code to a caller.** One document says support can, after identity questions; another says the case never shows codes. Drawn as one recorded exception (B4). The questions themselves are not defined.
6. **More kinds of exception than the data model lists.** The model lacks wrong state, bad time, device not active, unconfirmed too long and contents unknown, which the custody rule produces.
7. **Reviewing sellers.** The documents make a seller active on phone confirmation with low limits. The seller prompt draws "waiting for review" first. This prompt follows the documents: the review raises limits. Which role reviews is open; operations is drawn.
8. **Maintenance menu and ticket states.** Neither is defined. Drawn: open, taken, closed.
9. **Closing a gap** is given to support by the custody rule. It needs a reason but only one person.
10. **Correcting a time** as an outcome of `BAD_TIME`: the resolver enters the time they believe is true, and it is shown as stated, not measured.
11. **Settings groups and names.** Only a few settings have names in the documents. The plain groups are ours.
12. **Phone number search needs a reason.** Added here to protect recipients.
13. **Both SIM lines and alarms on the locker health page.** The hardware is not chosen; only battery, mains and the sensing abilities are in the model.
14. **Crypto finance reasons** (too little, too much, too late, wrong network) come from the payment decision, but are not yet in the list of reasons the payment code uses.
