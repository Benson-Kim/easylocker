import { OfflineError } from "../errors";
import type { DurableStore, RecordTransaction, StoredRecord } from "../ports";

type Row = Readonly<Record<string, unknown>>;

/** One connection that nothing else uses. Rejects with a `SqlError`, never with the SQL text. */
export interface SqlConnection {
  execute(sql: string): Promise<void>;
  rows(sql: string, parameters: readonly (string | number)[]): Promise<readonly Row[]>;
}

export class SqlError extends Error {
  override readonly name = "SqlError";

  constructor(readonly resultCode: number | null) {
    super(`the database refused a statement (code ${resultCode ?? "unknown"})`);
  }
}

const SQLITE_FULL = 13;
const SQLITE_CONSTRAINT = 19;
const SQLITE_NOT_A_DATABASE = 26;
const SYNCHRONOUS_FULL = 2;
const FORMAT_VERSION = 1;
const LOCK_WAIT_MS = 30_000;
const HEX_KEY = /^[0-9a-f]{64}$/;

export function isDatabaseKey(text: string | null): text is string {
  return text !== null && HEX_KEY.test(text);
}

const CREATE_TABLE = `CREATE TABLE IF NOT EXISTS records (
  collection TEXT NOT NULL,
  key TEXT NOT NULL,
  value TEXT NOT NULL,
  PRIMARY KEY (collection, key)
) WITHOUT ROWID`;

function toOfflineError(error: unknown): unknown {
  if (!(error instanceof SqlError)) return error;
  const primaryCode = error.resultCode === null ? null : error.resultCode & 0xff;
  if (primaryCode === SQLITE_FULL) {
    return new OfflineError("STORAGE_FULL", "there is no room left on this device");
  }
  if (primaryCode === SQLITE_CONSTRAINT) {
    return new OfflineError("RECORD_EXISTS", "this record is already stored");
  }
  if (primaryCode === SQLITE_NOT_A_DATABASE) {
    return new OfflineError("DATABASE_UNREADABLE", "the key does not open the database");
  }
  return new OfflineError("STORAGE_FAILED", error.message);
}

async function pragma(connection: SqlConnection, name: string): Promise<unknown> {
  const [row] = await connection.rows(`PRAGMA ${name}`, []);
  return row === undefined ? null : Object.values(row)[0];
}

async function unlock(connection: SqlConnection, databaseKey: string): Promise<void> {
  if (!isDatabaseKey(databaseKey)) {
    throw new OfflineError("STORAGE_FAILED", "the database key is not usable");
  }
  await connection.execute(`PRAGMA key = "x'${databaseKey}'"`);
  if (!(await pragma(connection, "cipher_version"))) {
    throw new OfflineError("STORAGE_FAILED", "this build cannot encrypt the database");
  }
}

async function prepare(connection: SqlConnection): Promise<void> {
  await connection.execute(`PRAGMA busy_timeout = ${LOCK_WAIT_MS}`);
  await connection.rows("PRAGMA journal_mode = WAL", []);
  await connection.execute("PRAGMA synchronous = FULL");
  const isDurable =
    (await pragma(connection, "journal_mode")) === "wal" &&
    (await pragma(connection, "synchronous")) === SYNCHRONOUS_FULL;
  if (!isDurable) {
    throw new OfflineError("STORAGE_FAILED", "the database cannot promise durable writes");
  }
  const version = await pragma(connection, "user_version");
  if (version !== 0 && version !== FORMAT_VERSION) {
    throw new OfflineError("STORAGE_FAILED", "the database was written by another version");
  }
  await connection.execute(CREATE_TABLE);
  await connection.execute(`PRAGMA user_version = ${FORMAT_VERSION}`);
}

/** The store port over one SQLite connection. */
export class SqliteRecordStore implements DurableStore {
  private queue: Promise<unknown> = Promise.resolve();

  private constructor(private readonly connection: SqlConnection) {}

  /** `databaseKey` is 32 bytes in hexadecimal. Only tests on plain SQLite pass null. */
  static async open(
    connection: SqlConnection,
    databaseKey: string | null,
  ): Promise<SqliteRecordStore> {
    try {
      if (databaseKey !== null) await unlock(connection, databaseKey);
      await prepare(connection);
    } catch (error) {
      throw toOfflineError(error);
    }
    return new SqliteRecordStore(connection);
  }

  transaction<Result>(work: (tx: RecordTransaction) => Promise<Result>): Promise<Result> {
    const turn = this.queue.then(() => this.run(work));
    this.queue = turn.catch(() => undefined);
    return turn;
  }

  private async run<Result>(work: (tx: RecordTransaction) => Promise<Result>): Promise<Result> {
    const tx = new SqliteTransaction(this.connection);
    try {
      await this.connection.execute("BEGIN IMMEDIATE");
      const result = await work(tx);
      tx.close();
      await this.connection.execute("COMMIT");
      return result;
    } catch (error) {
      tx.close();
      await this.connection.execute("ROLLBACK").catch(() => undefined);
      throw toOfflineError(error);
    }
  }
}

class SqliteTransaction implements RecordTransaction {
  private isOpen = true;

  constructor(private readonly connection: SqlConnection) {}

  close(): void {
    this.isOpen = false;
  }

  async get(collection: string, key: string): Promise<string | null> {
    const [row] = await this.query("SELECT value FROM records WHERE collection = ? AND key = ?", [
      collection,
      key,
    ]);
    return row === undefined ? null : String(row["value"]);
  }

  async list(
    collection: string,
    { after = "", limit }: { readonly after?: string; readonly limit: number },
  ): Promise<readonly StoredRecord[]> {
    const rows = await this.query(
      "SELECT key, value FROM records WHERE collection = ? AND key > ? ORDER BY key LIMIT ?",
      [collection, after, limit],
    );
    return rows.map((row) => ({ key: String(row["key"]), value: String(row["value"]) }));
  }

  async insert(collection: string, key: string, value: string): Promise<void> {
    await this.query("INSERT INTO records (collection, key, value) VALUES (?, ?, ?)", [
      collection,
      key,
      value,
    ]);
  }

  async put(collection: string, key: string, value: string): Promise<void> {
    await this.query(
      `INSERT INTO records (collection, key, value) VALUES (?, ?, ?)
       ON CONFLICT (collection, key) DO UPDATE SET value = excluded.value`,
      [collection, key, value],
    );
  }

  async delete(collection: string, key: string): Promise<void> {
    await this.query("DELETE FROM records WHERE collection = ? AND key = ?", [collection, key]);
  }

  async clear(): Promise<void> {
    await this.query("DELETE FROM records", []);
  }

  private async query(sql: string, parameters: readonly (string | number)[]) {
    if (!this.isOpen) throw new OfflineError("STORAGE_FAILED", "the transaction has ended");
    try {
      return await this.connection.rows(sql, parameters);
    } catch (error) {
      throw toOfflineError(error);
    }
  }
}
