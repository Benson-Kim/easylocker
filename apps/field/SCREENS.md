# Rider screens: what can go wrong, and what the person sees

One line per case that is not the normal path. The last column names the test or the state in the preview (`npm run preview`, then the name). Tests are in `src/rider/*.test.tsx` unless another file is named.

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

Presses and typed digits, counted from Today until the next task can start. The digits of the other person are included: 6 for a code, 4 for the end of a phone number. `src/rider/effort.test.tsx` fails when a task needs more than the last column.

| Task                                             | Before           | Now              | What went away                                                                                       |
| ------------------------------------------------ | ---------------- | ---------------- | ---------------------------------------------------------------------------------------------------- |
| Collect a parcel whose booking the phone knows   | 12 and 13 digits | 5 and 6 digits   | A tape and a scale when nothing is in doubt, two ticks, one page. A picture of a known thing instead |
| Deliver, nothing to pay, from the list           | 10 and 10 digits | 9 and 10 digits  | "You are here", unless the pin is far or the place is closed                                         |
| The same, when the parcel was scanned from Today | 11 and 10 digits | 8 and 10 digits  | The second scan of the same parcel within three minutes                                              |
| Deliver, the buyer pays the seller               | 12 and 10 digits | 12 and 10 digits | Nothing. The buyer may now open the parcel first                                                     |
| Nobody answers                                   | 17               | 8                | Three calls that could only reach support                                                            |
| End the day with nothing left                    | 5                | 5                | Nothing                                                                                              |

The scan before the code stays. It is what keeps the wrong box from being given with the right code.

## Differences from the drawings

| Drawing                                                        | Built                                                         | Why                                                              |
| -------------------------------------------------------------- | ------------------------------------------------------------- | ---------------------------------------------------------------- |
| Arrival and visit "Sent"                                       | "Saved on this phone"                                         | The server cannot take a visit                                   |
| "3 tries left" at sign-in                                      | Left out                                                      | The server does not say how many                                 |
| The full phone number at sign-in                               | Its last three digits                                         | A full number is not shown                                       |
| "13 numbers under the bars"                                    | "Under the square"                                            | The printed label has a square code                              |
| The line about sending above the number pad                    | Left out while typing on a small screen or with large letters | The keys need the room, and the next page says it again          |
| The fourth digit opens the next step                           | "Next", like "Check" after the sixth                          | A drop of rain could use up a try                                |
| "Hold the phone, they type" in the bar                         | Above the number pad, larger                                  | It was the smallest text and the most important one              |
| Copy button beside a reference                                 | Left out                                                      | It is read out by phone; one package less                        |
| Free space, name of the phone                                  | Left out                                                      | Nothing is done with them                                        |
| "Not a failed try by anyone"                                   | Every try counts                                              | The server counts each one                                       |
| "In the order we suggest", ambulance number, months of keeping | Left out or "ask support"                                     | Not decided yet                                                  |
| Measuring first, for each parcel                               | A picture to compare with; a tape only in doubt               | Measuring is unpaid work, and most parcels are what was booked   |
| "Call Peter" and three calls                                   | Only with a number from the server                            | Until then every call would reach the same few people at support |
| "This try does not count" when it rains                        | "Kept on this phone", and nothing recorded                    | The server knows no such reason                                  |
| Paying before the parcel is seen                               | Looking, then paying, then the code                           | Decided by the owner on 27 December 2026                         |
| Photos                                                         | "The app cannot send photos yet"                              | There is no way to send one                                      |
