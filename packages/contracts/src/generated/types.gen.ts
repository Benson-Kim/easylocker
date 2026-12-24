/** ActorKind */
export type ActorKind =
  | "person"
  | "device"
  | "provider"
  | "system"
  | "anonymous";

/** AddressItem */
export interface AddressItem {
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Landmark */
  landmark: string | null;
  /** Pin Latitude */
  pin_latitude: number | null;
  /** Pin Longitude */
  pin_longitude: number | null;
  /** Text */
  text: string;
}

/** AddressView */
export interface AddressView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Landmark */
  landmark: string | null;
  /** Pin Latitude */
  pin_latitude: number | null;
  /** Pin Longitude */
  pin_longitude: number | null;
  /** Text */
  text: string;
}

/**
 * BookingReceipt
 * Kept whole, so a repeated booking gets exactly the first answer. It has nothing personal
 * in it for that reason.
 */
export interface BookingReceipt {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Destination Kind */
  destination_kind: "DOOR" | "POINT" | "LOCKER";
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Pay On Delivery */
  pay_on_delivery: string;
  price: PriceView;
  /** Service */
  service: "SAME_DAY" | "NEXT_DAY" | "STANDARD";
  /** Status */
  status:
    | "BOOKED"
    | "READY"
    | "IN_TRANSIT"
    | "AT_HUB"
    | "OUT_FOR_DELIVERY"
    | "AT_POINT"
    | "IN_LOCKER"
    | "DISPUTED"
    | "EXPIRED"
    | "RETURNING"
    | "IN_CUSTODY"
    | "DELIVERED"
    | "RETURNED"
    | "CANCELLED"
    | "LOST"
    | "DAMAGED"
    | "DISPOSED";
  /** Tracking Number */
  tracking_number: string;
  /** Version */
  version: number;
}

/** Cancellation */
export interface Cancellation {
  /**
   * Note
   * @maxLength 500
   * @default ""
   */
  note?: string;
  /** Reason */
  reason:
    | "CHANGED_MIND"
    | "BOOKED_BY_MISTAKE"
    | "NOT_PAID"
    | "SOLD_ELSEWHERE"
    | "OTHER";
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/**
 * Clash
 * The record as it is now, for someone whose copy was out of date.
 */
export interface Clash {
  /** Saved At */
  saved_at: string | null;
  saved_by: SavedBy | null;
  /**
   * Values
   * The same shape as reading the record returns.
   */
  values: Record<string, any>;
  /** Version */
  version: number;
}

/** DestinationLabel */
export interface DestinationLabel {
  /** Kind */
  kind: "DOOR" | "POINT" | "LOCKER";
  /** Name */
  name: string | null;
}

/**
 * DestinationRequest
 * A door takes address_id. A point or a locker takes location_id.
 */
export interface DestinationRequest {
  /** Address Id */
  address_id?: string | null;
  /** Kind */
  kind: "DOOR" | "POINT" | "LOCKER";
  /** Location Id */
  location_id?: string | null;
}

/** DestinationView */
export interface DestinationView {
  address: AddressItem | null;
  /** Kind */
  kind: "DOOR" | "POINT" | "LOCKER";
  location: LocationView | null;
  /** Name */
  name: string | null;
}

/** ErrorBody */
export interface ErrorBody {
  error: ErrorDetail;
}

/** ErrorDetail */
export interface ErrorDetail {
  /** Sent with the code stale_version. */
  clash?: Clash | null;
  /** Code */
  code: string;
  /**
   * Details
   * What a screen needs to explain this code. The route gives its shape.
   */
  details?: Record<string, any> | null;
  /**
   * Fields
   * @default []
   */
  fields?: FieldProblem[];
  /** Message */
  message: string;
  /**
   * Reference
   * What to quote to support: two groups of four, such as E9TR 4K7M.
   */
  reference: string;
}

/** FieldProblem */
export interface FieldProblem {
  /** Kind */
  kind: string;
  /** Location */
  location: (string | number)[];
  /** Message */
  message: string;
}

/**
 * HandoffView
 * `unconfirmed` means only one side has reported it so far.
 */
export interface HandoffView {
  /** `person` is set only for someone of your own organisation. */
  from_party: PartyView;
  /** Movement */
  movement: string;
  /**
   * Occurred At
   * @format date-time
   */
  occurred_at: string;
  /** On Paper */
  on_paper: boolean;
  /**
   * Recorded At
   * @format date-time
   */
  recorded_at: string;
  /** `person` is set only for someone of your own organisation. */
  to_party: PartyView;
  /** Unconfirmed */
  unconfirmed: boolean;
}

/** LocationView */
export interface LocationView {
  /** Accepts Parcels */
  accepts_parcels: boolean;
  /** Area */
  area: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Kind */
  kind: "POINT" | "LOCKER" | "DESK" | "HUB";
  /** Name */
  name: string;
  /** Opening Hours */
  opening_hours: OpeningHoursView[];
  /** Status */
  status: string;
}

/** NewAddress */
export interface NewAddress {
  /** Landmark */
  landmark?: string | null;
  pin?: PinRequest | null;
  /**
   * Text
   * @minLength 3
   * @maxLength 500
   */
  text: string;
}

/** NewBooking */
export interface NewBooking {
  /** Accepts Prohibited Items Rule */
  accepts_prohibited_items_rule: boolean;
  /**
   * Contents
   * @minLength 1
   * @maxLength 200
   */
  contents: string;
  /** Declared Value */
  declared_value?: number | string | null;
  /** A door takes address_id. A point or a locker takes location_id. */
  destination: DestinationRequest;
  /**
   * Option Id
   * @minLength 1
   * @maxLength 64
   * @pattern ^[A-Za-z0-9_-]+$
   */
  option_id: string;
  /** Pay On Delivery */
  pay_on_delivery: number | string;
  /**
   * Quote Id
   * @format uuid
   */
  quote_id: string;
  recipient: RecipientRequest;
  size: SizeRequest;
}

/** NewRecipient */
export interface NewRecipient {
  /** Address Id */
  address_id?: string | null;
  /** Email */
  email?: string | null;
  /**
   * Name
   * @minLength 1
   * @maxLength 120
   */
  name: string;
  /** The same number typed twice. */
  phone: PhoneRequest;
}

/** OpeningHoursView */
export interface OpeningHoursView {
  /** Closes */
  closes: string;
  /** Opens */
  opens: string;
  /** Weekday */
  weekday: number;
}

/** ParcelItem */
export interface ParcelItem {
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Currency */
  currency: string;
  destination: DestinationLabel;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Pay On Delivery */
  pay_on_delivery: string;
  /** Recipient Name */
  recipient_name: string;
  /** Status */
  status:
    | "BOOKED"
    | "READY"
    | "IN_TRANSIT"
    | "AT_HUB"
    | "OUT_FOR_DELIVERY"
    | "AT_POINT"
    | "IN_LOCKER"
    | "DISPUTED"
    | "EXPIRED"
    | "RETURNING"
    | "IN_CUSTODY"
    | "DELIVERED"
    | "RETURNED"
    | "CANCELLED"
    | "LOST"
    | "DAMAGED"
    | "DISPOSED";
  /** Tracking Number */
  tracking_number: string;
  /** Version */
  version: number;
}

/** ParcelPage */
export interface ParcelPage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: ParcelItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/**
 * ParcelStanding
 * What changes when a seller cancels a parcel or asks for it back. Kept whole for a repeat,
 * so it has nothing personal in it. Read the parcel for the rest.
 */
export interface ParcelStanding {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Can Cancel */
  can_cancel: boolean;
  /** Can Request Return */
  can_request_return: boolean;
  /** Cancel Reason */
  cancel_reason:
    | "CHANGED_MIND"
    | "BOOKED_BY_MISTAKE"
    | "NOT_PAID"
    | "SOLD_ELSEWHERE"
    | "OTHER"
    | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Status */
  status:
    | "BOOKED"
    | "READY"
    | "IN_TRANSIT"
    | "AT_HUB"
    | "OUT_FOR_DELIVERY"
    | "AT_POINT"
    | "IN_LOCKER"
    | "DISPUTED"
    | "EXPIRED"
    | "RETURNING"
    | "IN_CUSTODY"
    | "DELIVERED"
    | "RETURNED"
    | "CANCELLED"
    | "LOST"
    | "DAMAGED"
    | "DISPOSED";
  /** Tracking Number */
  tracking_number: string;
  /** Version */
  version: number;
}

/**
 * ParcelView
 * `handoffs` holds the newest 100, oldest first.
 */
export interface ParcelView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Booked Via */
  booked_via: "PORTAL" | "LINK" | "USSD" | "DESK" | "API";
  /** Can Cancel */
  can_cancel: boolean;
  /** Can Request Return */
  can_request_return: boolean;
  /** Cancel Note */
  cancel_note: string | null;
  /** Cancel Reason */
  cancel_reason:
    | "CHANGED_MIND"
    | "BOOKED_BY_MISTAKE"
    | "NOT_PAID"
    | "SOLD_ELSEWHERE"
    | "OTHER"
    | null;
  /** Contents */
  contents: string;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Declared Value */
  declared_value: string | null;
  /** Delivered At */
  delivered_at: string | null;
  destination: DestinationView;
  /** Failed Attempts */
  failed_attempts: number;
  /** Handoffs */
  handoffs: HandoffView[];
  /** Has Earlier Handoffs */
  has_earlier_handoffs: boolean;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Pay On Delivery */
  pay_on_delivery: string;
  /** Pickup Deadline */
  pickup_deadline: string | null;
  price: PriceView;
  recipient: RecipientOnParcel;
  /** Returned At */
  returned_at: string | null;
  /** Service */
  service: "SAME_DAY" | "NEXT_DAY" | "STANDARD";
  size: SizeView;
  /** Status */
  status:
    | "BOOKED"
    | "READY"
    | "IN_TRANSIT"
    | "AT_HUB"
    | "OUT_FOR_DELIVERY"
    | "AT_POINT"
    | "IN_LOCKER"
    | "DISPUTED"
    | "EXPIRED"
    | "RETURNING"
    | "IN_CUSTODY"
    | "DELIVERED"
    | "RETURNED"
    | "CANCELLED"
    | "LOST"
    | "DAMAGED"
    | "DISPOSED";
  /** Tracking Number */
  tracking_number: string;
  /** Version */
  version: number;
}

/**
 * PartyView
 * `person` is set only for someone of your own organisation.
 */
export interface PartyView {
  /** Kind */
  kind:
    | "SELLER"
    | "RIDER"
    | "LOCATION"
    | "COMPARTMENT"
    | "RECIPIENT"
    | "OPERATOR";
  /** Organisation */
  organisation: string | null;
  /** Person */
  person: string | null;
  /** Place */
  place: string | null;
}

/**
 * PhoneRequest
 * The same number typed twice.
 */
export interface PhoneRequest {
  /**
   * Confirmation
   * @minLength 7
   * @maxLength 24
   */
  confirmation: string;
  /**
   * Number
   * @minLength 7
   * @maxLength 24
   */
  number: string;
}

/** PinRequest */
export interface PinRequest {
  /**
   * Latitude
   * @min -90
   * @max 90
   */
  latitude: number;
  /**
   * Longitude
   * @min -180
   * @max 180
   */
  longitude: number;
}

/** PriceLineView */
export interface PriceLineView {
  /** Amount */
  amount: string;
  /** Label */
  label: string;
}

/** PriceView */
export interface PriceView {
  /** Currency */
  currency: string;
  /** Lines */
  lines: PriceLineView[];
  /** Total */
  total: string;
}

/**
 * RecipientChanges
 * A field left out keeps its value. Null clears email and address_id.
 */
export interface RecipientChanges {
  /** Address Id */
  address_id?: string | null;
  /** Email */
  email?: string | null;
  /** Name */
  name?: string | null;
  phone?: PhoneRequest | null;
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** RecipientItem */
export interface RecipientItem {
  address: AddressItem | null;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Email */
  email: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Name */
  name: string;
  /** Phone */
  phone: string;
  /** Version */
  version: number;
}

/** RecipientOnParcel */
export interface RecipientOnParcel {
  /** Email */
  email: string | null;
  /** Name */
  name: string;
  /** Phone */
  phone: string;
}

/** RecipientPage */
export interface RecipientPage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: RecipientItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** RecipientRequest */
export interface RecipientRequest {
  /** Email */
  email?: string | null;
  /**
   * Name
   * @minLength 1
   * @maxLength 120
   */
  name: string;
  /** The same number typed twice. */
  phone: PhoneRequest;
}

/** RecipientView */
export interface RecipientView {
  address: AddressItem | null;
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Email */
  email: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Name */
  name: string;
  /** Phone */
  phone: string;
  /** Version */
  version: number;
}

/** ReturnRequest */
export interface ReturnRequest {
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/**
 * SavedBy
 * Who saved a record, without a name: the reader may work for another organisation.
 */
export interface SavedBy {
  kind: ActorKind;
  /** Organisation Id */
  organisation_id: string | null;
  /** Role */
  role: string | null;
}

/** SizeRequest */
export interface SizeRequest {
  /**
   * Height Mm
   * @min 1
   * @max 5000
   */
  height_mm: number;
  /**
   * Length Mm
   * @min 1
   * @max 5000
   */
  length_mm: number;
  /**
   * Weight G
   * @min 1
   * @max 1000000
   */
  weight_g: number;
  /**
   * Width Mm
   * @min 1
   * @max 5000
   */
  width_mm: number;
}

/** SizeView */
export interface SizeView {
  /** Height Mm */
  height_mm: number;
  /** Length Mm */
  length_mm: number;
  /** Weight G */
  weight_g: number;
  /** Width Mm */
  width_mm: number;
}

export namespace Addresses {
  /**
   * @description An address is never edited: enter a corrected one. Quotes, bookings and saved recipients refer to it by id.
   * @tags recipients
   * @name EnterAddressAddressesPost
   * @summary Enter Address
   * @request POST:/addresses
   */
  export namespace EnterAddressAddressesPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = NewAddress;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /** X-Stub-User */
      "x-stub-user"?: string | null;
      /** X-Stub-Organisation */
      "x-stub-organisation"?: string | null;
      /** X-Stub-Role */
      "x-stub-role"?: string | null;
    };
    export type ResponseBody = AddressView;
  }
}

export namespace Health {
  /**
   * No description
   * @tags health
   * @name LiveHealthLiveGet
   * @summary Live
   * @request GET:/health/live
   */
  export namespace LiveHealthLiveGet {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = Record<string, string>;
  }

  /**
   * No description
   * @tags health
   * @name ReadyHealthReadyGet
   * @summary Ready
   * @request GET:/health/ready
   */
  export namespace ReadyHealthReadyGet {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = Record<string, string>;
  }
}

export namespace Parcels {
  /**
   * @description Newest first. `search` takes a tracking number, a phone number, its last four digits, or words of the recipient's name.
   * @tags parcels
   * @name ListParcelsParcelsGet
   * @summary List Parcels
   * @request GET:/parcels
   */
  export namespace ListParcelsParcelsGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /**
       * Limit
       * @min 1
       * @max 100
       * @default 25
       */
      limit?: number;
      /** Cursor */
      cursor?: string | null;
      /** Search */
      search?: string | null;
      /**
       * Status
       * @maxItems 17
       * @default []
       */
      status?: (
        | "BOOKED"
        | "READY"
        | "IN_TRANSIT"
        | "AT_HUB"
        | "OUT_FOR_DELIVERY"
        | "AT_POINT"
        | "IN_LOCKER"
        | "DISPUTED"
        | "EXPIRED"
        | "RETURNING"
        | "IN_CUSTODY"
        | "DELIVERED"
        | "RETURNED"
        | "CANCELLED"
        | "LOST"
        | "DAMAGED"
        | "DISPOSED"
      )[];
      /**
       * Destination Kind
       * @maxItems 3
       * @default []
       */
      destination_kind?: ("DOOR" | "POINT" | "LOCKER")[];
      /** Booked From */
      booked_from?: string | null;
      /** Booked Before */
      booked_before?: string | null;
      /**
       * Needs Attention
       * @default false
       */
      needs_attention?: boolean;
    };
    export type RequestBody = never;
    export type RequestHeaders = {
      /** X-Stub-User */
      "x-stub-user"?: string | null;
      /** X-Stub-Organisation */
      "x-stub-organisation"?: string | null;
      /** X-Stub-Role */
      "x-stub-role"?: string | null;
    };
    export type ResponseBody = ParcelPage;
  }

  /**
   * @description Refused with `price_changed` when the price moved: `details` then holds the new quote_id and option_id, and the amounts before and after. Refused with `recipient_must_prepay` when the recipient may not pay on delivery.
   * @tags parcels
   * @name BookParcelsPost
   * @summary Book
   * @request POST:/parcels
   */
  export namespace BookParcelsPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = NewBooking;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /** X-Stub-User */
      "x-stub-user"?: string | null;
      /** X-Stub-Organisation */
      "x-stub-organisation"?: string | null;
      /** X-Stub-Role */
      "x-stub-role"?: string | null;
    };
    export type ResponseBody = BookingReceipt;
  }

  /**
   * No description
   * @tags parcels
   * @name ReadParcelParcelsParcelIdGet
   * @summary Read Parcel
   * @request GET:/parcels/{parcel_id}
   */
  export namespace ReadParcelParcelsParcelIdGet {
    export type RequestParams = {
      /**
       * Parcel Id
       * @format uuid
       */
      parcelId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /** X-Stub-User */
      "x-stub-user"?: string | null;
      /** X-Stub-Organisation */
      "x-stub-organisation"?: string | null;
      /** X-Stub-Role */
      "x-stub-role"?: string | null;
    };
    export type ResponseBody = ParcelView;
  }

  /**
   * @description Only before collection.
   * @tags parcels
   * @name CancelParcelsParcelIdCancelPost
   * @summary Cancel
   * @request POST:/parcels/{parcel_id}/cancel
   */
  export namespace CancelParcelsParcelIdCancelPost {
    export type RequestParams = {
      /**
       * Parcel Id
       * @format uuid
       */
      parcelId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = Cancellation;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /** X-Stub-User */
      "x-stub-user"?: string | null;
      /** X-Stub-Organisation */
      "x-stub-organisation"?: string | null;
      /** X-Stub-Role */
      "x-stub-role"?: string | null;
    };
    export type ResponseBody = ParcelStanding;
  }

  /**
   * @description The server decides from its own facts whether a return is possible, and why.
   * @tags parcels
   * @name AskForReturnParcelsParcelIdReturnPost
   * @summary Ask For Return
   * @request POST:/parcels/{parcel_id}/return
   */
  export namespace AskForReturnParcelsParcelIdReturnPost {
    export type RequestParams = {
      /**
       * Parcel Id
       * @format uuid
       */
      parcelId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = ReturnRequest;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /** X-Stub-User */
      "x-stub-user"?: string | null;
      /** X-Stub-Organisation */
      "x-stub-organisation"?: string | null;
      /** X-Stub-Role */
      "x-stub-role"?: string | null;
    };
    export type ResponseBody = ParcelStanding;
  }
}

export namespace Recipients {
  /**
   * No description
   * @tags recipients
   * @name ListRecipientsRecipientsGet
   * @summary List Recipients
   * @request GET:/recipients
   */
  export namespace ListRecipientsRecipientsGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /** Search */
      search?: string | null;
      /**
       * Limit
       * @min 1
       * @max 100
       * @default 25
       */
      limit?: number;
      /** Cursor */
      cursor?: string | null;
    };
    export type RequestBody = never;
    export type RequestHeaders = {
      /** X-Stub-User */
      "x-stub-user"?: string | null;
      /** X-Stub-Organisation */
      "x-stub-organisation"?: string | null;
      /** X-Stub-Role */
      "x-stub-role"?: string | null;
    };
    export type ResponseBody = RecipientPage;
  }

  /**
   * No description
   * @tags recipients
   * @name SaveRecipientRecipientsPost
   * @summary Save Recipient
   * @request POST:/recipients
   */
  export namespace SaveRecipientRecipientsPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = NewRecipient;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /** X-Stub-User */
      "x-stub-user"?: string | null;
      /** X-Stub-Organisation */
      "x-stub-organisation"?: string | null;
      /** X-Stub-Role */
      "x-stub-role"?: string | null;
    };
    export type ResponseBody = RecipientView;
  }

  /**
   * No description
   * @tags recipients
   * @name ReadRecipientRecipientsRecipientIdGet
   * @summary Read Recipient
   * @request GET:/recipients/{recipient_id}
   */
  export namespace ReadRecipientRecipientsRecipientIdGet {
    export type RequestParams = {
      /**
       * Recipient Id
       * @format uuid
       */
      recipientId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /** X-Stub-User */
      "x-stub-user"?: string | null;
      /** X-Stub-Organisation */
      "x-stub-organisation"?: string | null;
      /** X-Stub-Role */
      "x-stub-role"?: string | null;
    };
    export type ResponseBody = RecipientView;
  }

  /**
   * No description
   * @tags recipients
   * @name EditRecipientRecipientsRecipientIdPatch
   * @summary Edit Recipient
   * @request PATCH:/recipients/{recipient_id}
   */
  export namespace EditRecipientRecipientsRecipientIdPatch {
    export type RequestParams = {
      /**
       * Recipient Id
       * @format uuid
       */
      recipientId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = RecipientChanges;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /** X-Stub-User */
      "x-stub-user"?: string | null;
      /** X-Stub-Organisation */
      "x-stub-organisation"?: string | null;
      /** X-Stub-Role */
      "x-stub-role"?: string | null;
    };
    export type ResponseBody = RecipientView;
  }
}
