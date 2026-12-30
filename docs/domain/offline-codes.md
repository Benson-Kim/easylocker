# Threat model: codes checked offline

## Which codes a device has

A device asks for its codes: `POST /device-grants`, signed by the device with the purpose `grants`. It names the last message it applied and gets the signed messages after that one, oldest first. It asks again with the new number until none comes. That confirms them, and the codes are then `ARMED`. A lost answer comes again byte for byte.

It should ask after every sync, when the app opens, when the network comes back, and every half minute while a buyer waits for a payment to be confirmed.

| Device of | Code | From when |
|---|---|---|
| A rider | Collect | The leg is given to the rider (`POST /parcels/{id}/rider`) |
| A rider | Hand-over at a door | The last leg is the next one and is theirs, or they have the parcel |
| A rider, a point, a desk or a hub | Return to the seller | They have the parcel and a way back is planned; a rider also when that leg is theirs |
| A point or desk | Hand-over | The parcel is on its last leg to this place, so before it arrives, and while it waits there |
| A hub | None but a return | |
| A locker's controller, a device of operations | None yet | No compartment is fitted |

The recipient of a parcel to a point or a locker is sent the code when the parcel was reported there, and not before: a code that comes days early is lost, and sends people to a shop for nothing. The shop's phone has what it checks the code with ahead of time, so it works also when the shop has no network by then. Nobody can have the code sent early (`not_there_yet`). A parcel that does not arrive is a task for support, and nothing is sent. At a door the recipient hears while the parcel is on its last leg.

A shop takes a parcel from its seller without a code, so it is sent none for that. With pay on delivery the recipient's code stays on the server until the seller confirmed or waived the payment. A phone without it cannot let the parcel go, also when it is offline.

A device is told to forget a code when it was used, replaced, revoked, locked or has expired, and when the parcel is no longer coming to it: it was given to another rider or goes back. In the last case the code still opens elsewhere, and the device can be sent it again. Until it hears of this it can still check the code; the server then judges the event.

A rider gives parcels to a colleague of the same organisation with `POST /device-hand-ons`: the colleague's number and the parcels. The colleague is sent one code for all of them and how many they are, counts them and says the code. The giver's phone is armed for exactly these, and records a hand-off for each, with or without network. The code works for `grants.hand_on_minutes` (120), because whoever types it says that the colleague has the parcels. Asking again ends the code from before. A number that is no colleague's gets one answer whoever it belongs to, and can be tried ten times an hour.

Suspending a device stops new codes and leaves those it has, unless it is in the wrong hands: lost, stolen, used for a theft, or with somebody whose work ended. Then it is as for a revoked one. Revoking it, or approving its replacement, ends every live code it was ever sent, also one it was told to forget. The holders are sent new codes, and the other devices of the place get those the next time they ask.

## What it holds, and the threats

What a device holds: for each grant a verifier, `HMAC(device key, grant terms, code)`, its window, its try limit and the hand-off it allows, in a batch signed by the platform. It never holds a code.

| Threat | What stops it | What remains |
|---|---|---|
| **Guessing on a device** | Try limit per grant, counted on the device through restarts, and again on the server when it syncs | About tries × (devices + 1) × codes with a wrong try per hand-off, and one code more for each time a person was checked. A stolen phone that stays offline adds its tries on each code it was sent |
| **Guessing online** | Limit per grant in its row; limits per parcel, location and source over a window | One device can use up a location's limit and make others wait |
| **Replay of a used code** | Device keeps used grants; the server consumes once, under one `handover_id` | Two offline devices can each accept it once. The second event is a conflict |
| **Replay or change of a batch** | Signature over the device id, number and content; numbers only rise | A device kept offline misses revocations until the grant expires |
| **Revoked code offline** (C32) | The window inside the signed batch, at most `grants.offline_cap_hours` | Accepted until then. Recorded as `used_after_closing`; a newer code is revoked |
| **Clock rolled back** | The server judges by its own receipt time and the device's sequence, with `custody.clock_skew_minutes` allowed | The device may open. The event is then refused or flagged |
| **Cloned device** | Keys in hardware where there is any; a clone's events reuse sequence numbers and break the hash chain | A clone that never syncs is not seen |
| **Release before the seller was paid** | The device is not sent the code until the seller answered; the server refuses the event as well | Nothing |
| **Asking for the codes of another device** | The request is signed with the device's own key; messages are made for one device and signed | |
| **Stolen device** | Revoking it ends its grants and issues new codes | Six digits are few: with the extracted key a thief finds a code from its verifier in seconds. Only the expiry and the revocation limit that |
| **Database read** | Codes encrypted, verifiers keyed, both under keys kept outside the database | With the keys as well, live codes are readable |
| **Member of staff** | No route shows a code; reasons are recorded; sends are limited; the address cannot be chosen; the list of messages shows no code | Staff who can change a recipient's phone can redirect a code. That change is audited on the parcel |
| **Seller** | Reaches the collect and return codes only | A seller who enters their own number as the recipient's receives both |
