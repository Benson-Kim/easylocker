import {
  type ArmedGrant,
  type CodeEntry,
  EMPTY_VERIFIER_STATE,
  type HmacSha256,
  type KeypadLimit,
  type KeypadVerification,
  type Verification,
  type VerifierState,
  verifyHandoverCode,
  verifyKeypadEntry,
  webCryptoHmacSha256,
} from "./handoverCode";

export interface VerifierStateStore {
  load(): Promise<VerifierState | null>;
  /** Resolve only once the state would survive a power cut. */
  save(state: VerifierState): Promise<void>;
}

export interface HandoverCodeCheckerOptions {
  readonly deviceKey: Uint8Array;
  readonly store: VerifierStateStore;
  readonly nowMs: () => number;
  readonly keypadLimit: KeypadLimit;
  readonly hmac?: HmacSha256;
}

/** Owns the device's verifier state: one check at a time, saved before the outcome is known. */
export class HandoverCodeChecker {
  private readonly options: Required<HandoverCodeCheckerOptions>;
  private queue: Promise<unknown> = Promise.resolve();

  constructor(options: HandoverCodeCheckerOptions) {
    this.options = { hmac: webCryptoHmacSha256, ...options };
  }

  check(grant: ArmedGrant, entry: CodeEntry): Promise<Verification> {
    const { deviceKey, nowMs, hmac } = this.options;
    return this.inTurn((state) =>
      verifyHandoverCode(deviceKey, grant, entry, state, nowMs(), hmac),
    );
  }

  checkKeypad(grants: readonly ArmedGrant[], entry: CodeEntry): Promise<KeypadVerification> {
    const { deviceKey, nowMs, keypadLimit, hmac } = this.options;
    return this.inTurn((state) =>
      verifyKeypadEntry(deviceKey, grants, entry, state, nowMs(), keypadLimit, hmac),
    );
  }

  private inTurn<Result extends { readonly state: VerifierState }>(
    verify: (state: VerifierState) => Promise<Result>,
  ): Promise<Result> {
    const turn = this.queue.then(async () => {
      const { store } = this.options;
      const result = await verify((await store.load()) ?? EMPTY_VERIFIER_STATE);
      await store.save(result.state);
      return result;
    });
    this.queue = turn.catch(() => undefined);
    return turn;
  }
}
