import type { EventBatch } from "./wire/batch";

export interface StoredRecord {
  readonly key: string;
  readonly value: string;
}

export interface RecordTransaction {
  get(collection: string, key: string): Promise<string | null>;
  /** Records in key order, after the given key. */
  list(
    collection: string,
    range: { readonly after?: string; readonly limit: number },
  ): Promise<readonly StoredRecord[]>;
  /** Rejects with `RECORD_EXISTS` when the key is taken. */
  insert(collection: string, key: string, value: string): Promise<void>;
  put(collection: string, key: string, value: string): Promise<void>;
  delete(collection: string, key: string): Promise<void>;
  clear(): Promise<void>;
}

/**
 * Runs one transaction at a time across every open instance of the same store.
 *
 * Resolves only once the changes would survive a power cut. A rejection means that either all of
 * the changes were stored or none of them. `work` must not start another transaction.
 */
export interface DurableStore {
  transaction<Result>(work: (tx: RecordTransaction) => Promise<Result>): Promise<Result>;
}

/**
 * Small values that must not leave the device. `write` resolves once the value is on disk and reads
 * back the same. A null from `read` can mean never written, lost or unreadable just now.
 */
export interface SecureKeyStore {
  read(name: string): Promise<string | null>;
  write(name: string, value: string): Promise<void>;
  remove(name: string): Promise<void>;
}

/** One small text file with nothing secret in it, outside the secure key store. */
export interface TextFile {
  /** Null only when there is no such file. */
  read(): Promise<string | null>;
  write(text: string): Promise<void>;
  remove(): Promise<void>;
}

export type Algorithm = "ed25519" | "p256";

/** A key as it was registered. A message never decides which algorithm or key checks it. */
export interface PublicKey {
  readonly alg: Algorithm;
  /** Lower-case hexadecimal: 32 bytes for ed25519, the uncompressed point for p256. */
  readonly publicKey: string;
}

export interface SignatureVerifier extends PublicKey {
  /** The first half of the SHA-256 of the key bytes. Signed messages carry it. */
  readonly keyId: string;
  /** False for anything but a genuine signature. It never throws. */
  accepts(message: Uint8Array, signature: string): boolean;
}

export interface Signer extends SignatureVerifier {
  sign(message: Uint8Array): Promise<string>;
}

/**
 * Where a signing key lives, as the phone claims. `SECURE_HARDWARE` is hardware of unknown kind,
 * which is all Android 11 can say. `APP_MEMORY` is a key this app holds and uses itself.
 */
export type KeyProtection =
  "STRONGBOX" | "TEE" | "SECURE_HARDWARE" | "KEYSTORE_SOFTWARE" | "APP_MEMORY";

export interface SigningKey extends PublicKey {
  readonly protection: KeyProtection;
  /** 64 bytes for ed25519, DER for p256 with `s` high or low. It may be wrong; callers check it. */
  sign(message: Uint8Array): Promise<Uint8Array>;
}

/** Holds this device's one signing key. */
export interface SigningKeys {
  /** Null when there is no usable key. Rejects when the answer is not known just now. */
  find(): Promise<SigningKey | null>;
  /** Make a new key in place of any other. The same key is found again after a restart. */
  create(): Promise<SigningKey>;
  remove(): Promise<void>;
}

/** The device's wall clock. It can be wrong and can jump either way. */
export interface Clock {
  nowMs(): number;
}

/** Waits by elapsed time, so moving the wall clock changes nothing. Settles early on abort. */
export interface Timer {
  wait(durationMs: number, signal?: AbortSignal): Promise<void>;
}

/** Must be cryptographically secure. */
export interface RandomSource {
  bytes(count: number): Uint8Array;
}

export interface SyncAnswer {
  /** The parsed JSON body, not checked yet. */
  readonly body: unknown;
  readonly serverTimeMs: number | null;
}

/** One request, one answer, no retries. Rejects with a `TransportError`. */
export interface SyncTransport {
  exchange(batch: EventBatch, signal: AbortSignal): Promise<SyncAnswer>;
}
