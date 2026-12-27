import { NOT_AVAILABLE } from "./answer";
import type { ServerWork } from "./ports";

const none = async () => NOT_AVAILABLE;

/** Used by the real app until the server has these operations. */
export const notYetAvailable: ServerWork = {
  canTakeBackAtDoor: false,
  jobs: { work: none, accept: none, decline: none, giveBack: none, giveTripBack: none },
  shift: { read: none, step: none },
  notices: { list: none },
  tell: { mySide: none, missing: none, alarm: none, copyOfMyRecords: none },
  codes: { resend: none },
  calls: { numberFor: none },
  shop: {
    parcels: none,
    leaving: none,
    shelve: none,
    notFound: none,
    problem: none,
    notWanted: none,
  },
};
