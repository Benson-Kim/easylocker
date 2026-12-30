import { pbkdf2Async } from "@noble/hashes/pbkdf2.js";
import { sha256 } from "@noble/hashes/sha2.js";
import { bytesToHex, hexToBytes, utf8ToBytes } from "@noble/hashes/utils.js";

import type { Clock, RandomSource, SecureKeyStore } from "../offline/ports";

export const PIN_LENGTH = 4;
export const TRIES = 5;
const SECOND = 1_000;
const MINUTE = 60 * SECOND;
/** After every five wrong tries, and then for each further one. The last one stays. */
const WAITS_MS = [30 * SECOND, 2 * MINUTE, 10 * MINUTE] as const;
/** What keeps the number is the phone's key store. This only stops whoever gets a look at it. */
const ROUNDS = 10_000;
const HASH_BYTES = 32;
const SALT_BYTES = 16;

interface Kept {
  readonly salt: string;
  readonly hash: string;
  readonly rounds: number;
  readonly wrong: number;
  readonly lastWrongMs: number;
}

export type PinAnswer =
  | { readonly state: "RIGHT" }
  | { readonly state: "WRONG"; readonly triesLeft: number }
  | { readonly state: "WAIT"; readonly forMs: number };

const nameOf = (personId: string) => `pin.${personId}`;

/** Four of one digit, and digits in a row, are the first that anybody tries. */
export function isTooEasy(pin: string): boolean {
  const steps = [...pin].slice(1).map((digit, at) => (Number(digit) - Number(pin[at]) + 10) % 10);
  return steps.every((step) => step === steps[0]) && [0, 1, 9].includes(steps[0] ?? 0);
}

const waitAfter = (wrong: number) =>
  wrong < TRIES ? 0 : (WAITS_MS[Math.min(wrong - TRIES, WAITS_MS.length - 1)] ?? 0);

/**
 * A short number for each person on a phone that several share. It is checked here, works without
 * network and is never sent. It says who most likely pressed, and no more than that.
 */
export class Pins {
  constructor(
    private readonly keys: SecureKeyStore,
    private readonly random: RandomSource,
    private readonly clock: Clock,
  ) {}

  async has(personId: string): Promise<boolean> {
    return (await this.read(personId)) !== null;
  }

  async set(personId: string, pin: string): Promise<void> {
    if (!/^\d{4}$/.test(pin) || isTooEasy(pin)) throw new Error("this number cannot be used");
    const salt = bytesToHex(this.random.bytes(SALT_BYTES));
    const hash = await hashOf(pin, salt, ROUNDS);
    await this.keep(personId, { salt, hash, rounds: ROUNDS, wrong: 0, lastWrongMs: 0 });
  }

  forget(personId: string): Promise<void> {
    return this.keys.remove(nameOf(personId));
  }

  /** How long nobody can try. A clock that was put back starts the wait again. */
  async waitMs(personId: string): Promise<number> {
    const kept = await this.read(personId);
    if (kept === null) return 0;
    const wait = waitAfter(kept.wrong);
    const past = this.clock.nowMs() - kept.lastWrongMs;
    if (past >= 0) return Math.max(0, wait - past);
    await this.keep(personId, { ...kept, lastWrongMs: this.clock.nowMs() });
    return wait;
  }

  /** The try is counted before it is checked, so that closing the app wins none. */
  async check(personId: string, pin: string): Promise<PinAnswer> {
    const forMs = await this.waitMs(personId);
    if (forMs > 0) return { state: "WAIT", forMs };
    const kept = await this.read(personId);
    if (kept === null) throw new Error("this person has no number");
    const wrong = kept.wrong + 1;
    await this.keep(personId, { ...kept, wrong, lastWrongMs: this.clock.nowMs() });
    if ((await hashOf(pin, kept.salt, kept.rounds)) === kept.hash) {
      await this.keep(personId, { ...kept, wrong: 0, lastWrongMs: 0 });
      return { state: "RIGHT" };
    }
    const wait = waitAfter(wrong);
    if (wait > 0) return { state: "WAIT", forMs: wait };
    return { state: "WRONG", triesLeft: TRIES - wrong };
  }

  private async read(personId: string): Promise<Kept | null> {
    const text = await this.keys.read(nameOf(personId));
    return text === null ? null : (JSON.parse(text) as Kept);
  }

  private keep(personId: string, kept: Kept): Promise<void> {
    return this.keys.write(nameOf(personId), JSON.stringify(kept));
  }
}

async function hashOf(pin: string, salt: string, rounds: number): Promise<string> {
  const options = { c: rounds, dkLen: HASH_BYTES };
  return bytesToHex(await pbkdf2Async(sha256, utf8ToBytes(pin), hexToBytes(salt), options));
}
