import { RecipientFailure, type RecipientPort } from "./port";

const refuse = () => Promise.reject(new RecipientFailure("notAvailable"));

/**
 * Stands in for the server until it has a way in for people with no account. Nobody can be shown
 * a parcel, and the page that says how to know our messages works without one.
 */
export const notBuiltPort: RecipientPort = {
  standing: () => Promise.resolve("nobody"),
  sentMessages: () => Promise.resolve(null),
  openLink: refuse,
  findParcel: refuse,
  proveItIsMe: refuse,
  glimpse: refuse,
  askForProof: refuse,
  proveThePhone: refuse,
  askToOpen: refuse,
  openWithProof: refuse,
  parcel: refuse,
  acceptParcel: refuse,
  collection: refuse,
  code: refuse,
  sendCode: refuse,
  refusal: refuse,
  refuseParcel: refuse,
  denyRefusal: refuse,
  preferences: refuse,
  savePreferences: refuse,
  doorPlace: refuse,
  confirmDoor: refuse,
  correctDoor: refuse,
  riderVisit: refuse,
  proposeSpot: refuse,
  missedVisit: refuse,
  answerMissed: refuse,
  otherPlace: refuse,
  answerPlace: refuse,
  moreTime: refuse,
  askForTime: refuse,
  someoneElse: refuse,
  allowSomeone: refuse,
  removeSomeone: refuse,
  sellerPayment: refuse,
  sayPaid: refuse,
  reporting: refuse,
  whatBecameOf: refuse,
  sendReport: refuse,
  myReport: refuse,
  addToReport: refuse,
  answerReport: refuse,
  letSellerSee: refuse,
};
