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

| Case                                              | What the person sees                                                 | Proof                                 |
| ------------------------------------------------- | -------------------------------------------------------------------- | ------------------------------------- |
| Another customer's parcel is in the hand          | "This is another customer's parcel", its last five digits, no name   | another customer's parcel is refused  |
| Digits or code do not match                       | "These do not match" and how many tries are left. Never which        | a wrong code says only                |
| The last try is used                              | Locked, also after a restart                                         | the fifth wrong code locks it         |
| A call comes, or the app dies, after a right code | "Does Peter have the parcel?" before anything else                   | the app dies after the right code     |
| The code is used and the parcel is still here     | It stays on the list. Only this phone knows: call support            | the code was used                     |
| No check for this parcel on the phone             | Keep it. Nobody is asked to walk away to look for network            | no check on this phone                |
| Pay on delivery with no network                   | "Do not let them pay yet". The till is not shown                     | with no network the buyer is asked    |
| The buyer says they paid                          | A claim, kept once. Only the seller's answer brings the code's check | a claim is recorded once as said      |
| The job ends while the buyer types                | The page stays. It is said right after                               | a job that ends while the buyer types |
| Position refused, or not found                    | "Position not recorded". Nothing stops                               | a refused position does not stop      |
| Someone else is there, or the person has died     | Call from this app only. For a death no code is asked for            | `a5-else`, `a5-died`                  |

## Collect

| Case                                      | What the person sees                                        | Proof                                  |
| ----------------------------------------- | ----------------------------------------------------------- | -------------------------------------- |
| Too big or too heavy                      | "Do not take it yet". Nothing is recorded                   | a parcel that is too heavy             |
| No scale                                  | The weight stays empty                                      | without a scale                        |
| Not on the list, not paid, a first parcel | Do not take it, and what to tell the seller                 | `a4-other-rider`, `a4-fee`, `a4-first` |
| A parcel in the bag that is on no list    | Keep it apart and call. It is said that nothing is recorded | a parcel that is on no list here       |
| A torn label, a wrong digit               | Type the number. A wrong one is noticed before it is sent   | a camera that is refused               |
| The same label stays in view              | It counts once                                              | a label that is not ours is said once  |
| Camera refused, or taken away later       | Type the number, or open the settings. Coming back works    | the camera is allowed in the settings  |

## Could not deliver

| Case                         | What the person sees                                                      | Proof                                     |
| ---------------------------- | ------------------------------------------------------------------------- | ----------------------------------------- |
| Danger                       | One press from the door and from the wait. Written at once, nothing asked | not safe is one press                     |
| Danger on a full phone       | "Leave now" all the same, and that it is not saved yet                    | not safe on a full phone                  |
| Leaving before the wait ends | It counts as one try, and the reason stays on this phone                  | leaving early                             |
| Killed during the wait       | The wait goes on from the arrival                                         | the wait goes on after the app was killed |

## Differences from the drawings

| Drawing                                                        | Built                                                         | Why                                                     |
| -------------------------------------------------------------- | ------------------------------------------------------------- | ------------------------------------------------------- |
| Arrival and visit "Sent"                                       | "Saved on this phone"                                         | The server cannot take a visit                          |
| "3 tries left" at sign-in                                      | Left out                                                      | The server does not say how many                        |
| The full phone number at sign-in                               | Its last three digits                                         | A full number is not shown                              |
| "13 numbers under the bars"                                    | "Under the square"                                            | The printed label has a square code                     |
| The line about sending above the number pad                    | Left out while typing on a small screen or with large letters | The keys need the room, and the next page says it again |
| The fourth digit opens the next step                           | "Next", like "Check" after the sixth                          | A drop of rain could use up a try                       |
| "Hold the phone, they type" in the bar                         | Above the number pad, larger                                  | It was the smallest text and the most important one     |
| Copy button beside a reference                                 | Left out                                                      | It is read out by phone; one package less               |
| Free space, name of the phone                                  | Left out                                                      | Nothing is done with them                               |
| "Not a failed try by anyone"                                   | Every try counts                                              | The server counts each one                              |
| "In the order we suggest", ambulance number, months of keeping | Left out or "ask support"                                     | Not decided yet                                         |
| Photos                                                         | "The app cannot send photos yet"                              | There is no way to send one                             |
