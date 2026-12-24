import { openDatabaseAsync } from "expo-sqlite";

import { type SqlConnection, SqlError } from "../storage/sqliteRecordStore";

const RESULT_CODE = /Error code (\d+)/;

/** The native message can quote the statement, which may hold the database key. Keep the code. */
async function guarded<Result>(call: Promise<Result>): Promise<Result> {
  try {
    return await call;
  } catch (error) {
    const code = error instanceof Error ? RESULT_CODE.exec(error.message)?.[1] : undefined;
    throw new SqlError(code === undefined ? null : Number(code));
  }
}

/** A connection of its own: Expo otherwise shares one, and two users would mix transactions. */
export async function openExpoConnection(databaseName: string): Promise<SqlConnection> {
  const database = await guarded(openDatabaseAsync(databaseName, { useNewConnection: true }));
  return {
    execute: (sql) => guarded(database.execAsync(sql)),
    rows: (sql, parameters) =>
      guarded(database.getAllAsync<Record<string, unknown>>(sql, [...parameters])),
  };
}
