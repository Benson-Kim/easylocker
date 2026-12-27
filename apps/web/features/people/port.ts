export interface HeldRole {
  /** The record of this one role. It is what ends. */
  id: string;
  version: number;
  role: string;
  /** False while the person has not accepted. */
  isActive: boolean;
  addedAt: number;
}

export interface Business {
  id: string;
  name: string;
  roles: readonly string[];
}

export interface Person {
  id: string;
  name: string;
  phone: string | null;
  /** The strongest first. */
  roles: readonly HeldRole[];
  /** Businesses this person belongs to as well, which none of our own people may. */
  businesses: readonly Business[];
}

export interface People {
  asOf: number;
  /** Moves when somebody was added, changed or removed. */
  version: number;
  people: readonly Person[];
  /** False when there are more than were read. */
  isWhole: boolean;
  /** False when nobody could say who belongs to a business. True for whoever may not ask. */
  areBusinessesRead: boolean;
}

export interface Removal {
  roleId: string;
  version: number;
  reason: string;
}

/** Every call rejects with ApiFailure. */
export interface PeoplePort {
  load: (signal: AbortSignal) => Promise<People>;
  endRole: (removal: Removal, key: string) => Promise<unknown>;
}
