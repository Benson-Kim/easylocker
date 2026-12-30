/** A delivery that only our staff wrote down, and what follows when its recipient denies it. */
export const ourWordEn = {
  "ourWord.title": "Delivered by our word",
  "ourWord.body":
    "Our staff wrote down that the recipient has it. No code and no device stands for that.",
  "ourWord.written": "Written down {when} by {who}.",
  "ourWord.until":
    "The recipient can say that it is not so until {when}. Until then nothing about it is final.",
  "ourWord.final": "The time to say so is over. The recipient can still call.",
  "ourWord.unheard":
    "The time to say so is over, but it is not final: the recipient denies it, or nobody has reached them.",
  "ourWord.denied":
    "The recipient says that they never got it. Somebody who had no part in it decides.",
  "ourWord.undone":
    "The recipient never got it. It was put on the record again as where it was before.",
  "ourWord.never": "The recipient says they never got it",
  "ourWord.never.title": "Does the recipient say that they never got it?",
  "ourWord.never.first":
    "Only when they called us themselves, or when you called the number on the parcel.",
  "ourWord.never.change": "Somebody who had no part in it looks at this.",
  "ourWord.never.stay":
    "The record stays as it is until then. No claim ends and no money counts as settled.",
  "ourWord.never.told": "Our support. The recipient hears what came out.",
  "ourWord.never.note": "What did they say?",
  "ourWord.never.safe": "Not now",
  "ourWord.never.confirm": "They never got it",
  "ourWord.never.done.title": "It is written down that they never got it",
  "ourWord.never.done.body": "It is in the problems now, for somebody who had no part in it.",
  "stillThere.intro":
    "The recipient never got the parcel. Write down that it is still with whoever had it before. It can only go back there.",
  "stillThere.with": "It is still with {name}",
  "stillThere.first": "Call whoever has it and let them look at the label.",
  "stillThere.ask.title": "Ask a colleague to agree that it is still with {name}?",
  "stillThere.then":
    "When they agree, the parcel waits for its recipient again. They get a new code and enough time to collect it.",
  "stillThere.stay": "Until then the record says that the recipient has it.",
  "approval.correct.goesOn":
    "The recipient never got it. They get a new code and enough time to collect it.",
  "staff.refused.not_by_our_word.title": "This delivery does not rest on our word",
  "staff.refused.not_by_our_word.body":
    "A code or a device stands for it. Look at the hand-offs, and raise it with whoever gave it out.",
  "staff.refused.nobody_objects.title": "Nobody says that this is wrong",
  "staff.refused.nobody_objects.body":
    "Only a delivery that its recipient denies can be put right. Write down first that they never got it.",
  "staff.refused.back_to_the_giver.title": "It can only go back to where it was",
  "staff.refused.back_to_the_giver.body":
    "Write that down first. After that it can be corrected again.",
} as const;
