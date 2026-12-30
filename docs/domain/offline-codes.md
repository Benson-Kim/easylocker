# Threat model: codes checked offline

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
| **Stolen device** | Revoking it ends its grants and issues new codes | Six digits are few: with the extracted key a thief finds a code from its verifier in seconds. Only the expiry and the revocation limit that |
| **Database read** | Codes encrypted, verifiers keyed, both under keys kept outside the database | With the keys as well, live codes are readable |
| **Member of staff** | No route shows a code; reasons are recorded; sends are limited; the address cannot be chosen | Staff who can change a recipient's phone can redirect a code. That change is audited on the parcel |
| **Seller** | Reaches the collect and return codes only | A seller who enters their own number as the recipient's receives both |
