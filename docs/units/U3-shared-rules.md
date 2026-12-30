# U3: Shared rules with vectors (plan P08, rules half)

Branch `feat/p08-rules`. Owns: `packages/rules/` only.

Read first: `docs/domain/custody.md` (all), `docs/domain/invariants.md` rows I03, I20, I21, I73; `docs/adr/0006`, `0007`; plan prompt P08.

Implement each rule twice, in Python (`packages/rules/python/easylocker_rules`) and TypeScript (`packages/rules/src`), pure and dependency-free (standard library and Web Crypto / `node:crypto` only), both proved by the same JSON files in `packages/rules/vectors/`:

1. Parcel fits: sorted dimensions and weight against a compartment type or a location's maximum.
2. Tracking number: format with a random part and a check digit; generate (random source injected) and validate.
3. Handover-code verifier: HMAC-SHA-256 over code, grant id and phone suffix under a device key; expiry against an injected time; a used-code set; attempt counting. Constant-time comparison.
4. Custody-chain validity: the pure decision from `custody.md` (given the parcel's current holder and state, the device's standing and an event, return APPLY, DUPLICATE, PENDING, CONFLICT with reason, or QUARANTINED).
5. Phone normalisation: Kenya to E.164, with a registry for other countries.
6. Identifier validators: a registry keyed by country and party type; Kenya KRA PIN and business registration number; Romania CNP and CUI as the second entry.

Each rule has vectors for valid, invalid and edge cases, including every worked example A to F in `custody.md`. Where a format is not certain (KRA PIN, business registration number), implement the documented shape, mark the vector file `"confidence": "unverified"`, and list it in the close-out: a research unit is checking these.

Done when: changing one expected value in one vector fails both suites (show it, then restore); `make check` passes.

Not in scope: generating `packages/contracts` from OpenAPI; anything in `apps/`.

Consult: `implementing-jwt-signing-and-verification` (for HMAC and comparison practice only), `testing-for-business-logic-vulnerabilities`.
