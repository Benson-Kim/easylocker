/** Service */
export type Service = "same_day" | "next_day" | "standard";

/**
 * Role
 * In order of precedence: the first role a person holds is the one history records.
 */
export type Role =
  | "system_admin"
  | "operations"
  | "support"
  | "finance"
  | "maintenance"
  | "seller_admin"
  | "seller_staff"
  | "carrier_dispatcher"
  | "rider"
  | "point_staff";

/** ReviewStatus */
export type ReviewStatus = "pending" | "accepted" | "rejected";

/** RequestStatus */
export type RequestStatus = "open" | "approved" | "declined" | "lapsed";

/**
 * Permission
 * Everything a person can be allowed to do. A feature adds its own here, and identity says
 * which roles hold it. Clients receive these values and build their menus from them.
 */
export type Permission =
  | "audit.read"
  | "cases.read"
  | "claims.read"
  | "compliance.read"
  | "contracts.read"
  | "custody_exceptions.read"
  | "dashboard.read"
  | "invoices.read"
  | "locations.activate"
  | "locations.maintain"
  | "locations.manage"
  | "locations.operate"
  | "locations.read"
  | "manifests.dispatch"
  | "manifests.read"
  | "notifications.read"
  | "organisations.read"
  | "organisations.register"
  | "organisations.review"
  | "organisations.suspend"
  | "organisations.update"
  | "parcels.book"
  | "parcels.cancel"
  | "parcels.read"
  | "parcels.return"
  | "payments.read"
  | "recipients.manage"
  | "platform_rates.manage"
  | "point_terms.manage"
  | "rate_cards.manage"
  | "rate_cards.read"
  | "recipients.read"
  | "refunds.read"
  | "riders.read"
  | "seller_limits.manage"
  | "seller_money.read"
  | "settings.manage"
  | "settings.read"
  | "staff.manage"
  | "statements.read"
  | "users.manage"
  | "users.read"
  | "vehicles.read";

/** OrganisationStatus */
export type OrganisationStatus = "pending" | "active" | "suspended" | "closed";

/** OrganisationKind */
export type OrganisationKind =
  | "operator"
  | "seller"
  | "carrier"
  | "point_host"
  | "site_host";

/** NotOffered */
export type NotOffered =
  | "no_rate"
  | "no_route"
  | "location_unavailable"
  | "parcel_too_big";

/** MemberStatus */
export type MemberStatus = "invited" | "active" | "removed";

/** LocationStatus */
export type LocationStatus =
  | "planned"
  | "active"
  | "offline"
  | "fault"
  | "draining"
  | "inactive"
  | "suspended";

/** LocationKind */
export type LocationKind = "point" | "desk" | "hub" | "locker";

/** LegalType */
export type LegalType = "individual" | "business";

/**
 * LegKind
 * What a rule prices. Pay at a point is not here: it is the commission in the point's
 * terms.
 */
export type LegKind =
  | "collect"
  | "line_haul"
  | "door"
  | "locker_handling"
  | "return"
  | "platform_fee";

/** HoldKind */
export type HoldKind = "reserved" | "occupied" | "evidence";

/** DocumentKind */
export type DocumentKind =
  | "kyc"
  | "licence"
  | "insurance"
  | "permit"
  | "contract"
  | "evidence";

/** DestinationKind */
export type DestinationKind = "door" | "point" | "locker";

/** Decision */
export type Decision = "approved" | "rejected" | "suspended" | "reinstated";

/** CardStatus */
export type CardStatus = "draft" | "published" | "retired";

/** CardKind */
export type CardKind = "party" | "platform";

/** ActorKind */
export type ActorKind =
  | "person"
  | "device"
  | "provider"
  | "system"
  | "anonymous";

/**
 * ActivationReason
 * version is the location's. The request holds only while the location stays as it is.
 */
export interface ActivationReason {
  /**
   * Reason
   * @minLength 1
   * @maxLength 1000
   */
  reason: string;
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** ActivationRequestItem */
export interface ActivationRequestItem {
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Decided At */
  decided_at: string | null;
  /** Decided By */
  decided_by: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /**
   * Location Id
   * @format uuid
   */
  location_id: string;
  /** Location Name */
  location_name: string;
  /** Reason */
  reason: string;
  /**
   * Requested By
   * @format uuid
   */
  requested_by: string;
  status: RequestStatus;
  /**
   * Still Applies
   * False once decided, or once the location changed.
   */
  still_applies: boolean;
  /** Version */
  version: number;
  /**
   * Waived
   * The records that are missing.
   */
  waived: string[];
}

/** ActivationRequestPage */
export interface ActivationRequestPage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: ActivationRequestItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** ActivationRequestView */
export interface ActivationRequestView {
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
  /** Decided At */
  decided_at: string | null;
  /** Decided By */
  decided_by: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /**
   * Location Id
   * @format uuid
   */
  location_id: string;
  /** Location Name */
  location_name: string;
  /** Reason */
  reason: string;
  /**
   * Requested By
   * @format uuid
   */
  requested_by: string;
  status: RequestStatus;
  /**
   * Still Applies
   * False once decided, or once the location changed.
   */
  still_applies: boolean;
  /** Version */
  version: number;
  /**
   * Waived
   * The records that are missing.
   */
  waived: string[];
}

/** AddressItem */
export interface AddressItem {
  /** Area */
  area: string | null;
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
  /** Area */
  area: string | null;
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

/** AgreedTermsItem */
export interface AgreedTermsItem {
  commission: MoneyItem;
  /**
   * Effective From
   * @format date
   */
  effective_from: string;
  /** Max Hold Days */
  max_hold_days: number;
  /** Max Parcels */
  max_parcels: number;
}

/** AreaItem */
export interface AreaItem {
  /** Name */
  name: string;
  /** Town */
  town: string;
}

/** AreaList */
export interface AreaList {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: AreaItem[];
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
  /** Contents Check Required */
  contents_check_required: boolean;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Destination Kind */
  destination_kind: "DOOR" | "POINT" | "LOCKER";
  /** Drop Off Location Id */
  drop_off_location_id: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Pay On Delivery */
  pay_on_delivery: string;
  /** Pickup Area */
  pickup_area: string | null;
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

/** CapabilitiesModel */
export interface CapabilitiesModel {
  /**
   * Checks Id
   * @default false
   */
  checks_id?: boolean;
  /**
   * Has Printer
   * @default false
   */
  has_printer?: boolean;
  /**
   * Inspection Allowed
   * @default false
   */
  inspection_allowed?: boolean;
  /**
   * Takes Counter Payment
   * @default false
   */
  takes_counter_payment?: boolean;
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

/** CodeRequestView */
export interface CodeRequestView {
  /**
   * Valid For Seconds
   * How long a code works, if one was sent.
   */
  valid_for_seconds: number;
}

/** CollectionAddressView */
export interface CollectionAddressView {
  address: AddressItem;
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Updated At
   * @format date-time
   */
  updated_at: string;
  /** Version */
  version: number;
}

/** DayExceptionItem */
export interface DayExceptionItem {
  hours: HoursItem | null;
  /**
   * On Date
   * @format date
   */
  on_date: string;
}

/**
 * DayExceptionModel
 * Replaces the usual hours of one date. Without hours the location is closed.
 */
export interface DayExceptionModel {
  hours?: HoursModel | null;
  /**
   * On Date
   * @format date
   */
  on_date: string;
}

/** DecisionItem */
export interface DecisionItem {
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /**
   * Decided By
   * @format uuid
   */
  decided_by: string;
  decision: Decision;
  /** Organisation Version */
  organisation_version: number;
  /** Reason */
  reason: string;
}

/** DecisionRequest */
export interface DecisionRequest {
  /**
   * Reason
   * Kept for good and shown to the operations team. Leave out personal details.
   * @minLength 3
   * @maxLength 500
   */
  reason: string;
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** DestinationCapabilities */
export interface DestinationCapabilities {
  /** Checks Id */
  checks_id: boolean;
  /** Has Printer */
  has_printer: boolean;
  /** Inspection Allowed */
  inspection_allowed: boolean;
  /** Takes Counter Payment */
  takes_counter_payment: boolean;
}

/** DestinationHours */
export interface DestinationHours {
  /**
   * Closes
   * @format time
   */
  closes: string;
  /**
   * Opens
   * @format time
   */
  opens: string;
}

/** DestinationItem */
export interface DestinationItem {
  /** Address */
  address: string;
  /** Area */
  area: string;
  capabilities: DestinationCapabilities;
  /**
   * Distance M
   * From the position asked about.
   */
  distance_m: number | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  kind: LocationKind;
  /** Landmark */
  landmark: string | null;
  max_parcel: Size;
  /** Name */
  name: string;
  /** Open Now */
  open_now: boolean;
  position: DestinationPosition;
  /** The usual week. open_now also takes exceptions into account. */
  schedule: DestinationSchedule;
  /** Timezone */
  timezone: string;
}

/** DestinationLabel */
export interface DestinationLabel {
  /** Kind */
  kind: "DOOR" | "POINT" | "LOCKER";
  /** Name */
  name: string | null;
}

/** DestinationList */
export interface DestinationList {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: DestinationItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** DestinationPosition */
export interface DestinationPosition {
  /** Latitude */
  latitude: number;
  /** Longitude */
  longitude: number;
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

/**
 * DestinationSchedule
 * The usual week. open_now also takes exceptions into account.
 */
export interface DestinationSchedule {
  /** Weekly */
  weekly: DestinationWeekday[];
}

/** DestinationView */
export interface DestinationView {
  address: AddressItem | null;
  /** Kind */
  kind: "DOOR" | "POINT" | "LOCKER";
  location: AppFeaturesParcelsRouterViewsLocationView | null;
  /** Name */
  name: string | null;
}

/** DestinationWeekday */
export interface DestinationWeekday {
  hours: DestinationHours;
  /**
   * Weekday
   * 0 is Monday.
   */
  weekday: number;
}

/** DocumentItem */
export interface DocumentItem {
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Expires On */
  expires_on: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  kind: DocumentKind;
  /** Mime */
  mime: string;
  review_status: ReviewStatus;
  /** Reviewed By */
  reviewed_by: string | null;
  /** Size Bytes */
  size_bytes: number;
  /** Version */
  version: number;
}

/** DocumentReview */
export interface DocumentReview {
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** DocumentView */
export interface DocumentView {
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
  /** Expires On */
  expires_on: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  kind: DocumentKind;
  /** Mime */
  mime: string;
  review_status: ReviewStatus;
  /** Reviewed By */
  reviewed_by: string | null;
  /** Size Bytes */
  size_bytes: number;
  /** Version */
  version: number;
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
  /**
   * Given By Role
   * Sent with the code missing_permission: the role that can give access.
   */
  given_by_role?: string | null;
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

/** HeldOrganisationView */
export interface HeldOrganisationView {
  /**
   * Id
   * @format uuid
   */
  id: string;
  kind: OrganisationKind;
  /** Name */
  name: string;
  /**
   * Roles
   * Every role the person holds there.
   */
  roles: Role[];
  /** Status */
  status: string;
}

/** HoldItem */
export interface HoldItem {
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Expires At */
  expires_at: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  kind: HoldKind;
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
}

/** HoldPage */
export interface HoldPage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: HoldItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** HoursItem */
export interface HoursItem {
  /**
   * Closes
   * @format time
   */
  closes: string;
  /**
   * Opens
   * @format time
   */
  opens: string;
}

/**
 * HoursModel
 * Local times. closes 00:00 is the end of the day.
 */
export interface HoursModel {
  /**
   * Closes
   * @format time
   */
  closes: string;
  /**
   * Opens
   * @format time
   */
  opens: string;
}

/** InvitationView */
export interface InvitationView {
  /**
   * Id
   * @format uuid
   */
  id: string;
  /**
   * Organisation Id
   * @format uuid
   */
  organisation_id: string;
  /** Organisation Name */
  organisation_name: string;
  /** In order of precedence: the first role a person holds is the one history records. */
  role: Role;
}

/**
 * LocationChanges
 * Only the fields that are sent change. The kind and the code never do.
 */
export interface LocationChanges {
  /** Address */
  address?: string | null;
  /** Area */
  area?: string | null;
  capabilities?: CapabilitiesModel | null;
  /** Landmark */
  landmark?: string | null;
  max_parcel?: Size | null;
  /** Name */
  name?: string | null;
  /** Placement End */
  placement_end?: string | null;
  /** Placement Start */
  placement_start?: string | null;
  /** Plus Code */
  plus_code?: string | null;
  position?: PositionModel | null;
  /** Timezone */
  timezone?: string | null;
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** LocationItem */
export interface LocationItem {
  /** Address */
  address: string;
  /** Area */
  area: string;
  capabilities: CapabilitiesModel;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  kind: LocationKind;
  /** Landmark */
  landmark: string | null;
  /** Last Contact At */
  last_contact_at: string | null;
  /** Location Code */
  location_code: string;
  max_parcel: Size;
  /** Name */
  name: string;
  /**
   * Organisation Id
   * @format uuid
   */
  organisation_id: string;
  /** Placement End */
  placement_end: string | null;
  /** Placement Start */
  placement_start: string | null;
  /** Plus Code */
  plus_code: string | null;
  position: PositionModel;
  status: LocationStatus;
  /** Timezone */
  timezone: string;
  /**
   * Updated At
   * @format date-time
   */
  updated_at: string;
  /** Version */
  version: number;
}

/** LocationPage */
export interface LocationPage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: LocationItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** LocationVersion */
export interface LocationVersion {
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** MemberItem */
export interface MemberItem {
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /**
   * Full Name
   * For an invited person, the name the inviter typed.
   */
  full_name: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Phone */
  phone: string | null;
  /** In order of precedence: the first role a person holds is the one history records. */
  role: Role;
  status: MemberStatus;
  /**
   * User Id
   * @format uuid
   */
  user_id: string;
  /** Version */
  version: number;
}

/** MemberPageView */
export interface MemberPageView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: MemberItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** MemberView */
export interface MemberView {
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
  /**
   * Full Name
   * For an invited person, the name the inviter typed.
   */
  full_name: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Phone */
  phone: string | null;
  /** In order of precedence: the first role a person holds is the one history records. */
  role: Role;
  status: MemberStatus;
  /**
   * User Id
   * @format uuid
   */
  user_id: string;
  /** Version */
  version: number;
}

/** MissingOptionItem */
export interface MissingOptionItem {
  destination_kind: DestinationKind | null;
  /** Location Id */
  location_id: string | null;
  reason: NotOffered;
  service: Service | null;
}

/** MoneyItem */
export interface MoneyItem {
  /** Amount */
  amount: string;
  /** Currency */
  currency: string;
}

/** NewAddress */
export interface NewAddress {
  /**
   * Area
   * As given for the quote. A parcel to a door needs it.
   */
  area?: string | null;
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
   * Drop Off Location Id
   * A staffed point where you hand the parcel over yourself.
   */
  drop_off_location_id?: string | null;
  /**
   * Option Id
   * @minLength 1
   * @maxLength 2600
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
  /**
   * The seller's answer to the list from /refused-goods. contains is empty when the parcel
   * holds none of it.
   */
  refused_goods: RefusedGoodsRequest;
  size: SizeRequest;
}

/**
 * NewCollectionAddress
 * version is 0 when there is none yet.
 */
export interface NewCollectionAddress {
  /**
   * Address Id
   * @format uuid
   */
  address_id: string;
  /**
   * Version
   * @min 0
   * @max 2147483646
   */
  version: number;
}

/**
 * NewLocation
 * host_organisation_id is for staff who register a location for its host.
 */
export interface NewLocation {
  /**
   * Address
   * @minLength 1
   * @maxLength 200
   */
  address: string;
  /**
   * Area
   * @minLength 1
   * @maxLength 200
   */
  area: string;
  /** @default {"checks_id":false,"has_printer":false,"inspection_allowed":false,"takes_counter_payment":false} */
  capabilities?: CapabilitiesModel;
  /** Host Organisation Id */
  host_organisation_id?: string | null;
  kind: LocationKind;
  /** Landmark */
  landmark?: string | null;
  /**
   * Location Code
   * @minLength 2
   * @maxLength 20
   * @pattern ^[A-Z0-9-]+$
   */
  location_code: string;
  max_parcel: Size;
  /**
   * Name
   * @minLength 1
   * @maxLength 200
   */
  name: string;
  /** Placement End */
  placement_end?: string | null;
  /** Placement Start */
  placement_start?: string | null;
  /** Plus Code */
  plus_code?: string | null;
  position: PositionModel;
  /**
   * Timezone
   * @minLength 3
   * @maxLength 60
   * @pattern ^[A-Za-z0-9_+/-]+$
   */
  timezone: string;
}

/** NewMember */
export interface NewMember {
  /**
   * Full Name
   * @minLength 1
   * @maxLength 200
   */
  full_name: string;
  /**
   * Phone
   * @minLength 4
   * @maxLength 32
   */
  phone: string;
  /** In order of precedence: the first role a person holds is the one history records. */
  role: Role;
}

/** NewPasswordSignIn */
export interface NewPasswordSignIn {
  /**
   * Current Password
   * Not needed within 15 minutes of signing in with a code.
   */
  current_password?: string | null;
  /**
   * Email
   * @minLength 3
   * @maxLength 254
   */
  email: string;
  /**
   * New Password
   * @format password
   * @minLength 1
   * @maxLength 128
   */
  new_password: string;
}

/**
 * NewRateCard
 * organisation_id is for staff who keep the card for a carrier, a rider group or a host.
 */
export interface NewRateCard {
  /**
   * Currency
   * @pattern ^[A-Z]{3}$
   */
  currency: string;
  /** @default "party" */
  kind?: CardKind;
  /**
   * Name
   * @minLength 1
   * @maxLength 200
   */
  name: string;
  /** Organisation Id */
  organisation_id?: string | null;
  /**
   * Rules
   * @maxItems 500
   */
  rules: NewRule[];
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

/**
 * NewRule
 * Prices parcels over weight_from_g and up to weight_to_g. A zone left out is any zone.
 */
export interface NewRule {
  /**
   * What a rule prices. Pay at a point is not here: it is the commission in the point's
   * terms.
   */
  leg_kind: LegKind;
  /** Price */
  price: number | string;
  service: Service;
  /**
   * Weight From G
   * @min 0
   * @max 1000000
   */
  weight_from_g: number;
  /**
   * Weight To G
   * @min 0
   * @max 1000000
   */
  weight_to_g: number;
  /** Zone From */
  zone_from?: string | null;
  /** Zone To */
  zone_to?: string | null;
}

/** NewSeller */
export interface NewSeller {
  /** Address */
  address?: string | null;
  /**
   * Country
   * @default "KE"
   * @pattern ^[A-Z]{2}$
   */
  country?: string;
  /** Email */
  email?: string | null;
  legal_type: LegalType;
  /**
   * Name
   * @minLength 1
   * @maxLength 200
   */
  name: string;
  /**
   * Phone
   * @minLength 4
   * @maxLength 32
   */
  phone: string;
  tax_id?: TaxNumber | null;
}

/** OccupancyView */
export interface OccupancyView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Evidence */
  evidence: number;
  /**
   * Location Id
   * @format uuid
   */
  location_id: string;
  /** Max Parcels */
  max_parcels: number | null;
  /** Occupied */
  occupied: number;
  /** Reserved */
  reserved: number;
  /** Status */
  status: string;
  /** Version */
  version: number;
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

/**
 * OrganisationChanges
 * Fields left out keep their values. Null clears email, address and tax_id.
 */
export interface OrganisationChanges {
  /** Address */
  address?: string | null;
  /** Email */
  email?: string | null;
  /** Name */
  name?: string | null;
  /** Phone */
  phone?: string | null;
  tax_id?: TaxNumber | null;
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** OrganisationChoice */
export interface OrganisationChoice {
  /**
   * Organisation Id
   * @format uuid
   */
  organisation_id: string;
}

/** OrganisationView */
export interface OrganisationView {
  /** Address */
  address: string | null;
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Code */
  code: string;
  /** Country */
  country: string;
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
  kind: OrganisationKind;
  /** Kyc Level */
  kyc_level: number;
  legal_type: LegalType;
  /** Name */
  name: string;
  /** Phone */
  phone: string;
  status: OrganisationStatus;
  /**
   * Tax Id Masked
   * The last characters only.
   */
  tax_id_masked: string | null;
  /**
   * Updated At
   * @format date-time
   */
  updated_at: string;
  /** Version */
  version: number;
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
   * Contents Check Required
   * Whoever accepts the parcel must see the contents before it is sealed.
   */
  contents_check_required: boolean;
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
  /** Drop Off Location Id */
  drop_off_location_id: string | null;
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
  /**
   * Pickup Area
   * None on a parcel booked before it was stored.
   */
  pickup_area: string | null;
  /** Pickup Deadline */
  pickup_deadline: string | null;
  price: PriceView;
  recipient: RecipientOnParcel;
  /** Refused Goods Version */
  refused_goods_version: number | null;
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

/** PersonView */
export interface PersonView {
  /** Email */
  email: string | null;
  /** Full Name */
  full_name: string;
  /** Has Password */
  has_password: boolean;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Phone */
  phone: string | null;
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

/** PlaceView */
export interface PlaceView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Kept Until
   * @format date-time
   */
  kept_until: string;
  /**
   * Location Id
   * @format uuid
   */
  location_id: string;
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
}

/** PointTermsView */
export interface PointTermsView {
  agreed: AgreedTermsItem;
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
  /**
   * Location Id
   * @format uuid
   */
  location_id: string;
  /** Version */
  version: number;
}

/** PositionModel */
export interface PositionModel {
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

/** PriceItem */
export interface PriceItem {
  /** Amount */
  amount: string;
  /** Currency */
  currency: string;
}

/** PriceLineItem */
export interface PriceLineItem {
  amount: PriceItem;
  /** From Area */
  from_area: string;
  /**
   * Kind
   * A leg kind of a rate rule, or point_handling.
   */
  kind: string;
  /**
   * Payee Organisation Id
   * @format uuid
   */
  payee_organisation_id: string;
  /**
   * Rule Id
   * @format uuid
   */
  rule_id: string;
  /** Rule Version */
  rule_version: number;
  /** To Area */
  to_area: string;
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
 * Publication
 * Without effective_from the card takes effect at once.
 */
export interface Publication {
  /** Effective From */
  effective_from?: string | null;
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** PublishedRateCardItem */
export interface PublishedRateCardItem {
  /** Currency */
  currency: string;
  /**
   * Effective From
   * @format date-time
   */
  effective_from: string;
  /** Effective To */
  effective_to: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  kind: CardKind;
  /** Name */
  name: string;
  /**
   * Organisation Id
   * @format uuid
   */
  organisation_id: string;
}

/** PublishedRateCardPage */
export interface PublishedRateCardPage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: PublishedRateCardItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** PublishedRateCardView */
export interface PublishedRateCardView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Currency */
  currency: string;
  /**
   * Effective From
   * @format date-time
   */
  effective_from: string;
  /** Effective To */
  effective_to: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  kind: CardKind;
  /** Name */
  name: string;
  /**
   * Organisation Id
   * @format uuid
   */
  organisation_id: string;
  /** Rules */
  rules: RuleItem[];
}

/** QuoteView */
export interface QuoteView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Missing */
  missing: MissingOptionItem[];
  /** Options */
  options: QuotedOptionItem[];
  /**
   * Quote Id
   * Send it with the option chosen. It books one parcel.
   * @format uuid
   */
  quote_id: string;
}

/** QuotedOptionItem */
export interface QuotedOptionItem {
  destination_kind: DestinationKind;
  /**
   * Expires At
   * @format date-time
   */
  expires_at: string;
  /**
   * Id
   * Send it with the booking. The server prices the parcel again.
   */
  id: string;
  /** Lines */
  lines: PriceLineItem[];
  /** Location Id */
  location_id: string | null;
  platform_fee: PriceItem;
  service: Service;
  size: Size;
  total: PriceItem;
}

/** RateCardItem */
export interface RateCardItem {
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Currency */
  currency: string;
  /** Effective From */
  effective_from: string | null;
  /** Effective To */
  effective_to: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  kind: CardKind;
  /** Name */
  name: string;
  /**
   * Organisation Id
   * @format uuid
   */
  organisation_id: string;
  /** Rules Version */
  rules_version: number;
  status: CardStatus;
  /**
   * Updated At
   * @format date-time
   */
  updated_at: string;
  /** Version */
  version: number;
}

/** RateCardPage */
export interface RateCardPage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: RateCardItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** RateCardReplacement */
export interface RateCardReplacement {
  /**
   * Name
   * @minLength 1
   * @maxLength 200
   */
  name: string;
  /**
   * Rules
   * @maxItems 500
   */
  rules: NewRule[];
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** RateCardVersion */
export interface RateCardVersion {
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** RateCardView */
export interface RateCardView {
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
  /** Currency */
  currency: string;
  /** Effective From */
  effective_from: string | null;
  /** Effective To */
  effective_to: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  kind: CardKind;
  /** Name */
  name: string;
  /**
   * Organisation Id
   * @format uuid
   */
  organisation_id: string;
  /** Rules */
  rules: RuleItem[];
  /** Rules Version */
  rules_version: number;
  status: CardStatus;
  /**
   * Updated At
   * @format date-time
   */
  updated_at: string;
  /** Version */
  version: number;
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

/**
 * RefusedGoodsRequest
 * The seller's answer to the list from /refused-goods. contains is empty when the parcel
 * holds none of it.
 */
export interface RefusedGoodsRequest {
  /**
   * Contains
   * @maxItems 20
   */
  contains: ("CASH" | "MEDICINES" | "ALCOHOL" | "TOBACCO" | "PERISHABLES")[];
  /**
   * List Version
   * @min 1
   * @max 1000000
   */
  list_version: number;
}

/** RefusedGoodsView */
export interface RefusedGoodsView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Categories */
  categories: ("CASH" | "MEDICINES" | "ALCOHOL" | "TOBACCO" | "PERISHABLES")[];
  /**
   * List Version
   * Send it with the answer when you book.
   */
  list_version: number;
}

/** Removal */
export interface Removal {
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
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

/** RoleChange */
export interface RoleChange {
  /** In order of precedence: the first role a person holds is the one history records. */
  role: Role;
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** RuleItem */
export interface RuleItem {
  /**
   * Id
   * @format uuid
   */
  id: string;
  terms: RuleTermsItem;
}

/** RuleTermsItem */
export interface RuleTermsItem {
  /**
   * What a rule prices. Pay at a point is not here: it is the commission in the point's
   * terms.
   */
  leg_kind: LegKind;
  price: PriceItem;
  service: Service;
  /** Weight From G */
  weight_from_g: number;
  /** Weight To G */
  weight_to_g: number;
  /** Zone From */
  zone_from: string | null;
  /** Zone To */
  zone_to: string | null;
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

/** ScheduleItem */
export interface ScheduleItem {
  /** Exceptions */
  exceptions: DayExceptionItem[];
  /** Weekly */
  weekly: WeekdayHoursItem[];
}

/** ScheduleReplacement */
export interface ScheduleReplacement {
  /**
   * Exceptions
   * @maxItems 100
   */
  exceptions: DayExceptionModel[];
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
  /**
   * Weekly
   * @maxItems 28
   */
  weekly: WeekdayHoursModel[];
}

/**
 * ScheduleView
 * version is the location's.
 */
export interface ScheduleView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  schedule: ScheduleItem;
  /** Version */
  version: number;
}

/** SellerItem */
export interface SellerItem {
  /** Code */
  code: string;
  /** Country */
  country: string;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  legal_type: LegalType;
  /** Name */
  name: string;
  status: OrganisationStatus;
  /** Version */
  version: number;
}

/** SellerLimitsChange */
export interface SellerLimitsChange {
  /** Max Declared Value */
  max_declared_value: number | string;
  /**
   * Parcels Per Day
   * @min 1
   * @max 100000
   */
  parcels_per_day: number;
  /**
   * Reason
   * @minLength 1
   * @maxLength 1000
   */
  reason: string;
  /**
   * Version
   * @min 0
   * @max 2147483646
   */
  version: number;
}

/** SellerLimitsView */
export interface SellerLimitsView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Delivered Parcels
   * Stops counting at the number that is needed.
   */
  delivered_parcels: number;
  /** In Good Standing Since */
  in_good_standing_since: string | null;
  /** Max Declared Value */
  max_declared_value: string;
  /**
   * May Be Raised
   * Whether the seller has earned higher limits.
   */
  may_be_raised: boolean;
  /** Parcels Per Day */
  parcels_per_day: number;
  /**
   * Seller Id
   * @format uuid
   */
  seller_id: string;
  /** Version */
  version: number;
}

/** SellerPage */
export interface SellerPage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: SellerItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** SellerView */
export interface SellerView {
  /** Address */
  address: string | null;
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Code */
  code: string;
  /** Country */
  country: string;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /**
   * Decisions
   * Newest first, at most 50.
   */
  decisions: DecisionItem[];
  /**
   * Documents
   * Newest first, at most 50.
   */
  documents: DocumentItem[];
  /** Email */
  email: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  kind: OrganisationKind;
  /** Kyc Level */
  kyc_level: number;
  legal_type: LegalType;
  /** Name */
  name: string;
  /** Phone */
  phone: string;
  status: OrganisationStatus;
  /**
   * Tax Id Masked
   * The last characters only.
   */
  tax_id_masked: string | null;
  /**
   * Updated At
   * @format date-time
   */
  updated_at: string;
  /** Version */
  version: number;
}

/** SentCode */
export interface SentCode {
  /**
   * Code
   * @format password
   * @minLength 6
   * @maxLength 6
   */
  code: string;
  /**
   * Phone
   * @minLength 4
   * @maxLength 32
   */
  phone: string;
}

/** SentPassword */
export interface SentPassword {
  /**
   * Email
   * @minLength 3
   * @maxLength 254
   */
  email: string;
  /**
   * Password
   * @format password
   * @minLength 1
   * @maxLength 128
   */
  password: string;
}

/** SentPhone */
export interface SentPhone {
  /**
   * Phone
   * @minLength 4
   * @maxLength 32
   */
  phone: string;
}

/** SessionView */
export interface SessionView {
  /** Active Organisation Id */
  active_organisation_id: string | null;
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Expires At
   * @format date-time
   */
  expires_at: string;
  /** Invitations */
  invitations: InvitationView[];
  /** Organisations */
  organisations: HeldOrganisationView[];
  /**
   * Permissions
   * What the person may do in the active organisation. Build menus from this.
   */
  permissions: Permission[];
  person: PersonView;
}

/** SettingChangeItem */
export interface SettingChangeItem {
  /**
   * Changed By
   * @format uuid
   */
  changed_by: string;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /**
   * Effective From
   * @format date-time
   */
  effective_from: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Reason */
  reason: string | null;
  /** Revision */
  revision: number;
  /** Value */
  value: boolean | number | string;
}

/** SettingChangePage */
export interface SettingChangePage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: SettingChangeItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** SettingItem */
export interface SettingItem {
  /** Allowed Scopes */
  allowed_scopes: string[];
  /** Default */
  default: boolean | number | string;
  /** Description */
  description: string;
  /**
   * In Use
   * False when nothing reads this setting yet.
   */
  in_use: boolean;
  /** Kind */
  kind: string;
  /** Maximum */
  maximum: number | null;
  /** Minimum */
  minimum: number | null;
  /** Name */
  name: string;
  /**
   * Source
   * default, platform, organisation or location.
   */
  source: string;
  /** Value */
  value: boolean | number | string;
  /** Version */
  version: number;
}

/** SettingList */
export interface SettingList {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: SettingItem[];
}

/**
 * SettingUpdate
 * version is the one read for the same scope, 0 when nothing was ever set there. Name the
 * organisation or the location to change the value only for it.
 */
export interface SettingUpdate {
  /** Effective From */
  effective_from?: string | null;
  /** Location Id */
  location_id?: string | null;
  /** Organisation Id */
  organisation_id?: string | null;
  /** Value */
  value: boolean | number | string;
  /**
   * Version
   * @min 0
   * @max 2147483646
   */
  version: number;
}

/** SettingView */
export interface SettingView {
  /** Allowed Scopes */
  allowed_scopes: string[];
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Default */
  default: boolean | number | string;
  /** Description */
  description: string;
  /**
   * In Use
   * False when nothing reads this setting yet.
   */
  in_use: boolean;
  /** Kind */
  kind: string;
  /** Maximum */
  maximum: number | null;
  /** Minimum */
  minimum: number | null;
  /** Name */
  name: string;
  /**
   * Source
   * default, platform, organisation or location.
   */
  source: string;
  /** Value */
  value: boolean | number | string;
  /** Version */
  version: number;
}

/** SignInView */
export interface SignInView {
  /**
   * Expires At
   * @format date-time
   */
  expires_at: string;
  /**
   * Sign In Id
   * @format uuid
   */
  sign_in_id: string;
  /**
   * Token
   * Send it as a bearer token. It is shown only here.
   */
  token: string;
}

/** SignInsEnded */
export interface SignInsEnded {
  /** Sign Ins Ended */
  sign_ins_ended: number;
}

/** Size */
export interface Size {
  /**
   * Height Mm
   * @min 1
   * @max 10000
   */
  height_mm: number;
  /**
   * Length Mm
   * @min 1
   * @max 10000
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
   * @max 10000
   */
  width_mm: number;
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

/** TaxNumber */
export interface TaxNumber {
  /** Kind */
  kind: "KRA_PIN" | "BUSINESS_REGISTRATION" | "CNP" | "CUI";
  /**
   * Value
   * @format password
   * @minLength 1
   * @maxLength 30
   */
  value: string;
}

/**
 * TermsReplacement
 * version is 0 when the location has no terms yet.
 */
export interface TermsReplacement {
  /** Commission Per Parcel */
  commission_per_parcel: number | string;
  /**
   * Currency
   * @pattern ^[A-Z]{3}$
   */
  currency: string;
  /**
   * Effective From
   * @format date
   */
  effective_from: string;
  /**
   * Max Hold Days
   * @min 1
   * @max 90
   */
  max_hold_days: number;
  /**
   * Max Parcels
   * @min 1
   * @max 100000
   */
  max_parcels: number;
  /**
   * Version
   * @min 0
   * @max 2147483646
   */
  version: number;
}

/** WeekdayHoursItem */
export interface WeekdayHoursItem {
  hours: HoursItem;
  /** Weekday */
  weekday: number;
}

/** WeekdayHoursModel */
export interface WeekdayHoursModel {
  /**
   * Closes
   * @format time
   */
  closes: string;
  /**
   * Opens
   * @format time
   */
  opens: string;
  /**
   * Weekday
   * 0 is Monday.
   * @min 0
   * @max 6
   */
  weekday: number;
}

/** LocationView */
export interface AppFeaturesLocationsRouterLocationView {
  /** Address */
  address: string;
  /** Area */
  area: string;
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  capabilities: CapabilitiesModel;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  kind: LocationKind;
  /** Landmark */
  landmark: string | null;
  /** Last Contact At */
  last_contact_at: string | null;
  /** Location Code */
  location_code: string;
  max_parcel: Size;
  /** Name */
  name: string;
  /**
   * Organisation Id
   * @format uuid
   */
  organisation_id: string;
  /** Placement End */
  placement_end: string | null;
  /** Placement Start */
  placement_start: string | null;
  /** Plus Code */
  plus_code: string | null;
  position: PositionModel;
  status: LocationStatus;
  /** Timezone */
  timezone: string;
  /**
   * Updated At
   * @format date-time
   */
  updated_at: string;
  /** Version */
  version: number;
}

/** LocationView */
export interface AppFeaturesParcelsRouterViewsLocationView {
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

export namespace Account {
  /**
   * @description Every sign-in ends, this one included. Sign in again with the new password.
   * @tags account
   * @name SetPasswordSignInAccountPasswordSignInPut
   * @summary Set Password Sign In
   * @request PUT:/account/password-sign-in
   * @secure
   */
  export namespace SetPasswordSignInAccountPasswordSignInPut {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = NewPasswordSignIn;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = SignInsEnded;
  }
}

export namespace ActivationRequests {
  /**
   * No description
   * @tags locations
   * @name ListActivationRequestsActivationRequestsGet
   * @summary List Activation Requests
   * @request GET:/activation-requests
   * @secure
   */
  export namespace ListActivationRequestsActivationRequestsGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /** Status */
      status?: RequestStatus | null;
      /** Location Id */
      location_id?: string | null;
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
    export type RequestHeaders = {};
    export type ResponseBody = ActivationRequestPage;
  }

  /**
   * No description
   * @tags locations
   * @name ReadActivationRequestActivationRequestsRequestIdGet
   * @summary Read Activation Request
   * @request GET:/activation-requests/{request_id}
   * @secure
   */
  export namespace ReadActivationRequestActivationRequestsRequestIdGet {
    export type RequestParams = {
      /**
       * Request Id
       * @format uuid
       */
      requestId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = ActivationRequestView;
  }

  /**
   * No description
   * @tags locations
   * @name ApproveActivationActivationRequestsRequestIdApprovePost
   * @summary Approve Activation
   * @request POST:/activation-requests/{request_id}/approve
   * @secure
   */
  export namespace ApproveActivationActivationRequestsRequestIdApprovePost {
    export type RequestParams = {
      /**
       * Request Id
       * @format uuid
       */
      requestId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = LocationVersion;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = ActivationRequestView;
  }

  /**
   * No description
   * @tags locations
   * @name DeclineActivationActivationRequestsRequestIdDeclinePost
   * @summary Decline Activation
   * @request POST:/activation-requests/{request_id}/decline
   * @secure
   */
  export namespace DeclineActivationActivationRequestsRequestIdDeclinePost {
    export type RequestParams = {
      /**
       * Request Id
       * @format uuid
       */
      requestId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = LocationVersion;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = ActivationRequestView;
  }
}

export namespace Addresses {
  /**
   * @description An address is never edited: enter a corrected one. Quotes, bookings and saved recipients refer to it by id.
   * @tags recipients
   * @name EnterAddressAddressesPost
   * @summary Enter Address
   * @request POST:/addresses
   * @secure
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
    };
    export type ResponseBody = AddressView;
  }
}

export namespace Areas {
  /**
   * @description The areas a quote and a collection address are checked against.
   * @tags locations
   * @name ListAreasAreasGet
   * @summary List Areas
   * @request GET:/areas
   * @secure
   */
  export namespace ListAreasAreasGet {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = AreaList;
  }
}

export namespace CollectionAddress {
  /**
   * No description
   * @tags selling
   * @name ReadCollectionAddressCollectionAddressGet
   * @summary Read Collection Address
   * @request GET:/collection-address
   * @secure
   */
  export namespace ReadCollectionAddressCollectionAddressGet {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = CollectionAddressView;
  }

  /**
   * @description Where your parcels are picked up. A quote has to start in its area.
   * @tags selling
   * @name SetCollectionAddressCollectionAddressPut
   * @summary Set Collection Address
   * @request PUT:/collection-address
   * @secure
   */
  export namespace SetCollectionAddressCollectionAddressPut {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = NewCollectionAddress;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = CollectionAddressView;
  }
}

export namespace Destinations {
  /**
   * No description
   * @tags capacity
   * @name ListDestinationsDestinationsGet
   * @summary List Destinations
   * @request GET:/destinations
   * @secure
   */
  export namespace ListDestinationsDestinationsGet {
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
      /** Kind */
      kind?: LocationKind | null;
      /** Area */
      area?: string | null;
      /**
       * Open Now
       * @default false
       */
      open_now?: boolean;
      /** Length Mm */
      length_mm?: number | null;
      /** Width Mm */
      width_mm?: number | null;
      /** Height Mm */
      height_mm?: number | null;
      /** Weight G */
      weight_g?: number | null;
      /** Latitude */
      latitude?: number | null;
      /** Longitude */
      longitude?: number | null;
      /**
       * Radius M
       * @min 1
       * @max 100000
       * @default 5000
       */
      radius_m?: number;
    };
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = DestinationList;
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

export namespace Invitations {
  /**
   * No description
   * @tags account
   * @name AcceptInvitationInvitationsInvitationIdAcceptPost
   * @summary Accept Invitation
   * @request POST:/invitations/{invitation_id}/accept
   * @secure
   */
  export namespace AcceptInvitationInvitationsInvitationIdAcceptPost {
    export type RequestParams = {
      /**
       * Invitation Id
       * @format uuid
       */
      invitationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = MemberView;
  }

  /**
   * No description
   * @tags account
   * @name DeclineInvitationInvitationsInvitationIdDeclinePost
   * @summary Decline Invitation
   * @request POST:/invitations/{invitation_id}/decline
   * @secure
   */
  export namespace DeclineInvitationInvitationsInvitationIdDeclinePost {
    export type RequestParams = {
      /**
       * Invitation Id
       * @format uuid
       */
      invitationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = MemberView;
  }
}

export namespace Locations {
  /**
   * No description
   * @tags locations
   * @name ListLocationsLocationsGet
   * @summary List Locations
   * @request GET:/locations
   * @secure
   */
  export namespace ListLocationsLocationsGet {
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
      /** Kind */
      kind?: LocationKind | null;
      /** Status */
      status?: LocationStatus | null;
      /** Area */
      area?: string | null;
      /**
       * Open Now
       * @default false
       */
      open_now?: boolean;
      /** Length Mm */
      length_mm?: number | null;
      /** Width Mm */
      width_mm?: number | null;
      /** Height Mm */
      height_mm?: number | null;
      /** Weight G */
      weight_g?: number | null;
    };
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = LocationPage;
  }

  /**
   * No description
   * @tags locations
   * @name RegisterLocationLocationsPost
   * @summary Register Location
   * @request POST:/locations
   * @secure
   */
  export namespace RegisterLocationLocationsPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = NewLocation;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = AppFeaturesLocationsRouterLocationView;
  }

  /**
   * No description
   * @tags locations
   * @name ReadLocationLocationsLocationIdGet
   * @summary Read Location
   * @request GET:/locations/{location_id}
   * @secure
   */
  export namespace ReadLocationLocationsLocationIdGet {
    export type RequestParams = {
      /**
       * Location Id
       * @format uuid
       */
      locationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = AppFeaturesLocationsRouterLocationView;
  }

  /**
   * No description
   * @tags locations
   * @name ChangeLocationLocationsLocationIdPatch
   * @summary Change Location
   * @request PATCH:/locations/{location_id}
   * @secure
   */
  export namespace ChangeLocationLocationsLocationIdPatch {
    export type RequestParams = {
      /**
       * Location Id
       * @format uuid
       */
      locationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = LocationChanges;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = AppFeaturesLocationsRouterLocationView;
  }

  /**
   * No description
   * @tags locations
   * @name ActivateLocationLocationsLocationIdActivatePost
   * @summary Activate Location
   * @request POST:/locations/{location_id}/activate
   * @secure
   */
  export namespace ActivateLocationLocationsLocationIdActivatePost {
    export type RequestParams = {
      /**
       * Location Id
       * @format uuid
       */
      locationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = LocationVersion;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = AppFeaturesLocationsRouterLocationView;
  }

  /**
   * @description Asks to open a location whose contract, compliance or device is not on record. Someone else has to approve it.
   * @tags locations
   * @name RequestActivationLocationsLocationIdActivationRequestsPost
   * @summary Request Activation
   * @request POST:/locations/{location_id}/activation-requests
   * @secure
   */
  export namespace RequestActivationLocationsLocationIdActivationRequestsPost {
    export type RequestParams = {
      /**
       * Location Id
       * @format uuid
       */
      locationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = ActivationReason;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = ActivationRequestView;
  }

  /**
   * No description
   * @tags locations
   * @name ClearFaultLocationsLocationIdClearFaultPost
   * @summary Clear Fault
   * @request POST:/locations/{location_id}/clear-fault
   * @secure
   */
  export namespace ClearFaultLocationsLocationIdClearFaultPost {
    export type RequestParams = {
      /**
       * Location Id
       * @format uuid
       */
      locationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = LocationVersion;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = AppFeaturesLocationsRouterLocationView;
  }

  /**
   * No description
   * @tags capacity
   * @name DrainLocationLocationsLocationIdDrainPost
   * @summary Drain Location
   * @request POST:/locations/{location_id}/drain
   * @secure
   */
  export namespace DrainLocationLocationsLocationIdDrainPost {
    export type RequestParams = {
      /**
       * Location Id
       * @format uuid
       */
      locationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = LocationVersion;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = OccupancyView;
  }

  /**
   * No description
   * @tags capacity
   * @name ListHoldsLocationsLocationIdHoldsGet
   * @summary List Holds
   * @request GET:/locations/{location_id}/holds
   * @secure
   */
  export namespace ListHoldsLocationsLocationIdHoldsGet {
    export type RequestParams = {
      /**
       * Location Id
       * @format uuid
       */
      locationId: string;
    };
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
    };
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = HoldPage;
  }

  /**
   * No description
   * @tags capacity
   * @name ReadOccupancyLocationsLocationIdOccupancyGet
   * @summary Read Occupancy
   * @request GET:/locations/{location_id}/occupancy
   * @secure
   */
  export namespace ReadOccupancyLocationsLocationIdOccupancyGet {
    export type RequestParams = {
      /**
       * Location Id
       * @format uuid
       */
      locationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = OccupancyView;
  }

  /**
   * No description
   * @tags locations
   * @name ReadOpeningHoursLocationsLocationIdOpeningHoursGet
   * @summary Read Opening Hours
   * @request GET:/locations/{location_id}/opening-hours
   * @secure
   */
  export namespace ReadOpeningHoursLocationsLocationIdOpeningHoursGet {
    export type RequestParams = {
      /**
       * Location Id
       * @format uuid
       */
      locationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = ScheduleView;
  }

  /**
   * No description
   * @tags locations
   * @name ReplaceOpeningHoursLocationsLocationIdOpeningHoursPut
   * @summary Replace Opening Hours
   * @request PUT:/locations/{location_id}/opening-hours
   * @secure
   */
  export namespace ReplaceOpeningHoursLocationsLocationIdOpeningHoursPut {
    export type RequestParams = {
      /**
       * Location Id
       * @format uuid
       */
      locationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = ScheduleReplacement;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = ScheduleView;
  }

  /**
   * No description
   * @tags locations
   * @name ReportFaultLocationsLocationIdReportFaultPost
   * @summary Report Fault
   * @request POST:/locations/{location_id}/report-fault
   * @secure
   */
  export namespace ReportFaultLocationsLocationIdReportFaultPost {
    export type RequestParams = {
      /**
       * Location Id
       * @format uuid
       */
      locationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = LocationVersion;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = AppFeaturesLocationsRouterLocationView;
  }

  /**
   * No description
   * @tags locations
   * @name ReadTermsLocationsLocationIdTermsGet
   * @summary Read Terms
   * @request GET:/locations/{location_id}/terms
   * @secure
   */
  export namespace ReadTermsLocationsLocationIdTermsGet {
    export type RequestParams = {
      /**
       * Location Id
       * @format uuid
       */
      locationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = PointTermsView;
  }

  /**
   * No description
   * @tags locations
   * @name ReplaceTermsLocationsLocationIdTermsPut
   * @summary Replace Terms
   * @request PUT:/locations/{location_id}/terms
   * @secure
   */
  export namespace ReplaceTermsLocationsLocationIdTermsPut {
    export type RequestParams = {
      /**
       * Location Id
       * @format uuid
       */
      locationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = TermsReplacement;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = PointTermsView;
  }
}

export namespace Organisations {
  /**
   * @description Whoever registers their own business becomes its administrator. It starts as pending.
   * @tags organisations
   * @name RegisterSellerOrganisationsPost
   * @summary Register Seller
   * @request POST:/organisations
   * @secure
   */
  export namespace RegisterSellerOrganisationsPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = NewSeller;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = OrganisationView;
  }

  /**
   * No description
   * @tags organisations
   * @name ReadOrganisationOrganisationsOrganisationIdGet
   * @summary Read Organisation
   * @request GET:/organisations/{organisation_id}
   * @secure
   */
  export namespace ReadOrganisationOrganisationsOrganisationIdGet {
    export type RequestParams = {
      /**
       * Organisation Id
       * @format uuid
       */
      organisationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = OrganisationView;
  }

  /**
   * No description
   * @tags organisations
   * @name ChangeOrganisationOrganisationsOrganisationIdPatch
   * @summary Change Organisation
   * @request PATCH:/organisations/{organisation_id}
   * @secure
   */
  export namespace ChangeOrganisationOrganisationsOrganisationIdPatch {
    export type RequestParams = {
      /**
       * Organisation Id
       * @format uuid
       */
      organisationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = OrganisationChanges;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = OrganisationView;
  }

  /**
   * @description One item for each role a person holds here.
   * @tags members
   * @name ListMembersOrganisationsOrganisationIdMembersGet
   * @summary List Members
   * @request GET:/organisations/{organisation_id}/members
   * @secure
   */
  export namespace ListMembersOrganisationsOrganisationIdMembersGet {
    export type RequestParams = {
      /**
       * Organisation Id
       * @format uuid
       */
      organisationId: string;
    };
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
    };
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = MemberPageView;
  }

  /**
   * @description Someone new to the organisation must accept. The answer does not say whether the number already had an account.
   * @tags members
   * @name InviteMemberOrganisationsOrganisationIdMembersPost
   * @summary Invite Member
   * @request POST:/organisations/{organisation_id}/members
   * @secure
   */
  export namespace InviteMemberOrganisationsOrganisationIdMembersPost {
    export type RequestParams = {
      /**
       * Organisation Id
       * @format uuid
       */
      organisationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = NewMember;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = MemberView;
  }

  /**
   * No description
   * @tags members
   * @name RemoveMemberOrganisationsOrganisationIdMembersMemberIdRemovePost
   * @summary Remove Member
   * @request POST:/organisations/{organisation_id}/members/{member_id}/remove
   * @secure
   */
  export namespace RemoveMemberOrganisationsOrganisationIdMembersMemberIdRemovePost {
    export type RequestParams = {
      /**
       * Organisation Id
       * @format uuid
       */
      organisationId: string;
      /**
       * Member Id
       * @format uuid
       */
      memberId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = Removal;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = MemberView;
  }

  /**
   * @description The answer can carry another id, when the person held the new role here before.
   * @tags members
   * @name ChangeMemberRoleOrganisationsOrganisationIdMembersMemberIdRolePut
   * @summary Change Member Role
   * @request PUT:/organisations/{organisation_id}/members/{member_id}/role
   * @secure
   */
  export namespace ChangeMemberRoleOrganisationsOrganisationIdMembersMemberIdRolePut {
    export type RequestParams = {
      /**
       * Organisation Id
       * @format uuid
       */
      organisationId: string;
      /**
       * Member Id
       * @format uuid
       */
      memberId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = RoleChange;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = MemberView;
  }
}

export namespace Parcels {
  /**
   * @description Newest first. `search` takes a tracking number, a phone number, its last four digits, or words of the recipient's name.
   * @tags parcels
   * @name ListParcelsParcelsGet
   * @summary List Parcels
   * @request GET:/parcels
   * @secure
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
    export type RequestHeaders = {};
    export type ResponseBody = ParcelPage;
  }

  /**
   * @description Refused with `price_changed` when the price moved: `details` then holds the new quote_id and option_id, and the amounts before and after. Refused with `recipient_must_prepay` when the recipient may not pay on delivery, and with `pay_on_delivery_paused` once a seller was told that too often. A new seller also hears `daily_parcel_limit`, `declared_value_too_high` and `staffed_point_needed`. `details` then holds the limit. `contents_refused` names the categories, and `pickup_area_mismatch` the two areas.
   * @tags parcels
   * @name BookParcelsPost
   * @summary Book
   * @request POST:/parcels
   * @secure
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
    };
    export type ResponseBody = BookingReceipt;
  }

  /**
   * No description
   * @tags parcels
   * @name ReadParcelParcelsParcelIdGet
   * @summary Read Parcel
   * @request GET:/parcels/{parcel_id}
   * @secure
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
    export type RequestHeaders = {};
    export type ResponseBody = ParcelView;
  }

  /**
   * @description Only before collection.
   * @tags parcels
   * @name CancelParcelsParcelIdCancelPost
   * @summary Cancel
   * @request POST:/parcels/{parcel_id}/cancel
   * @secure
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
    };
    export type ResponseBody = ParcelStanding;
  }

  /**
   * @description Takes the place at the pickup point or locker again after its reservation ran out. Harmless while it is still kept. Refused with `no_capacity` when the place is full.
   * @tags parcels
   * @name KeepPlaceParcelsParcelIdPlacePost
   * @summary Keep Place
   * @request POST:/parcels/{parcel_id}/place
   * @secure
   */
  export namespace KeepPlaceParcelsParcelIdPlacePost {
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
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = PlaceView;
  }

  /**
   * @description The server decides from its own facts whether a return is possible, and why.
   * @tags parcels
   * @name AskForReturnParcelsParcelIdReturnPost
   * @summary Ask For Return
   * @request POST:/parcels/{parcel_id}/return
   * @secure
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
    };
    export type ResponseBody = ParcelStanding;
  }
}

export namespace Quotes {
  /**
   * No description
   * @tags pricing
   * @name ReadQuoteQuotesGet
   * @summary Read Quote
   * @request GET:/quotes
   * @secure
   */
  export namespace ReadQuoteQuotesGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /**
       * From Area
       * @minLength 1
       * @maxLength 200
       */
      from_area: string;
      /** To Area */
      to_area?: string | null;
      /** Location Id */
      location_id?: string | null;
      /** Length Mm */
      length_mm?: number | null;
      /** Width Mm */
      width_mm?: number | null;
      /** Height Mm */
      height_mm?: number | null;
      /** Weight G */
      weight_g?: number | null;
    };
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = QuoteView;
  }
}

export namespace RateCards {
  /**
   * No description
   * @tags pricing
   * @name ListRateCardsRateCardsGet
   * @summary List Rate Cards
   * @request GET:/rate-cards
   * @secure
   */
  export namespace ListRateCardsRateCardsGet {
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
      /** Status */
      status?: CardStatus | null;
      /** Kind */
      kind?: CardKind | null;
    };
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = RateCardPage;
  }

  /**
   * No description
   * @tags pricing
   * @name DraftRateCardRateCardsPost
   * @summary Draft Rate Card
   * @request POST:/rate-cards
   * @secure
   */
  export namespace DraftRateCardRateCardsPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = NewRateCard;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = RateCardView;
  }

  /**
   * No description
   * @tags pricing
   * @name ListPublishedRateCardsRateCardsPublishedGet
   * @summary List Published Rate Cards
   * @request GET:/rate-cards/published
   * @secure
   */
  export namespace ListPublishedRateCardsRateCardsPublishedGet {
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
    };
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = PublishedRateCardPage;
  }

  /**
   * No description
   * @tags pricing
   * @name ReadPublishedRateCardRateCardsPublishedCardIdGet
   * @summary Read Published Rate Card
   * @request GET:/rate-cards/published/{card_id}
   * @secure
   */
  export namespace ReadPublishedRateCardRateCardsPublishedCardIdGet {
    export type RequestParams = {
      /**
       * Card Id
       * @format uuid
       */
      cardId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = PublishedRateCardView;
  }

  /**
   * No description
   * @tags pricing
   * @name ReadRateCardRateCardsCardIdGet
   * @summary Read Rate Card
   * @request GET:/rate-cards/{card_id}
   * @secure
   */
  export namespace ReadRateCardRateCardsCardIdGet {
    export type RequestParams = {
      /**
       * Card Id
       * @format uuid
       */
      cardId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = RateCardView;
  }

  /**
   * No description
   * @tags pricing
   * @name RewriteRateCardRateCardsCardIdPut
   * @summary Rewrite Rate Card
   * @request PUT:/rate-cards/{card_id}
   * @secure
   */
  export namespace RewriteRateCardRateCardsCardIdPut {
    export type RequestParams = {
      /**
       * Card Id
       * @format uuid
       */
      cardId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = RateCardReplacement;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = RateCardView;
  }

  /**
   * No description
   * @tags pricing
   * @name PublishRateCardRateCardsCardIdPublishPost
   * @summary Publish Rate Card
   * @request POST:/rate-cards/{card_id}/publish
   * @secure
   */
  export namespace PublishRateCardRateCardsCardIdPublishPost {
    export type RequestParams = {
      /**
       * Card Id
       * @format uuid
       */
      cardId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = Publication;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = RateCardView;
  }

  /**
   * No description
   * @tags pricing
   * @name RetireRateCardRateCardsCardIdRetirePost
   * @summary Retire Rate Card
   * @request POST:/rate-cards/{card_id}/retire
   * @secure
   */
  export namespace RetireRateCardRateCardsCardIdRetirePost {
    export type RequestParams = {
      /**
       * Card Id
       * @format uuid
       */
      cardId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = RateCardVersion;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = RateCardView;
  }
}

export namespace Recipients {
  /**
   * No description
   * @tags recipients
   * @name ListRecipientsRecipientsGet
   * @summary List Recipients
   * @request GET:/recipients
   * @secure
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
    export type RequestHeaders = {};
    export type ResponseBody = RecipientPage;
  }

  /**
   * No description
   * @tags recipients
   * @name SaveRecipientRecipientsPost
   * @summary Save Recipient
   * @request POST:/recipients
   * @secure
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
    };
    export type ResponseBody = RecipientView;
  }

  /**
   * No description
   * @tags recipients
   * @name ReadRecipientRecipientsRecipientIdGet
   * @summary Read Recipient
   * @request GET:/recipients/{recipient_id}
   * @secure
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
    export type RequestHeaders = {};
    export type ResponseBody = RecipientView;
  }

  /**
   * No description
   * @tags recipients
   * @name EditRecipientRecipientsRecipientIdPatch
   * @summary Edit Recipient
   * @request PATCH:/recipients/{recipient_id}
   * @secure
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
    };
    export type ResponseBody = RecipientView;
  }
}

export namespace RefusedGoods {
  /**
   * No description
   * @tags selling
   * @name ReadRefusedGoodsRefusedGoodsGet
   * @summary Read Refused Goods
   * @request GET:/refused-goods
   * @secure
   */
  export namespace ReadRefusedGoodsRefusedGoodsGet {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = RefusedGoodsView;
  }
}

export namespace SellerLimits {
  /**
   * No description
   * @tags selling
   * @name ReadSellerLimitsSellerLimitsSellerIdGet
   * @summary Read Seller Limits
   * @request GET:/seller-limits/{seller_id}
   * @secure
   */
  export namespace ReadSellerLimitsSellerLimitsSellerIdGet {
    export type RequestParams = {
      /**
       * Seller Id
       * @format uuid
       */
      sellerId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = SellerLimitsView;
  }

  /**
   * @description may_be_raised advises. It does not stop you, and the audit trail keeps what it said.
   * @tags selling
   * @name ChangeSellerLimitsSellerLimitsSellerIdPut
   * @summary Change Seller Limits
   * @request PUT:/seller-limits/{seller_id}
   * @secure
   */
  export namespace ChangeSellerLimitsSellerLimitsSellerIdPut {
    export type RequestParams = {
      /**
       * Seller Id
       * @format uuid
       */
      sellerId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = SellerLimitsChange;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = SellerLimitsView;
  }
}

export namespace Sellers {
  /**
   * @description Sellers waiting for a decision, unless another status is asked for. Oldest first.
   * @tags sellers
   * @name ListSellersSellersGet
   * @summary List Sellers
   * @request GET:/sellers
   * @secure
   */
  export namespace ListSellersSellersGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /** @default "pending" */
      status?: OrganisationStatus;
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
    export type RequestHeaders = {};
    export type ResponseBody = SellerPage;
  }

  /**
   * No description
   * @tags sellers
   * @name ReadSellerSellersOrganisationIdGet
   * @summary Read Seller
   * @request GET:/sellers/{organisation_id}
   * @secure
   */
  export namespace ReadSellerSellersOrganisationIdGet {
    export type RequestParams = {
      /**
       * Organisation Id
       * @format uuid
       */
      organisationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = SellerView;
  }

  /**
   * @description A pending seller may book from now on.
   * @tags sellers
   * @name ApproveSellerSellersOrganisationIdApprovePost
   * @summary Approve Seller
   * @request POST:/sellers/{organisation_id}/approve
   * @secure
   */
  export namespace ApproveSellerSellersOrganisationIdApprovePost {
    export type RequestParams = {
      /**
       * Organisation Id
       * @format uuid
       */
      organisationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = DecisionRequest;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = SellerView;
  }

  /**
   * No description
   * @tags sellers
   * @name AcceptDocumentSellersOrganisationIdDocumentsDocumentIdAcceptPost
   * @summary Accept Document
   * @request POST:/sellers/{organisation_id}/documents/{document_id}/accept
   * @secure
   */
  export namespace AcceptDocumentSellersOrganisationIdDocumentsDocumentIdAcceptPost {
    export type RequestParams = {
      /**
       * Organisation Id
       * @format uuid
       */
      organisationId: string;
      /**
       * Document Id
       * @format uuid
       */
      documentId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = DocumentReview;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = DocumentView;
  }

  /**
   * No description
   * @tags sellers
   * @name RejectDocumentSellersOrganisationIdDocumentsDocumentIdRejectPost
   * @summary Reject Document
   * @request POST:/sellers/{organisation_id}/documents/{document_id}/reject
   * @secure
   */
  export namespace RejectDocumentSellersOrganisationIdDocumentsDocumentIdRejectPost {
    export type RequestParams = {
      /**
       * Organisation Id
       * @format uuid
       */
      organisationId: string;
      /**
       * Document Id
       * @format uuid
       */
      documentId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = DocumentReview;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = DocumentView;
  }

  /**
   * No description
   * @tags sellers
   * @name ReinstateSellerSellersOrganisationIdReinstatePost
   * @summary Reinstate Seller
   * @request POST:/sellers/{organisation_id}/reinstate
   * @secure
   */
  export namespace ReinstateSellerSellersOrganisationIdReinstatePost {
    export type RequestParams = {
      /**
       * Organisation Id
       * @format uuid
       */
      organisationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = DecisionRequest;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = SellerView;
  }

  /**
   * @description Closes a pending seller for good. The business can register again.
   * @tags sellers
   * @name RejectSellerSellersOrganisationIdRejectPost
   * @summary Reject Seller
   * @request POST:/sellers/{organisation_id}/reject
   * @secure
   */
  export namespace RejectSellerSellersOrganisationIdRejectPost {
    export type RequestParams = {
      /**
       * Organisation Id
       * @format uuid
       */
      organisationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = DecisionRequest;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = SellerView;
  }

  /**
   * @description Stops new bookings. Parcels already booked go on, and the seller still sees them.
   * @tags sellers
   * @name SuspendSellerSellersOrganisationIdSuspendPost
   * @summary Suspend Seller
   * @request POST:/sellers/{organisation_id}/suspend
   * @secure
   */
  export namespace SuspendSellerSellersOrganisationIdSuspendPost {
    export type RequestParams = {
      /**
       * Organisation Id
       * @format uuid
       */
      organisationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = DecisionRequest;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = SellerView;
  }
}

export namespace Session {
  /**
   * No description
   * @tags account
   * @name ReadSessionSessionGet
   * @summary Read Session
   * @request GET:/session
   * @secure
   */
  export namespace ReadSessionSessionGet {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = SessionView;
  }

  /**
   * No description
   * @tags account
   * @name SwitchOrganisationSessionOrganisationPut
   * @summary Switch Organisation
   * @request PUT:/session/organisation
   * @secure
   */
  export namespace SwitchOrganisationSessionOrganisationPut {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = OrganisationChoice;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = SessionView;
  }

  /**
   * No description
   * @tags account
   * @name SignOutSessionSignOutPost
   * @summary Sign Out
   * @request POST:/session/sign-out
   * @secure
   */
  export namespace SignOutSessionSignOutPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = SignInsEnded;
  }

  /**
   * No description
   * @tags account
   * @name SignOutEverywhereSessionSignOutEverywherePost
   * @summary Sign Out Everywhere
   * @request POST:/session/sign-out-everywhere
   * @secure
   */
  export namespace SignOutEverywhereSessionSignOutEverywherePost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = SignInsEnded;
  }
}

export namespace Settings {
  /**
   * No description
   * @tags settings
   * @name ListSettingsSettingsGet
   * @summary List Settings
   * @request GET:/settings
   * @secure
   */
  export namespace ListSettingsSettingsGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /** Organisation Id */
      organisation_id?: string | null;
      /** Location Id */
      location_id?: string | null;
    };
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = SettingList;
  }

  /**
   * No description
   * @tags settings
   * @name ReadSettingSettingsNameGet
   * @summary Read Setting
   * @request GET:/settings/{name}
   * @secure
   */
  export namespace ReadSettingSettingsNameGet {
    export type RequestParams = {
      /**
       * Name
       * @maxLength 80
       * @pattern ^[a-z_]+\.[a-z_]+$
       */
      name: string;
    };
    export type RequestQuery = {
      /** Organisation Id */
      organisation_id?: string | null;
      /** Location Id */
      location_id?: string | null;
    };
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = SettingView;
  }

  /**
   * No description
   * @tags settings
   * @name ChangeSettingSettingsNamePut
   * @summary Change Setting
   * @request PUT:/settings/{name}
   * @secure
   */
  export namespace ChangeSettingSettingsNamePut {
    export type RequestParams = {
      /**
       * Name
       * @maxLength 80
       * @pattern ^[a-z_]+\.[a-z_]+$
       */
      name: string;
    };
    export type RequestQuery = {};
    export type RequestBody = SettingUpdate;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = SettingView;
  }

  /**
   * No description
   * @tags settings
   * @name ReadSettingHistorySettingsNameHistoryGet
   * @summary Read Setting History
   * @request GET:/settings/{name}/history
   * @secure
   */
  export namespace ReadSettingHistorySettingsNameHistoryGet {
    export type RequestParams = {
      /**
       * Name
       * @maxLength 80
       * @pattern ^[a-z_]+\.[a-z_]+$
       */
      name: string;
    };
    export type RequestQuery = {
      /** Organisation Id */
      organisation_id?: string | null;
      /** Location Id */
      location_id?: string | null;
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
    export type RequestHeaders = {};
    export type ResponseBody = SettingChangePage;
  }
}

export namespace SignIn {
  /**
   * No description
   * @tags sign-in
   * @name SignInWithCodeSignInCodePost
   * @summary Sign In With Code
   * @request POST:/sign-in/code
   */
  export namespace SignInWithCodeSignInCodePost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = SentCode;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = SignInView;
  }

  /**
   * @description The answer is the same whether or not the number has an account.
   * @tags sign-in
   * @name RequestSignInCodeSignInCodeRequestsPost
   * @summary Request Sign In Code
   * @request POST:/sign-in/code-requests
   */
  export namespace RequestSignInCodeSignInCodeRequestsPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = SentPhone;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = CodeRequestView;
  }

  /**
   * No description
   * @tags sign-in
   * @name SignInWithPasswordSignInPasswordPost
   * @summary Sign In With Password
   * @request POST:/sign-in/password
   */
  export namespace SignInWithPasswordSignInPasswordPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = SentPassword;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = SignInView;
  }
}
