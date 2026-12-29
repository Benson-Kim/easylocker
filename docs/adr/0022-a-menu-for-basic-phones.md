# ADR 0022: A menu for basic phones, where the phone that calls is the proof

Status: accepted, 2026-12-29. No short code exists yet.

## Context

ADR 0008 makes USSD one of the channels over the same commands. A person without a browser needs it, and it is the one place where we do not have to ask who somebody is: the network says which phone calls.

## Decision

- `apps/ussd` is a web server of its own beside the API, with the same database and commands. A flood of calls does not take the pages down, and the other way round.
- The company that carries the calls is behind a port (`Gateway`). The first is Africa's Talking, which we need for SMS anyway. It signs nothing. The address holds a secret, and `USSD_FROM` names the networks its calls come from. Outside development the server does not start without both.
- **Whoever learns that secret can call in the name of any phone.** So nothing that such a caller could take a parcel or money with is on a screen: no code, no name or number of the recipient, no address, not what is in the parcel and not what a buyer still has to pay. The names of the seller and of the shop are there, because without them nobody knows which parcel is meant. A code goes by SMS to the phone on file and never onto the screen, also when both SMS providers are down. What the menu does for a seller is told by SMS to everybody who may answer for them. With the secret somebody could still refuse parcels for others. Each refusal is told by SMS to the recipient, and is one more reason to change the secret at once when calls are there that nobody made.
- What is typed behind the short code is dropped. A link on a web page can dial for somebody, and would otherwise answer for them in one tap.
- State is on the server (`ussd_session`). A step that was heard before gets the screen it got then. A step that comes late, or after one that is missing, chooses nothing. One call has one effect, in the transaction that marks it.
- The first screen says nothing about anybody. Phones are shared and borrowed, and numbers are given to other people.
- What cannot be undone or lets goods go, a refusal and "the money came", is behind two switches. Both are off until a real short code has shown that nobody can set the number. Two people switch them on, one is enough to switch them off.
- An unusual number of calls or of such answers is told to staff and closes nothing.
- A refusal cannot be undone, so the screen says that before anybody answers, and the reason they choose is the yes. More steps would lose people: each one is another chance for the call to drop.
- A call is bound to the phone that began it. The role of a seller's person is looked up again with each step.
- What a menu cannot know is not asked for: no PIN and no password, because people must never learn to type one for us.

## What only a real short code can show

| What | Assumed | Confirm |
|---|---|---|
| Fields `sessionId`, `phoneNumber`, `text` and answers with `CON` and `END` | Help pages and public samples; the reference pages could not be opened | One call in the sandbox and one on each network |
| `text` repeats everything typed, joined by `*` | The same | The same, with a repeat and a dropped call |
| The number comes in full, as `+254…`, on every network | The same | One call from each network. A masked number makes the menu useless there |
| Nobody but the network can set the number | Assumed | Ask the gateway how it gets the number, and whether callers from abroad are carried |
| Which addresses the calls come from | Unknown | Ask, then set `USSD_FROM` |
| How long a call and an answer may take | Help pages: 180 seconds in all; 30 seconds to answer on Safaricom and Equitel, 60 on Airtel; we have 10 to 15 seconds on Airtel | Time the slowest screen on each network |
| 160 letters on Safaricom, 184 on Airtel | Help pages | The longest screen on two basic phones |
| Who pays for a call | Unknown | The contract. The first screen has to say it when the caller pays |
