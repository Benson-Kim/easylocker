# Canvas corrections and open questions

From building the web shell against the canvas. Paste the two lists into the design session. Where the canvas and the domain documents disagreed, the build followed the domain documents.

## Change these boards

1. **Payment status names.** "Requested" is the state `PENDING`; "Timed out" is `EXPIRED`. Keep the labels if they read well, but add a board for **Partly refunded**.
2. **Pay-on-delivery.** Add boards for **Disputed** and **Waived**. Remove "Unknown" here; it is not a pay-on-delivery state.
3. **Parcel.** Add a board for **Disposed**. "Unknown" is not a parcel state; it is shown only for a hand-off one side has not yet confirmed. "Held by us" is the state `IN_CUSTODY`.
4. **Location.** "Unknown" means the location has never reported. "Suspended" means a compliance lapse: no new parcels, existing ones can still be collected.
5. **Custody exception.** Add a board for **Escalated**. The build shows it as "Passed up"; confirm the wording.
6. **Tracking number.** The boards show "PK 4821 7093". The real number is 13 digits with a check digit and no prefix. The build shows it in groups of 4, 4 and 5.
7. **Error references.** The boards use 0 and 1 (`P3HX 81TC`). The alphabet is `23456789ABCDEFGHJKMNPQRSTVWXYZ`: no 0, 1, I, L, O or U. Eight characters in two groups of four.
8. **No-permission board.** It shows the Money tab to someone who may not open it. A person sees only the menus their permissions allow.
9. **Roles.** The boards assume one role per person. A person can hold several roles in one organisation; menus are the union. Manifests sits in different places for a carrier dispatcher and for operations.
10. **Missing menus.** Maintenance, rider and point staff have no menu on the boards.
11. **Label.** Take "Phone ends in" off every label board (C4). The last four digits of the phone open a parcel together with its number, and the number is on the label. A shop tells two buyers of one name apart by the last five digits of the parcel number, which the buyer has in the SMS.

## Questions for the designer

1. After how long is a list stale? The build uses 15 minutes.
2. Is 4-4-5 the right grouping for the tracking number?
3. How does a long list page on a phone and on a wide screen? No board shows it.
4. Which menus do maintenance, rider and point staff get?
5. Are the labels, icons and Swahili for the added statuses right?
6. Is "Seller manager" the right label for the seller administrator role?
7. Who reviews the Swahili? Some is the designers' draft and some was written during the build.
8. In the organisation list, keyboard focus starts on Close, at the end of the list. Is that intended?
