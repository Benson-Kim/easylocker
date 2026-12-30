# Design prompt: the seller's screens

Paste everything below the line into the design session that holds the canvas. It continues the existing canvas; it does not restart it.

---

Design the complete set of screens a seller uses in the web portal. Add them to the existing canvas as new pages. Use what the canvas already has: the tokens, the Ant theme, the phone and wide shells, the status tags, and the components `BottomNav`, `RecordCard`, `StatusTag`, `SyncBanner`, `AsOf`, `Reference`, `ConflictField` and `OrgSwitcher`. Do not redraw or restyle any of them. If a screen needs something they cannot do, add a new component and say why.

## Who the seller is

A person or small business in Kenya that sells goods and ships them. Many sell through social media and work from one phone, often with one hand, on a slow or dropping connection. Some are not confident with apps. A larger seller has staff at a laptop booking many parcels a day.

Two roles use these screens:

- **Seller administrator:** everything below.
- **Seller staff:** books parcels, follows them, confirms pay-on-delivery, reports problems. Cannot see money pages, the team page or the organisation page. Show what staff see when they follow a link to one of those: the existing no-permission state, naming the role that can give access, never a person.

One person can belong to more than one organisation. The organisation switcher already handles that.

## Rules for every screen

1. Phone first at 360 px, then 1280 px. A table on the wide layout becomes stacked `RecordCard`s on the phone. No sideways scrolling for a main task.
2. One main action per screen. Touch targets at least 44 px, body text at least 16 px.
3. Ant Design 6 components, changed through tokens. List the Ant components each screen uses.
4. English copy, written so Swahili (about 30% longer) still fits. Mark strings that need Swahili review. No meaning carried by colour alone.
5. Money is written as people say it: KES 1,500. Counts as "3 parcels".
6. Every screen that reads data shows `AsOf` with the server's time for that data.
7. Every error shows a `Reference`: 8 characters in two groups of four.
8. An unknown result is its own state. It is never shown as failed or as done.
9. An action that cannot be undone states its consequence before it runs.
10. Menus are driven by permissions, not role names.

## States to draw for every screen

Loading, empty, error with reference, no permission, offline, stale (data older than expected, with its time), and, on any screen that edits a record, edited by someone else (keep what the user typed, show the current values, offer reload). Draw each one on the screen itself, not as a general note.

## The screens

Draw group A first. It is what the build wires first.

### A. First to be built

**A1. Sign in.** Two ways: email and password, or phone number and a one-time code sent by SMS. States: wrong details, code expired, too many attempts and locked until a time, account disabled, reset password. Never reveal whether an account exists: the same wording for a wrong password and an unknown account, and "if this number is registered we have sent a code".

**A2. Parcel list.** The seller's home for daily work. Each row: tracking number, recipient name, destination (door, pickup point or locker, with its name), status tag, pay-on-delivery amount if any, and booked date. Search by tracking number, recipient name or phone. Filter by status, destination type and date. Paged, never endless. Quick filter for "needs my attention": disputed, returning, pay-on-delivery waiting for confirmation, fee unpaid. Main action: book a parcel.

**A3. Parcel detail.** Header: tracking number, status tag, as-of time. Sections:
- Recipient: name, phone, destination and its opening hours when it is a point or locker.
- The parcel: size, weight, contents, declared value.
- Price: the breakdown by leg and the total, as fixed at booking.
- Custody timeline: each hand-off with who held it, where and when, and the proof (code verified, photo, signature on paper). A person from another organisation is shown as organisation and role only, for example "Rider at [carrier name]", never by name. A hand-off recorded by one side only is shown as "Unconfirmed" with the Unknown tag until the other side's record arrives.
- Collection deadline when the parcel is waiting at a point or locker.
- Payment and pay-on-delivery status.
- Actions, shown only when the status allows them: cancel (before collection; states what is refunded), ask for a return, report a problem, confirm pay-on-delivery received, book another like this.
The collection code is never shown to the seller.

**A4. Book a parcel.** The longest form. Steps on the phone, one page with sections on the wide layout:
1. Recipient: name, phone, optional email. Pick from saved recipients or type new. Offer to save.
2. The parcel: length, width, height, weight, contents, optional declared value. Offer size presets (small, medium, large) with the measurements shown. The seller must tick that it contains nothing prohibited, with a link to the list.
3. Where it goes: a door (address text, landmark, optional map pin), a pickup point, or a locker. For a point or locker show name, area, opening hours, status and whether the parcel fits. A location that is offline, in fault, draining or suspended cannot be chosen and says why.
4. Service: same day, next day or standard, each with its price.
5. Pay-on-delivery: optional amount the recipient pays the seller directly to the seller's till. Say plainly that this money never passes through us.
6. Review: every detail, the price breakdown and the total. Main action: confirm booking.
7. Result: tracking number, what happens next, print or share the label, book another.

Also draw: field errors; the parcel is too big for the chosen place; the recipient is flagged as "must prepay"; the price changed between review and confirm (show old and new, ask again); **offline** (the booking is saved as a draft on this device only, with no price, no tracking number and no code; it is not a booking until it is sent while the page is open); sending a draft twice is safe and shows the first result.

### B. Getting started

**B1. Register as a seller.** Choose individual or business. Individual: name, phone, national ID number. Business: legal name, tax number, contact person, phone, email, address. Upload documents (photo from the phone camera or a file). Then a "waiting for review" screen saying what was sent, what happens next and how long it usually takes. States: a document rejected with the reason and a way to send another; approved; suspended.

**B2. First-time home.** What a new seller sees before any parcel exists: the three things to do (finish registration, set the till for pay-on-delivery, book the first parcel) and their state.

### C. Daily work

**C1. Home.** Counts that link to the filtered list: in transit, waiting for collection, needs attention, delivered this week. Fee balance for administrators. Drafts waiting to send. Main action: book a parcel.

**C2. Drafts.** Bookings saved on this device and not yet sent. Each shows when it was saved and why it has not gone. Actions: send now, edit, delete. Say clearly that drafts live on this device only and are sent only while the page is open.

**C3. Saved recipients.** List, add, edit, delete. One entry per phone number. Edited-by-someone-else state on edit.

**C4. Label.** A printable label and a share-as-image form: tracking number, barcode or QR, recipient name, destination, size. Never the collection code and never the full phone number.

**C5. Returns.** Parcels on their way back or returned, why (not collected in time, refused, seller asked), where each is now and what the seller must do.

**C6. Report a problem and follow it.** Start from a parcel: not received, wrong or empty, damaged, payment question, other. Then the case view: reference, status, entries in order, add a note or photo. List of the seller's cases.

**C7. Notifications.** A list of what happened to the seller's parcels, each linking to the parcel.

### D. Money (administrators)

Our service fee is the only money that passes through us. It can be paid by M-Pesa, Airtel Money, any bank or PesaLink, or crypto. Pay-on-delivery goes from the recipient straight to the seller's till.

**D1. Pay the service fee.** The seller first chooses how to pay. Draw the chooser and each method:
- **M-Pesa:** a prompt sent to a phone number, or PayBill number and account reference to type in M-Pesa.
- **Airtel Money:** a prompt sent to a phone number, or the business number and reference to type in.
- **Bank or PesaLink:** our account details and a reference the seller must quote, with copy buttons. Say that a bank transfer can take until the next working day and PesaLink is usually within minutes.
- **Crypto:** the amount in the chosen coin, a receiving address as text and QR, the network, and how long the quoted rate holds. Say that sending on the wrong network or after the rate expires delays the payment. Underpaid, overpaid and late arrivals each need a state.

For every method draw: started and waiting; paid; failed (no money moved, pay again offered); cancelled by the payer; timed out (no money moved, pay again offered); **checking payment** (we have no answer yet: do not pay again, we are checking and will update this page; this is the Unknown state, never Failed). For bank, PesaLink and crypto, "waiting" can last hours: show what was asked for, the reference, and when we last checked. Messages never contain a payment link, so never design one. Offer only the methods the server lists for this seller; do not hard-code the list.

**D2. Fee balance and top-up.** Current balance, top up by any of the methods in D1, the list of charges and top-ups with the method used. A seller who must prepay sees what is blocked when the balance is too low.

**D3. Confirm pay-on-delivery.** List of parcels where the recipient says they paid. Each shows the expected amount and the till. The seller checks their own M-Pesa and confirms or says not received. States: expected, recipient says paid, seller confirmed. Confirming is recorded and cannot be undone; say so before it runs.

**D4. Statements.** One per period: totals, download. Refunds listed with their status.

### E. Organisation (administrators)

**E1. Organisation profile.** Legal details, contact details, the till used for pay-on-delivery, documents with review status and expiry. Status of the organisation (pending, active, suspended) with what each means for booking. Edited-by-someone-else state.

**E2. Team.** Members with their roles. Invite by phone or email, change role, remove. Removing states the consequence. A person can hold both seller roles.

**E3. Notification preferences.** Which events reach the seller and by which channel (SMS, email, in the portal).

**E4. My account.** Name, phone, email, change password, signed-in devices with sign out of one or all.

## What to hand back

For each screen:

- Frames at 360 and 1280 with every state above that applies.
- The Ant components used and any token overrides.
- Any new component with its properties and states, and why an existing one would not do.
- The English copy, with strings marked for Swahili review.
- Questions for the backend: any field or answer the screen needs that this prompt does not give.

Finish with one page that shows how the screens connect: where each is reached from and where each main action leads.
