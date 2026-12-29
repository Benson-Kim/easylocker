# Rider and shop screens: what can go wrong, and what the person sees

One line per case that is not the normal path. The last column names the test or the state in the preview (`npm run preview`, then the name). Tests are in `src/rider/*.test.tsx`, and those of a shop in `src/shop/*.test.tsx`, unless another file is named.

## Every screen

| Case                                                 | What the person sees                                                                                          | Proof                                                           |
| ---------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------- |
| The app is killed before a press is stored           | Nothing happened. The step is there again                                                                     | `offline/crash.test.ts`                                         |
| Killed after it is stored, before the screen changes | The next start shows the stored result                                                                        | the app dies after the right code                               |
| The same press twice                                 | One record                                                                                                    | two quick presses on arrival                                    |
| The phone is full                                    | "Not saved", never a success. The same press works later                                                      | an arrival that the full phone cannot keep, `a5-not-saved`      |
| The phone's back button                              | What the arrow does. Where there is no arrow, nothing is lost and nothing happens                             | the phone's back button                                         |
| Midnight, or a clock put right, while waiting        | The wait goes on. A time from another day says its day                                                        | `work/visits.test.ts`, `i18n/messages.test.ts`                  |
| The clock is ahead                                   | A red line on every page. Fix it before the next parcel                                                       | a clock that is ahead                                           |
| Network goes or comes back in the middle             | The line on top changes. The step stays                                                                       | with no network it works the same                               |
| The server has no such operation                     | "Not available yet" and whom to ask. No made-up data                                                          | with a server that has no job list                              |
| Asked, and no answer came                            | "We do not know yet", never yes or no                                                                         | an offer whose answer never came                                |
| The phone was stopped, copied or damaged             | One page: stop, keep the phone, call. Help still opens                                                        | a server that knows more, `s3-stop`, `s3-revoked`, `s3-damaged` |
| The phone is paused                                  | It records, checks no code, and Today says so                                                                 | `a2-paused`, `a5-not-active`                                    |
| Battery at 10% or less                               | What to send and what to write down. Once, and never in the middle of a hand-over                             | a nearly empty battery                                          |
| A small phone (640 high) or letters at 200%          | Every key and what was typed are in view together, without scrolling. Pages scroll, and the main button stays | `preview/measured.test.ts`, in a real browser                   |

## Sign in, pair, start

| Case                                       | What the person sees                                                                  | Proof                                |
| ------------------------------------------ | ------------------------------------------------------------------------------------- | ------------------------------------ |
| Wrong, old, unknown or blocked: one answer | "This code does not work". Nothing says whether a number is known                     | `server/server.test.ts`              |
| Phone and SIM were taken                   | Call from any phone. No sign-in is needed                                             | `s1-taken`                           |
| The answer to pairing is lost              | "We do not know yet". Trying again cannot pair twice                                  | `server/server.test.ts`              |
| A second phone                             | Someone has to approve it                                                             | `startNotice.test.ts`, `s2-waits`    |
| Someone else signs in on this phone        | It is another person's work phone                                                     | a second person cannot work          |
| The key is lost                            | How many records are here and safe. Pair again and go on working; the bag stays known | a phone that lost its key            |
| The server cannot take the old records yet | "12 older records are still here" on every page, and never "All sent"                 | a phone that lost its key, `s3-left` |
| Someone else pairs a phone after a loss    | They see nothing of what the person before them held                                  | `work/parcelBook.test.ts`            |
| Secure storage does not answer             | Try again. Never "pair"                                                               | secure storage that does not answer  |

## Hand over

| Case                                               | What the person sees                                                                                                                              | Proof                                                                          |
| -------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| Another customer's parcel is in the hand           | "This is another customer's parcel", its last five digits, no name                                                                                | another customer's parcel is refused                                           |
| Digits or code do not match                        | "These do not match" and how many tries are left. Never which                                                                                     | a wrong code says only                                                         |
| The last try is used                               | Locked, also after a restart                                                                                                                      | the fifth wrong code locks it                                                  |
| A call comes, or the app dies, after a right code  | "Does Peter have the parcel?" before anything else                                                                                                | the app dies after the right code                                              |
| The code is used and the parcel is still here      | It stays on the list. Only this phone knows: call support                                                                                         | the code was used                                                              |
| No check for this parcel on the phone              | Keep it. Nobody is asked to walk away to look for network                                                                                         | no check on this phone                                                         |
| Pay on delivery with no network                    | "Do not let them pay yet". The till is not shown                                                                                                  | with no network the buyer is asked                                             |
| The buyer says they paid                           | A claim, kept once. Only the seller's answer brings the code's check                                                                              | a claim is recorded once as said                                               |
| It is not what they ordered                        | They may open it before they pay and before the code. Then one press: the parcel stays with the rider and goes back. The words stay on this phone | not what they ordered                                                          |
| The seller sealed it at booking                    | It stays closed until the code is right                                                                                                           | `a5-look-sealed`                                                               |
| The answer came after a long wait                  | The parcel is scanned once more, because it may be another one by now                                                                             | after a long wait                                                              |
| The job ends while the buyer types                 | The page stays. It is said right after                                                                                                            | a job that ends while the buyer types                                          |
| The server gives no number to call                 | No call is asked for and none is counted. The wait and the position are the evidence. "Call support" is a link, not a duty                        | nobody answered opens after the wait alone                                     |
| Between two stops, on a break, with the app closed | No position is read. The app has no service and no permission that would allow it                                                                 | a position is looked for from opening a stop, `plugins/androidProject.test.ts` |
| Position refused, or not found                     | "Position not recorded". Nothing stops                                                                                                            | a refused position does not stop                                               |
| Someone else is there, or the person has died      | Call from this app only. For a death no code is asked for                                                                                         | `a5-else`, `a5-died`                                                           |

## After the hand-over

| Case                                          | What the person sees                                                                                          | Proof                                    |
| --------------------------------------------- | ------------------------------------------------------------------------------------------------------------- | ---------------------------------------- |
| The buyer says at the door that it is wrong   | Within half an hour it is scanned back and is on record with the rider again                                  | the buyer gives it back at the door      |
| The server cannot take that record yet        | The app does not offer it. Leave it with the buyer, and call support together                                 | where the server cannot take that record |
| Another parcel is held in front of the camera | Nothing is recorded, and the question is asked again                                                          | the buyer gives it back at the door      |
| A parcel that came back                       | "Came back. Do not deliver it". It can only be handed in, and on a trip it is left over                       | the same test, `known-back`              |
| Later than half an hour                       | This phone cannot do it. Support can                                                                          | half an hour after the hand-over         |
| A phone dies                                  | Before it happens: what to do, and a list to copy with the last five digits only. A door never works on paper | `dead-rider`, before the phone dies      |

## Collect

| Case                                                  | What the person sees                                        | Proof                                  |
| ----------------------------------------------------- | ----------------------------------------------------------- | -------------------------------------- |
| It looks bigger than booked, or the rider is not sure | Only then a tape and a scale                                | a parcel that looks bigger             |
| Too big or too heavy                                  | "Do not take it yet". Nothing is recorded                   | a parcel that is too heavy             |
| No scale                                              | The weight stays empty                                      | without a scale                        |
| Not on the list, not paid, a first parcel             | Do not take it, and what to tell the seller                 | `a4-other-rider`, `a4-fee`, `a4-first` |
| A parcel in the bag that is on no list                | Keep it apart and call. It is said that nothing is recorded | a parcel that is on no list here       |
| A torn label, a wrong digit                           | Type the number. A wrong one is noticed before it is sent   | a camera that is refused               |
| The same label stays in view                          | It counts once                                              | a label that is not ours is said once  |
| Camera refused, or taken away later                   | Type the number, or open the settings. Coming back works    | the camera is allowed in the settings  |

## Could not deliver

| Case                             | What the person sees                                                                                                                                                     | Proof                                           |
| -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------- |
| Danger                           | One press from the door and from the wait. Written at once, nothing asked                                                                                                | not safe is one press                           |
| Danger, robbed or an accident    | The records that wait are sent without a pause, and a person is told by a request that goes past them. The page says who knows: our office, or nobody yet                | not safe tells a person, robbed with no network |
| The server cannot raise an alarm | "Nobody has been told yet", and whom to call. Also when the record itself was sent, because nobody looks at it by itself                                                 | with a server that cannot raise an alarm        |
| Danger on a full phone           | "Leave now" all the same, and that it is not saved yet                                                                                                                   | not safe on a full phone                        |
| Leaving before the wait ends     | "You left early. It is kept on this phone." No record is written, because the server has no such reason and "nobody answered" would be untrue. The list shows the reason | leaving early because of rain                   |
| Killed during the wait           | The wait goes on from the arrival                                                                                                                                        | the wait goes on after the app was killed       |

## What a task costs

Presses and typed digits, counted from Today until the next task can start. The digits of the other person are included: 6 for a code, 4 for the end of a phone number. `src/rider/effort.test.tsx` fails when a task needs more than the last column, and so do the tests of the three tasks of a shop.

| Task                                             | Before           | Now              | What went away                                                                                       |
| ------------------------------------------------ | ---------------- | ---------------- | ---------------------------------------------------------------------------------------------------- |
| Collect a parcel whose booking the phone knows   | 12 and 13 digits | 5 and 6 digits   | A tape and a scale when nothing is in doubt, two ticks, one page. A picture of a known thing instead |
| Deliver, nothing to pay, from the list           | 10 and 10 digits | 9 and 10 digits  | "You are here", unless the pin is far or the place is closed                                         |
| The same, when the parcel was scanned from Today | 11 and 10 digits | 8 and 10 digits  | The second scan of the same parcel within three minutes                                              |
| Deliver, the buyer pays the seller               | 12 and 10 digits | 12 and 10 digits | Nothing. The buyer may now open the parcel first                                                     |
| Nobody answers                                   | 17               | 8                | Three calls that could only reach support                                                            |
| End the day with nothing left                    | 5                | 5                | Nothing                                                                                              |

The tasks of a shop, against the steps on the drawings:

| Task                                               | Drawn                      | Now                      | Why                                                                                                                    |
| -------------------------------------------------- | -------------------------- | ------------------------ | ---------------------------------------------------------------------------------------------------------------------- |
| Take three parcels in and put them on one shelf    | 8, 3 scans                 | 4, 4 scans               | The rider's square is a scan more and says who gives. No page to check what was just scanned, and one shelf for all    |
| Hand over a parcel that was scanned on its shelf   | 5, 10 digits, 1 scan       | 7, 10 digits, 1 scan     | Two more on purpose: "Next" after the digits, as at the door, and "Peter has it", because a right code moves no parcel |
| The same, found by the last five digits            | 5, 15 digits, no scan      | 8, 15 digits, 1 scan     | The same two, and the scan that keeps the wrong box from going out with the right code                                 |
| End the day when one shelf changed and it is right | Every shelf, every evening | 5, 1 digit for the shelf | Shelves where nothing happened are left alone                                                                          |

The scan before the code stays. It is what keeps the wrong box from being given with the right code.

## Several trips in one day

A trip is one load from a hub and the stops it serves. What is loaded and what is done comes from the records of this phone. No press begins or ends a trip. `src/rider/trips.ts` has the rules.

| Case                                                   | What the person sees                                                                                                       | Proof                                        |
| ------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------- |
| The day begins, or a trip is under way                 | "Now: trip 1 of 3" and "Next: trip 2" with its parcels, stops, hub and time, from the first minute on                      | the trip that is ridden and the next one     |
| Back at the hub                                        | One page. What is still in the bag comes first, then "Load trip 2". The trip begins with the first parcel                  | back at the hub                              |
| A parcel is left over from trip one                    | Hand it in, or let it ride along. It never makes trip two look begun, and it is asked about again                          | a parcel from the first trip rides along     |
| Not all of the load is scanned                         | How many stay at the hub, their last five digits, and the hub's next square                                                | what is not scanned stays at the hub         |
| The load does not fit the box                          | "It fits", "it just fits" or "more than your box holds", as planned. Without a plan the app says that nobody worked it out | `trip-too-much`, `hub-load-unknown`          |
| A trip comes while the phone is offline                | "Trip 2 is new", as soon as there is network, also after a restart, until it is read                                       | a trip that comes while the phone is offline |
| A trip changes while the phone is offline              | How many parcels came and went. If none, look at the stops and the time                                                    | a trip that was changed                      |
| A trip is cancelled while the phone is offline         | Do not load it. What is in the bag already goes back to the hub. A trip that is no longer sent counts as cancelled         | a trip that is cancelled                     |
| All stops of a trip went to someone else               | There is nothing to load, and the one after it is next                                                                     | a trip that lost all its stops               |
| No network                                             | The day as it was last heard, with its time                                                                                | without network the day is still there       |
| The next load is taken before the first trip has ended | It is possible, and the page says how many stops are still open                                                            | `trip-next`                                  |
| The rider stops early and trip two is not started      | "1 trip is not started", with a way to give it back. Where that is not possible: nobody has been told, call                | a rider who stops early, where a trip cannot |
| A stop is closed on arrival                            | Three presses. It is on record, the trip goes on, and the parcel is left over at the end                                   | a stop that is closed on arrival             |
| The server plans no trips                              | One list of jobs, as before                                                                                                | all other tests of the rider                 |

## At a shop: who is on duty

One phone, several people. The name decides whose press a record was. It stays on the phone, because the server has no place for it yet.

| Case                                                  | What the person sees                                                                                          | Proof                                  |
| ----------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- | -------------------------------------- |
| Nobody touched the phone for half an hour             | "Who serves now?" They tap a name. There is no button that only says "still me", because it is pressed unread | after half an hour without a touch     |
| The person went home and the next one takes the phone | The same question, also between the right code and the hand. Then "Does Peter have the parcel?"               | the same test                          |
| A new day, or a clock that was moved                  | The same question. Nobody inherits yesterday's name                                                           | nobody inherits the name               |
| Two people with one name                              | The end of the number they signed in with stands beside the name                                              | two people with one name               |
| Someone only wants to look                            | "I only look": everything can be read, and the first step that makes a record asks for a name                 | who only looks                         |
| A new person without network                          | Those from before can take over. A new one needs network                                                      | without network nobody new             |
| Someone who does not work at this shop signs in       | "You are not on this shop's list", and nobody is on duty in their name                                        | someone who does not work at this shop |
| Someone leaves the job                                | They take their name off the phone. What they recorded stays                                                  | a person who leaves the shop           |
| A wrong person taps a right name on purpose           | Nothing stops it: a PIN for each change is a decision for the owner                                           |                                        |

## At a shop: parcels that come and go

A rider and a shop show each other a square code. It holds who they are, a number for the hand-off and the parcels. It proves nothing: it saves typing, and gives both records the same number, so that the server can put the two halves together.

| Case                                                   | What the person sees                                                                      | Proof                                                    |
| ------------------------------------------------------ | ----------------------------------------------------------------------------------------- | -------------------------------------------------------- |
| Large letters leave no room for the whole square       | "Show it on the whole screen" stands in its place, because no camera reads half a square  | the square can have the whole screen, `pb3-square-large` |
| The rider offers three and brings two                  | Only what was scanned is on record. The third stays with the rider                        | only what was scanned                                    |
| A parcel for another shop                              | "Do not take it", and where it goes                                                       | the same test                                            |
| One is damaged                                         | It is taken off before the press. The app cannot record damage: call support first        | one parcel is taken off                                  |
| Scanned twice, or already here                         | "You have this one already". Nothing changes                                              | only what was scanned                                    |
| The rider's phone is off                               | Someone met before is chosen by name. A stranger cannot be named: paper and support       | without the rider's phone                                |
| Killed after the record and before the shelf           | The parcel is here, with "No shelf yet"                                                   | closed between the record                                |
| The phone is full in the middle                        | "The phone is full". The same press goes on where it stopped, and writes each parcel once | a full phone takes nothing in                            |
| The shop shows its square and the rider walks away     | Nothing is on record, and the page says so                                                | a rider takes a parcel                                   |
| The rider took fewer than were offered                 | Their square says which. The rest stays here                                              | `pb3-given`                                              |
| Given while the rider's phone is off                   | "Given, not confirmed". Until their record comes the parcels are on record with the shop  | with the rider's phone off                               |
| A parcel that a customer waits for is given to a rider | It is asked about first                                                                   | a parcel that a customer waits for                       |
| Two riders want to pass a parcel on                    | Not possible yet, and where it can be done                                                | two riders are told                                      |
| A label on the shelf that is on no list                | Keep it apart and call, never "receive it now"                                            | a label that is on no list                               |
| Two phones at one shop                                 | "Parcels taken in on another phone can be missing here"                                   | `pa5-own`                                                |

## At a shop: customers

| Case                                                | What the person sees                                                                                        | Proof                               |
| --------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- | ----------------------------------- |
| The customer looks for an SMS and others wait       | On hold, from every step. The first moment counts. What was typed is not kept                               | a customer who looks for the code   |
| The customer walks away                             | One press puts the parcel back on the shelf. Nothing is recorded                                            | a customer on hold who walked away  |
| The wrong parcel is taken from the shelf            | Seen by the scan, before any code                                                                           | another parcel in the hand          |
| It is not on its shelf                              | Where to look, then "noted on this phone". It is asked about again tonight. The shop still has it on record | a parcel that is not on its shelf   |
| Someone else collects                               | With the digits and the code it is fine. Without them never. Whom the buyer named needs the server          | `pb1-else`, `pb1-named`             |
| The buyer pays the seller and the answer takes long | On hold. Only the seller's answer brings the code's check                                                   | the buyer pays the seller           |
| They do not want it                                 | Their reason, no delivery, and the shelf "Leaves"                                                           | they do not want it                 |
| Something is wrong after the hand-over              | Within half an hour it is scanned back in, and is on record here again. Kept apart from the others          | something is wrong after            |
| Later than that                                     | This phone cannot do it. Support can                                                                        | half an hour later                  |
| No case can be opened from here                     | "Call support now, while they are here". Nobody is told that a case is open                                 | where the server cannot open a case |

## At a shop: the end of the day

Only shelves where something came, went or was missing are looked at. Every shelf is asked for about once a week, on a quiet day, and that can be refused. The rules are in `src/shop/closing.ts`.

| Case                                              | What the person sees                                                     | Proof                                 |
| ------------------------------------------------- | ------------------------------------------------------------------------ | ------------------------------------- |
| The number is not the one on the list             | "Count once more", without saying what the list has                      | one fewer                             |
| Still fewer                                       | The last five digits of each. What is not ticked is missing              | one fewer                             |
| Still more                                        | Scan them. One from another shelf is put right, a stranger is kept apart | one more                              |
| The number is right and a parcel is the wrong one | One parcel is looked at by its number, another one each day              | the number is right                   |
| A parcel without a shelf                          | "Not on a shelf yet" is counted like a shelf                             | a parcel that nobody has put anywhere |
| Nothing changed                                   | There is nothing to count                                                | `pe-none`                             |
| Killed while counting                             | The day is not closed. The count begins again                            | closed in the middle of counting      |

## Differences from the drawings

| Drawing                                                        | Built                                                         | Why                                                                                                              |
| -------------------------------------------------------------- | ------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| Arrival and visit "Sent"                                       | "Saved on this phone"                                         | The server cannot take a visit                                                                                   |
| "3 tries left" at sign-in                                      | Left out                                                      | The server does not say how many                                                                                 |
| The full phone number at sign-in                               | Its last three digits                                         | A full number is not shown                                                                                       |
| "13 numbers under the bars"                                    | "Under the square"                                            | The printed label has a square code                                                                              |
| The line about sending above the number pad                    | Left out while typing on a small screen or with large letters | The keys need the room, and the next page says it again                                                          |
| The fourth digit opens the next step                           | "Next", like "Check" after the sixth                          | A drop of rain could use up a try                                                                                |
| "Hold the phone, they type" in the bar                         | Above the number pad, larger                                  | It was the smallest text and the most important one                                                              |
| Copy button beside a reference                                 | Left out                                                      | It is read out by phone; one package less                                                                        |
| Free space, name of the phone                                  | Left out                                                      | Nothing is done with them                                                                                        |
| "Not a failed try by anyone"                                   | Every try counts                                              | The server counts each one                                                                                       |
| "In the order we suggest", ambulance number, months of keeping | Left out or "ask support"                                     | Not decided yet                                                                                                  |
| Measuring first, for each parcel                               | A picture to compare with; a tape only in doubt               | Measuring is unpaid work, and most parcels are what was booked                                                   |
| "Call Peter" and three calls                                   | Only with a number from the server                            | Until then every call would reach the same few people at support                                                 |
| "This try does not count" when it rains                        | "Kept on this phone", and nothing recorded                    | The server knows no such reason                                                                                  |
| Paying before the parcel is seen                               | Looking, then paying, then the code                           | Decided by the owner on 27 December 2026                                                                         |
| Photos                                                         | "The app cannot send photos yet"                              | There is no way to send one                                                                                      |
| "The shop answers for them"                                    | "On record they are at this shop", and whom to call           | What the words mean is not decided yet                                                                           |
| "Stay as Mary Akoth" as the main button                        | Everyone taps a name, also the one from before                | A button that only confirms is pressed without reading                                                           |
| Change with a PIN                                              | Left out                                                      | Not decided yet                                                                                                  |
| The rider's code, typed at the shop                            | Two square codes                                              | The server gives no such code. The squares need no typing and no network                                         |
| "Receive it now" for a parcel found on a shelf                 | Keep it apart and call                                        | Without its number for the server no record is possible                                                          |
| Find a customer by name                                        | By the last five digits, or by scanning                       | Names come only from the server, which does not give them to a shop yet. A name said aloud is heard by the queue |
| Every shelf, every evening                                     | Only where something changed                                  | Minutes that nobody pays, and counting where nothing happened finds little                                       |
| "33 parcels, step 2 of 3"                                      | The number on the list is not shown before counting           | A number that is known is written down without counting                                                          |
