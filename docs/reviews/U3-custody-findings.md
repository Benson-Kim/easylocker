# U3 findings on docs/domain (for correction)

Branch feat/p08-rules. The readings the vectors fix are tabled in packages/rules/README.md.

## Contradictions (a choice was made)
1. Check order v example D: check 6 (terminal) comes before check 8, so the second use of a code on a delivered parcel would be AFTER_TERMINAL. The example says GRANT_REUSED. Chosen: 7 and 8 run before 6. Side effect: a late event with a bad grant on a finished parcel reads BAD_GRANT.
2. Check order v example A mirrored: if the shop syncs first and the parcel is delivered, the rider's normal second half hits check 6 and opens a false exception. Chosen: 9 runs straight after 5.
3. PUT_BACK leaves DELIVERED, which check 6 forbids. Chosen: the one exception; wrong device is WRONG_DEVICE, late is AFTER_TERMINAL.
4. TRANSFER by "the code of the other party" needs a grant, but access_grant.purpose has no transfer value. Chosen: purpose TRANSFER, also used for RETURN. model.md needs it.
5. Section 6 re-checks pending events in occurred_at order; I65 says device time never orders events. The rule judges one event, so the applier must decide.

## Gaps (a choice was made)
6. Check 7 names only expiry. Chosen: not_before is checked too, with the same skew. The skew setting has no name in the document.
7. SUSPENDED and REGISTERED devices have no reason of their own. Chosen: REVOKED_DEVICE.
8. "Precedes the revocation point": chosen as sequence <= the recorded point.
9. Pending window start is not stated. Chosen: server receipt.
10. "Same handover_id" does not say the holders must match. Chosen: both must, or a different claim would vanish as a duplicate.
11. Rider to rider is missing from section 3, although the job `release` command allows it. Now QUARANTINED.
12. TAKE_CUSTODY: check 5 would let the releasing rider's phone issue it. Chosen: operations device only.
13. MANUAL loses its underlying kind. Chosen: inferred from the holders, code still required for recipient, seller, compartment and rider collection.

## Not solved by the rule (needs an owner decision)
14. Section 1 says both sides must release and accept, but example A applies one device's TRANSFER alone with no code. A rider can therefore record a hand-off to a shop that never happened. Consider a "single-sided" flag until the other half arrives.
15. Example F: if the rider's phone already synced, the desk's keyed event is a DUPLICATE only if it carries the same handover_id. Otherwise it waits, then becomes a false NOT_HOLDER. The printed code should resolve to the manifest's handover_id.
16. Check 3 treats any seen sequence as a duplicate. A different event with a reused number (restored or cloned phone) is dropped silently. Compare event hashes. Implemented as written.
17. No outcome exists for a non-terminal state that does not allow the movement (HANDOVER while DISPUTED, COLLECT while BOOKED and unpaid), nor for an unknown parcel. The rule returns APPLY for the first group, so the applier must guard.
18. Not judged, because section 5 has no check: door events for DEPOSIT, "item inside" for PUT_BACK, two approvers and reason for TAKE_CUSTODY, the return leg for RETURN, and use of a LOCKED grant.
19. Checks 1 to 4 also apply to non-custody device events, and CORRECTIVE is not in the section 3 table. judge_event covers neither.
20. access_grant has both `verifier` and `phone_suffix_hmac`. The verifier already covers the suffix, and a separate HMAC of four digits is easy to brute force for anyone holding the key. Consider dropping it.
21. Code length is not specified. The verifier accepts 4 to 10 digits; the issuer should set one length.
