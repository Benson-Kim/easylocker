import { FieldCore } from "./fieldCore";
import { type PairingParts, readPairing } from "./pairing";
import { type DeviceKey, readMarker } from "./pairingMarker";
import type {
  Clock,
  RandomSource,
  SecureKeyStore,
  SigningKeys,
  SyncTransport,
  TextFile,
  Timer,
} from "./ports";
import { RetiredOutbox } from "./retiredOutbox";
import { DEFAULT_SETTINGS, type FieldSettings } from "./settings";
import type { LockedReason, StoreOpening } from "./storage/openStore";

export interface StartOptions {
  readonly openStore: () => Promise<StoreOpening>;
  readonly keys: SecureKeyStore;
  readonly signingKeys: SigningKeys;
  readonly marker: TextFile;
  readonly transport: SyncTransport;
  readonly clock: Clock;
  readonly timer: Timer;
  readonly random: RandomSource;
  readonly settings?: FieldSettings;
}

/** What the app can do now. Only `READY` can record or check codes. */
export type FieldStart =
  | { readonly state: "READY"; readonly core: FieldCore }
  | { readonly state: "NOT_PAIRED"; readonly pairing: PairingParts }
  /** The keys are gone and the log is not. Send what is signed, then pair as a new device. */
  | {
      readonly state: "PAIR_AGAIN";
      readonly previous: DeviceKey | null;
      /** Null when the log is gone too, so nobody can tell. */
      readonly unsentEvents: number | null;
      readonly outbox: RetiredOutbox | null;
      readonly pairing: PairingParts;
    }
  /** The log is on the phone and cannot be opened. Nothing here may be deleted or replaced. */
  | {
      readonly state: "STORE_LOCKED";
      readonly reason: LockedReason;
      readonly previous: DeviceKey | null;
    };

/** The one way into the offline core. Rejects when the phone cannot tell which state it is in. */
export async function startField(options: StartOptions): Promise<FieldStart> {
  const { keys, signingKeys, marker, clock, settings = DEFAULT_SETTINGS } = options;
  const opening = await options.openStore();
  if (opening.state === "LOCKED") {
    const device = await readMarker(marker);
    const previous = typeof device === "string" ? null : device;
    return { state: "STORE_LOCKED", reason: opening.reason, previous };
  }
  const { store } = opening;
  const pairing: PairingParts = { keys, signingKeys, marker, store, clock };
  const found = await readPairing(pairing);
  switch (found.state) {
    case "PAIRED": {
      const core = await FieldCore.open({ ...options, store, settings, pairing: found.pairing });
      return { state: "READY", core };
    }
    case "NEVER_PAIRED":
      return { state: "NOT_PAIRED", pairing };
    case "LOST": {
      const outbox = await RetiredOutbox.open({ ...options, store, settings });
      const unsentEvents = (await outbox?.unsentEvents()) ?? null;
      return { state: "PAIR_AGAIN", previous: found.previous, unsentEvents, outbox, pairing };
    }
  }
}
