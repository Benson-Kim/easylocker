import type { FieldStart } from "./offline/startField";

export interface StartNotice {
  readonly title: string;
  readonly lines: readonly string[];
}

type Unready = Exclude<FieldStart, { readonly state: "READY" }>;

function unsentLine(count: number | null): string {
  if (count === null) return "The stored hand-overs are gone from this phone. Contact support.";
  if (count === 0) return "No hand-over is waiting to be sent.";
  const handOvers = count === 1 ? "1 hand-over is" : `${count} hand-overs are`;
  return `${handOvers} not sent yet. Send first, then pair again.`;
}

/** What the rider reads when the app cannot record. It names no fault of theirs. */
export function startNotice(start: Unready): StartNotice {
  switch (start.state) {
    case "NOT_PAIRED":
      return { title: "Pair this phone", lines: ["This phone is not set up for deliveries yet."] };
    case "PAIR_AGAIN":
      return {
        title: "Pair this phone again",
        lines: [
          "This phone lost its security key. This can happen to any phone.",
          unsentLine(start.unsentEvents),
          "Use paper for new hand-overs until the phone is paired.",
        ],
      };
    case "STORE_LOCKED": {
      const device = start.previous === null ? [] : [`Device: ${start.previous.deviceId}`];
      return {
        title: "Contact support",
        lines: [
          "The app cannot open the hand-overs stored on this phone, so it stopped recording.",
          "Hand-overs that were not sent are still on this phone.",
          "Do not uninstall the app or clear its data.",
          "Use paper for new hand-overs and contact support.",
          ...device,
        ],
      };
    }
  }
}
