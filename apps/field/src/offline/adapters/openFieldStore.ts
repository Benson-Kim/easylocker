import type { RandomSource, SecureKeyStore } from "../ports";
import { openStore, type StoreOpening } from "../storage/openStore";
import { databaseFileExists } from "./expoFiles";
import { openExpoConnection } from "./expoSqlite";

const DATABASE_NAME = "field-events.db";

/** A locked store is a state to show, not an error. The file is never replaced. */
export function openFieldStore(keys: SecureKeyStore, random: RandomSource): Promise<StoreOpening> {
  const database = {
    exists: async () => databaseFileExists(DATABASE_NAME),
    connect: () => openExpoConnection(DATABASE_NAME),
  };
  return openStore({ keys, random, database });
}
