import * as SecureStore from "expo-secure-store";

import { checkedKeyStore } from "../checkedKeyStore";
import { OfflineError } from "../errors";
import type { SecureKeyStore } from "../ports";

const options: SecureStore.SecureStoreOptions = { keychainService: "field-offline-core" };
const NEVER_USED = "flush";

/** The native message is dropped, and with it any chance that it quotes a value. */
async function guarded<Result>(call: Promise<Result>): Promise<Result> {
  try {
    return await call;
  } catch {
    throw new OfflineError("STORAGE_FAILED", "the secure storage refused a call");
  }
}

/**
 * `setItemAsync` ignores a failed write to disk, and a read then still answers from memory.
 * `deleteItemAsync` does report it, and Android writes the whole file again if the last write
 * failed. So deleting a name that never existed proves that the value is on disk.
 */
export const expoKeyStore: SecureKeyStore = checkedKeyStore({
  read: (name) => guarded(SecureStore.getItemAsync(name, options)),
  write: async (name, value) => {
    await guarded(SecureStore.setItemAsync(name, value, options));
    await guarded(SecureStore.deleteItemAsync(NEVER_USED, options));
  },
  remove: (name) => guarded(SecureStore.deleteItemAsync(name, options)),
});
