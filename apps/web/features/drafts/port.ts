import type { Outbox } from "../booking/useOutbox";

/** What this device keeps, and the one thing that may be sent from here: a question asked again. */
export type DraftsPort = Pick<
  Outbox,
  "drafts" | "sending" | "elsewhere" | "askAgain" | "remove" | "isReadable"
>;
