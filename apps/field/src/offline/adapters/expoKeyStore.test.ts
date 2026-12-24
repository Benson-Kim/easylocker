import { beforeEach, expect, test, vi } from "vitest";

import { expoKeyStore } from "./expoKeyStore";

/** As `expo-secure-store` on Android: reads come from memory, and a failed save goes unreported. */
const phone = vi.hoisted(() => ({
  memory: new Map<string, string>(),
  disk: new Map<string, string>(),
  isFull: false,
  dropsWrites: false,
  commit(): boolean {
    if (!phone.isFull) phone.disk = new Map(phone.memory);
    return !phone.isFull;
  },
}));

vi.mock("expo-secure-store", () => ({
  getItemAsync: async (name: string) => phone.memory.get(name) ?? null,
  setItemAsync: async (name: string, value: string) => {
    if (!phone.dropsWrites) phone.memory.set(name, value);
    phone.commit();
  },
  deleteItemAsync: async (name: string) => {
    phone.memory.delete(name);
    if (!phone.commit()) throw new Error("Could not delete the item from SecureStore");
  },
}));

beforeEach(() => {
  phone.memory.clear();
  phone.disk.clear();
  phone.isFull = false;
  phone.dropsWrites = false;
});

test("a value that was written is on disk and reads back", async () => {
  await expoKeyStore.write("name", "value");
  expect([...phone.disk]).toEqual([["name", "value"]]);
  expect(await expoKeyStore.read("name")).toBe("value");
  await expoKeyStore.remove("name");
  expect(await expoKeyStore.read("name")).toBeNull();
});

test("a write that reads back differently is an error", async () => {
  phone.dropsWrites = true;
  await expect(expoKeyStore.write("name", "value")).rejects.toMatchObject({
    code: "KEY_NOT_SAVED",
  });
});

test("a write that reached memory but not the disk is an error", async () => {
  phone.isFull = true;
  await expect(expoKeyStore.write("name", "value")).rejects.toMatchObject({
    code: "STORAGE_FAILED",
  });
  expect(phone.memory.get("name")).toBe("value");
});
