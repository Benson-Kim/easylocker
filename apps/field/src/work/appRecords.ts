import type { DurableStore, RecordTransaction } from "../offline/ports";

/**
 * What the screens keep beside the log, in the same encrypted store. It outlives a lost key, and is
 * cleared when someone else pairs the phone. None of it is ever sent as if it were a signed record.
 */
export const APP_COLLECTIONS = [
  "app_parcels",
  "app_custody",
  "app_last",
  "app_outcomes",
  "app_visits",
  "app_state",
  "app_shelves",
  "app_holds",
  "app_by",
] as const;
export type AppCollection = (typeof APP_COLLECTIONS)[number];

export class AppRecords {
  constructor(private readonly store: DurableStore) {}

  within<Result>(work: (tx: RecordTransaction) => Promise<Result>): Promise<Result> {
    return this.store.transaction(work);
  }

  read<Value>(collection: AppCollection, key: string): Promise<Value | null> {
    return this.within((tx) => readIn<Value>(tx, collection, key));
  }

  write(collection: AppCollection, key: string, value: object): Promise<void> {
    return this.within((tx) => tx.put(collection, key, JSON.stringify(value)));
  }

  all<Value>(collection: AppCollection): Promise<readonly Value[]> {
    return this.within((tx) => allIn<Value>(tx, collection));
  }
}

export async function readIn<Value>(
  tx: RecordTransaction,
  collection: AppCollection,
  key: string,
): Promise<Value | null> {
  const text = await tx.get(collection, key);
  return text === null ? null : (JSON.parse(text) as Value);
}

const PAGE = 200;

export async function allIn<Value>(
  tx: RecordTransaction,
  collection: AppCollection,
): Promise<readonly Value[]> {
  const found: Value[] = [];
  let after = "";
  for (;;) {
    const page = await tx.list(collection, { after, limit: PAGE });
    for (const { value } of page) found.push(JSON.parse(value) as Value);
    if (page.length < PAGE) return found;
    after = page.at(-1)?.key ?? after;
  }
}
