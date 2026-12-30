# Decisions taken by the integrator for the owner

The owner said "take the best decisions" on 2026-12-25, and accepted rows 16 to 25 the same day and rows 28 to 46 on 2026-12-27. Rows 26 and 27 are proposed. Each is built as one rule or setting so it can be changed. Say so to reverse any of them.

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
| 16 | A parcel collected just before its cancellation arrives | The refund stands, a case opens at once, the holder is recorded and the parcel comes back free | Nobody should pay for a race between two messages |
| 17 | A locker or point out of use for more than 24 hours with parcels inside | Two staff may record "taken out by staff"; the recipient chooses another place, else it goes back free | Today the only exits are a false damage report or "lost" |
| 18 | A parcel that is waiting is refused, sent back or redirected | All three allowed; a refusal ends the wait at once; a redirect needs the recipient's yes | A known refusal should not hold a place for days |
| 19 | A wrong phone number found after the last leg started | Support only, at the seller's signed-in request; the new number confirms; always a new code | A changed number can steal a parcel |
| 20 | A rider is silent with parcels | Alarm 4 hours past the planned time, support calls, a case for every parcel the next day; operations may move parcels with two approvals | Somebody must own the silence |
| 21 | The buyer says they paid and the seller does not answer | Remind at 5 minutes, tell the buyer to wait or leave at 15 with the deadline paused, support calls at 24 hours; never released on the buyer's word | A buyer's claim is not proof |
| 22 | Nobody can run a seller's account | Operations may add an administrator after identity and business papers, with a second person and 48 hours' notice to the old number | Slow enough to stop a takeover |
| 23 | Recording a delivery with no valid code | Two people | One person could otherwise turn a refusal into a delivery |
| 24 | A point's only phone is dead | No hand-over on paper; support releases with two people | Proof stays a code (ADR 0006) |
| 25 | An arrival the server hears of days later | The recipient gets at least 24 opening hours from the moment they are told | They cannot collect what they have not heard of |
| 26 | The seller never answers a claim that a buyer paid | Seven days after support took over, the time to collect goes on and the parcel can go back. Nobody releases it, not even two people. *Proposed 2026-12-27* | A message on the buyer's phone can be made up. Row 21 stays whole |
| 27 | The buyer paid and the parcel went back, was cancelled or was lost | It stays an open matter between seller and buyer: 24 hours for the seller, then support, until support writes down how it ended. *Proposed 2026-12-27* | We never hold the money, so we can only record it and chase it |
| 28 | Which failed visits use up a buyer's tries | Not those that were unsafe, and not those where the buyer had paid and the seller did not answer. Visits within 4 hours are one. After 3 visits of that kind our staff may send it back | A buyer should not lose a parcel for what others did, and no parcel should ride for ever |
| 29 | Where a buyer pays the seller on delivery | To a till or to Pochi la Biashara, under the payee's name as the seller typed it. A PayBill and an ordinary personal number stay refused | Many small sellers have no till, and a payment to either is not reversed without the business agreeing |
| 30 | May a buyer look inside before paying | Yes, everybody, in front of the staff or rider, before paying and before giving the code. Only goods of a closed list that the seller marked as sealed at booking stay shut, and the buyer is told before they are sent. "Not what I ordered" is a refusal: the wait ends and it goes back | Money on delivery is hard to get back, so the look has to come first |
| 31 | The wrong parcel was handed over at a door | The rider may take it back within the same 30 minutes as a counter, with a report, and a photo once photos exist | A door should not be worse than a counter |
| 32 | A visit that was unsafe, or where the seller did not answer about a payment | Never uses up a try (row 28) | The buyer did nothing wrong |
| 33 | Who lets a seller in | Never the person who registered it. No parcel before approval. Clean checks approve by themselves once they are connected (row 11) | One person should not both bring in and let in |
| 34 | How many people it takes | One may stop something. Starting it, or giving somebody more power, takes two | A wrong stop costs an hour, a wrong start can cost everything |
| 35 | Refunds above KES 1,000 | A second person | Small ones should be fast |
| 36 | A recipient cannot get their code | Support never reads a code aloud. Two people release the parcel instead | A code that is spoken can be overheard or asked for by a thief |
| 37 | A rider's visit that failed | Paid when the rider did their part, also when it was unsafe or the seller did not answer | Otherwise riders take risks or write down what is not true |
| 38 | Where riders were | Exact positions for 90 days, then only time and area. A lawyer looks at it first | Long enough for a dispute, and no longer |
| 39 | A rider whose work is paused | A person hears them within 24 hours | It is their income |
| 40 | A dispatcher who also rides | May give jobs to themselves, and it is recorded | Small carriers have one person for both |
| 41 | A silent rider | May name a person to call, used only for that | Somebody should look for them |
| 42 | Staff of a shop | The shop's owner adds them | They know who works there |
| 43 | More time to collect | Free during the test | We want to learn how often people need it |
| 44 | When a parcel will arrive | An expected day is shown and never promised | A promise we cannot keep costs more trust than none |
| 45 | The message "on its way" | Has no link | People learn to distrust links in messages, and thieves send them |
| 46 | Doors for customers | Only after pickup points work | One thing at a time |
| 47 | How row 19 works | The seller says yes in their own account, two of our staff agree, the earlier number is told at once and can stop it, and the new code goes out after 2 hours of daytime. The new number does not read a code to us to confirm itself: we tell people never to read a code to anybody. *Proposed 2026-12-29* | One person, or one side, could otherwise take a parcel |
| 48 | Our staff write that a recipient has the parcel, and no device recorded it | The recipient is told, also at a number that was changed, and has 24 hours in which support answers to say that it is not so. Until then no claim ends and no money counts as settled. Afterwards they can still call. *Proposed 2026-12-29* | Otherwise two of our people could end a parcel without the buyer ever hearing of it |
| 49 | Somebody denies what we wrote, and nobody can find out who is right | Whoever denied it pays nothing on our word alone, and we look for the parcel. *Proposed 2026-12-29* | A record we made ourselves is not proof against somebody |
| 50 | How many people we need before the first real parcel | Three in support and three in operations. The home page counts them and says what cannot be decided with fewer. *Proposed 2026-12-30* | When two people wrote something and somebody says that it is wrong, a third decides. With two, nobody can |

Still the owner's alone: questions for a lawyer (courier licence and locker drops, data protection impact assessment 60 days before storing learned locations, crypto), who reviews the Swahili, first sellers and sites, and access to the Safaricom and tax authority checks.
