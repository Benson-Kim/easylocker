import { Directory, File, Paths } from "expo-file-system";
import { defaultDatabaseDirectory } from "expo-sqlite";

import { OfflineError } from "../errors";
import type { TextFile } from "../ports";

const PROBE = "listing-probe";

/**
 * Expo answers "not there" and "empty" for a folder that it could not read. A list counts only
 * when it shows a file that was put there just before.
 */
function namesIn(folder: Directory): readonly string[] {
  const probe = new File(folder, PROBE);
  probe.create({ overwrite: true });
  const names = folder.list().map(({ name }) => name);
  probe.delete();
  if (!names.includes(PROBE)) throw new Error("the folder could not be read");
  return names;
}

/** The write-ahead log can hold events that the main file does not have yet, so any part counts. */
export function databaseFileExists(databaseName: string): boolean {
  const folder = new Directory(`file://${String(defaultDatabaseDirectory)}`);
  try {
    return (
      namesIn(folder.parentDirectory).includes(folder.name) &&
      namesIn(folder).some((name) => name.startsWith(databaseName))
    );
  } catch {
    throw new OfflineError("STORAGE_FAILED", "the app could not look for its database");
  }
}

export function expoTextFile(name: string): TextFile {
  const file = () => new File(Paths.document, name);
  return {
    read: async () => (file().exists ? file().text() : null),
    write: async (text) => {
      file().create({ overwrite: true });
      await file().write(text);
    },
    remove: async () => {
      if (file().exists) file().delete();
    },
  };
}

export const expoPairingMarker = expoTextFile("pairing.json");
