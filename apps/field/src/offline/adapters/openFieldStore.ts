import { toHex } from "../crypto";
import type { RandomSource, SecureKeyStore } from "../ports";
import { SqliteRecordStore } from "../storage/sqliteRecordStore";
import { openExpoConnection } from "./expoSqlite";

const DATABASE_KEY = "database_key";
const DATABASE_NAME = "field-events.db";

/** If the key is ever lost, the old file cannot be opened and this rejects. It never starts afresh. */
export async function openFieldStore(
  keys: SecureKeyStore,
  random: RandomSource,
): Promise<SqliteRecordStore> {
  let databaseKey = await keys.read(DATABASE_KEY);
  if (databaseKey === null) {
    databaseKey = toHex(random.bytes(32));
    await keys.write(DATABASE_KEY, databaseKey);
  }
  return SqliteRecordStore.open(await openExpoConnection(DATABASE_NAME), databaseKey);
}
