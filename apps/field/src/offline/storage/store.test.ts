import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

import { afterAll, describe, expect, test } from "vitest";

import { signerOf } from "../crypto";
import { createLog, EventLog } from "../eventLog";
import type { DurableStore, RecordTransaction } from "../ports";
import { CountingRandom, FakeClock, seedOf } from "../testing/fakes";
import { MemoryDisk, MemoryStore } from "../testing/memoryStore";
import { openNodeConnection } from "../testing/nodeSqlite";
import { type SqlConnection, SqlError, SqliteRecordStore } from "./sqliteRecordStore";

const folder = mkdtempSync(join(tmpdir(), "field-store-"));
const connections: ReturnType<typeof openNodeConnection>[] = [];
let files = 0;

afterAll(() => {
  connections.forEach((connection) => connection.close());
  rmSync(folder, { recursive: true });
});

function connect(path: string) {
  const connection = openNodeConnection(path);
  connections.push(connection);
  return connection;
}

function newPath(): string {
  files += 1;
  return join(folder, `${files}.db`);
}

type Open = () => Promise<DurableStore>;

const kinds: readonly [string, () => Open][] = [
  [
    "memory",
    () => {
      const disk = new MemoryDisk();
      return async () => new MemoryStore(disk);
    },
  ],
  [
    "SQLite",
    () => {
      const path = newPath();
      return () => SqliteRecordStore.open(connect(path), null);
    },
  ],
];

describe.each(kinds)("the %s store", (_, make) => {
  test("lists in key order, after a key, up to a limit, in one collection", async () => {
    const store = await make()();
    await store.transaction(async (tx) => {
      for (const key of ["c", "a", "d", "b"]) await tx.insert("one", key, key.toUpperCase());
      await tx.put("two", "bb", "x");
      await tx.put("one", "d", "changed");
    });
    await store.transaction(async (tx) => {
      expect(await tx.list("one", { after: "a", limit: 2 })).toEqual([
        { key: "b", value: "B" },
        { key: "c", value: "C" },
      ]);
      expect(await tx.get("one", "d")).toBe("changed");
      expect(await tx.get("two", "a")).toBeNull();
      await tx.delete("one", "a");
      expect(await tx.list("one", { limit: 9 })).toHaveLength(3);
      await tx.clear();
      expect(await tx.list("two", { limit: 9 })).toEqual([]);
    });
  });

  test("keeps all of a transaction or none of it", async () => {
    const store = await make()();
    await store.transaction((tx) => tx.insert("one", "a", "first"));
    const twice = store.transaction(async (tx) => {
      await tx.put("one", "b", "second");
      await tx.insert("one", "a", "again");
    });
    await expect(twice).rejects.toMatchObject({ code: "RECORD_EXISTS" });
    const thrown = store.transaction(async (tx) => {
      await tx.put("one", "b", "second");
      throw new Error("the work failed");
    });
    await expect(thrown).rejects.toThrow("the work failed");
    const left = await store.transaction((tx) => tx.list("one", { limit: 9 }));
    expect(left).toEqual([{ key: "a", value: "first" }]);
  });

  test("runs one transaction at a time across two instances", async () => {
    const open = make();
    const stores = [await open(), await open()] as const;
    const add = (store: DurableStore) =>
      store.transaction(async (tx) => {
        const count = Number((await tx.get("one", "count")) ?? "0");
        await Promise.resolve();
        await tx.put("one", "count", String(count + 1));
      });
    for (let n = 0; n < 10; n += 1) await add(stores[n % 2 === 0 ? 0 : 1]);
    await Promise.all(Array.from({ length: 10 }, () => add(stores[0])));
    expect(await stores[1].transaction((tx) => tx.get("one", "count"))).toBe("20");
  });

  test("refuses a transaction that is used after it ended", async () => {
    const store = await make()();
    let kept: RecordTransaction | null = null;
    await store.transaction(async (tx) => {
      kept = tx;
    });
    const late = (kept as RecordTransaction | null)?.put("one", "a", "late");
    await expect(late).rejects.toMatchObject({ code: "STORAGE_FAILED" });
  });
});

test("an event log on SQLite is whole after it is opened again", async () => {
  const path = newPath();
  const signer = signerOf("ed25519", seedOf(5));
  const options = {
    deviceId: "device-1",
    signer,
    clock: new FakeClock(),
    random: new CountingRandom(),
  };
  const store = await SqliteRecordStore.open(connect(path), null);
  await store.transaction((tx) =>
    createLog(tx, { deviceId: "device-1", publicKey: signer.publicKey }),
  );
  const log = await EventLog.open({ ...options, store });
  const draft = (n: number) => ({
    kind: "HEARTBEAT",
    payload: { note: "habari 😀", n },
    idempotencyKey: `key ${n}`,
  });
  const written = await Promise.all([1, 2, 3].map((n) => log.append(draft(n))));
  const again = await SqliteRecordStore.open(connect(path), null);
  const reopened = await EventLog.open({ ...options, store: again });
  expect(reopened.health).toEqual({ state: "SOUND", repaired: false });
  expect(await reopened.unacknowledged(10)).toEqual(written);
});

test("a full SQLite file refuses the write and keeps what it had", async () => {
  const connection = connect(newPath());
  const store = await SqliteRecordStore.open(connection, null);
  await store.transaction((tx) => tx.put("one", "a", "kept"));
  await connection.rows("PRAGMA max_page_count = 4", []);
  const big = store.transaction((tx) => tx.put("one", "b", "x".repeat(200_000)));
  await expect(big).rejects.toMatchObject({ code: "STORAGE_FULL" });
  expect(await store.transaction((tx) => tx.get("one", "a"))).toBe("kept");
  expect(await store.transaction((tx) => tx.get("one", "b"))).toBeNull();
});

test("a commit that fails is reported and leaves the store usable", async () => {
  const real = connect(newPath());
  let failNext = false;
  const connection: SqlConnection = {
    rows: real.rows,
    execute: (sql) => {
      if (sql !== "COMMIT" || !failNext) return real.execute(sql);
      failNext = false;
      return Promise.reject(new SqlError(10));
    },
  };
  const store = await SqliteRecordStore.open(connection, null);
  failNext = true;
  const lost = store.transaction((tx) => tx.put("one", "a", "lost"));
  await expect(lost).rejects.toMatchObject({ code: "STORAGE_FAILED" });
  expect(await store.transaction((tx) => tx.get("one", "a"))).toBeNull();
});

test("an encrypted store is refused when the build has no encryption or the key is odd", async () => {
  const key = "ab".repeat(32);
  const plain = SqliteRecordStore.open(connect(newPath()), key);
  await expect(plain).rejects.toMatchObject({
    code: "STORAGE_FAILED",
    message: expect.not.stringContaining(key) as string,
  });
  const odd = SqliteRecordStore.open(connect(newPath()), `${key}'; --`);
  await expect(odd).rejects.toMatchObject({ code: "STORAGE_FAILED" });
});

test("a file from another version, or one that cannot write durably, is refused", async () => {
  const path = newPath();
  await connect(path).execute("PRAGMA user_version = 7");
  await expect(SqliteRecordStore.open(connect(path), null)).rejects.toMatchObject({
    code: "STORAGE_FAILED",
  });
  await expect(SqliteRecordStore.open(connect(":memory:"), null)).rejects.toMatchObject({
    code: "STORAGE_FAILED",
  });
});
