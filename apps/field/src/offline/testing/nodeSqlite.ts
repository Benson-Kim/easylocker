import { DatabaseSync } from "node:sqlite";

import { type SqlConnection, SqlError } from "../storage/sqliteRecordStore";

function guarded<Result>(call: () => Result): Promise<Result> {
  try {
    return Promise.resolve(call());
  } catch (error) {
    const code = (error as { errcode?: unknown }).errcode;
    return Promise.reject(new SqlError(typeof code === "number" ? code : null));
  }
}

/** Real SQLite under Node, so the statements the phone will run are run here. */
export function openNodeConnection(path: string): SqlConnection & { close(): void } {
  const database = new DatabaseSync(path);
  return {
    execute: (sql) => guarded(() => database.exec(sql)),
    rows: (sql, parameters) =>
      guarded(() => database.prepare(sql).all(...parameters) as Record<string, unknown>[]),
    close: () => database.close(),
  };
}
