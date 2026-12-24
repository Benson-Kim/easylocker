import {
  existsSync,
  mkdirSync,
  mkdtempSync,
  readdirSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { basename, dirname, join } from "node:path";

import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { CountingRandom, MemoryKeyStore } from "../testing/fakes";
import { openNodeConnection } from "../testing/nodeSqlite";
import { openFieldStore } from "./openFieldStore";

const phone = vi.hoisted(() => ({
  files: "",
  keyOfDatabase: null as string | null,
  isBlind: false,
  close: [] as (() => void)[],
}));

vi.mock("expo-sqlite", () => ({
  get defaultDatabaseDirectory() {
    return join(phone.files, "SQLite");
  },
  /** Plain SQLite that refuses every statement after a wrong key, as SQLCipher does. */
  openDatabaseAsync: async (name: string) => {
    mkdirSync(join(phone.files, "SQLite"), { recursive: true });
    const connection = openNodeConnection(join(phone.files, "SQLite", name));
    phone.close.push(() => connection.close());
    let isLocked = true;
    const requireOpen = () => {
      if (isLocked) throw new Error("Error code 26: file is not a database");
    };
    return {
      execAsync: async (sql: string) => {
        const key = /^PRAGMA key = "x'(\w+)'"$/.exec(sql)?.[1];
        if (key === undefined) {
          if (!sql.startsWith("PRAGMA busy_timeout")) requireOpen();
          return connection.execute(sql);
        }
        phone.keyOfDatabase ??= key;
        isLocked = key !== phone.keyOfDatabase;
      },
      getAllAsync: async (sql: string, parameters: string[]) => {
        if (sql === "PRAGMA cipher_version") return [{ cipher_version: "4" }];
        requireOpen();
        return connection.rows(sql, parameters);
      },
    };
  },
}));

vi.mock("expo-file-system", () => {
  const pathOf = (uri: string) => uri.replace("file://", "");
  class Directory {
    constructor(readonly uri: string) {}
    get name() {
      return basename(this.uri);
    }
    get parentDirectory() {
      return new Directory(dirname(this.uri));
    }
    list() {
      return phone.isBlind ? [] : readdirSync(pathOf(this.uri)).map((name) => ({ name }));
    }
  }
  class File {
    private readonly path: string;
    constructor(folder: Directory, name: string) {
      this.path = join(pathOf(folder.uri), name);
    }
    create() {
      writeFileSync(this.path, "");
    }
    delete() {
      rmSync(this.path);
    }
  }
  return { Directory, File, Paths: {} };
});

let keys: MemoryKeyStore;
const open = () => openFieldStore(keys, new CountingRandom(keys.values.size + 1));
const databasePath = () => join(phone.files, "SQLite", "field-events.db");

beforeEach(() => {
  phone.files = mkdtempSync(join(tmpdir(), "field-store-"));
  phone.keyOfDatabase = null;
  phone.isBlind = false;
  keys = new MemoryKeyStore();
});

afterEach(() => {
  for (const close of phone.close.splice(0)) close();
  rmSync(phone.files, { recursive: true });
});

async function writeOneEvent(): Promise<string> {
  const opening = await open();
  if (opening.state !== "OPEN") throw new Error("the store did not open");
  await opening.store.transaction((tx) => tx.put("events", "1", "unsent"));
  return keys.values.get("database_key") ?? "";
}

test("a new phone gets a key, and the next start opens the same database", async () => {
  const key = await writeOneEvent();
  expect(key).toMatch(/^[0-9a-f]{64}$/);
  const again = await open();
  expect(keys.values.get("database_key")).toBe(key);
  if (again.state !== "OPEN") throw new Error("the store did not open");
  expect(await again.store.transaction((tx) => tx.get("events", "1"))).toBe("unsent");
});

test.each([
  ["missing", null],
  ["empty", ""],
  ["cut short", "ab12"],
])("a %s key never makes a new one while a database exists", async (_, stored) => {
  const key = await writeOneEvent();
  if (stored === null) keys.values.clear();
  else keys.values.set("database_key", stored);
  const before = readFileSync(databasePath());
  expect(await open()).toEqual({ state: "LOCKED", reason: "KEY_MISSING" });
  expect(keys.values.get("database_key") ?? null).toBe(stored);
  expect(readFileSync(databasePath())).toEqual(before);
  keys.values.set("database_key", key);
  expect((await open()).state).toBe("OPEN");
});

test("a leftover write-ahead log counts as a database", async () => {
  mkdirSync(join(phone.files, "SQLite"));
  writeFileSync(`${databasePath()}-wal`, "events");
  expect(await open()).toEqual({ state: "LOCKED", reason: "KEY_MISSING" });
});

test("a key that does not open the database locks the store", async () => {
  await writeOneEvent();
  keys.values.set("database_key", "cd".repeat(32));
  expect(await open()).toEqual({ state: "LOCKED", reason: "KEY_DOES_NOT_FIT" });
});

test("no key is made when the phone cannot say whether a database exists", async () => {
  phone.isBlind = true;
  await expect(open()).rejects.toMatchObject({ code: "STORAGE_FAILED" });
  expect(keys.values.size).toBe(0);
});

test("no database is made when its key could not be saved", async () => {
  keys.failAt = 1;
  await expect(open()).rejects.toMatchObject({ code: "STORAGE_FAILED" });
  expect(existsSync(databasePath())).toBe(false);
});
