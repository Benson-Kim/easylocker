import type { Person } from "../server/session";
import type { Payloads } from "../offline/wire/payloads";
import type { AppRecords } from "../work/appRecords";

type OnDuty = Payloads["ON_DUTY"];

export type CheckedBy = OnDuty["checked_by"];

/** Who stands at the counter. Watching lets someone look and call, and record nothing. */
export type Duty =
  | {
      readonly kind: "SERVING";
      readonly person: Person;
      readonly sinceMs: number;
      readonly lastActMs: number;
      /** How they showed who they are. It is no proof: a number can be told to others. */
      readonly checkedBy?: CheckedBy;
      /** A record of this phone says so. */
      readonly isTold?: boolean;
    }
  | { readonly kind: "WATCHING"; readonly sinceMs: number; readonly lastActMs: number };

/** After this long without a touch the person at the counter may be another one. */
export const QUIET_MS = 30 * 60_000;

const PEOPLE = "people";
const DUTY = "duty";
const KEEPER = "keeper";
const PIN_OFFERED = "pin_offered";
const NAIROBI_MS = 3 * 3_600_000;
const dayOf = (ms: number) => Math.floor((ms + NAIROBI_MS) / 86_400_000);

/**
 * Whether the app has to ask who is there. A clock that was moved either way counts as quiet, and
 * so does a new day: nobody inherits yesterday's name.
 */
export function mustAskWho(duty: Duty | null, nowMs: number): boolean {
  if (duty === null) return true;
  return Math.abs(nowMs - duty.lastActMs) > QUIET_MS || dayOf(nowMs) !== dayOf(duty.lastActMs);
}

/** Two people with one name are told apart by the end of the number they signed in with. */
export function toldApart(people: readonly Person[], person: Person): boolean {
  return people.some(({ id, name }) => id !== person.id && name === person.name);
}

/** Who has signed in on this phone, and who is at the counter now. */
export class People {
  constructor(private readonly records: AppRecords) {}

  async all(): Promise<readonly Person[]> {
    const kept = await this.records.read<{ people: readonly Person[] }>("app_state", PEOPLE);
    return kept?.people ?? [];
  }

  async know(person: Person): Promise<void> {
    const others = (await this.all()).filter(({ id }) => id !== person.id);
    await this.keepKeeper((await this.all()).at(-1) ?? person);
    await this.records.write("app_state", PEOPLE, { people: [person, ...others] });
  }

  /** Once a day is enough: whoever does not want a number is not asked at every change. */
  async isPinOffered(personId: string, nowMs: number): Promise<boolean> {
    const offered = await this.records.read<Record<string, number>>("app_state", PIN_OFFERED);
    return offered !== null && dayOf(offered[personId] ?? 0) === dayOf(nowMs);
  }

  async pinOffered(personId: string, nowMs: number): Promise<void> {
    const offered = await this.records.read<Record<string, number>>("app_state", PIN_OFFERED);
    await this.records.write("app_state", PIN_OFFERED, { ...offered, [personId]: nowMs });
  }

  /** Whoever signed in on it first set this phone up. */
  async keeper(): Promise<Person | null> {
    const people = await this.all();
    const kept = await this.records.read<{ readonly id: string }>("app_state", KEEPER);
    return people.find(({ id }) => id === kept?.id) ?? people.at(-1) ?? null;
  }

  private async keepKeeper(person: Person): Promise<void> {
    const kept = await this.records.read<{ readonly id: string }>("app_state", KEEPER);
    if (kept === null) await this.records.write("app_state", KEEPER, { id: person.id });
  }

  async forget(personId: string): Promise<void> {
    const people = (await this.all()).filter(({ id }) => id !== personId);
    await this.records.write("app_state", PEOPLE, { people });
  }

  async duty(): Promise<Duty | null> {
    return (await this.records.read<{ duty: Duty | null }>("app_state", DUTY))?.duty ?? null;
  }

  setDuty(duty: Duty | null): Promise<void> {
    return this.records.write("app_state", DUTY, { duty });
  }
}

const BY = "app_by";

/** Whose press made a record. Written before the record, under the key that the record carries. */
export interface Actor {
  readonly key: string;
  readonly name: string;
  readonly personId: string;
}

export const rememberActor = (records: AppRecords, actor: Actor) =>
  records.write(BY, actor.key, actor);
export const actorOf = (records: AppRecords, key: string) => records.read<Actor>(BY, key);
