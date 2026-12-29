import type { AppRecords } from "../work/appRecords";

export type HoldReason = "NO_CODE" | "SELLER" | "SUPPORT" | "OTHER";

/** A customer who waits, so that the next one can be served. What they typed is never kept. */
export interface Hold {
  readonly parcelId: string;
  readonly why: HoldReason;
  readonly sinceMs: number;
  readonly by: string | null;
}

export class Holds {
  constructor(private readonly records: AppRecords) {}

  async all(): Promise<readonly Hold[]> {
    const kept = await this.records.all<Hold>("app_holds");
    return [...kept].sort((a, b) => a.sinceMs - b.sinceMs);
  }

  /** The first moment counts, so that nobody waits longer because they were asked again. */
  put(hold: Hold): Promise<void> {
    return this.records.within(async (tx) => {
      const before = await tx.get("app_holds", hold.parcelId);
      const sinceMs = before === null ? hold.sinceMs : (JSON.parse(before) as Hold).sinceMs;
      await tx.put("app_holds", hold.parcelId, JSON.stringify({ ...hold, sinceMs }));
    });
  }

  end(parcelId: string): Promise<void> {
    return this.records.within((tx) => tx.delete("app_holds", parcelId));
  }
}
