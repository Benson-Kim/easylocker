# ADR 0026: Every day M-Pesa's list is held against our records, and every month the seller reads the same

Status: accepted, 2026-12-29. Tried against a simulator only. No M-Pesa account exists yet.

## Context

Most of what goes wrong is noticed while it happens (ADR 0023, 0025). What is left is what nobody noticed: money that we counted and M-Pesa does not have, an amount that differs, and a return that a person wrote down and never made. Copies of Safaricom's page say that the list has only money that came in and reaches back 48 hours. So it can never prove that money went out.

## Decision

- **A day is matched once**, by the clock of Nairobi, as soon as a reading of the list that is three hours younger than the day has come. When the list could not be read for two days the day is matched all the same and marked as not whole.
- **Receipts are compared, not sums.** Two sums differ every day because of midnight, and then nobody looks at them any more.
- **Four kinds of difference**, in the order in which to look, and two more from the portal's file:
  1. `refund_by_hand`: every return that a person wrote down. The list cannot show it, so somebody else than the one who wrote it down looks for its receipt in the portal.
  2. `only_ours`: we counted money that the list does not have.
  3. `other_amount`: both have it and differ.
  4. `only_theirs`: nobody knows whose it is. It is settled where it lies, by giving it to a bill or giving it back, and not by an explanation.
- **Finance looks within a day.** `explained` closes a difference. `wrong` keeps it open and counts it apart, so that nobody forgets it. One closes by itself when the other side comes.
- **The list is read as far back as it goes every six hours**, besides the short readings, for lines that come very late.
- **The statement** has each month of a seller: what was paid with the parts of each price, what came and paid nothing, and what went back. A payment is dated by when M-Pesa first confirmed it and a return by when it was made, so a past month stays as it was. It is closed when its last day was matched.
- **It is no invoice**, and it does not say whose money the part of a carrier or a shop is, nor who gets it. ADR 0024 leaves that open.

## The file from M-Pesa's portal

The list never has a reversal that one of our staff agrees to in the portal and does not write down. The portal's own statement does. So finance exports it as CSV and hands it in (2026-12-30).

- **The file is untrusted.** A person can have changed it. It never makes, places or returns money. It only adds things to look at.
- **All of it or nothing.** Another month, another PayBill, a row that cannot be read, one receipt that says two things, or a row that differs from an earlier file refuses the whole file and names the rows. Rows that are there twice count once. The same file again changes nothing.
- **Names, phones and details are not kept**, only receipt, time, amount, direction, kind, and another receipt that the row names. No cell reaches a page or another file as it was, so no formula does.
- **What went out and is not known here** becomes `gone_without_us`: a reversal, a transfer to our bank, anything. Only what M-Pesa itself calls a charge, and is at most KES 300, is left out. What our staff typed in the details never makes a withdrawal look harmless. What came in and was never in the list becomes `came_without_us`.
- **A return written down by hand is closed by the file** when the file has it with the same amount, each balance in it follows from the one before, and somebody else than the one who wrote it down handed the file in. When a file covers that day and does not have it, `in_portal` is false, and that is serious.

The form of the file is known only from developers' pages. Headings, dates and separators are read in several ways. One real export has to confirm it.

## What would make us revisit

The list turns out to have reversals. We have an initiator: then M-Pesa itself can be asked whether a receipt written down by hand is real, and a person looks only at those that are not. More than about 2,000 payments in two days: one long reading does not hold them.
