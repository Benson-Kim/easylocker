import { eventsLeftBy, readLeftLogs } from "../offline/leftBehind";
import { emptyOut } from "../offline/records";
import { readStanding } from "../offline/standing";
import type { EventLog, KeptEvent } from "../offline/eventLog";
import type { RecordTransaction } from "../offline/ports";
import type { DeviceEvent } from "../offline/wire/deviceEvent";
import type { HolderRef } from "../offline/wire/holder";
import { allIn, APP_COLLECTIONS, type AppRecords, readIn } from "./appRecords";
import { type Outcome, outcomeKey } from "./outcomes";
import { isSettled, type RecordState, recordState } from "./recordState";

/** What this phone recorded about one parcel. */
export interface Custody {
  readonly parcelId: string;
  readonly takenAtMs: number;
  readonly takenFrom: HolderRef | null;
  readonly release: {
    readonly sequence: number;
    /** The device that signed it, when that is one whose key was lost here. */
    readonly log?: string;
    readonly atMs: number;
    readonly to: HolderRef;
    readonly kind: string;
    /** The person who was given it proved who they are with a code. */
    readonly isProven: boolean;
    readonly recordState: RecordState;
    /** When the rider said the parcel left their hand. Null while nobody has said so. */
    readonly gaveAtMs: number | null;
    /** When the rider said it is still with them although the code was used. */
    readonly stillHereAtMs: number | null;
  } | null;
  readonly takeState: RecordState;
  readonly takeSequence: number;
  readonly takeLog?: string;
  readonly lastTry: { readonly atMs: number; readonly reason: string } | null;
  /** The change that somebody has read here. */
  readonly readChange?: string;
}

/** The server has the parcel somewhere else than this phone's own records say. */
export interface Change {
  readonly parcelId: string;
  readonly isWithMe: boolean;
  /** When a person at the platform wrote it down. Null when it came from somebody's phone. */
  readonly correctedAtMs: number | null;
  readonly isByPerson: boolean;
}

interface Told {
  readonly state: RecordState;
  readonly isHeard: boolean;
  /** Null while nothing is settled, and when nobody has asked. */
  readonly withMe: boolean | null;
  readonly correctedAtMs: number | null;
}

interface Read {
  readonly custody: Custody;
  /** Nothing was recorded here when it left, and the server knows that it did. */
  readonly isGone: boolean;
  readonly change: (Change & { readonly key: string }) | null;
}

/** The buyer gave it back after the hand-over. It is not delivered a second time. */
export const isBack = (custody: Custody | null) =>
  custody !== null && custody.release === null && custody.takenFrom?.kind === "RECIPIENT";

export interface Book {
  /** Everything the rider still answers for, oldest first. */
  readonly held: readonly Custody[];
  readonly unconfirmed: readonly Custody[];
  /** The code was right and nobody has said that the parcel left the rider's hand. */
  readonly toGive: readonly Custody[];
  /** The code is used up and the parcel is still here. No record can say this to the server yet. */
  readonly stillHere: readonly Custody[];
  readonly refused: readonly Custody[];
  /** Given with a code, and the rider said so. */
  readonly given: readonly Custody[];
  /** Everything whose newest record here gave it away, and that the server did not refuse. */
  readonly released: ReadonlySet<string>;
  /** What became of the last record about each parcel, whatever it was about. */
  readonly answers: ReadonlyMap<string, RecordState>;
  /** What the holder has to hear, because the server knows better than this phone. */
  readonly changes: readonly Change[];
  readonly asking: Asking;
}

/** What there is to ask the server about again. */
export interface Asking {
  /** The time of the newest record that is not settled. Null when all are. */
  readonly openSinceMs: number | null;
  /** The newest record that the server had already, without a word on what became of it. */
  readonly inDoubt: string | null;
  /** Logs of keys that were lost here, as long as a parcel of theirs is kept. */
  readonly logs: readonly string[];
}

interface LastRecord {
  readonly parcelId: string;
  readonly sequence: number;
  readonly log?: string;
  readonly kind: string;
  /** Not kept by an earlier release. */
  readonly atMs?: number;
  /** Nobody else has to say the same: a code was used, or this phone's side took it. */
  readonly standsAlone: boolean;
}

interface Cursor {
  readonly sequence: number;
  readonly deviceId: string;
  readonly holder: HolderRef;
}

const PAGE = 100;
const KEPT_MS = 14 * 86_400_000;
const CURSOR = "book";

const idOf = (payload: DeviceEvent["payload"]) => String(payload["parcel_id"]);

/** Follows the phone's own log. The log is what counts; this only says it per parcel. */
export class ParcelBook {
  constructor(
    private readonly records: AppRecords,
    private readonly log: Pick<EventLog, "after" | "deviceId">,
    /** Who this phone speaks for. Another rider or shop can be on the other side of a hand-off. */
    private readonly me: HolderRef,
  ) {}

  async read(): Promise<Book> {
    await this.catchUp();
    return this.records.within(async (tx) => {
      const read = await Promise.all(
        (await allIn<Custody>(tx, "app_custody")).map((custody) => this.judged(tx, custody)),
      );
      const kept = read.map(({ custody }) => custody);
      const newestMs = Math.max(
        0,
        ...kept.map(({ release, takenAtMs }) => release?.atMs ?? takenAtMs),
      );
      for (const { custody, change, isGone } of read) {
        const { parcelId, release, takenAtMs, readChange } = custody;
        const isRead = change === null || change.key === readChange;
        const isDone = release === null ? isGone : isSettled(release.recordState);
        const isOver = isRead && isDone && (release?.atMs ?? takenAtMs) < newestMs - KEPT_MS;
        if (!isOver) continue;
        await tx.delete("app_custody", parcelId);
        await tx.delete("app_last", parcelId);
      }
      const all = read.filter(({ isGone }) => !isGone).map(({ custody }) => custody);
      const open = all.filter(({ release }) => release === null);
      const refused = all.filter(({ release }) => release?.recordState === "REFUSED");
      const stillHere = all.filter(
        ({ release }) =>
          release !== null &&
          release.recordState !== "REFUSED" &&
          release.gaveAtMs === null &&
          release.stillHereAtMs !== null,
      );
      const oldestFirst = (a: Custody, b: Custody) => a.takenAtMs - b.takenAtMs;
      return {
        held: [...open, ...refused, ...stillHere].sort(oldestFirst),
        unconfirmed: all
          .filter(({ release }) => release !== null && !release.isProven)
          .filter(({ release }) => release !== null && isOnItsWay(release.recordState))
          .sort(oldestFirst),
        toGive: all.filter(
          ({ release }) =>
            release?.isProven && release.gaveAtMs === null && release.stillHereAtMs === null,
        ),
        stillHere,
        refused,
        released: new Set(
          all
            .filter((one) => one.release !== null && !refused.includes(one))
            .map(({ parcelId }) => parcelId),
        ),
        given: all.filter(({ release }) => release?.isProven && release.gaveAtMs !== null),
        ...(await this.answers(tx)),
        changes: read.flatMap(({ custody, change }) =>
          change === null || change.key === custody.readChange ? [] : [change],
        ),
      };
    });
  }

  /** The rider says the parcel left their hand. The first time counts. */
  gave(parcelId: string, atMs: number): Promise<void> {
    return this.say(parcelId, (release) => ({ gaveAtMs: release.gaveAtMs ?? atMs }));
  }

  stillHave(parcelId: string, atMs: number): Promise<void> {
    return this.say(parcelId, (release) => ({ stillHereAtMs: release.stillHereAtMs ?? atMs }));
  }

  /** Somebody has read it. Another change of the same parcel is said again. */
  async readChange(parcelId: string): Promise<void> {
    await this.records.within(async (tx) => {
      const custody = await readIn<Custody>(tx, "app_custody", parcelId);
      if (custody === null) return;
      const { change } = await this.judged(tx, custody);
      if (change === null) return;
      const read: Custody = { ...custody, readChange: change.key };
      await tx.put("app_custody", parcelId, JSON.stringify(read));
    });
  }

  private async say(
    parcelId: string,
    what: (release: NonNullable<Custody["release"]>) => Partial<Custody["release"]>,
  ): Promise<void> {
    await this.catchUp();
    await this.records.within(async (tx) => {
      const custody = await readIn<Custody>(tx, "app_custody", parcelId);
      if (!custody?.release) throw new Error("this phone recorded no hand-over of this parcel");
      const release = { ...custody.release, ...what(custody.release) };
      await tx.put("app_custody", parcelId, JSON.stringify({ ...custody, release }));
    });
  }

  private isMe(holder: HolderRef | undefined): boolean {
    return isSameHolder(holder, this.me);
  }

  private async catchUp(): Promise<void> {
    for (;;) {
      const from = await this.records.within((tx) => this.position(tx));
      const page = await this.log.after(from, PAGE);
      if (page.length === 0) return;
      await this.records.within(async (tx) => {
        const now = await this.position(tx);
        for (const { event } of page) if (event.sequence > now) await this.follow(tx, event);
        const sequence = Math.max(now, page.at(-1)?.event.sequence ?? now);
        await this.keepPosition(tx, sequence);
      });
    }
  }

  private keepPosition(tx: RecordTransaction, sequence: number): Promise<void> {
    const cursor: Cursor = { sequence, deviceId: this.log.deviceId, holder: this.me };
    return tx.put("app_state", CURSOR, JSON.stringify(cursor));
  }

  /** How far this book has read. A phone that was paired again starts a new log at one. */
  private async position(tx: RecordTransaction): Promise<number> {
    const cursor = await readIn<Cursor>(tx, "app_state", CURSOR);
    const lost = cursor?.deviceId ?? (await readLeftLogs(tx)).at(-1)?.deviceId;
    if (lost === undefined) return 0;
    const isMine = cursor === null || isSameHolder(cursor.holder, this.me);
    if (isMine && lost === this.log.deviceId) return cursor?.sequence ?? 0;
    if (isMine) {
      const unread = await eventsLeftBy(tx, lost, cursor?.sequence ?? 0);
      for (const event of unread) await this.follow(tx, event);
      await turnPage(tx, lost);
    } else await forgetSomeoneElse(tx);
    await this.keepPosition(tx, 0);
    return 0;
  }

  private async follow(tx: RecordTransaction, event: DeviceEvent): Promise<void> {
    const { payload, sequence, occurred_at_ms: atMs, kind } = event;
    if (typeof payload["parcel_id"] !== "string") return;
    const parcelId = idOf(payload);
    const known = await readIn<Custody>(tx, "app_custody", parcelId);
    const save = (custody: Custody) =>
      tx.put("app_custody", parcelId, JSON.stringify(custody satisfies Custody));
    const from = payload["from_holder"] as unknown as HolderRef;
    const to = payload["to_holder"] as unknown as HolderRef;
    const isTaken = this.isMe(to);
    const standsAlone = isTaken || (payload["grant_id"] ?? null) !== null;
    const last: LastRecord = { parcelId, sequence, kind, atMs, standsAlone };
    await tx.put("app_last", parcelId, JSON.stringify(last));
    if (kind === "ATTEMPT_FAILED" || kind === "RECIPIENT_REFUSED") {
      const reason = kind === "RECIPIENT_REFUSED" ? "REFUSED" : String(payload["reason"]);
      if (known) await save({ ...known, lastTry: { atMs, reason } });
    } else if (isTaken) {
      await save({
        parcelId,
        takenAtMs: atMs,
        takenFrom: from,
        takeState: "WAITING",
        takeSequence: sequence,
        release: null,
        lastTry: null,
      });
    } else if (this.isMe(from)) {
      const isProven = payload["grant_id"] !== null;
      await save({
        parcelId,
        takenAtMs: known?.takenAtMs ?? atMs,
        takenFrom: known?.takenFrom ?? null,
        takeState: known?.takeState ?? "SENT",
        takeSequence: known?.takeSequence ?? sequence,
        lastTry: known?.lastTry ?? null,
        release: {
          sequence,
          atMs,
          to,
          kind,
          isProven,
          recordState: "WAITING",
          gaveAtMs: null,
          stillHereAtMs: null,
        },
      });
    }
  }

  private async answers(tx: RecordTransaction): Promise<Pick<Book, "answers" | "asking">> {
    const told = await this.told(tx);
    const last = await allIn<LastRecord>(tx, "app_last");
    const answers = new Map<string, RecordState>();
    const logs = new Set<string>();
    let openSinceMs: number | null = null;
    let inDoubt: string | null = null;
    for (const { parcelId, sequence, log, kind, atMs = 0, standsAlone } of last) {
      const { state, isHeard } = await told(sequence, log, kind, standsAlone);
      answers.set(parcelId, state);
      if (log !== undefined) logs.add(log);
      if (!isSettled(state)) openSinceMs = Math.max(openSinceMs ?? 0, atMs);
      if (state === "SENT" && !isHeard) inDoubt = newer(inDoubt, outcomeKey(sequence, log));
    }
    return { answers, asking: { openSinceMs, inDoubt, logs: [...logs] } };
  }

  /**
   * Where the parcel is follows the newest record here. Once the server has settled that one and
   * still has the parcel somewhere else, the server is right: somebody recorded it on another
   * phone, or a person decided.
   */
  private async judged(tx: RecordTransaction, custody: Custody): Promise<Read> {
    const told = await this.told(tx);
    const take = await told(custody.takeSequence, custody.takeLog, "COLLECT", true);
    const { release, parcelId } = custody;
    const last =
      release === null
        ? take
        : await told(release.sequence, release.log, release.kind, release.isProven);
    const { withMe, correctedAtMs, state } = last;
    const isElse = withMe !== null && withMe === (release !== null);
    const isByPerson = correctedAtMs !== null || state === "DECIDED";
    const number = release?.sequence ?? custody.takeSequence;
    const key = `${number}/${withMe}/${correctedAtMs ?? ""}`;
    const isBackHere = isElse && withMe;
    return {
      isGone: isElse && !withMe,
      custody: {
        ...custody,
        takeState: take.state,
        release: release === null || isBackHere ? null : { ...release, recordState: state },
      },
      change:
        isElse && (isByPerson || this.me.kind === "RIDER")
          ? { parcelId, isWithMe: withMe, correctedAtMs, isByPerson, key }
          : null,
    };
  }

  private async told(tx: RecordTransaction) {
    const { acknowledgedThrough } = await readStanding(tx);
    const left = await readLeftLogs(tx);
    return async (
      sequence: number,
      log: string | undefined,
      kind: string,
      isProven: boolean,
    ): Promise<Told> => {
      const outcome = await readIn<Outcome>(tx, "app_outcomes", outcomeKey(sequence, log));
      const event = { kind, payload: { grant_id: isProven ? "proven" : null } };
      const old = left.find(({ deviceId }) => deviceId === log);
      const through = log === undefined ? acknowledgedThrough : (old?.acknowledgedThrough ?? 0);
      const state = recordState(event, sequence <= through, outcome);
      const isTrue = state === "CONFIRMED" || state === "DECIDED" || state === "UNCONFIRMED";
      const isApplied = isTrue && outcome?.outcome !== "PENDING";
      return {
        state,
        isHeard: outcome?.later !== undefined,
        withMe: isApplied ? (outcome?.later?.withYou ?? null) : null,
        correctedAtMs: outcome?.later?.correctedAtMs ?? null,
      };
    };
  }
}

const newer = (one: string | null, other: string) => (one !== null && one > other ? one : other);

const isOnItsWay = (state: RecordState) => !isSettled(state) && state !== "REFUSED";

const isSameHolder = (one: HolderRef | undefined, other: HolderRef) =>
  one?.kind === other.kind && one.id === other.id;

/** The same person is still holding the same parcels. Only the numbers belong to the old log. */
async function turnPage(tx: RecordTransaction, log: string): Promise<void> {
  for (const custody of await allIn<Custody>(tx, "app_custody")) {
    const { release } = custody;
    const next: Custody = {
      ...custody,
      takeLog: custody.takeLog ?? log,
      release: release && { ...release, log: release.log ?? log },
    };
    await tx.put("app_custody", custody.parcelId, JSON.stringify(next));
  }
  for (const last of await allIn<LastRecord>(tx, "app_last")) {
    const kept: LastRecord = { ...last, log: last.log ?? log };
    await tx.put("app_last", last.parcelId, JSON.stringify(kept));
  }
  for (const outcome of await allIn<Outcome>(tx, "app_outcomes")) {
    if (outcome.log !== undefined) continue;
    const kept: Outcome = { ...outcome, log };
    await tx.delete("app_outcomes", outcomeKey(outcome.sequence, undefined));
    await tx.put("app_outcomes", outcomeKey(outcome.sequence, log), JSON.stringify(kept));
  }
}

/** Nobody sees what the person before them carried, or to whom. */
async function forgetSomeoneElse(tx: RecordTransaction): Promise<void> {
  for (const collection of APP_COLLECTIONS) await emptyOut(tx, collection);
}

export interface RecordLine {
  readonly event: DeviceEvent;
  readonly state: RecordState;
  readonly reason: Outcome["reason"];
}

/** The rider's proof: what this phone recorded, newest first. */
export async function recordLines(
  log: Pick<EventLog, "after">,
  records: AppRecords,
  limit: number,
): Promise<{ readonly lines: readonly RecordLine[]; readonly hasOlder: boolean }> {
  const latest: KeptEvent[] = [];
  let after = 0;
  for (;;) {
    const page = await log.after(after, PAGE);
    latest.push(...page.filter(({ event }) => event.kind !== "HEARTBEAT"));
    if (page.length < PAGE) break;
    after = page.at(-1)?.event.sequence ?? after;
  }
  const shown = latest.slice(-limit).reverse();
  const lines = await records.within((tx) =>
    Promise.all(
      shown.map(async ({ event, isSent }) => {
        const key = outcomeKey(event.sequence, undefined);
        const outcome = await readIn<Outcome>(tx, "app_outcomes", key);
        const reason = outcome?.reason ?? null;
        return { event, state: recordState(event, isSent, outcome), reason };
      }),
    ),
  );
  return { lines, hasOlder: latest.length > shown.length };
}
