export type OfflineErrorCode =
  | "STORAGE_FAILED"
  | "STORAGE_FULL"
  | "KEY_NOT_SAVED"
  | "DATABASE_UNREADABLE"
  | "RECORD_EXISTS"
  | "NOT_ENCODABLE"
  | "BAD_KEY"
  | "BAD_PAYLOAD"
  | "KIND_NOT_ALLOWED"
  | "BAD_TIME"
  | "KEY_REUSED"
  | "SIGNING_FAILED"
  | "LOG_DAMAGED"
  | "DEVICE_STOPPED"
  | "DEVICE_NOT_ACTIVE"
  | "GRANT_NOT_ARMED"
  | "BATCH_REFUSED"
  | "BATCH_MISSING"
  | "NOT_PAIRED"
  | "ALREADY_PAIRED"
  | "DEVICE_ID_REUSED"
  | "UNSENT_EVENTS";

/** The message never holds a key, a code, a verifier or a payload. */
export class OfflineError extends Error {
  override readonly name = "OfflineError";

  constructor(
    readonly code: OfflineErrorCode,
    message: string,
  ) {
    super(message);
  }
}

export type TransportFailure = "NO_ANSWER" | "BUSY" | "REFUSED";

export class TransportError extends Error {
  override readonly name = "TransportError";

  constructor(
    readonly failure: TransportFailure,
    readonly retryAfterMs = 0,
  ) {
    super(`the server did not take the batch: ${failure}`);
  }
}
