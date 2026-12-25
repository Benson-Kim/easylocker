export interface RecipientAddress {
  area: string;
  text: string;
  landmark: string | null;
}

export interface SavedRecipient {
  id: string;
  /** Sent back with every change, so an old copy never overwrites a newer one. */
  version: number;
  name: string;
  phone: string;
  email: string | null;
  address: RecipientAddress | null;
}

export interface RecipientPage {
  asOf: number;
  recipients: readonly SavedRecipient[];
  nextCursor: string | null;
}

export interface PhoneEntry {
  number: string;
  again: string;
}

export interface NewRecipient {
  name: string;
  phone: PhoneEntry;
  email: string | null;
  address: RecipientAddress | null;
}

/** Only what changed. A field that is left out stays as it is. */
export interface RecipientChange extends Partial<NewRecipient> {
  id: string;
  version: number;
}

/** Every call rejects with ApiFailure. */
export interface RecipientsPort {
  list: (search: string, cursor: string | null, signal: AbortSignal) => Promise<RecipientPage>;
  read: (recipientId: string, signal: AbortSignal) => Promise<SavedRecipient>;
  /** Every area we serve, by its own name. */
  areas: (signal: AbortSignal) => Promise<readonly string[]>;
  save: (recipient: NewRecipient, key: string) => Promise<SavedRecipient>;
  change: (change: RecipientChange, key: string) => Promise<SavedRecipient>;
  /** Left out while the server cannot delete one. Nothing offers it then. */
  remove?: (recipient: { id: string; version: number }, key: string) => Promise<unknown>;
}
