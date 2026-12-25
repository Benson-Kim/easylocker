export const PROBLEM_KINDS = [
  "NOT_RECEIVED",
  "WRONG_OR_EMPTY",
  "DAMAGED",
  "PAYMENT",
  "OTHER",
] as const;
export type ProblemKind = (typeof PROBLEM_KINDS)[number];

export interface CaseParcel {
  id: string;
  trackingNumber: string;
  recipientName: string;
  /** Such as "Locker, Kakamega". */
  destination: string;
  status: string;
}

export interface CaseSummary {
  id: string;
  /** What the seller quotes to support. */
  reference: string;
  kind: ProblemKind;
  status: string;
  parcel: CaseParcel;
  changedAt: number;
}

export interface CaseEntry {
  id: string;
  at: number;
  /** Named only inside the reader's own organisation. */
  person: string | null;
  organisation: string | null;
  isOurs: boolean;
  message: string;
  photoNames: readonly string[];
}

export interface CaseDetails extends CaseSummary {
  asOf: number;
  /** Sent back with every entry, so nobody answers something they have not seen. */
  version: number;
  openedAt: number;
  entries: readonly CaseEntry[];
  canAdd: boolean;
}

export interface CasePage {
  asOf: number;
  cases: readonly CaseSummary[];
  nextCursor: string | null;
}

/** The facts beside the file tell two photos apart, which a File by itself does not. */
export interface Photo {
  name: string;
  size: number;
  lastModified: number;
  file: File;
  /** For showing it on this device only. */
  preview: string | null;
}

export interface NewCase {
  parcelId: string;
  kind: ProblemKind;
  message: string;
  photos: readonly Photo[];
}

export interface NewEntry {
  caseId: string;
  version: number;
  message: string;
  photos: readonly Photo[];
}

/** The server has no cases for sellers yet, so there is no adapter. Every call rejects with ApiFailure. */
export interface CasesPort {
  list: (cursor: string | null, signal: AbortSignal) => Promise<CasePage>;
  read: (caseId: string, signal: AbortSignal) => Promise<CaseDetails>;
  parcels: (search: string, signal: AbortSignal) => Promise<readonly CaseParcel[]>;
  report: (problem: NewCase, key: string) => Promise<CaseSummary>;
  add: (entry: NewEntry, key: string) => Promise<unknown>;
}
