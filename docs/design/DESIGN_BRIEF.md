# Design brief

For the design work in Claude Design. The frontend is not built until a screen here has a design. Backend work proceeds in parallel and fixes the data each screen can show.

## 1. What is being designed

A parcel shipping service for Kenya. A seller books a parcel; it travels by rider or carrier to a door, a staffed pickup point or a locker; the recipient collects with a one-time code. Every hand-off is recorded. Much of it must work on cheap phones, on bad networks and for people who are not confident with apps.

Two visual surfaces come out of one system:

| Surface | Users | Device | Library |
|---|---|---|---|
| Web portal | Sellers, carrier dispatchers, operations, support, finance, admin | Phone browser first (360 px wide), then laptop | Ant Design 6, customised with theme tokens |
| Public pages | Recipients: tracking, pickup details, pay the fee | Phone browser, slow network, opened from an SMS | Ant Design, lightest possible |
| Field app | Riders, point staff, desk staff | Android phone, 2 GB RAM, outdoors, one hand, often offline | React Native. Same tokens, own components |

SMS, USSD and the locker keypad have no visual design. Their wording is part of the content work in section 7.

## 2. Constraints that shape every screen

- **Ant Design is the base.** Customise through tokens and component tokens first. Build a custom component only where Ant has none or cannot meet a rule below. List every custom component and why.
- **Phone first.** Design at 360 px, then 768 and 1280. Tables must have a phone form (stacked cards), never horizontal scroll for primary tasks.
- **Touch targets** at least 44 px. Body text at least 16 px. Contrast at least 4.5 to 1; the field app must be readable in direct sun.
- **English and Swahili.** Swahili runs about 30% longer. No text inside images. No meaning carried by colour alone.
- **Light data.** No hero images, no web fonts beyond one family in two weights, no animation that carries meaning.
- **Low confidence users.** One primary action per screen. Plain words. Numbers shown as people say them (KES 1,500; 3 parcels).

## 3. States every screen must have

Design these for each screen, not once in general:

1. Loading, empty, error with a reference the user can quote, and no permission.
2. **Offline and unsynced** (field app, and the portal's banner): what is saved on the device, how many events are waiting, when it last synced. Unsynced work is never shown as finished.
3. **As-of age.** Any status that may be stale shows its time ("as of 14:05").
4. **Unknown.** A payment or delivery whose result has not arrived is its own state with its own colour and wording, never shown as failed or done.
5. **Edited by someone else** (stale version): keep the user's input and offer reload.
6. **Destructive or irreversible action:** states the consequence before it runs.

## 4. Status language

One vocabulary across web, field app and messages. Design a status tag set for these, with a colour, an icon and a short label each:

- Parcel: Booked, Ready, In transit, At hub, Out for delivery, At pickup point, In locker, Delivered, Disputed, Expired, Returning, Returned, Held by us, Cancelled, Lost, Damaged.
- Payment: Requested, Paid, Failed, Cancelled, Timed out, **Unknown**, Refunded.
- Pay-on-delivery: Expected, Recipient says paid, Seller confirmed.
- Location: Planned, Active, Offline, Fault, Draining, Inactive, Suspended.
- Custody exception: Open, Being checked, Resolved.

The full state lists are in `docs/domain/state-machines.md`.

## 5. Screens, in the order the build needs them

Batch 1 is needed first. Each later batch is needed when the backend reaches the milestone named.

### Batch 1: foundations and the first journey (milestone M1)

| # | Screen | Surface | Notes |
|---|---|---|---|
| 1 | Design tokens and the Ant theme: colour, type scale, spacing, radius, status colours, light mode | All | Deliver as a token table that maps to Ant's `token` and `components` |
| 2 | App shell: navigation by role, organisation switcher, offline banner, error boundary | Portal | Phone: bottom or drawer navigation |
| 3 | Sign in: password, or phone number with one-time code; lockout; reset | Portal, field | No hint about whether an account exists |
| 4 | Seller registration: individual or business, documents upload, pending review | Portal | |
| 5 | Book a parcel: recipient, size and weight, contents, choose door, point or locker, price breakdown, confirm | Portal | The longest form. Must work one-handed on a phone |
| 6 | Parcel list and parcel detail with a custody timeline | Portal | Timeline shows who held it, where, when, and proof |
| 7 | Public tracking page | Public | Opened from SMS. Status, as-of time, where to collect, hours |
| 8 | Field app home: today's work, sync state, unsynced count | Field | |
| 9 | Scan in and receive at a point, including the offline path | Field | Scan, confirm, receipt code |
| 10 | Hand over to a recipient: last four phone digits, code, result | Field | Wrong code, locked out, already used, expired |

### Batch 2: any device (M2)

Rider job offer and accept; delivery to a door with call and failed-attempt reasons; address pin confirmation; manifest create, close and receive with discrepancies; printed manifest and label; notification list; notification preferences; saved recipients.

### Batch 3: money (M3)

Pay the platform fee (prompt sent, waiting, paid, failed, unknown, pay another way); pay-on-delivery confirmation by the seller; fee balance and top-up; statements; refunds.

### Batch 4: lockers (M4)

Locker and compartment map; locker health; deposit flow for riders; dispute "wrong, empty or damaged"; pay before open on the public page; override with reason and second approver.

### Batch 5: operations (M5)

Support case and custody exception workspace; claims with two approvers; contracts wizard; invoices; rate cards; operations dashboard with service objectives; compliance records and expiry; users and roles; settings; audit log viewer.

### Batch 6: partners (M7)

Carrier workspace; rider and fleet management; vehicle use and service reminders.

## 6. What to hand back per screen

- Frames at 360 and 1280 (field app: 360 only), each state in section 3 that applies.
- The Ant components used, and token overrides.
- Any custom component, with its props and states.
- Copy in English. Mark strings that need Swahili review.
- Open questions for the backend (a field the screen needs that `docs/domain/model.md` lacks).

## 7. Content outside the screens

SMS templates (160 characters, no links for payment), USSD menus (three steps at most, 160 characters a screen), locker keypad prompts, printed label and manifest. Same vocabulary as section 4.

## 8. Reference in this repository

- `prototype/locker-bench/index.html`: engineering prototype of locker behaviour. Behaviour reference only, not a visual one.
- `docs/domain/glossary.md`: the words to use.
- `docs/research/02`, `05`, `08`: what users said, fear and complain about.
