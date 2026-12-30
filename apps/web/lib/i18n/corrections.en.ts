/** What the pages that show a correction need, and not those where one is written. */
export const correctionsEn = {
  "holder.named": "{name}, {detail}",
  "holder.unnamed": "No name on record",
  "holder.toldApart": "{name}, phone ends in {digits}",
  "holder.riderUnnamed": "A rider we cannot name",
  "holder.placeUnnamed": "A place we cannot name",
  "holder.now": "By our record now",
  "holder.after": "After the correction",
  "approvals.about.correct_holder": "Correct who has a parcel",
  "approval.correct.before": "By the record then",
  "approval.correct.happened": "It got there",
  "approval.correct.evidence": "What was written down",
  "approval.correct.buyer": "The recipient was called",
  "approval.correct.buyer.yes": "Yes, and they said that they have it",
  "approval.correct.buyer.no": "No",
  "approval.correct.check.title": "Ask the other side yourself",
  "approval.correct.check.body":
    "Call whoever has it now, on a number you had before. After this, {from} does not answer for the parcel any more, so a loss could be hidden this way.",
  "approval.correct.last.title": "This is from before the last hand-over on record",
  "approval.correct.last.body":
    "Your colleague says that the last hand-over is itself wrong. Both sides recorded it, so ask both before you agree.",
  "approval.correct.noPhone.title": "We know of no working phone of this rider",
  "approval.correct.noPhone.body":
    "They cannot pass the parcel on or record what they do with it. If they really have it, agree all the same, and see to it that somebody fetches the parcel.",
  "approval.correct.lately.one": "This colleague asked for {count} correction in the last 30 days.",
  "approval.correct.lately.other":
    "This colleague asked for {count} corrections in the last 30 days.",
  "approval.off.ownParcel": "You are one of the two sides here, so someone else has to answer.",
  "approval.off.supportOnly": "Only support answers this.",
  "approval.approve.title.correct_holder": "Put this on the record?",
  "approval.approve.change.correct_holder":
    "The record changes at once. {to} answers for the parcel from then on.",
  "approval.correct.final.RECIPIENT":
    "The parcel counts as delivered. The recipient is told, and can say for a while that it is not so.",
  "approval.correct.final.SELLER": "The parcel ends as returned. Nobody can undo that here.",
  "approval.approve.stay.correct_holder":
    "What stood there before stays in the story. This is marked as corrected.",
  "approval.correct.told":
    "Whoever has it from then on is told, and can say that they never had it. The seller sees it in the parcel. The recipient gets a message only if it can be collected now.",
  "approval.correct.done.title": "It is on the record",
  "approval.correct.done.body": "The story of the parcel shows it, marked as corrected later.",
  "approval.correct.left": "Two people agreed, and the record has not changed yet.",
  "approval.correct.apply": "Put it on the record now",
  "approval.correct.open": "Open the parcel",
  "staff.refused.correction_refused.title": "Agreed, but the record could not change",
  "staff.refused.correction_refused.body":
    "Either a payment is still open, or a parcel should end as returned before anybody sent it back. Settle that first. The agreement stays, and support can finish from here.",
  "staff.refused.correction_moved.title": "The parcel has changed hands since",
  "staff.refused.correction_moved.body":
    "Somebody passed it on after this was written down, and perhaps it came back. Nothing changed. Look at its story, and write a new correction if it is still wrong.",
  "staff.refused.already_corrected.title": "This is on the record already",
  "staff.refused.already_corrected.body": "A colleague was faster. The page now shows it.",
} as const;
