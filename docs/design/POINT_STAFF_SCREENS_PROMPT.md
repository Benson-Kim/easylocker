# Design prompt: the point staff's screens

Paste everything below the line into the design session that holds the canvas. It continues the existing canvas; it does not restart it.

---

Design the complete set of screens used by staff at a pickup point, a desk or a hub. They use the field app, the same app as the rider, with a different menu. Add the screens to the existing canvas as new pages. Use what the canvas already has: the tokens, the phone shell and its states, the status tags, and the components `BottomNav`, `RecordCard`, `StatusTag`, `SyncBanner`, `AsOf`, `Reference` and `ConflictField`. Reuse the rider screens where this prompt says so. Do not redraw or restyle any of them. If a screen needs something they cannot do, add a new component and say why.

## Who the staff are

- **Pickup point:** a shopkeeper or shop assistant. Parcels are a side job between customers. They earn a commission per parcel and have little room to store them. One cheap Android phone, often shared by whoever is on duty.
- **Desk:** a counter of a carrier or bus company. Many parcels at once, handed over by manifest, with a queue waiting.
- **Hub:** a place where parcels are sorted between two stages of the journey. Mostly whole batches, rarely a recipient.

All of them face the customer. When a code fails or a parcel is missing, the person at the counter is angry at them, not at us. The app must give them the next step and words to say.

The menu follows permissions. A hub that never meets recipients does not see hand-over to a recipient.

## What makes this app different

**It works with no network, all day.** Every action is written to the phone first as a signed, numbered record and sent later. The rules are the same as in the rider prompt:

- Work not yet sent is **saved on this phone, waiting to send**, never finished.
- The count waiting and the time of the last sync are always one glance away.
- A hand-off the other side has not confirmed is **unconfirmed**, with the Unknown tag.
- The server can refuse a record later. Staff see which parcel, why, and what to do.
- Success is shown only after the record is stored on the phone.

**The place holds the parcel, not the person.** From the moment it is received until it is handed on, this place is responsible for it. "Parcels here" is the list of what the place answers for. The record also says which person did each step.

**A code, never a tap.** A parcel is handed to a recipient only with the last four digits of their phone and their one-time code. There is no "mark as delivered".

**Nobody here can mark anything paid.** A message or screenshot on a customer's phone is not proof. The app shows "paid" only when the provider or the seller has confirmed it.

**The app refuses gently.** The right parcel at the wrong place is refused with the name of the right place, so the rider can go there.

## Rules for every screen

1. Design at 360 px wide. A desk or hub may use a tablet on a stand: also draw A3, A5, A6, B3 and B4 at 768 px.
2. One main action per screen, large, at the bottom. Touch targets at least 48 px, body text at least 16 px, codes, counts and shelf labels much larger.
3. Scan first, type as the fallback. Number pads for codes. A manifest is scanned one after another without closing the camera.
4. The customer may see the screen. Never show the recipient's full phone number or its last four digits. The recipient says the digits; the app checks them.
5. English copy written so Swahili (about 30% longer) fits. Mark strings for Swahili review. No meaning by colour alone.
6. Every error shows a `Reference`. Every screen fed by the server shows the last sync through `AsOf`.
7. An unknown result is its own state, never failed and never done.
8. An action that cannot be undone says what will happen first.
9. Confirm success with a clear word, a sound and a vibration.
10. For every problem at the counter, write one sentence the staff can say to the customer.

## States to draw for every screen

Loading, empty, error with reference, no permission, **offline**, **saved and waiting to send**, **refused by the server later**, and stale (last sync long ago, with its time). Draw each on the screen itself.

## The screens

Draw group A first. It is what the build wires first.

### A. First to be built

**A1. Sign in and pair this device.** Phone number and one-time code, as in the rider prompt. Then pairing: the device is tied to this place, not to a person. Show the place's name large, so nobody pairs to the wrong one. A second person can sign in on the same device; the name on duty is shown on every screen. States: wrong or expired code, locked until a time, device not active yet, device suspended, device revoked, app too old, no network (sign-in needs it). Never reveal whether a number is registered.

**A2. Today.** Top: place name, open or closed now, sync state, count waiting. Then four counts, each opening its list: expected today, here now, last day today, past their time. Then space: 34 of 60 parcels. Then anything needing attention (a refused record, a difference in a manifest, a parcel kept as evidence). Main action: scan a parcel. The app decides from the scan what can be done and offers it: receive, hand over, give to a rider, or explain.

**A3. Receive from a rider.** Scan each parcel, see the count, check its condition, then both sides confirm. Both devices record the same hand-off, or staff enter the rider's code. Result per parcel: received, with a receipt code on the screen that the rider can note or photograph, and the shelf (A4). States:

- Expected here: receive it.
- **Wrong place:** "This parcel goes to [place]. Do not take it." Main action: tell the rider. Nothing is recorded as received.
- Not on this phone's list, and offline: it can be received; it is marked to be checked when the network is back.
- Rider's phone is offline or dead: our record alone is complete. The place is now responsible.
- Over the space limit: it is received, never refused after the fact; an alert goes to us.
- Damaged: receive with a photo and a note, or do not take it. Say who is responsible in each case.
- Already here: scanned twice, nothing changes.
- The place is draining or suspended: no new parcels; say why.

**A4. Put it on the shelf.** Right after receiving. The app suggests a shelf label; staff accept, change or skip it. The label is large, so it can be read from the shelf. Print or write a sticker with the shelf label and the last five digits of the tracking number, never the recipient's phone number. States: no printer (write it), label already used by another parcel (allowed, with a warning), several parcels at once.

**A5. Parcels here.** Everything this place holds: tracking number, recipient's name, shelf, days here, last day to collect, and tags for past its time, disputed, pay-on-delivery, fee due, waiting for a rider. Search by tracking number, name or shelf. Filter by those tags. Opens the parcel: its details, the hand-offs at this place only, its photos and the actions allowed now. States: a parcel in the list but not on the shelf ("I cannot find it": a report with a case reference), a parcel on the shelf but not in the list (scan it).

**A6. Hand over to a recipient.** The most used screen, often with a queue. Steps: find the parcel (scan, tracking number or name), show its shelf in large type, the recipient says the last four digits of their phone, then the code, result. Before the result, give the recipient a moment to look at the parcel. States:

- Handed over, with the time.
- Not right, tries left. Never say whether the digits or the code were wrong.
- Too many tries: locked. Say what to do (A7).
- Code already used, and when. Code run out. Code replaced by a newer one.
- The parcel is not here, or is here but already on its way back.
- Pay-on-delivery is not confirmed (B7). Our fee is not paid (B8). Both block the hand-over.
- Disputed parcel: cannot be handed over.
- **Offline:** the same steps. The code is checked on the phone and the hand-over is saved, waiting to send.
- **Offline and this phone never received this parcel's code check:** the app cannot check it. Not the customer's fault. Go to A7.

**A7. The code does not work.** One screen that turns a problem into a next step. No SMS: the recipient dials *000# or we send the code again (needs network). Locked or run out: call support; they check who the person is and send a new code. Wrong parcel or wrong place: name the right one. No network and no check on this phone: use another paired device of this place, or call support. Each with the sentence to say. Main action: call support, with the parcel's reference ready to read out. Never offer to hand over anyway.

### B. The rest of the counter

**B1. Someone else is collecting.** Only when the recipient named a person. Shows that name. Steps: look at the person's ID, confirm "The name on the ID is [name]", then the recipient's last four phone digits and the code as in A6. No photo and no ID number is taken. States: the name does not match (do not hand over); nobody was named (the recipient can name someone on the tracking page or by calling us); offline and the name has not reached this phone; this place cannot check IDs.

**B2. A seller drops off a parcel.** Scan the label of a booked parcel, or enter the seller's collect code. Check size and contents against the booking. Result: received, with a receipt code for the seller. States: not booked yet (needs a booking first), our fee is not paid (cannot take it), too big or too heavy for this place, already dropped off, cancelled booking, contents refused as prohibited (reason). If this place is also the destination, it goes straight to waiting for the recipient.

**B3. Give parcels to a rider.** Onward, or back to a seller. The list of what should leave today, by rider or carrier. Scan each, confirm the rider (both devices, or the rider's code), done. States: rider not expected for this parcel; one parcel missing from the shelf; the rider's phone is offline and no code was given: the place **stays responsible** until the rider's record arrives, so say "Unconfirmed: ask for the rider's code if you can"; the parcel is disputed and stays here.

**B4. Manifests.** The list, with status: open, closed by the sender, receiving, difference found, received. Make one: scan to add, remove a line, close with a count typed by hand; if the typed count differs from the scanned count, it cannot close until they agree or the difference is explained. Receive one: scan against the list, mark each line fine, missing, extra or damaged. A manifest with a difference cannot be finished until each line is resolved or passed to a case; show which lines are holding it. State: the other end has not closed it yet; two people receiving the same manifest on two devices.

**B5. Past their time.** Parcels whose last day has passed. Each: days here, shelf, what will happen (a rider comes to take it back) and when. Staff do nothing but keep it and hand it to the rider (B3). A recipient who arrives now: say "Call us"; a code already on this phone may still work. Staff cannot give more time; the recipient asks by USSD or support does. The seller gets the reminders, not the shop.

**B6. Hand back to the seller.** The seller comes for a returned parcel with a return code. Enter the code; done. States as in A6. No return planned for this parcel: call support.

**B7. Pay-on-delivery at the counter.** The recipient pays the seller's own till, with their own phone. Show the amount and the till number, large, to read out. "This money goes to the seller. Do not take cash." The one button is "The customer says they have paid", which only records what they said. Then wait: seller asked to confirm; confirmed, hand over (A6); the seller says it has not arrived; the seller let it go without payment. A message on the customer's phone is not proof: write the sentence to say. Offline: it cannot be confirmed here; the parcel stays. Where this place allows it, the customer may open the parcel before paying; show that rule.

**B8. Our fee is due.** Extra storage, or a fee the recipient pays. The amount and why. The prompt goes to the customer's phone; staff never touch the money. States: waiting, paid, failed, cancelled, timed out, **checking payment** (do not pay again; the parcel is safe; its time is paused), payment not possible now. Release happens only when "paid" has reached this device. If it was paid and then the network drops, the parcel can still be released.

**B9. Wrong, empty or damaged.** Right after a hand-over, on the same device. Three choices, a photo, a note. The recipient gives the parcel back: scan it in; it is kept apart as evidence, on a marked shelf, and must not be handed over or sent on. The case reference is shown for the customer. States: the customer keeps the parcel (the case still opens); the time for this has passed (call support); offline (saved; the reference follows by SMS); a parcel kept as evidence that a rider asks for (no, say why).

**B10. The customer refuses it.** Before the hand-over. The reason, in their words. The parcel stays here and goes back to the seller. It is never recorded as delivered.

### C. When things break

**C1. Print the paper list.** Before it is needed. The manifest and the list of parcels here on paper: one line per parcel with its paper code, tracking number, a box to tick, the time and a signature. Design the paper too, in black and white, for a small printer and for A4. The recipient's codes and phone numbers are never on it.

**C2. Key in from paper.** Choose the paper list, tick the parcels, enter each paper code and the time written on the paper. Shows who is keying. Entries are marked "from paper" everywhere. What can be keyed: collected from a seller, received, given to a rider, given back on a return. What cannot: a hand-over to a recipient or a seller. States: paper code not right; time later than now, or more than 7 days ago (saved, but will be checked); already recorded by a phone; the other side's record disagrees.

**C3. This phone is not working.** A short printed card and the same page in the app: use another paired device; if there is none, receive on paper; do not hand over to recipients on paper; the number to call. Say what the customer is told.

**C4. Ask us to release a parcel.** For the rare case where the code cannot be checked at all and support has confirmed who the person is. Staff ask; two people on our side decide. Staff see: asked, approved until a time (check the ID, hand over, confirm), refused with the reason, time ran out. Staff can never approve it themselves. Every release like this is reported the same day; say so.

**C5. Sync.** As the rider's D5: count waiting, last sync, send now, what to do when it has not synced for long, and the stop screen when this device's log conflicts with ours (stop, keep the device, call support). Add: other devices of this place and when each last synced, because a parcel received on one phone may be missing on the other.

**C6. Our record.** Every action on this device, newest first: what, which parcel, who was on duty, when, and its state. This is the place's proof. Filter to "needs attention". Opening a refused record says in plain words what was refused and why (another holder has it; the code was already used; this phone's clock was wrong; this device was not active), whether the place still holds the parcel, and who to call.

### D. The place itself

**D1. Space.** How many parcels are here, how many are promised or on their way, and the limit agreed for this place, by size where sizes are counted. Parcels kept as evidence use space too: show them. States: nearly full; full (no new parcels are booked here; those on the way are asked about, not sent silently); over the limit. Action: "We have no more room", which asks us to pause; it does not change the agreed limit.

**D2. Opening hours.** The week's hours, and special days: closed, or different hours. Add a special day. Before saving, show what it changes: 6 parcels have their last day then; each gets more time, and their recipients see the new hours. States: a day already past; closing today with parcels expected; hours on this phone differ from ours (edited by someone else); offline (cannot be changed offline).

**D3. This place's status.** Active, Offline, Fault, Draining, Inactive, Suspended, with what each means here: can we receive, can we hand over, are the days paused. Suspended: which document lapsed, what is blocked (no new parcels), what still works (handing over what is here), and what to do. Draining: how many parcels are left.

**D4. Commission.** Per parcel, as agreed, and since when. This period so far: parcels handled and the amount, marked as not final. Past statements, one per period, each with its parcels and a download. States: the period is still open; closed; no parcels; a parcel the staff think is missing (report it, with a reference); no permission (shop assistants may not see money). Say plainly that the amount is paid to the business outside this app.

**D5. Notifications.** A list, each linking to the parcel, manifest or place.

**D6. Settings and help.** Language (English, Swahili), sound and vibration, printer, app version, call support, change person on duty, sign out. Signing out with records waiting is blocked or warned: those records would be at risk. Changing the person on duty does not lose them.

## What to hand back

For each screen:

- Frames at 360 (and 768 where asked) with every state above that applies.
- The components used and any token overrides. Mark what is shared with the rider's screens.
- Any new component with its properties and states, and why an existing one would not do.
- The English copy, including the sentences to say to customers, with strings marked for Swahili review.
- Questions for the backend: any field or answer the screen needs that this prompt does not give.

Finish with one page showing how the screens connect, one page showing a full day at a shop with no network (receive, shelve, hand over, a code that cannot be checked, then sync), and the printed sheets: shelf sticker, manifest, paper list and the "phone not working" card.

## Assumptions to confirm

These are not settled by the domain documents. Each is drawn as written until the owner says otherwise.

1. **No hand-over to a recipient on paper.** The custody rule forbids it: a paper entry can never stand in for the recipient's code. The fallback table and the plan speak of releasing against a paper manifest. This prompt follows the custody rule. A shop whose only phone dies cannot hand over until another device or support helps.
2. **Who at a point may see and change things.** There is one role, `point_staff`, and no role for the owner of the shop. So who sees commission, changes hours and signs in others is open. This prompt lets staff add special days and hides money from anyone without that permission.
3. **Changing the weekly hours** is a request to us; special days are immediate.
4. **Shelf location** has no field in the data model. A short text per parcel per place is needed.
5. **Several people on one device.** The device belongs to the place and each person signs in. How a person changes over with no network is open.
6. **Commission: when is it earned?** Per parcel, but on receiving, on hand-over, or also for returns, is not said.
7. **What happens after "Ask us to release".** The override rules exist; a request that starts at the counter, and how the approval reaches a device with no network, do not.
8. **The recipient's name in the list of parcels here.** Needed to find parcels. No phone digits are shown.
9. **The closed list of reasons** covers failed door deliveries. Reasons for a refusal at the counter reuse "refused" plus a note.
10. **A tablet width of 768 px** for desks and hubs. The brief designs the field app at 360 only.
11. **"I cannot find it"** opens a case of kind "other". A missing parcel has no kind of its own.
12. **A receipt code** is shown after receiving. Its form is not defined; two groups of four, like the reference, is drawn.
