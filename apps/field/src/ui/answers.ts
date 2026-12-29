import type { PlainKey } from "../i18n/translate";
import type { Tone } from "../theme/tokens";
import type { RecordState } from "../work/recordState";
import type { IconName } from "./icons";

/** One look for each thing that the server can have said about a record. */
export const stateLooks: Readonly<
  Record<RecordState, { tone: Tone; icon: IconName; label: PlainKey }>
> = {
  WAITING: { tone: "attention", icon: "upload", label: "record.waiting" },
  SENT: { tone: "sent", icon: "tick", label: "record.sent" },
  CONFIRMED: { tone: "done", icon: "right", label: "record.confirmed" },
  UNCONFIRMED: { tone: "unknown", icon: "question", label: "record.unconfirmed" },
  REFUSED: { tone: "failed", icon: "wrong", label: "record.refused" },
  DECIDED: { tone: "sent", icon: "person", label: "record.decided" },
};

export const lookOf = (answer: RecordState) => {
  const { tone, icon } = stateLooks[answer];
  return { tone, icon };
};
