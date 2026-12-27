import type { SecureKeyStore } from "../offline/ports";
import type { Preferences } from "../screens/me";

const NAME = "preferences";
export const FIRST_PREFERENCES: Preferences = { language: "en", sound: true, vibration: true };

export interface NoticeRead {
  readonly atMs: number;
  readonly version: number;
}

/** Raise it when the words of "What we record about you" change, and everyone reads them again. */
export const NOTICE_VERSION = 1;

/** Kept with the keys, because they are needed before the database is open. */
export async function readPreferences(keys: SecureKeyStore): Promise<Preferences> {
  try {
    const stored = JSON.parse((await keys.read(NAME)) ?? "null") as Partial<Preferences> | null;
    return {
      language: stored?.language === "sw" ? "sw" : "en",
      sound: stored?.sound ?? true,
      vibration: stored?.vibration ?? true,
    };
  } catch {
    return FIRST_PREFERENCES;
  }
}

/** A choice that could not be kept still holds until the app closes. */
export function keepPreferences(keys: SecureKeyStore, preferences: Preferences): Promise<void> {
  return keys.write(NAME, JSON.stringify(preferences)).catch(() => undefined);
}
