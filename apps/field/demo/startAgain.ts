import { countUnsent } from "../src/offline/eventLog";
import { type PairingParts, unpair } from "../src/offline/pairing";
import type { Clock } from "../src/offline/ports";

/** Clears the phone as if the demo had just been installed. The language and sounds stay. */
export async function startAgain(parts: Omit<PairingParts, "clock">, clock: Clock): Promise<void> {
  const unsentEvents = await parts.store.transaction(countUnsent);
  await unpair({ ...parts, clock }, { unsentEvents });
  for (const name of ["session", "rider", "phone_owner"]) await parts.keys.remove(name);
}
