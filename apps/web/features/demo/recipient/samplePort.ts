import { notBuiltPort } from "../../recipient/notBuilt";
import { type Match, RecipientFailure, type RecipientPort } from "../../recipient/port";
import type { Sample } from "./samples";

export interface SamplePort {
  port: RecipientPort;
  /** The state that a press led to. Null while nothing was pressed. */
  ledTo: () => string | null;
}

/** Answers with the sample's own data, and remembers where a press leads. */
export function samplePort(sample: Sample): SamplePort {
  let next: string | null = null;
  const port = { ...notBuiltPort } as Record<string, (...asked: never[]) => Promise<unknown>>;

  for (const [name, value] of Object.entries(sample.reads ?? {})) {
    port[name] = () =>
      value instanceof RecipientFailure ? Promise.reject(value) : Promise.resolve(value);
  }
  const matched: Match = sample.match ?? { kind: "matched" };
  port.findParcel = () => Promise.resolve(matched);
  port.proveItIsMe = () => Promise.resolve(matched);
  port.proveThePhone = () => Promise.resolve(matched);
  const { fate } = sample;
  if (fate) port.whatBecameOf = () => Promise.resolve(fate);
  port.standing = () => Promise.resolve(sample.standing ?? "holder");

  for (const [name, lead] of Object.entries(sample.writes ?? {})) {
    port[name] = (...asked) => {
      const led = (lead as (...asked: never[]) => string | RecipientFailure)(...asked);
      if (led instanceof RecipientFailure) return Promise.reject(led);
      next = led;
      return Promise.resolve();
    };
  }
  return { port: port as unknown as RecipientPort, ledTo: () => next };
}
