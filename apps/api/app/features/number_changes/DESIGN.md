# Changing the number of a recipient: design

States and guards: `docs/domain/state-machines.md`, section 20. Invariants I160 to I162. Owner decisions 19 and 47.

| Step | Route | Who |
|---|---|---|
| Correct it before it leaves | `POST /parcels/{id}/recipient-phone` (feature parcels) | Seller |
| Ask | `POST /parcels/{id}/recipient-phone-changes` | Seller, staff |
| Say yes or no | `POST /recipient-phone-changes/{id}/seller-answer` | Seller |
| Agree | `/approvals`, kind `change_recipient_phone` | Two of the staff |
| Start | `POST /recipient-phone-changes/{id}/start` | Staff |
| Stop | `POST /recipient-phone-changes/{id}/stop`, `POST /my-parcel/number-change/stop` | Staff for a caller; whoever has number and digits |
| Decide about an objection | `POST /recipient-phone-changes/{id}/decide` | A third person |
| Look at both numbers | `GET /parcels/{id}/recipient-phone-changes/{id}/numbers` | Staff. Recorded and counted |

## Choices

- **The number is written to the parcel at the end, not at the start.** Until then every message about the parcel still goes to the phone it had, and the new one learns nothing, not even the number of the parcel.
- **Codes stop at the start.** When the first number was typed wrong, a stranger has the code. An hour without a code costs the right person less than the parcel.
- **Stopping it is easy, starting it is not.** Number and digits are enough to object. Somebody can do that out of spite. Then a third person decides, and an objection counts once.
- **The seller's yes comes before the start.** They know their buyer. Without them nothing changes, and the earlier code goes on working.
- **The new number does not confirm itself with a code read to us.** We tell people never to do that. A second typing mistake shows when no code arrives, and is asked for again.
- **It locks the parcel first and the change after it**, as everything that moves a parcel does.

## Not covered

- Lockers: the code has to be confirmed dead by the controller first. None is fitted yet.
- The recipient's email, when the booking has one, is not written to: nothing sends email yet.
