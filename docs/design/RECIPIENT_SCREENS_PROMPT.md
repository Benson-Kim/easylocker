# Design prompt: the recipient's screens, messages and menus

Paste everything below the line into the design session that holds the canvas. It continues the existing canvas; it does not restart it.

---

Design everything a person receiving a parcel sees: the public pages opened from an SMS, the prompts on the locker's own small screen, the SMS texts and the USSD menus. Add them to the existing canvas as new pages. Use what the canvas already has: the tokens, the Ant theme, the status tags, and the components `RecordCard`, `StatusTag`, `AsOf` and `Reference`. Do not redraw or restyle them. The public pages have no menu, no sign-in and no organisation, so do not use `BottomNav`, `OrgSwitcher` or `SyncBanner`. If a screen needs something the canvas cannot do, add a new component and say why.

## Who the recipient is

Anyone in Kenya with a phone number. They did not choose us; a seller did. They have no account and never will. They meet us a few times a year, usually through one SMS, and want one thing: their parcel.

- Many have a basic phone: calls, SMS and USSD, no browser. The web page is a convenience, never the only way.
- Some borrow a phone, share one, or do not read easily. A person they can call must always be one step away.
- Many have been sent fake "your parcel is held, pay a fee" messages. They are right to be suspicious of us.
- They fear three things: "delivered" when nothing came, a parcel moved or sent back without asking, and paying for something they never saw.

## What works on which phone

Draw this as one page of the handover. It is the promise the rest must keep.

| The recipient wants to | Phone with a browser | Basic phone |
|---|---|---|
| Know a parcel is coming, and from whom | SMS, tracking page | SMS, USSD |
| Get the code, or get it again | SMS, "send it again" on the page | SMS, USSD |
| Collect at a pickup point | Last four phone digits and the code, told to staff | The same |
| Collect at a locker | Keypad, or the page | Keypad. No phone needed at the locker if the code is written down |
| See where the parcel is | Tracking page | USSD, or an SMS keyword |
| Agree to a new place, refuse before dispatch, ask for more time | Tracking page | USSD |
| Confirm or change where it is delivered | Page with a pin | USSD, using a landmark in words |
| Pay a fee due at a locker | Prompt on the phone, or the page | M-Pesa or Airtel Money prompt on the phone |
| Send someone else | Tracking page | Call us |
| Report wrong, empty or damaged | At the locker or counter, or the page | At the locker or counter, or call us |

## What makes these surfaces different

**The code is the proof.** The recipient collects with two things: the last four digits of their phone number and a one-time code. Nobody can mark a parcel delivered without that code. So:

- The page never shows the code. It offers to send it again to the phone on the parcel.
- The page, the locker screen and any screen a stranger can see never show the last four digits of the phone. They are half of the proof. Say "the phone number on this parcel".
- Every place that mentions the code says who to give it to: only the person or locker handing over the parcel, only when it is in front of you. We never call to ask for it.

**We ask before we move it.** A parcel never goes to another place without the recipient saying yes. No answer is not a yes.

**The only money we take is our own fee.** A recipient owes us money only for extra storage time, or when the seller chose that the recipient pays our service fee. Money for the goods is paid to the seller's own till, never to us, never to the rider and never at a locker.

**No message ever carries a payment link.** Pay from the prompt on your own phone, or from details shown on the page or the locker.

**The page may be old.** A pickup point can work all day with no network. The page shows the last thing we know and when it was true.

## Rules for every screen

1. Phone first at 360 px, then 1280 px (one narrow centred column, not a new layout). The first view must make sense on a slow network before anything else loads: no map, no images, no web font needed.
2. One main action per screen. Touch targets at least 44 px, body text at least 16 px. Codes, amounts and place names larger.
3. Ant Design 6 components, changed through tokens, and as few as possible. List the ones each screen uses.
4. English and Swahili. The language switch is on every page, at the top. Swahili is about 30% longer and must fit. Mark strings for Swahili review. No meaning by colour alone.
5. Money as people say it: KES 50. Dates as "Friday 2 January, 18:00". Always the place's own time.
6. Every page that reads data shows `AsOf`. Every error shows a `Reference`.
7. An unknown result is its own state, never failed and never done.
8. An action that cannot be undone says what will happen before it runs.
9. Always visible at the bottom: "Call us", with the number as text and as a tap-to-call link.
10. Show only what the recipient needs. The seller's name, a summary of the contents, the place. Never the recipient's full name or number, the declared value, or another party's phone number.

## States to draw for every page

Loading, error with reference, offline (the phone has no network: keep what was last shown, with its time), stale (last known status is old, with its time), the link does not work (see A1), and too many tries (locked until a time). Draw each on the page itself. There is no "no permission" state here: a person who cannot prove the parcel is theirs sees A1.

## The screens

Draw group A first. It is what the build wires first.

### A. First to be built

**A1. Find my parcel.** Where a person lands with no link, or a link that no longer works. Two fields: tracking number (13 digits, shown in groups of 4, 4 and 5) and the last four digits of the phone the SMS came to. A signed link in the SMS skips this page. States: number does not exist and digits do not match share one message, "We could not match these. Check the SMS." Also: too many tries, locked until a time; the number is mistyped (its check digit is wrong, found before sending).

**A2. Tracking page.** The page most people will ever see. From the top: one plain sentence that answers "where is it and what do I do", the status tag, the as-of time, the one main action, the place or address, who sent it and what it is, then the history. Draw the top part for every parcel status:

| Status | What the sentence says | Main action |
|---|---|---|
| Booked, Ready | [Seller] is sending you [contents]. It has not left yet | This is right. Second: I did not order this (A5) |
| In transit, At hub | It is on its way to [place or area] | None, or answer a question that is waiting (B1, B3, B4) |
| Out for delivery | A rider is bringing it today | See who is coming (B2) |
| At pickup point | It is waiting for you at [place] | How to collect (A3) |
| In locker | It is waiting for you in the locker at [place] | How to collect (C1) |
| Delivered | It was handed over at [place], [time], with your code | Something is wrong (E2) |
| Disputed | You told us something is wrong. We are keeping it safe | See my case (E3) |
| Expired | The time to collect has passed | Call us |
| Returning, Returned | It is going back, or is back, with [seller] | Contact the seller |
| Held by us | We are keeping it safe | Call us |
| Cancelled | This parcel was cancelled before it left | None |
| Lost, Damaged | We could not deliver it. [Seller] has been told | See my case, or call us |
| Disposed | We could not deliver or return it, and it has been disposed of | Call us |

The history lists each step with place and time only: "Collected from the seller", "Arrived at a hub", "Arrived at [place]", "Handed over with your code". A step that only one side has recorded is shown as "Being confirmed" with the Unknown tag. Also draw: the delivered page opened by someone who did not collect it ("I did not get this parcel" is one tap, E2).

**A3. Collect at a pickup point.** Place name, landmark, address, today's hours and the next opening time, the last day to collect, and the three things to bring: the parcel's tracking number, the last four digits of your phone, your code. Main action: send me my code again (A4). Second: directions (opens the phone's own map app). States: closed now, opens at; closed on a special day; the place is offline (you can still collect); the place has a fault (do not go; your time to collect is paused); one day left; pay-on-delivery is expected (D6). Opening the parcel before paying is shown only when that place allows it.

**A4. Get my code again.** One button: "Send the code to the phone on this parcel." Never type a new number here. Result: sent, with the time. States: not arrived after a while ("Dial *000# or call us"); sent too many times, wait until a time; locked because of too many wrong codes (call us); the parcel is not ready to collect yet, so there is no code to send; no network on our side. If a new code replaced the old one, say that the old one has stopped working.

**A5. I did not order this.** Possible only before the parcel leaves the seller (Booked or Ready). Shows seller, contents and what happens: "The parcel will be cancelled and will not be sent. This cannot be undone." States: done; too late, it has already left (you can still refuse it at the door or counter); already cancelled.

**A6. Language and messages.** English or Swahili, for the page and for every later SMS. Also which messages to get. The code message cannot be turned off while a parcel is on its way; say why. Show both sender names our messages come from.

### B. Before it arrives

**B1. Confirm where to bring it.** For door delivery. Shows the address text and landmark the seller gave. Three ways, in this order: "This is right"; "Use my place from last time" (only when we have learned one from an earlier delivery); "Correct it" with the address text, a landmark, and a pin dropped by "use where I am now" or on a map. The map is optional and never blocks the page: draw the page working with no map. States: phone refuses to share its position; position not accurate; confirmed; the rider is already on the way (the change goes to the rider, or call); the same pin was already confirmed by the seller.

**B2. The rider is coming.** Rider's first name and photo, the kind of vehicle, who they ride for, and the area they are in as text. "The rider will ask for the last four digits of your phone and your code. The rider never takes money." Buttons: call the rider (through a masked number), meet at a different spot nearby. States: no photo; rider changed since the last look (say so plainly, "Your rider has changed"); parcel no longer out for delivery. Never show a live map.

**B3. We could not deliver.** Shows the reason in plain words, one of: could not find the place, no answer to calls, you refused it, not safe to stop, the place was closed. Then the choices: try again, or send it to a pickup point (goes to B4). If the reason was "you refused it", the parcel does not go out again until the recipient says so here: "I did not refuse it" and "I want it after all" are both offered, and both mean yes to a new delivery; the first also opens a case.

**B4. Agree to a different place.** Used when the chosen place is full, closed or broken, or when the recipient asks. Shows the old place and why it will not work, then up to three open places with distance, today's hours, and whether each is a counter or a locker. Main action: "Yes, send it to [place]". Second: "No, keep it as it is" with what will happen then. The consent is recorded; say "We will send this parcel to [place]. You will get a new code there." States: the place filled up while deciding (choose again); the parcel has already arrived, so it can no longer be moved this way (call us); pay-on-delivery is expected, so no locker is offered; the recipient has not answered (the parcel waits; it is not moved).

**B5. Ask for more time.** For a parcel at a point or in a locker, before the last day to collect. Shows the last day now, the new last day, and the cost: free, or an amount (then D1). States: given; the place has no space, so no; you have already had the most time allowed; the time has already passed (Expired: call us).

**B6. Someone else will collect.** Staffed pickup points only, never a locker. The recipient gives the person's full name as it is on their ID. Explain what that person needs: the ID, the last four digits of the recipient's phone and the code. "We look at the ID. We do not keep a copy or its number." Main action: allow [name]. Change or remove until the parcel is collected. States: allowed; removed; the parcel is at a locker (explain: anyone you give the code to can open it, so give it only to someone you trust); already collected.

### C. At a locker

**C1. Collect at a locker.** Place, landmark, how to find the locker, hours if the site has any, last day to collect. Steps in big numbers: go to the locker, type the last four digits of your phone, type your code, take the parcel, close the door. Two ways to open: the keypad (first, always works) and this phone (C3). States: the locker is offline (the keypad still works; opening by phone does not); the locker has a fault (do not go; your time is paused); a fee is due (D1; "you can pay at the locker").

**C2. The locker's own screen and keypad.** A set, not one screen. The locker has a metal keypad with 12 keys and a small one-colour screen under a hood, and may have two or three lamps and a buzzer. No touch. English and Swahili together on the first screen. Write each prompt for 4 lines of 20 characters. Design for each: the words, the lamp, the sound, and what is printed on the door for when the screen is dead. The set:

1. Waiting: "Type the last 4 digits of your phone, then #".
2. "Now type your code, then #". Digits typed show as dots with a count.
3. Wrong: "Not right. Tries left: 3". Never say which of the two was wrong.
4. Locked: "Too many tries. Wait until 14:20". Also after a power cut: the count is kept.
5. This code was already used.
6. This code has run out. Call [number].
7. Your parcel is not here yet.
8. Opening: "Door 07 is open. Take your parcel." With a long beep and the door's lamp.
9. "Something wrong? Press 9 before you close the door." (E1)
10. "Please close the door." Then "Thank you. Door closed."
11. Door left open: a repeating beep, "Please close door 07".
12. The door did not open: "Door 07 did not open. Press 1 to try again." Then "Call [number]. You will not pay again."
13. Fee due: "KES 50 to pay. Check your phone." With the payment prompts in D4.
14. No connection and nothing due: no change at all. The code works. Do not design a warning.
15. No connection and a fee is due: "Cannot take payment now. Your parcel is safe. Try later or call."
16. Out of service, and battery low (doors stay locked): what is printed on the front and who to call.
17. Someone else is using the locker: wait.

**C3. Open with this phone.** The page asks for the short code shown on the locker's screen now. It changes often, so this proves the person is standing there. Then confirm: "Door 07 will open now. Are you in front of it?" States: the screen code is wrong or has changed; opening; the door is open, take your parcel; door closed, done; the door did not open (try again, no new payment); **checking the door** (we have no answer yet: look at the door; this page will update; the Unknown state); the locker is offline (use the keypad).

**C4. The door did not open.** Reached from C2 and C3. Says first: your parcel is still inside, nothing was collected, you will not pay twice. Then: try again, or call us with this reference. If it cannot be opened: what we will do and when we will update you.

**C5. I need a low door.** A short request, reachable from B4, C1 and A6: "Give me a door I can reach from a chair, or without stretching." Saved for later parcels too. States: saved; the parcel is already in a high door (call us, or choose a staffed pickup point); no low door free at this locker (offer another place, B4).

### D. Paying

Used only when a fee is due to us. The page never opens from a payment link in a message.

**D1. What is due and why.** The amount, the reason in one line ("2 more days of storage", or "The seller chose that you pay the delivery fee"), and "This is our fee. It is not the price of the goods." Main action: pay.

**D2. Choose how to pay.** Only the ways the server lists for this parcel and this locker; do not hard-code the list. M-Pesa, Airtel Money, bank or PesaLink, crypto. Each row says how long it takes: seconds, minutes, or up to the next working day. A person standing at the locker sees only the ways that confirm in seconds, with one line saying why the others are not there. State: only one way is available; none is available now (your parcel is safe, your time to collect is paused).

**D3. Pay.** One page per way:

- **M-Pesa:** send a prompt to a phone number (it may be another person's phone), or a PayBill number, account reference and amount to type in M-Pesa.
- **Airtel Money:** send a prompt to a phone number, or the business number and reference.
- **Bank or PesaLink:** our account details and the reference to quote, with copy buttons. A bank transfer can take until the next working day; PesaLink is usually within minutes.
- **Crypto:** the amount in the chosen coin, the address as text and QR, the network, and how long the rate holds. Sending on the wrong network or after the rate ends delays the payment.

**D4. Did it work.** Draw every state on the page, and the first six on the locker's screen too:

- **Waiting:** a prompt was sent; enter your PIN on your phone. For bank, PesaLink and crypto: what to send, the reference, and when we last checked.
- **Paid.** Type your code again to open the door, or "Open" when using C3.
- **Failed:** no money moved. The provider's reason in plain words (wrong PIN, not enough money). Pay again.
- **Cancelled:** you closed the prompt. No money moved. Pay again.
- **Timed out:** the prompt closed. No money moved. Pay again.
- **Checking payment:** we have no answer yet. Do not pay again. Your parcel is safe and your time to collect is paused. The page updates by itself; we also send an SMS. This is the Unknown state. The locker says: "Checking payment. Do not pay again. We will SMS you."
- **We are looking into it:** the money that arrived does not match (too little, too much, late, wrong network, or paid twice). A person is on it; here is the reference.
- **Refunded:** the amount, the way it went back, and when.

**D5. Paid, but not opened yet.** The payment is kept. It opens the door once and is never charged again, even if the door jams or the network drops. If the parcel is never released, the money goes back by itself. States: ready to open; used; being refunded; refunded.

**D6. Paying the seller for the goods.** Only at a pickup point or at the door. Shows the amount and the seller's own till number. "Pay the seller on M-Pesa. Then tell the staff or rider. The parcel is handed over once the seller confirms." States: expected; you say you have paid, waiting for the seller; confirmed by the seller; the seller says it has not arrived; the seller let it go without payment. This page has no "I have paid" button: the staff or rider records it.

### E. When something is wrong

**E1. Report before you leave.** At the locker (press 9) or at the counter (staff do it with the recipient). Three choices: wrong parcel, empty, damaged. At the locker: put it back, close the door, take the case reference shown on the screen and sent by SMS. The door then stays shut as evidence. States: put back and closed; the recipient kept the parcel (the report still opens a case); the time to put it back has passed (E2); the locker has no network (it is saved here and sent later; the reference follows by SMS).

**E2. Report from the page.** For a delivered parcel: I did not get it; wrong or empty; damaged. For any other: I cannot collect; a question about payment; something else. A short description and up to a few photos. Main action: send. Result: the case reference in large type, and what happens next. States: a case is already open (show it); the time for putting the parcel back has passed, but the report is still taken; a photo is too large or did not upload (send without it). Never say a refund is certain.

**E3. My case.** The reference, status (Open, Being worked on, Waiting for you, Answered, Closed), each entry in order, what we need from the recipient, and a box to add a note or photo. Main action when it is waiting for them: answer. State: closed, with the outcome in one sentence.

## The SMS texts

Design one page with every text below, shown on a basic phone and on a smartphone. Rules:

- 160 characters at most, in one message. English is kept near 120 so that Swahili fits. Plain letters only: a curly quote or an emoji halves the space.
- The first word is always our name. We send from two sender names because we use two providers. Both are shown on the page (A6) and by USSD.
- Never a payment link. Never a link of any kind in a message with a code or an amount. One message only (M2) carries the tracking link.
- The code message says where, until when, and who to give it to.
- `[Name]` is our name, `*000#` our USSD number and `0700 000 000` our phone number, all to be decided. The count is for the sample shown, brackets included; a longer name uses more.

| # | When | Text (sample) | Count |
|---|---|---|---|
| M1 | Booked | [Name]: Njeri Fabrics is sending you 2 dresses. Parcel 4821 7093 44156. Did not order it? Dial *000# before it leaves. | 118 |
| M2 | Left the seller | [Name]: Parcel 44156 is on its way. Follow it: example.co.ke/t/8KQ2MX. We never ask for money by SMS. | 101 |
| M3 | Confirm the door address | [Name]: Is this right for parcel 44156? Blue gate, near Kapsoya Primary. Dial *000# to confirm or change it. | 108 |
| M4 | Rider is coming | [Name]: Brian is bringing parcel 44156 today by motorcycle. Your code is 482916. Give it only when you see the parcel. | 118 |
| M5 | Rider has changed | [Name]: Your rider for parcel 44156 is now Peter, not Brian. Your new code is 730258. The old code has stopped. | 111 |
| M6 | At a pickup point | [Name]: Collect parcel 44156 at Mama Njeri Shop, Section 9, by Fri 18:00. Code 482916. Give it only to shop staff. | 114 |
| M7 | In a locker | [Name]: Parcel 44156 is in the locker at Mega Plaza until Fri 18:00. Type your last 4 phone digits, then code 482916. | 117 |
| M8 | Code sent again | [Name]: Your code for parcel 44156 is 482916. We never call to ask for it. Help: 0700 000 000 | 93 |
| M9 | Someone else may collect | [Name]: Otieno Odhiambo may collect parcel 44156 with ID, your last 4 phone digits and your code. Wrong? 0700 000 000 | 117 |
| M10 | Reminder | [Name]: Parcel 44156 is still at Mama Njeri Shop. Last day is Fri, 18:00. Need more time? Dial *000# | 100 |
| M11 | More time given | [Name]: You now have until Mon 5 Jan, 18:00 to collect parcel 44156 at Mama Njeri Shop. Your code is the same. | 110 |
| M12 | We need your answer | [Name]: Mama Njeri Shop is full. May we take parcel 44156 to Section 9 Chemist? We wait for your yes. Dial *000# | 112 |
| M13 | Could not deliver | [Name]: We could not deliver parcel 44156 today: no answer to our calls. Dial *000# to choose what happens next. | 112 |
| M14 | The place is not working | [Name]: Mega Plaza locker is not working. Parcel 44156 is safe. Your days to collect are paused. We will SMS you. | 113 |
| M15 | Fee due | [Name]: KES 50 is due for more days, parcel 44156. Pay at the locker after you type your code. We never send pay links. | 119 |
| M16 | Checking payment | [Name]: We are checking your KES 50 payment for parcel 44156. Please do not pay again. We will SMS you. | 103 |
| M17 | Payment received | [Name]: We received KES 50 for parcel 44156. Type your code at the locker to open the door. | 91 |
| M18 | Refunded | [Name]: We sent back KES 50 for parcel 44156 the same way you paid. Questions? Call 0700 000 000 | 96 |
| M19 | Collected | [Name]: Parcel 44156 was collected at Mama Njeri Shop, 2 Jan 14:05, with your code. Not you? Call 0700 000 000 now. | 115 |
| M20 | Time has passed | [Name]: The time to collect parcel 44156 has passed. It goes back to Njeri Fabrics. Still want it? Call 0700 000 000 | 116 |
| M21 | Case opened | [Name]: We have your report about parcel 44156. Your case number is P3HX 8RTC. We will SMS you. Call 0700 000 000 | 113 |
| M22 | Refused before it left | [Name]: You refused parcel 44156 from Njeri Fabrics. It will not be sent. You owe nothing. | 90 |

A person can also text a keyword and get an answer: STATUS and the tracking number. A wrong keyword gets a list of what works.

## The USSD menus

Design each as the plain text screen a basic phone shows. Rules: 160 characters a screen, counting line breaks; three steps at most after dialling; one commit, at the last step; every flow ends with an SMS that confirms it. If the call drops before the last step, nothing has changed and dialling again carries on. The phone number that dials is the identity: a person sees only parcels sent to that number. If there is one parcel, skip the list.

**U0. Start.**

```text
[Name]
1 My code
2 Where is my parcel
3 Change delivery
4 More time to collect
5 I did not order this
6 Is this SMS real?
7 Help
8 Kiswahili
```

**U1. My code.** Step 2 is the list, if there are several.

```text
Which parcel?
1 44156 Njeri Fabrics
2 90215 Kamau Phones
3 77340 Asha Beauty
0 Back
```

```text
Code: 482916
Parcel 44156
Mama Njeri Shop, Section 9
Until Fri 18:00
Give it only to shop staff.
```

**U2. Where is my parcel.**

```text
Parcel 44156
At Mama Njeri Shop, Section 9
Open today 8:00-19:00
Collect by Fri 18:00
As of 14:05
```

**U3. Change delivery.** Opens the parcel that is waiting for an answer, so it needs no list. The screen depends on what is being asked: confirm the address, a new place, or try again.

```text
Parcel 44156. Bring it to:
Blue gate, near Kapsoya Primary?
1 Yes
2 Write a new landmark
3 Take it to Mama Njeri Shop
```

```text
Mama Njeri Shop is full. Take parcel 44156 to Section 9 Chemist, 200 m away, open to 20:00?
1 Yes
2 No, keep it waiting
3 Call me
```

**U4. More time.**

```text
Parcel 44156
Last day now: Fri 2 Jan
New last day: Mon 5 Jan
Cost: free
1 Yes, give me more time
2 No
```

**U5. I did not order this.**

```text
Parcel 44156 from Njeri Fabrics: 2 dresses.
Refuse it? It will be cancelled. This cannot be undone.
1 Yes, refuse it
2 No, I want it
```

**U6. Is this SMS real?**

```text
We last wrote to you today at 09:12 about parcel 44156.
Our SMS come only from [Name] and [Name2].
We never send payment links.
```

**U7. Help.**

```text
Call 0700 000 000, 8:00-20:00.
We can help with any step.
1 Call me back
0 Back
```

Also draw: no parcel for this number; the parcel has already left (U5); no more time can be given (U4); too late to change (U3); the choice typed is not on the list; the service is busy, nothing was changed; carry on where you stopped.

## What to hand back

For each page:

- Frames at 360 and 1280 with every state above that applies.
- The Ant components used, any token overrides, and an estimate of the page's weight.
- Any new component with its properties and states, and why an existing one would not do.
- The English copy, with strings marked for Swahili review.
- Questions for the backend: any field or answer the page needs that this prompt does not give.

For the locker: every prompt with its words, lamp and sound, and the print for the door. For SMS and USSD: every text in English and draft Swahili, with its character count.

Finish with one page showing how a person moves between SMS, page, USSD and locker, and one page showing the whole journey for someone with a basic phone who never opens a browser.

## Assumptions to confirm

These are not settled by the domain documents. Each is drawn as written until the owner says otherwise.

1. **The page never shows the code.** The documents allow SMS, USSD and support. They also let a seller see the code on the portal when both SMS providers fail, but the seller prompt says the seller never sees it. This prompt keeps the code away from both the page and the seller.
2. **One SMS carries the tracking link.** One rule says no payment links; another says templates carry no links at all. Here only M2 has a link, and never beside a code or an amount.
3. **Which ways of paying open a locker.** The decision says an unattended locker releases only on a payment that confirms in seconds. This prompt hides bank, PesaLink and crypto from a person at the locker, but lets them be used from the page beforehand. Is a transfer that was confirmed yesterday enough to open the door?
4. **Extra storage: free or paid.** One document gives a free extension by USSD where there is space; another has a storage extension payment. Both are drawn. The price, the length and the number of extensions are open.
5. **Who can ask for more time on the web page.** The state table names USSD and support only. The page is added here.
6. **Rider's name and photo.** The plan shows them to the recipient. The rule for the portal hides people of other organisations. This prompt shows the first name and photo to the recipient only.
7. **Naming another person to collect.** There is consent for it but no field for the person's name. A name and its status are needed. The basic-phone route is a call to us.
8. **The ID is looked at, not kept.** Staff confirm that they checked it. No number and no photo is stored.
9. **The time to report and put back.** The length of the dispute window is a setting with no value yet. A report from the page after that window opens a case but does not make the parcel Disputed.
10. **After a door that did not open.** The payment stays good. Whether the same code works again at once, or a new one is sent, must be fixed before the locker prompts are final.
11. **The locker screen size** (4 lines of 20 characters), key 9 for a problem, and lamps and buzzer. No hardware is chosen.
12. **A new pickup place is possible only while the parcel is on its way.** A parcel already at a point or in a locker cannot be redirected by the recipient.
13. **The new code when the rider changes.** Codes tied to a rider change with the rider. If the recipient's code does not change, M5 loses its last two sentences.
14. **"I did not refuse it" opens a case** (B3), and **"Call me" by USSD** (U3, U7) asks support to ring. Neither is in the documents.
15. **Our name, both sender names, the USSD number, the phone number and its hours, and the STATUS keyword.**
