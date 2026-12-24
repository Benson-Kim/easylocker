import * as SecureStore from "expo-secure-store";

import type { SecureKeyStore } from "../ports";

const options: SecureStore.SecureStoreOptions = { keychainService: "field-offline-core" };

export const expoKeyStore: SecureKeyStore = {
  read: (name) => SecureStore.getItemAsync(name, options),
  write: (name, value) => SecureStore.setItemAsync(name, value, options),
  remove: (name) => SecureStore.deleteItemAsync(name, options),
};
