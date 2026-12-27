import { sequenceKey } from "../offline/records";
import type { EventLog, KeptEvent } from "../offline/eventLog";
import type { RecordTransaction } from "../offline/ports";
import type { DeviceEvent } from "../offline/wire/deviceEvent";
import type { HolderRef } from "../offline/wire/holder";
import { allIn, type AppRecords, readIn } from "./appRecords";
import type { Outcome } from "./outcomes";
import { type RecordState, recordState } from "./recordState";

/** What this phone recorded about one parcel. */
export interface Custody {
  readonly parcelId: string;
  readonly takenAtMs: number;
  readonly takenFrom: HolderRef | null;
  readonly release: {
    readonly sequence: number;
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
  readonly lastTry: { readonly atMs: number; readonly reason: string } | null;
}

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
}

interface Cursor {
  readonly sequence: number;
}

const PAGE = 100;
const KEPT_MS = 14 * 86_400_000;
const CURSOR = "book";

const idOf = (payload: DeviceEvent["payload"]) => String(payload["parcel_id"]);

/** Follows the phone's own log. The log is what counts; this only says it per parcel. */
export class ParcelBook {
  constructor(
    private readonly records: AppRecords,
    private readonly log: Pick<EventLog, "after">,
    /** The rider this phone speaks for. Another rider can be on the other side of a hand-off. */
    private readonly riderId: string,
  ) {}

  async read(): Promise<Book> {
    await this.catchUp();
    return this.records.within(async (tx) => {
      const all = await Promise.all(
        (await allIn<Custody>(tx, "app_custody")).map((custody) => this.judged(tx, custody)),
      );
      const newestMs = Math.max(
        0,
        ...all.map(({ release, takenAtMs }) => release?.atMs ?? takenAtMs),
      );
      for (const { parcelId, release } of all) {
        const isOver = release?.recordState === "CONFIRMED" && release.atMs < newestMs - KEPT_MS;
        if (isOver) await tx.delete("app_custody", parcelId);
      }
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
          .filter(({ release }) => !["CONFIRMED", "REFUSED"].includes(release?.recordState ?? ""))
          .sort(oldestFirst),
        toGive: all.filter(
          ({ release }) =>
            release?.isProven && release.gaveAtMs === null && release.stillHereAtMs === null,
        ),
        stillHere,
        refused,
        given: all.filter(({ release }) => release?.isProven && release.gaveAtMs !== null),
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
    return holder?.kind === "RIDER" && holder.id === this.riderId;
  }

  private async catchUp(): Promise<void> {
    for (;;) {
      const from = (await this.records.read<Cursor>("app_state", CURSOR))?.sequence ?? 0;
      const page = await this.log.after(from, PAGE);
      if (page.length === 0) return;
      await this.records.within(async (tx) => {
        const now = (await readIn<Cursor>(tx, "app_state", CURSOR))?.sequence ?? 0;
        for (const { event } of page) if (event.sequence > now) await this.follow(tx, event);
        const sequence = Math.max(now, page.at(-1)?.event.sequence ?? now);
        await tx.put("app_state", CURSOR, JSON.stringify({ sequence }));
      });
    }
  }

  private async follow(tx: RecordTransaction, event: DeviceEvent): Promise<void> {
    const { payload, sequence, occurred_at_ms: atMs, kind } = event;
    const parcelId = idOf(payload);
    const known = await readIn<Custody>(tx, "app_custody", parcelId);
    const save = (custody: Custody) =>
      tx.put("app_custody", parcelId, JSON.stringify(custody satisfies Custody));
    const from = payload["from_holder"] as unknown as HolderRef;
    const to = payload["to_holder"] as unknown as HolderRef;
    if (kind === "ATTEMPT_FAILED") {
      if (known) await save({ ...known, lastTry: { atMs, reason: String(payload["reason"]) } });
    } else if (this.isMe(to)) {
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

  private async judged(tx: RecordTransaction, custody: Custody): Promise<Custody> {
    const { acknowledgedThrough } = JSON.parse(
      (await tx.get("state", "standing")) ?? '{"acknowledgedThrough":0}',
    ) as { acknowledgedThrough: number };
    const stateOf = async (sequence: number, kind: string, isProven: boolean) => {
      const outcome = await readIn<Outcome>(tx, "app_outcomes", sequenceKey(sequence));
      const event = { kind, payload: { grant_id: isProven ? "proven" : null } };
      return recordState(event as unknown as DeviceEvent, sequence <= acknowledgedThrough, outcome);
    };
    const takeState = await stateOf(custody.takeSequence, "COLLECT", true);
    const { release } = custody;
    if (release === null) return { ...custody, takeState };
    const { sequence, kind, isProven } = release;
    return {
      ...custody,
      takeState,
      release: { ...release, recordState: await stateOf(sequence, kind, isProven) },
    };
  }
}

export interface RecordLine {
  readonly event: DeviceEvent;
  readonly state: RecordState;
  readonly reason: string | null;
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
        const key = sequenceKey(event.sequence);
        const outcome = await readIn<Outcome>(tx, "app_outcomes", key);
        const reason = outcome?.reason ?? null;
        return { event, state: recordState(event, isSent, outcome), reason };
      }),
    ),
  );
  return { lines, hasOlder: latest.length > shown.length };
}
