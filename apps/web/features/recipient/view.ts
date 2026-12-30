import type { ReportKind } from "./port";
import type { Words } from "./words";

export const PAGE_IDS = [
  "find",
  "link",
  "parcel",
  "collect",
  "code",
  "refuse",
  "messages",
  "realSms",
  "door",
  "rider",
  "missed",
  "place",
  "time",
  "someone",
  "payment",
  "report",
  "myReport",
] as const;
export type PageId = (typeof PAGE_IDS)[number];

/** A step inside a page. Written in the address, so it never says anything about the person. */
export interface Step {
  step?: string;
  /** A shop on the list of other places. */
  shop?: string;
  about?: ReportKind;
}

/** What someone typed, and what is wrong with it. */
export interface Attempt {
  action: string;
  values: Readonly<Record<string, readonly string[]>>;
  /** How many were chosen. No page can put a file back into a field, so they are chosen again. */
  photos?: number;
  problem: Problem | null;
}

export type Problem =
  | {
      kind: "field";
      field: string;
      message: string;
    }
  | { kind: "noMatch"; triesLeft: number }
  | { kind: "locked"; until: number }
  /** A code is on its way to the phone, or was asked for once more. */
  | { kind: "proofAsked"; asked: string | null }
  | { kind: "photo"; why: "large" | "many" | "kind"; name: string };

export interface View {
  words: Words;
  now: number;
  /** Where a page is. The demo leads to its own copies. */
  href: (page: PageId, step?: Step) => string;
  /** Null while the notice about people's information is closed. */
  privacyHref?: string | null;
  step: Step;
  attempt: Attempt | null;
  /** The browser has no network, so what is shown is what was known. Only the demo says so. */
  isOffline: boolean;
  /** What came of asking the phone where it is. A browser finds out by itself; the demo is told. */
  position?: { kind: "refused" } | { kind: "wide"; metres: number };
  /** Sent with a write, so that sending it twice does nothing twice. */
  key: string;
}

/**
 * What was pressed on a phone that has to give the digits first. The page that asks for them
 * carries it along, key and all, so that nothing has to be typed or pressed twice.
 */
export const PRESSED = "pressed";
export const PRESSED_KEY = "pressedKey";
export const PHOTOS_SENT = "photosSent";

export const typed = ({ attempt }: View, field: string): string =>
  attempt?.values[field]?.[0] ?? "";

export function problemWith({ attempt }: View, field: string): string | null {
  const problem = attempt?.problem;
  return problem?.kind === "field" && problem.field === field ? problem.message : null;
}
