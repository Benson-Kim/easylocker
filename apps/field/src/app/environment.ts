import type { ReactNode } from "react";

import type {
  Clock,
  RandomSource,
  SecureKeyStore,
  SigningKeys,
  SyncTransport,
  TextFile,
  Timer,
} from "../offline/ports";
import type { StoreOpening } from "../offline/storage/openStore";
import type { Phone } from "../phone/ports";
import type { ServerWork } from "../work/ports";

export interface Environment {
  readonly phone: Phone;
  readonly keys: SecureKeyStore;
  readonly signingKeys: SigningKeys;
  readonly marker: TextFile;
  readonly openStore: () => Promise<StoreOpening>;
  readonly clock: Clock;
  readonly timer: Timer;
  readonly random: RandomSource;
  /** Null when this build names no server that it may use. */
  readonly address: string | null;
  readonly fetch: typeof globalThis.fetch;
  readonly server: ServerWork;
  readonly version: string;
  readonly supportNumber: string | null;
  /** Only the preview gives one, in place of the network. */
  readonly transport?: SyncTransport;
  /** Shown on top of every page. The app itself gives none. */
  readonly mark?: ReactNode;
}
