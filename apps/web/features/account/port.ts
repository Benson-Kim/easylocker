import type { Problem } from "../../lib/api/problem";

export interface AccountDetails {
  version: number;
  name: string;
  phone: string | null;
  email: string | null;
}

export interface Account extends AccountDetails {
  asOf: number;
  hasPassword: boolean;
  /** Null while the server does not say. */
  passwordChangedAt: number | null;
  /** When the sign-in on this device ends by itself. */
  signedInUntil: number;
}

/** One place where this person is signed in. */
export interface SignedInDevice {
  id: string;
  name: string;
  place: string | null;
  lastUsedAt: number;
  isThisOne: boolean;
}

export interface NewPassword {
  email: string;
  /** Null for somebody who has just signed in with a code to their phone instead. */
  current: string | null;
  next: string;
}

/** Every call rejects with ApiFailure. */
export interface AccountPort {
  read: (signal: AbortSignal) => Promise<Account>;
  /** Ends every sign-in, this one included. */
  setPassword: (password: NewPassword, key: string) => Promise<unknown>;
  signOutEverywhere: (_: null, key: string) => Promise<unknown>;
  /** Left out while the server lets nobody change their own name or number. */
  details?: {
    save: (details: AccountDetails, key: string) => Promise<unknown>;
    inClash: (problem: Problem) => AccountDetails | null;
  };
  /** Left out while the server does not tell where somebody is signed in. */
  devices?: {
    list: (signal: AbortSignal) => Promise<readonly SignedInDevice[]>;
    signOut: (deviceId: string, key: string) => Promise<unknown>;
  };
}
