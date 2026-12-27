import { mayHoldSecret } from "./longNumbers";

const STORED_AS = "easylocker.typed";
const LONGEST_AWAY_MS = 12 * 60 * 60_000;

/** What one person typed on the page they are on, by the step it belongs to. */
interface Typed {
  personId: string;
  steps: Record<string, unknown>;
  /** The version of the record that was on the screen. */
  seen: number | null;
}
interface Held extends Typed {
  at: number;
  /** Something was left out, because it may have been a code or somebody's number. */
  isPart: boolean;
}

/**
 * Text lives in memory while people work. It is held only while they are at the sign-in page, for
 * the same person and the same step. The copy in the tab's storage is for phones that drop a page
 * while the code is read in another app, and it goes as soon as anyone is back.
 */
let typed: Typed | null = null;
let held: Held | null = null;

function storage(): Storage | null {
  try {
    return window.sessionStorage;
  } catch {
    return null;
  }
}

function removeStored(): void {
  storage()?.removeItem(STORED_AS);
}

function stored(): Held | null {
  try {
    const found = JSON.parse(storage()?.getItem(STORED_AS) ?? "null") as Partial<Held> | null;
    if (typeof found?.personId !== "string" || typeof found.at !== "number") return null;
    if (typeof found.steps !== "object" || found.steps === null) return null;
    const { personId, at, steps, seen = null, isPart = false } = found;
    return { personId, at, steps, seen, isPart };
  } catch {
    return null;
  }
}

function heldBy(personId: string, now: number): Held | null {
  const found = held ?? stored();
  return found?.personId === personId && now - found.at < LONGEST_AWAY_MS ? found : null;
}

const of = (personId: string): Typed =>
  typed?.personId === personId ? typed : { personId, steps: {}, seen: null };

/** Notes what is typed for a step. Undefined takes it away again. */
export function noteTyped(personId: string, step: string, value: unknown): void {
  const { [step]: before, ...others } = of(personId).steps;
  if (value === undefined && before === undefined) return;
  typed = { ...of(personId), steps: value === undefined ? others : { ...others, [step]: value } };
}

export function noteSeen(personId: string, seen: number | null): void {
  typed = { ...of(personId), seen };
}

/** For the sign-in page, which people only reach with something typed when their session ended. */
export function holdTyped(now: number): boolean {
  if (typed && Object.keys(typed.steps).length > 0) {
    const { personId, seen } = typed;
    const earlier = held?.personId === personId ? held : null;
    const steps = { ...earlier?.steps, ...typed.steps };
    held = { personId, seen, steps, at: now, isPart: earlier?.isPart ?? false };
    const kept = Object.fromEntries(
      Object.entries(steps).filter(([, value]) => !mayHoldSecret(value)),
    );
    const isPart = held.isPart || Object.keys(kept).length < Object.keys(steps).length;
    try {
      storage()?.setItem(STORED_AS, JSON.stringify({ ...held, steps: kept, isPart }));
    } catch {
      removeStored();
    }
  }
  typed = null;
  return Object.keys((held ?? stored())?.steps ?? {}).length > 0;
}

export interface Returned {
  seen: number | null;
  isPart: boolean;
  steps: Readonly<Record<string, unknown>>;
}

/** What waits for this person after they signed in again. */
export function heldFor(personId: string, now: number): Returned | null {
  return heldBy(personId, now);
}

/** Once a step has its text back, it is that step's alone. */
export function takeHeld(personId: string, step: string, now: number): void {
  const found = heldBy(personId, now);
  if (!found || !(step in found.steps)) return;
  const steps = Object.fromEntries(Object.entries(found.steps).filter(([name]) => name !== step));
  held = { ...found, steps };
}

/** Somebody is signed in. What belongs to anybody else goes, and nothing stays in storage. */
export function arrive(personId: string, now: number): void {
  held = heldBy(personId, now);
  if (typed?.personId !== personId) typed = null;
  removeStored();
}

/** Signing out on purpose, clearing the device, or going on to another page. */
export function forgetTyped(): void {
  typed = null;
  held = null;
  removeStored();
}
