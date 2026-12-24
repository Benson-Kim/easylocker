import { toHex } from "../crypto";
import { OfflineError } from "../errors";
import type { DurableStore, RandomSource, SecureKeyStore } from "../ports";
import { isDatabaseKey, type SqlConnection, SqliteRecordStore } from "./sqliteRecordStore";

const DATABASE_KEY = "database_key";
const KEY_BYTES = 32;

export interface DatabaseFile {
  /** False only when it is certain that no part of the database is on the phone. */
  exists(): Promise<boolean>;
  /** Creates the file when there is none. */
  connect(): Promise<SqlConnection>;
}

/** In both cases the file stays as it is, with every unsent event in it. */
export type LockedReason = "KEY_MISSING" | "KEY_DOES_NOT_FIT";

export type StoreOpening =
  | { readonly state: "OPEN"; readonly store: DurableStore }
  | { readonly state: "LOCKED"; readonly reason: LockedReason };

export interface StoreParts {
  readonly keys: SecureKeyStore;
  readonly database: DatabaseFile;
  readonly random: RandomSource;
}

/** Makes a key only when there is no database. A new key would shut away the events in an old one. */
export async function openStore({ keys, database, random }: StoreParts): Promise<StoreOpening> {
  const stored = await keys.read(DATABASE_KEY);
  if (isDatabaseKey(stored)) return unlock(database, stored);
  if (await database.exists()) return { state: "LOCKED", reason: "KEY_MISSING" };
  const databaseKey = toHex(random.bytes(KEY_BYTES));
  await keys.write(DATABASE_KEY, databaseKey);
  return unlock(database, databaseKey);
}

async function unlock(database: DatabaseFile, databaseKey: string): Promise<StoreOpening> {
  try {
    const store = await SqliteRecordStore.open(await database.connect(), databaseKey);
    return { state: "OPEN", store };
  } catch (error) {
    if (error instanceof OfflineError && error.code === "DATABASE_UNREADABLE") {
      return { state: "LOCKED", reason: "KEY_DOES_NOT_FIT" };
    }
    throw error;
  }
}
