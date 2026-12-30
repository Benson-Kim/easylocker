import type { Problem } from "../../lib/api/problem";

export const CHOICE_EVENTS = [
  "PAYMENT_CLAIMED",
  "DELIVERED",
  "RETURNING",
  "WAITING_LONG",
  "CASE_CHANGED",
  "BALANCE_LOW",
] as const;
export type ChoiceEvent = (typeof CHOICE_EVENTS)[number];

export const CHANNELS = ["sms", "email"] as const;
export type Channel = (typeof CHANNELS)[number];

/** Everything shows in the portal as well, whatever is chosen. */
export type Choices = Readonly<Record<ChoiceEvent, Readonly<Record<Channel, boolean>>>>;

export interface NotificationChoices {
  asOf: number;
  version: number;
  choices: Choices;
  /** Null when nothing can be sent that way. */
  phone: string | null;
  email: string | null;
}

/** Every call rejects with ApiFailure. */
export interface NotificationChoicesPort {
  read: (signal: AbortSignal) => Promise<NotificationChoices>;
  save: (
    change: { version: number; choices: Choices },
    key: string,
  ) => Promise<NotificationChoices>;
  inClash: (problem: Problem) => NotificationChoices | null;
}
