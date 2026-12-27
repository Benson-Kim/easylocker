import type { SessionView, SignInView } from "@easylocker/contracts";
import { normalisePhone } from "@easylocker/rules";

import type { Clock, SecureKeyStore } from "../offline/ports";
import { type ApiClient, bytesOf } from "./apiClient";

export interface Person {
  readonly id: string;
  readonly name: string;
  readonly worksFor: string | null;
  /** Whether they carry parcels or serve at a counter. It decides what a new phone is paired to. */
  readonly role: "RIDER" | "SHOP";
  /** The end of the number they signed in with. It tells two people with one name apart. */
  readonly ending: string;
}

interface StoredSession {
  readonly token: string;
  readonly expiresAtMs: number;
}

export type SignInProblem =
  | { readonly kind: "BAD_PHONE" }
  | { readonly kind: "NO_NETWORK" }
  /** Wrong, too old, or not allowed. The server gives one answer for all, and so does the app. */
  | { readonly kind: "NOT_RIGHT"; readonly untilMs: number | null }
  | { readonly kind: "WAIT"; readonly untilMs: number; readonly reference: string | null }
  | { readonly kind: "BROKEN"; readonly reference: string | null };

export type SignInAnswer = "DONE" | SignInProblem;

const PERSON = "person";
const tokenOf = (personId: string) => `session.${personId}`;
const COUNTER_ROLE = "point_staff";
const COUNTRY = "KE";
const DEFAULT_WAIT_MS = 5 * 60_000;

/**
 * Session tokens live in secure storage and in the header of a request, and nowhere else. A shop's
 * phone holds one for each person who signed in on it, and uses that of the person on duty.
 */
export class Session {
  constructor(
    private readonly api: ApiClient,
    private readonly keys: SecureKeyStore,
    private readonly clock: Clock,
  ) {}

  static async tokenIn(keys: SecureKeyStore, clock: Clock): Promise<string | null> {
    const person = parse<Person>(await keys.read(PERSON));
    if (person === null) return null;
    const stored = parse<StoredSession>(await keys.read(tokenOf(person.id)));
    return stored !== null && stored.expiresAtMs > clock.nowMs() ? stored.token : null;
  }

  /** Who uses this phone now. It is known without network and after a token ends. */
  async person(): Promise<Person | null> {
    return parse<Person>(await this.keys.read(PERSON));
  }

  /** Someone who signed in here before takes over. */
  become(person: Person): Promise<void> {
    return this.keys.write(PERSON, JSON.stringify(person));
  }

  async requestCode(phone: string, key: string): Promise<SignInAnswer> {
    const number = normalisePhone(phone, COUNTRY);
    if (number === null) return { kind: "BAD_PHONE" };
    const body = bytesOf({ phone: number });
    const path = "/sign-in/code-requests";
    return this.problemOf(await this.api.send({ method: "POST", path, body, idempotencyKey: key }));
  }

  async signIn(phone: string, code: string, key: string): Promise<SignInAnswer> {
    const number = normalisePhone(phone, COUNTRY);
    if (number === null) return { kind: "BAD_PHONE" };
    const body = bytesOf({ phone: number, code });
    const request = { method: "POST", path: "/sign-in/code", body, idempotencyKey: key } as const;
    const result = await this.api.send(request);
    if (result.state !== "OK") return this.problemOf(result);
    const { token, expires_at } = result.body as SignInView;
    const session: StoredSession = { token, expiresAtMs: Date.parse(expires_at) };
    const who = await this.api.send({ method: "GET", path: "/session", token });
    if (who.state !== "OK") return this.problemOf(who);
    const person = personIn(who.body as SessionView, number.slice(-3));
    await this.keys.write(tokenOf(person.id), JSON.stringify(session));
    await this.become(person);
    return "DONE";
  }

  /** The phone forgets the session even when the server cannot be told. */
  async signOut(key: string): Promise<void> {
    await this.api.send({ method: "POST", path: "/session/sign-out", idempotencyKey: key });
    const person = await this.person();
    if (person !== null) await this.keys.remove(tokenOf(person.id));
    await this.keys.remove(PERSON);
  }

  private problemOf(result: Awaited<ReturnType<ApiClient["send"]>>): SignInAnswer {
    if (result.state === "OK") return "DONE";
    if (result.state === "NO_ANSWER") return { kind: "NO_NETWORK" };
    const { problem, retryAfterMs } = result;
    const untilMs = retryAfterMs > 0 ? this.clock.nowMs() + retryAfterMs : null;
    if (problem.status === 401) return { kind: "NOT_RIGHT", untilMs };
    if (problem.status === 429) {
      const wait = untilMs ?? this.clock.nowMs() + DEFAULT_WAIT_MS;
      return { kind: "WAIT", untilMs: wait, reference: problem.reference };
    }
    if (problem.code === "invalid_phone") return { kind: "BAD_PHONE" };
    return { kind: "BROKEN", reference: problem.reference };
  }
}

function personIn(session: SessionView, ending: string): Person {
  const { person, organisations, active_organisation_id: active } = session;
  const held = organisations.find(({ id }) => id === active) ?? organisations[0] ?? null;
  const isAtCounter = held?.roles.some((role) => role === COUNTER_ROLE) ?? false;
  return {
    id: person.id,
    name: person.full_name,
    worksFor: held?.name ?? null,
    role: isAtCounter ? "SHOP" : "RIDER",
    ending,
  };
}

function parse<Value>(text: string | null): Value | null {
  try {
    return JSON.parse(text ?? "null") as Value | null;
  } catch {
    return null;
  }
}
