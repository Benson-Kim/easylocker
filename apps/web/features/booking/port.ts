import type { NotOffered, RefusedGoodsView } from "@easylocker/contracts";
import type { ParcelSize } from "@easylocker/rules";

import type { Money } from "../../lib/format/values";

export type DestinationKind = "DOOR" | "POINT" | "LOCKER";
export type PlaceKind = Exclude<DestinationKind, "DOOR">;
export type ServiceCode = "SAME_DAY" | "NEXT_DAY" | "STANDARD";

/** This page's organisation is no longer the one the session works for. */
export const ORGANISATION_CHANGED = "organisation_changed";

export interface SavedRecipient {
  id: string;
  version: number;
  name: string;
  phone: string;
  email: string | null;
}

export interface OpeningHours {
  /** 0 is Monday. */
  weekday: number;
  opens: string;
  closes: string;
}

export interface ChosenPlace {
  id: string;
  name: string;
  area: string;
  limit: ParcelSize;
}

export interface Place extends ChosenPlace {
  address: string;
  landmark: string | null;
  isOpenNow: boolean;
  hours: readonly OpeningHours[];
}

export interface PlaceQuery {
  kind: PlaceKind;
  area: string;
  cursor: string | null;
}

export type RefusedGoods = RefusedGoodsView["categories"][number];

/** What we do not carry. Each change of the list has a new version. */
export interface RefusedGoodsList {
  version: number;
  categories: readonly RefusedGoods[];
}

export interface RefusedGoodsAnswer {
  listVersion: number;
  /** Empty when the parcel holds none of them. */
  contains: readonly RefusedGoods[];
}

/** Where the seller's parcels are picked up. A price has to start in its area. */
export interface CollectionAddress {
  version: number;
  area: string;
  text: string;
  landmark: string | null;
}

/** What the server needs to find the same price again. Only the adapter looks inside. */
export interface QuoteReference {
  quoteId: string;
  optionId: string;
}

export interface QuoteRequest {
  fromArea: string;
  to: { area: string } | { placeId: string };
  size: ParcelSize;
}

export interface PriceLine {
  kind: string;
  amount: Money;
}

export interface QuoteOption {
  quote: QuoteReference;
  service: ServiceCode;
  total: Money;
  lines: readonly PriceLine[];
  expiresAt: number;
}

export type MissingReason = NotOffered;

export interface Quote {
  asOf: number;
  options: readonly QuoteOption[];
  missing: readonly { service: ServiceCode | null; reason: MissingReason }[];
}

export interface BookingRequest {
  quote: QuoteReference;
  /** An address for a door, a location for a point or a locker. */
  destination: { kind: DestinationKind; id: string };
  recipient: { name: string; phone: string; phoneAgain: string; email: string | null };
  size: ParcelSize;
  contents: string;
  declaredValue: string;
  refusedGoods: RefusedGoodsAnswer;
  /** A staffed point where the seller hands the parcel over. Null when a rider collects it. */
  dropOffId: string | null;
  acceptsRule: boolean;
  payOnDelivery: string;
}

export interface Receipt {
  parcelId: string;
  trackingNumber: string;
  status: string;
  total: Money;
  /** Whoever takes the parcel has to see what is inside before it is sealed. */
  needsContentsCheck: boolean;
}

export interface Page<Item> {
  asOf: number;
  items: readonly Item[];
  nextCursor: string | null;
}

export interface PriceChange {
  quote: QuoteReference;
  before: Money;
  after: Money;
}

export interface RecipientChange {
  id: string;
  version: number;
  name?: string;
  phone?: { number: string; again: string };
  email?: string | null;
}

/** Every call rejects with ApiFailure. */
export interface BookingPort {
  /** Every area we serve, by its own name. */
  areas: (signal: AbortSignal) => Promise<readonly string[]>;
  refusedGoods: (signal: AbortSignal) => Promise<RefusedGoodsList>;
  /** Whether this seller can book with pay on delivery now. It needs a till on file. */
  takesPayOnDelivery: (signal: AbortSignal) => Promise<boolean>;
  /** Null while there is none. */
  collectionAddress: (signal: AbortSignal) => Promise<CollectionAddress | null>;
  /** `version` is the one on screen, or 0 when there was none. */
  setCollectionAddress: (address: CollectionAddress, key: string) => Promise<unknown>;
  quote: (request: QuoteRequest, signal: AbortSignal) => Promise<Quote>;
  places: (query: PlaceQuery, signal: AbortSignal) => Promise<Page<Place>>;
  recipients: (search: string, signal: AbortSignal) => Promise<Page<SavedRecipient>>;
  saveRecipient: (
    recipient: { name: string; phone: string; phoneAgain: string; email: string | null },
    key: string,
  ) => Promise<SavedRecipient>;
  changeRecipient: (change: RecipientChange, key: string) => Promise<SavedRecipient>;
  enterAddress: (
    address: { text: string; landmark: string | null; area: string },
    key: string,
  ) => Promise<string>;
  book: (request: BookingRequest, key: string) => Promise<Receipt>;
}
