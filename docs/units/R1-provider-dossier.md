# R1: Provider and format dossier (research, no code)

Writes one file: `docs/research/11-provider-integration-dossier.md`. Changes nothing else.

The build needs exact facts for adapters and validators. For each item give the fact, the source URL, the date read, and a confidence (confirmed from the provider's own documentation, secondary, or not found). Never guess; "not found" is an answer.

1. M-Pesa (Safaricom Daraja): STK push request and callback fields; result codes and what each means; the transaction-status and STK-query calls, their limits and when results become available; timeout behaviour; C2B PayBill validation and confirmation; reversals and refunds (B2C) and who may call them; sandbox behaviour and its differences from production; onboarding steps and time for a PayBill or till with API access; published fees.
2. SMS in Kenya: two providers suitable as primary and fallback; delivery-report semantics and delays; sender ID registration and time; rules on promotional versus transactional traffic; opt-out rules; per-message price.
3. USSD in Kenya: how a shared or dedicated code is obtained, cost and lead time; session time limits per operator; maximum characters; the gateway callback shape of one mainstream aggregator.
4. Identifier formats: KRA PIN (individual and company) and whether a public check algorithm exists; business registration number formats (BRS); national ID number length; Kenyan mobile number ranges by operator for normalisation and for telling mobile from landline.
5. Addressing: Plus Codes coverage and offline encoding; any Kenyan addressing scheme usable by an API.
6. Regulation touching the adapters: Communications Authority courier licence classes and fees; ODPC registration thresholds; what a data controller must tell recipients whose phone number a seller supplied.

Rules: public sources only; do not put the owner's name, email, company or project name in any search or request; do not search for private individuals; skip sites that refuse access and never work around them. End with a table of every fact the build should treat as unverified.
