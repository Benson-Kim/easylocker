import { OfflineError } from "./errors";
import type { SecureKeyStore } from "./ports";

/** Turns a write or removal that did not take effect into an error. */
export function checkedKeyStore(inner: SecureKeyStore): SecureKeyStore {
  const requireStored = async (name: string, expected: string | null) => {
    if ((await inner.read(name)) !== expected) {
      throw new OfflineError("KEY_NOT_SAVED", "the secure storage did not keep the change");
    }
  };
  return {
    read: (name) => inner.read(name),
    write: async (name, value) => {
      await inner.write(name, value);
      await requireStored(name, value);
    },
    remove: async (name) => {
      await inner.remove(name);
      await requireStored(name, null);
    },
  };
}
