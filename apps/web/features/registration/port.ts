export type LegalType = "individual" | "business";
export type DocumentKind = "ID_FRONT" | "ID_BACK" | "REGISTRATION" | "TAX" | "PERMIT";
export type Review = "WAITING" | "ACCEPTED" | "REJECTED";

export interface NewSeller {
  legalType: LegalType;
  name: string;
  phone: string;
  email: string | null;
  address: string | null;
  /** Leaves this device once, and is never shown again in full. */
  taxNumber: string | null;
}

export interface SentDocument {
  kind: DocumentKind;
  review: Review;
  /** Why it was rejected, in words for the seller. */
  reason: string | null;
}

export interface Registration {
  asOf: number;
  name: string;
  phone: string;
  legalType: LegalType;
  /** Such as `pending`, `active`, `suspended` or `closed`. */
  status: string;
  /** Null while the server tells a seller nothing about documents. */
  documents: readonly SentDocument[] | null;
  /** Why the organisation was stopped. Null while the server does not say. */
  reason: string | null;
}

export interface DocumentToSend {
  organisationId: string;
  kind: DocumentKind;
  file: File;
}

/** Every call rejects with ApiFailure. */
export interface RegistrationPort {
  register: (seller: NewSeller, key: string) => Promise<{ organisationId: string }>;
  read: (organisationId: string, signal: AbortSignal) => Promise<Registration>;
  /** Left out while the server takes no documents. Nobody is asked for any then. */
  sendDocument?: (document: DocumentToSend, key: string) => Promise<unknown>;
}
