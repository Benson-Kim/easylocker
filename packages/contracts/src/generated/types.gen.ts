/** Whereabouts */
export type Whereabouts =
  | "payment"
  | "received"
  | "refund"
  | "payout"
  | "portal";

/** WaiveReason */
export type WaiveReason =
  | "PAID_ANOTHER_WAY"
  | "AGREED_WITH_RECIPIENT"
  | "WRONG_AMOUNT"
  | "OTHER";

/**
 * SuspensionReason
 * Why a device is on hold. LEFT is what the server writes when its person's work ended.
 */
export type SuspensionReason =
  | "LOST"
  | "STOLEN"
  | "THEFT"
  | "WRONG_RECORDS"
  | "COMPLAINT"
  | "SAFETY"
  | "OTHER"
  | "LEFT";

/** StaffState */
export type StaffState = "active" | "invited" | "left";

/**
 * StaffRequestStatus
 * ALONE and EMERGENCY are records of a role that nobody else agreed to: the first colleague of
 * the first administrator, and the way in from the server itself.
 */
export type StaffRequestStatus =
  | "open"
  | "approved"
  | "declined"
  | "lapsed"
  | "alone"
  | "emergency";

/**
 * StaffNoticeKind
 * What somebody else of the platform has to know, because nobody else took part in it.
 */
export type StaffNoticeKind =
  | "emergency_admin"
  | "first_colleague"
  | "many_parcels"
  | "many_parcels_in_a_day"
  | "new_approver";

/**
 * Settlement
 * How support found the money of a parcel that ended without a delivery.
 */
export type Settlement =
  | "PAID_BACK"
  | "NOTHING_WAS_PAID"
  | "AGREED_BETWEEN_THEM"
  | "NOT_RECOVERED";

/** Service */
export type Service = "same_day" | "next_day" | "standard";

/** Ruling */
export type Ruling =
  | "accepted"
  | "rejected"
  | "noted"
  | "resumed"
  | "sent_back"
  | "settled";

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

/** RevocationReason */
export type RevocationReason =
  | "KEY_LOST"
  | "REPORTED_LOST"
  | "RETIRED"
  | "COMPROMISED"
  | "PAIRING_REJECTED";

/** ReviewStatus */
export type ReviewStatus = "pending" | "accepted" | "rejected";

/** ResendReason */
export type ResendReason = "not_received" | "lost" | "phone_changed";

/** RequestStatus */
export type RequestStatus = "open" | "approved" | "declined" | "lapsed";

/** ReplaceReason */
export type ReplaceReason =
  | "locked_out"
  | "seen_by_others"
  | "expired"
  | "not_working";

/**
 * RefundWay
 * `by_hand`: a person returns it in the provider's own portal and writes down the receipt.
 */
export type RefundWay = "provider" | "by_hand";

/** RefundStep */
export type RefundStep = "approve" | "decline" | "record";

/** RefundStanding */
export type RefundStanding =
  | "waits_for_second"
  | "due"
  | "done"
  | "declined"
  | "failed";

/** RefundReason */
export type RefundReason =
  | "cancelled"
  | "paid_twice"
  | "came_for_nothing"
  | "fits_no_bill"
  | "service_failed";

/** PortalKind */
export type PortalKind = "payment" | "reversal" | "charge" | "other";

/**
 * Permission
 * Everything a person can be allowed to do. A feature adds its own here, and identity says
 * which roles hold it. Clients receive these values and build their menus from them.
 */
export type Permission =
  | "access_grants.manage"
  | "access_grants.resend_own"
  | "approvals.decide"
  | "audit.read"
  | "cases.read"
  | "claims.read"
  | "compliance.read"
  | "contracts.read"
  | "custody_exceptions.read"
  | "custody_exceptions.resolve"
  | "custody.take"
  | "dashboard.read"
  | "device_events.review"
  | "devices.manage"
  | "devices.pair"
  | "devices.read"
  | "fees.pay"
  | "fees.read"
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
  | "parcels.dispatch"
  | "parcels.read"
  | "parcels.redirect"
  | "parcels.return"
  | "pay_on_delivery.answer"
  | "pay_on_delivery.settle"
  | "payments.read"
  | "payments.settle"
  | "payouts.send"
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
  | "staff.approve"
  | "staff.manage"
  | "statements.read"
  | "users.manage"
  | "users.read"
  | "vehicles.read";

/** PaymentMethod */
export type PaymentMethod =
  | "mpesa_stk"
  | "mpesa_paybill"
  | "mpesa_payout"
  | "bank_transfer"
  | "card";

/**
 * PayeeKind
 * POCHI is Pochi la Biashara: a phone number that receives business payments, which the payer
 * chooses in a menu of its own.
 */
export type PayeeKind = "TILL" | "POCHI";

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
  | "parcel_too_big"
  | "no_way_back";

/**
 * NextStep
 * What finance can do about a case.
 */
export type NextStep =
  | "ask_again"
  | "accept"
  | "give_back"
  | "look_in_the_portal";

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

/** LineKind */
export type LineKind = "paid" | "not_used" | "given_back";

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

/**
 * KeyProtection
 * Where the signing key lives, in the device's own words.
 */
export type KeyProtection =
  | "STRONGBOX"
  | "TEE"
  | "SECURE_HARDWARE"
  | "KEYSTORE_SOFTWARE"
  | "APP_MEMORY";

/**
 * HolderKind
 * The id is the seller's organisation, the parcel for its recipient, the rider or
 * technician's user, or the location.
 */
export type HolderKind =
  | "seller"
  | "recipient"
  | "rider"
  | "location"
  | "technician";

/** HoldKind */
export type HoldKind = "reserved" | "occupied" | "evidence";

/** GrantStatus */
export type GrantStatus =
  | "issued"
  | "pushed"
  | "armed"
  | "consumed"
  | "revoked"
  | "locked"
  | "expired";

/** GrantPurpose */
export type GrantPurpose =
  | "collect"
  | "transfer"
  | "deposit"
  | "handover"
  | "return"
  | "service";

/** Finding */
export type Finding = "explained" | "wrong";

/** FinanceCaseReason */
export type FinanceCaseReason =
  | "unresolved"
  | "amount_not_confirmed"
  | "paid_after_closing"
  | "paid_twice"
  | "receipt_conflict"
  | "over_refunded"
  | "contradicted"
  | "paid_for_nothing";

/** ExceptionStatus */
export type ExceptionStatus = "open" | "in_review" | "escalated" | "resolved";

/** ExceptionOrder */
export type ExceptionOrder = "newest" | "oldest";

/** ExceptionKind */
export type ExceptionKind =
  | "not_holder"
  | "grant_reused"
  | "bad_grant"
  | "revoked_device"
  | "device_not_active"
  | "wrong_device"
  | "after_terminal"
  | "wrong_state"
  | "bad_time"
  | "quarantined"
  | "unconfirmed"
  | "contents_unknown"
  | "sequence_gap"
  | "missing_events"
  | "put_back"
  | "collected_after_cancel"
  | "code_locked"
  | "standing_still"
  | "phone_on_hold"
  | "left_with_parcels"
  | "rider_silent"
  | "released_in_fault";

/** DocumentKind */
export type DocumentKind =
  | "kyc"
  | "licence"
  | "insurance"
  | "permit"
  | "contract"
  | "evidence";

/**
 * Difference
 * In the order in which a person should look.
 */
export type Difference =
  | "refund_by_hand"
  | "payout_by_hand"
  | "gone_without_us"
  | "only_ours"
  | "other_amount"
  | "came_without_us"
  | "only_theirs";

/** DeviceStatus */
export type DeviceStatus = "registered" | "active" | "suspended" | "revoked";

/** DeviceKind */
export type DeviceKind =
  | "field_phone"
  | "desk"
  | "locker_controller"
  | "operations";

/** DestinationKind */
export type DestinationKind = "door" | "point" | "locker";

/** Decision */
export type Decision = "approved" | "rejected" | "suspended" | "reinstated";

/**
 * ConfirmedBy
 * Where a confirmation came from. A field device is not among them.
 */
export type ConfirmedBy = "seller_session" | "seller_ussd" | "till_integration";

/** CodStatus */
export type CodStatus =
  | "EXPECTED"
  | "CLAIMED_PAID"
  | "CONFIRMED"
  | "DISPUTED"
  | "WAIVED";

/**
 * Channel
 * How a message left us. A line in a log is none.
 */
export type Channel = "sms" | "whatsapp" | "push";

/** CardStatus */
export type CardStatus = "draft" | "published" | "retired";

/** CardKind */
export type CardKind = "party" | "platform";

/** BillState */
export type BillState =
  | "asking"
  | "on_the_phone"
  | "checking"
  | "not_paid"
  | "with_finance"
  | "paid"
  | "closed";

/**
 * Because
 * Why no money moved, as far as it helps whoever pays.
 */
export type Because =
  | "not_enough_money"
  | "wrong_pin"
  | "over_a_limit"
  | "phone_not_reached"
  | "not_answered"
  | "cancelled_by_payer"
  | "too_soon_again"
  | "provider_down"
  | "not_said";

/** ApprovalStatus */
export type ApprovalStatus =
  | "open"
  | "approved"
  | "declined"
  | "lapsed"
  | "used";

/**
 * ApprovalKind
 * What two people agree to. subject_id names the one record it is about.
 */
export type ApprovalKind =
  | "extra_code"
  | "take_custody"
  | "accept_hand_over"
  | "correct_holder";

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

/** AnswerRequest */
export interface AnswerRequest {
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/**
 * ApprovalItem
 * Two people agreed once `status` is `approved`: `requested_by` and `decided_by`.
 */
export interface ApprovalItem {
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Decided At */
  decided_at: string | null;
  /** Decided By */
  decided_by: string | null;
  /** Decided By Name */
  decided_by_name: string | null;
  /**
   * Expires At
   * @format date-time
   */
  expires_at: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** What two people agree to. subject_id names the one record it is about. */
  kind: ApprovalKind;
  /** Reason */
  reason: string;
  /**
   * Requested By
   * @format uuid
   */
  requested_by: string;
  /** Requested By Name */
  requested_by_name: string | null;
  status: ApprovalStatus;
  /**
   * Subject Id
   * @format uuid
   */
  subject_id: string;
  /** Used At */
  used_at: string | null;
  /** Version */
  version: number;
}

/** ApprovalPage */
export interface ApprovalPage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: ApprovalItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** ApprovalVersion */
export interface ApprovalVersion {
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** ApprovalView */
export interface ApprovalView {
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
  /** Decided By Name */
  decided_by_name: string | null;
  /**
   * Expires At
   * @format date-time
   */
  expires_at: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** What two people agree to. subject_id names the one record it is about. */
  kind: ApprovalKind;
  /** Reason */
  reason: string;
  /**
   * Requested By
   * @format uuid
   */
  requested_by: string;
  /** Requested By Name */
  requested_by_name: string | null;
  status: ApprovalStatus;
  /**
   * Subject Id
   * @format uuid
   */
  subject_id: string;
  /** Used At */
  used_at: string | null;
  /** Version */
  version: number;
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

/** ArmedParcel */
export interface ArmedParcel {
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
  /**
   * Sealed Goods
   * Null: the recipient may look inside before they give their code. Else why they may not.
   */
  sealed_goods: string | null;
  /** Tracking Number */
  tracking_number: string;
}

/** AssignMoney */
export interface AssignMoney {
  /**
   * Bill Id
   * @format uuid
   */
  bill_id: string;
}

/** BatchAnswer */
export interface BatchAnswer {
  /**
   * Acknowledged Through
   * Every number up to it is held. Only these may be deleted from the device.
   */
  acknowledged_through: number;
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Batch Id */
  batch_id: string;
  /**
   * Conflict At
   * The lowest number at which the server holds a different event. The device stops and keeps its log. Null when there is none.
   */
  conflict_at: number | null;
  /**
   * Device Id
   * @format uuid
   */
  device_id: string;
  /** Device Status */
  device_status: string;
  /** Results */
  results: SentEventResult[];
  /** Server Time Ms */
  server_time_ms: number;
}

/** BillItem */
export interface BillItem {
  /** Amount */
  amount: string;
  /** Asked At */
  asked_at: string | null;
  /** Why the last prompt brought nothing. */
  because: Because | null;
  /** How to pay without a prompt. Null as long as a prompt may still be answered. */
  by_hand: PayByHand | null;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Currency */
  currency: string;
  /** Given Back */
  given_back: GivenBackItem[];
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** May Ask Again */
  may_ask_again: boolean;
  /** Paid At */
  paid_at: string | null;
  /** Parcels */
  parcels: ParcelOnBill[];
  /**
   * Phone Ends In
   * The last two digits of the number asked.
   */
  phone_ends_in: string | null;
  /**
   * Seller Id
   * @format uuid
   */
  seller_id: string;
  /** `asking`: the prompt is about to leave. `on_the_phone`: it is out. `checking`: nobody knows yet, and we ask M-Pesa. `not_paid`: it ended without money, see `because`. `with_finance`: a person of ours looks at it. While it is one of the first three, say that nobody should pay a second time. */
  state: BillState;
}

/** BillPage */
export interface BillPage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: BillItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** BillView */
export interface BillView {
  /** Amount */
  amount: string;
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Asked At */
  asked_at: string | null;
  /** Why the last prompt brought nothing. */
  because: Because | null;
  /** How to pay without a prompt. Null as long as a prompt may still be answered. */
  by_hand: PayByHand | null;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Currency */
  currency: string;
  /** Given Back */
  given_back: GivenBackItem[];
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** May Ask Again */
  may_ask_again: boolean;
  /** Paid At */
  paid_at: string | null;
  /** Parcels */
  parcels: ParcelOnBill[];
  /**
   * Phone Ends In
   * The last two digits of the number asked.
   */
  phone_ends_in: string | null;
  /**
   * Seller Id
   * @format uuid
   */
  seller_id: string;
  /** `asking`: the prompt is about to leave. `on_the_phone`: it is out. `checking`: nobody knows yet, and we ask M-Pesa. `not_paid`: it ended without money, see `because`. `with_finance`: a person of ours looks at it. While it is one of the first three, say that nobody should pay a second time. */
  state: BillState;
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
  /** Declared Value */
  declared_value: string | null;
  /** Destination Kind */
  destination_kind: "DOOR" | "POINT" | "LOCKER";
  /** Drop Off Location Id */
  drop_off_location_id: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  liability_cap: AppFeaturesParcelsRouterViewsLiabilityCap | null;
  /** Pay On Delivery */
  pay_on_delivery: string;
  /**
   * Pay On Delivery Available
   * Whether your organisation can book with pay on delivery now. False until its till is on file.
   */
  pay_on_delivery_available: boolean;
  /**
   * Pay On Delivery Status
   * Null when nothing is to be paid on delivery.
   */
  pay_on_delivery_status:
    | "EXPECTED"
    | "CLAIMED_PAID"
    | "CONFIRMED"
    | "DISPUTED"
    | "WAIVED"
    | null;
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

/** CallView */
export interface CallView {
  /** Name */
  name: string | null;
  /**
   * Phone
   * Null when nobody gave one. Go on to the next.
   */
  phone: string | null;
  /** Who */
  who: "RIDER" | "NAMED_PERSON" | "CARRIER" | "EMERGENCY";
}

/** CallsView */
export interface CallsView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Calls */
  calls: CallView[];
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
  /**
   * Will Pay Back
   * The seller promises to send the recipient's money back. Needed when they have it: the platform never does, so it cannot pay it back.
   * @default false
   */
  will_pay_back?: boolean;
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
   * Always true. What is sent is not used.
   * @default true
   */
  inspection_allowed?: boolean;
  /**
   * Takes Counter Payment
   * @default false
   */
  takes_counter_payment?: boolean;
}

/**
 * CaseItem
 * `asked` is what the bill came to and `came` what M-Pesa says that arrived.
 */
export interface CaseItem {
  /** Asked */
  asked: string;
  /** Bill Id */
  bill_id: string | null;
  /** Came */
  came: string | null;
  /**
   * Claim Id
   * When it is a payout for a claim.
   */
  claim_id: string | null;
  /** Closed At */
  closed_at: string | null;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Currency */
  currency: string;
  /**
   * Due At
   * @format date-time
   */
  due_at: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Is Late */
  is_late: boolean;
  method: PaymentMethod;
  /**
   * Payment Id
   * @format uuid
   */
  payment_id: string;
  reason: FinanceCaseReason;
  /** Receipt */
  receipt: string | null;
  /**
   * Seller Id
   * @format uuid
   */
  seller_id: string;
  /** Steps */
  steps: NextStep[];
}

/** CasePage */
export interface CasePage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: CaseItem[];
  /** Next Cursor */
  next_cursor: string | null;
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

/** CloseGapRequest */
export interface CloseGapRequest {
  /**
   * First Missing
   * @min 1
   * @max 9007199254740991
   */
  first_missing: number;
  /**
   * Last Missing
   * @min 1
   * @max 9007199254740991
   */
  last_missing: number;
  /**
   * Reason
   * @minLength 3
   * @maxLength 1000
   * @pattern \S
   */
  reason: string;
}

/** CodeRequestView */
export interface CodeRequestView {
  /**
   * Valid For Seconds
   * How long a code works, if one was sent.
   */
  valid_for_seconds: number;
}

/** CodesForDevice */
export interface CodesForDevice {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Batches
   * Signed messages, oldest first, as easylocker/grant-batch/v1 fixes them. Apply them in order, then ask again with the number of the last one, until none comes.
   */
  batches: Record<string, any>[];
  /**
   * Device Id
   * @format uuid
   */
  device_id: string;
  /**
   * Device Status
   * Only an ACTIVE device is given codes.
   */
  device_status: string;
  /**
   * Parcels
   * What is written on the parcels that these messages arm a code for.
   */
  parcels: ArmedParcel[];
}

/** ColleagueAsked */
export interface ColleagueAsked {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Colleague Name */
  colleague_name: string;
  /** Parcels */
  parcels: number;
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

/** CollectionHere */
export interface CollectionHere {
  /**
   * Recipient Agreed
   * You asked the recipient on the number we have, and they said yes.
   */
  recipient_agreed: true;
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** CorrectionApplied */
export interface CorrectionApplied {
  /**
   * Approval Id
   * @format uuid
   */
  approval_id: string;
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** CorrectionView */
export interface CorrectionView {
  /** Applied At */
  applied_at: string | null;
  /** Applied By */
  applied_by: string | null;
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
  /** Evidence */
  evidence: string;
  /**
   * From Id
   * @format uuid
   */
  from_id: string;
  /** From Kind */
  from_kind: string;
  /**
   * Happened At
   * @format date-time
   */
  happened_at: string;
  /** Holders */
  holders: NamedHolderView[];
  /**
   * Id
   * @format uuid
   */
  id: string;
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
  /** Recipient Agrees */
  recipient_agrees: boolean;
  /**
   * Taker Has No Device
   * A warning: this rider has no work phone in use now, so they can neither show a code nor record what they do with the parcel.
   */
  taker_has_no_device: boolean;
  /**
   * To Id
   * @format uuid
   */
  to_id: string;
  /** To Kind */
  to_kind: string;
  /** Version */
  version: number;
  /**
   * Written By
   * @format uuid
   */
  written_by: string;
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

/** DeviceItem */
export interface DeviceItem {
  /**
   * Acknowledged Through
   * Every number up to it is held. Lower than last_sequence when one is missing.
   */
  acknowledged_through: number;
  /** Algorithm */
  algorithm: "ed25519" | "p256";
  /** App Version */
  app_version: string | null;
  /** Battery Pct */
  battery_pct: number | null;
  /** Where the signing key lives, in the device's own words. */
  claimed_protection: KeyProtection;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Flag Reason */
  flag_reason: string | null;
  /** Flagged At */
  flagged_at: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  kind: DeviceKind;
  /** Last Contact At */
  last_contact_at: string | null;
  /**
   * Last Sequence
   * The highest event number held.
   */
  last_sequence: number;
  /** Location Id */
  location_id: string | null;
  /** Model */
  model: string | null;
  /**
   * Organisation Id
   * @format uuid
   */
  organisation_id: string;
  /** Replaces Device Id */
  replaces_device_id: string | null;
  revocation_reason: RevocationReason | null;
  /** Revoked At */
  revoked_at: string | null;
  /** Revoked At Sequence */
  revoked_at_sequence: number | null;
  status: DeviceStatus;
  /** Suspended At */
  suspended_at: string | null;
  /**
   * Suspended By
   * Null when the server did it.
   */
  suspended_by: string | null;
  /** Suspension Note */
  suspension_note: string | null;
  suspension_reason: SuspensionReason | null;
  /** User Id */
  user_id: string | null;
  verified_protection: KeyProtection | null;
  /** Version */
  version: number;
}

/** DevicePageView */
export interface DevicePageView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: DeviceItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** DeviceStep */
export interface DeviceStep {
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** DeviceView */
export interface DeviceView {
  /**
   * Acknowledged Through
   * Every number up to it is held. Lower than last_sequence when one is missing.
   */
  acknowledged_through: number;
  /** Algorithm */
  algorithm: "ed25519" | "p256";
  /** App Version */
  app_version: string | null;
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Battery Pct */
  battery_pct: number | null;
  /** Where the signing key lives, in the device's own words. */
  claimed_protection: KeyProtection;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Flag Reason */
  flag_reason: string | null;
  /** Flagged At */
  flagged_at: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  kind: DeviceKind;
  /** Last Contact At */
  last_contact_at: string | null;
  /**
   * Last Sequence
   * The highest event number held.
   */
  last_sequence: number;
  /** Location Id */
  location_id: string | null;
  /** Model */
  model: string | null;
  /**
   * Organisation Id
   * @format uuid
   */
  organisation_id: string;
  /** Replaces Device Id */
  replaces_device_id: string | null;
  revocation_reason: RevocationReason | null;
  /** Revoked At */
  revoked_at: string | null;
  /** Revoked At Sequence */
  revoked_at_sequence: number | null;
  status: DeviceStatus;
  /** Suspended At */
  suspended_at: string | null;
  /**
   * Suspended By
   * Null when the server did it.
   */
  suspended_by: string | null;
  /** Suspension Note */
  suspension_note: string | null;
  suspension_reason: SuspensionReason | null;
  /** User Id */
  user_id: string | null;
  verified_protection: KeyProtection | null;
  /** Version */
  version: number;
}

/**
 * DifferenceItem
 * `refund_by_hand` and `payout_by_hand`: somebody wrote down that money left, and somebody
 * else has to see it in the portal. `only_ours`: we counted money that M-Pesa's list does not
 * have. `other_amount`: both
 * have it and differ. `only_theirs`: nobody knows whose it is; settle it at `received_id`.
 */
export interface DifferenceItem {
  /**
   * About Receipt
   * The payment that a reversal in the portal took back. `bill_id` is its bill.
   */
  about_receipt: string | null;
  /** Bill Id */
  bill_id: string | null;
  /** Closed At */
  closed_at: string | null;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Currency */
  currency: string;
  /**
   * Day
   * @format date
   */
  day: string;
  /**
   * Due At
   * @format date-time
   */
  due_at: string;
  finding: Finding | null;
  /** Found At */
  found_at: string | null;
  /** Found By Name */
  found_by_name: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /**
   * In Portal
   * Of money that somebody wrote down as sent: whether a file of the portal has it. False is serious. Null when no file was read for that day.
   */
  in_portal: boolean | null;
  /** Is Late */
  is_late: boolean;
  /** In the order in which a person should look. */
  kind: Difference;
  /** Ours */
  ours: string | null;
  /** Payment Id */
  payment_id: string | null;
  /** Payout Id */
  payout_id: string | null;
  portal_kind: PortalKind | null;
  /** Portal Line Id */
  portal_line_id: string | null;
  /**
   * Receipt
   * What to look for in the portal.
   */
  receipt: string | null;
  /** Received Id */
  received_id: string | null;
  /**
   * Recorded By Id
   * This person cannot look at it themselves.
   */
  recorded_by_id: string | null;
  /** Recorded By Name */
  recorded_by_name: string | null;
  /** Refund Id */
  refund_id: string | null;
  /** Seller Id */
  seller_id: string | null;
  /** Theirs */
  theirs: string | null;
}

/** DifferencePage */
export interface DifferencePage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: DifferenceItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** DifferenceSummary */
export interface DifferenceSummary {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Kinds
   * In the order in which to look.
   */
  kinds: KindOfDifference[];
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

/**
 * DueItem
 * A parcel that waits for its fee. It does not travel before.
 */
export interface DueItem {
  /** Amount */
  amount: string;
  /** The newest payment that was asked for it. */
  bill: BillItem | null;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Currency */
  currency: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Recipient Name */
  recipient_name: string;
  /** Tracking Number */
  tracking_number: string;
}

/** DuePage */
export interface DuePage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Count
   * All that wait, not only those on this page.
   */
  count: number;
  /** Items */
  items: DueItem[];
  /** Next Cursor */
  next_cursor: string | null;
  /** Total */
  total: string;
}

/** EmergencyContact */
export interface EmergencyContact {
  /**
   * Name
   * @minLength 1
   * @maxLength 120
   */
  name: string;
  /**
   * Phone
   * @minLength 1
   * @maxLength 30
   */
  phone: string;
}

/** EmergencyContactChange */
export interface EmergencyContactChange {
  /** Null takes it back. */
  contact: EmergencyContact | null;
}

/**
 * EmergencyContactView
 * What the person typed about somebody else. Nobody but them sees it here.
 */
export interface EmergencyContactView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Name */
  name: string | null;
  /** Phone */
  phone: string | null;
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

/** ExceptionItem */
export interface ExceptionItem {
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /**
   * Detail
   * The rule that refused the event.
   */
  detail: string | null;
  /** Device Id */
  device_id: string | null;
  /**
   * Due At
   * By when somebody has to decide.
   */
  due_at: string | null;
  /** First Missing */
  first_missing: number | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  kind: ExceptionKind;
  /** Last Missing */
  last_missing: number | null;
  /** Parcel Id */
  parcel_id: string | null;
  /**
   * Person Id
   * Whom it is about: hear them, fetch what they have, or find them. What they have by the record is in `GET /parcels?held_by_rider=`.
   */
  person_id: string | null;
  /** Resolution */
  resolution: string | null;
  /** Resolved At */
  resolved_at: string | null;
  /** Resolved By */
  resolved_by: string | null;
  /** Reviewer Id */
  reviewer_id: string | null;
  ruling: Ruling | null;
  status: ExceptionStatus;
  /** Version */
  version: number;
}

/** ExceptionPageView */
export interface ExceptionPageView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: ExceptionItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** ExceptionStep */
export interface ExceptionStep {
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** ExceptionView */
export interface ExceptionView {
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
   * Detail
   * The rule that refused the event.
   */
  detail: string | null;
  /** Device Id */
  device_id: string | null;
  /**
   * Due At
   * By when somebody has to decide.
   */
  due_at: string | null;
  /** Events */
  events: ReportedEventView[];
  /** First Missing */
  first_missing: number | null;
  /**
   * Holders
   * Everyone the events name as giver or taker, once each, to show by name.
   */
  holders: NamedHolderView[];
  /**
   * Id
   * @format uuid
   */
  id: string;
  kind: ExceptionKind;
  /** Last Missing */
  last_missing: number | null;
  /** Parcel Id */
  parcel_id: string | null;
  /**
   * Person Id
   * Whom it is about: hear them, fetch what they have, or find them. What they have by the record is in `GET /parcels?held_by_rider=`.
   */
  person_id: string | null;
  /** Resolution */
  resolution: string | null;
  /** Resolved At */
  resolved_at: string | null;
  /** Resolved By */
  resolved_by: string | null;
  /** Reviewer Id */
  reviewer_id: string | null;
  ruling: Ruling | null;
  status: ExceptionStatus;
  /** Version */
  version: number;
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

/** FinanceSummaryView */
export interface FinanceSummaryView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Late Cases */
  late_cases: number;
  /** Late Refunds */
  late_refunds: number;
  /**
   * List Has A Gap
   * Some of the list was never read. Compare with the statement in the portal.
   */
  list_has_a_gap: boolean;
  /**
   * List Known Until
   * How far we read M-Pesa's own list. When it stands still, money can have come that nobody knows of.
   */
  list_known_until: string | null;
  /** Nobodys Count */
  nobodys_count: number;
  /** Nobodys Total */
  nobodys_total: string;
  /** Open Cases */
  open_cases: number;
  /** Open Refunds */
  open_refunds: number;
}

/** GapClosed */
export interface GapClosed {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Device Id
   * @format uuid
   */
  device_id: string;
  /** First Missing */
  first_missing: number;
  /** Last Missing */
  last_missing: number;
}

/** GiveBack */
export interface GiveBack {
  /** Amount */
  amount: number | string;
  /**
   * Currency
   * @default "KES"
   * @pattern ^[A-Z]{3}$
   */
  currency?: string;
}

/**
 * GivenBackItem
 * Money that goes back to the number that paid.
 */
export interface GivenBackItem {
  /** Amount */
  amount: string;
  /**
   * At
   * Null as long as it is on its way.
   */
  at: string | null;
  /** Receipt */
  receipt: string | null;
}

/** GivenBeforeItem */
export interface GivenBeforeItem {
  /** Count */
  count: number;
  /** Total */
  total: string;
}

/**
 * GrantItem
 * `held_by` says who receives the code. The code itself is never shown to anyone here.
 */
export interface GrantItem {
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /**
   * Expires At
   * @format date-time
   */
  expires_at: string;
  /**
   * Generation
   * Counts the codes made for this hand-off.
   */
  generation: number;
  /**
   * The id is the seller's organisation, the parcel for its recipient, the rider or
   * technician's user, or the location.
   */
  held_by: HolderKind;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Leg Id */
  leg_id: string | null;
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
  purpose: GrantPurpose;
  status: GrantStatus;
  /** Version */
  version: number;
  /** Wrong Tries */
  wrong_tries: number;
  /** Wrong Tries Allowed */
  wrong_tries_allowed: number;
}

/** GrantPage */
export interface GrantPage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: GrantItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/**
 * HandoffView
 * `unconfirmed` means only one side has reported it so far.
 */
export interface HandoffView {
  /**
   * Correction Id
   * Set when no device reported this: two people of support wrote it down later.
   */
  correction_id: string | null;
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

/** HolderSent */
export interface HolderSent {
  /**
   * Id
   * The parcel's own id for a recipient.
   * @format uuid
   */
  id: string;
  /** Kind */
  kind: "SELLER" | "RIDER" | "LOCATION" | "RECIPIENT";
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

/** KeyModel */
export interface KeyModel {
  /** Alg */
  alg: "ed25519" | "p256";
  /**
   * Publickey
   * @pattern ^([0-9a-f]{64}|[0-9a-f]{130})$
   */
  publicKey: string;
}

/** KindOfDifference */
export interface KindOfDifference {
  /** In the order in which a person should look. */
  kind: Difference;
  /** Late */
  late: number;
  /** Open */
  open: number;
  /**
   * Wrong
   * Somebody looked, and it is not right. It stays open.
   */
  wrong: number;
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

/** Looked */
export interface Looked {
  /** `explained`: it is right, and closed. `wrong`: it is not, and stays open until somebody can say `explained`. */
  finding: Finding;
}

/**
 * MatchedDayItem
 * `lines` and `payments` can differ by those around midnight. Look at the differences.
 */
export interface MatchedDayItem {
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /**
   * Day
   * @format date
   */
  day: string;
  /** Differences */
  differences: number;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /**
   * Is Whole
   * False when some of M-Pesa's list was never read for that day. Compare it with the portal by hand.
   */
  is_whole: boolean;
  /** Lines */
  lines: number;
  /** Lines Total */
  lines_total: string;
  /** Open Differences */
  open_differences: number;
  /** Payments */
  payments: number;
  /** Payments Total */
  payments_total: string;
  /** Refunds */
  refunds: number;
  /** Refunds Total */
  refunds_total: string;
}

/** MatchedDays */
export interface MatchedDays {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: MatchedDayItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** MeantParcel */
export interface MeantParcel {
  /** Bill Id */
  bill_id: string | null;
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
  /** Tracking Number */
  tracking_number: string;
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
  /**
   * Invitation Ends At
   * Until when an invited person can accept. In the past it has ended: ask again.
   */
  invitation_ends_at: string | null;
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
  /**
   * Invitation Ends At
   * Until when an invited person can accept. In the past it has ended: ask again.
   */
  invitation_ends_at: string | null;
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

/** NamedHolderView */
export interface NamedHolderView {
  /** Area */
  area: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Kind */
  kind: string;
  /**
   * Name
   * Null for a recipient and for a rider.
   */
  name: string | null;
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

/** NewApproval */
export interface NewApproval {
  /** What two people agree to. subject_id names the one record it is about. */
  kind: ApprovalKind;
  /**
   * Reason
   * @minLength 1
   * @maxLength 1000
   */
  reason: string;
  /**
   * Subject Id
   * The code that is replaced, for `extra_code`. The parcel, for `take_custody`. The custody exception, for `accept_hand_over`. The correction, for `correct_holder`.
   * @format uuid
   */
  subject_id: string;
}

/** NewBill */
export interface NewBill {
  /**
   * Expected Total
   * The sum that the page showed. Refused with `total_changed` when it is another one by now.
   */
  expected_total: number | string;
  /**
   * Parcel Ids
   * @maxItems 50
   * @minItems 1
   */
  parcel_ids: string[];
  /**
   * Phone
   * The M-Pesa number that pays. The prompt goes there. It need not be the number of the person who asks.
   * @maxLength 30
   */
  phone: string;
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
  /**
   * Sealed Goods
   * Only for goods that nobody can use once they were opened. The recipient is told now that they cannot look inside before they pay. Everybody else can.
   */
  sealed_goods?:
    | "COSMETICS"
    | "UNDERWEAR"
    | "FOOD_SUPPLEMENTS"
    | "HYGIENE"
    | null;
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

/** NewCorrection */
export interface NewCorrection {
  /**
   * Corrects Last Handoff
   * Send true when the newest hand-off on record is itself wrong. Only then may `happened_at` be before it.
   * @default false
   */
  corrects_last_handoff?: boolean;
  /**
   * Evidence
   * What you saw or heard, and from whom. No codes.
   * @minLength 3
   * @maxLength 1000
   * @pattern \S
   */
  evidence: string;
  /**
   * Happened At
   * @format date-time
   */
  happened_at: string;
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
  /**
   * Recipient Agrees
   * Needed when the recipient has it: you asked them, and they said yes.
   * @default false
   */
  recipient_agrees?: boolean;
  /** Who really has the parcel now. */
  to_holder: HolderSent;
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
  /** @default {"checks_id":false,"has_printer":false,"inspection_allowed":true,"takes_counter_payment":false} */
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
  /**
   * Reason
   * Needed when platform staff change the people of another organisation. It is kept for good, so leave out names, numbers and other personal details.
   */
  reason?: string | null;
  /** In order of precedence: the first role a person holds is the one history records. */
  role: Role;
}

/** NewPasswordSignIn */
export interface NewPasswordSignIn {
  /**
   * Current Password
   * Not needed within 15 minutes of signing in with a code. Platform staff always need it.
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

/** NewPayoutNumber */
export interface NewPayoutNumber {
  /**
   * Phone
   * A Kenyan number that is registered for M-Pesa.
   * @maxLength 30
   */
  phone: string;
  /**
   * Registered Name
   * As M-Pesa shows it. We compare it before we send by hand.
   * @maxLength 80
   */
  registered_name: string;
  /**
   * Version
   * @min 0
   */
  version: number;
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

/**
 * NewSettingRequest
 * version is the setting's, as it was read for the same scope. The request holds only while
 * the setting stays as it is.
 */
export interface NewSettingRequest {
  /** Effective From */
  effective_from?: string | null;
  /** Location Id */
  location_id?: string | null;
  /**
   * Name
   * @maxLength 80
   * @pattern ^[a-z_]+\.[a-z_]+$
   */
  name: string;
  /** Organisation Id */
  organisation_id?: string | null;
  /**
   * Reason
   * @minLength 3
   * @maxLength 500
   */
  reason: string;
  /** Value */
  value: boolean | number | string;
  /**
   * Version
   * @min 0
   * @max 2147483646
   */
  version: number;
}

/**
 * NewStaffRequest
 * Either `full_name` and `phone`, for somebody who gets a role, or `member`, for one whose
 * role changes.
 */
export interface NewStaffRequest {
  /** Full Name */
  full_name?: string | null;
  member?: PresentMember | null;
  /**
   * Organisation Id
   * @format uuid
   */
  organisation_id: string;
  /** Phone */
  phone?: string | null;
  /**
   * Reason
   * Needed when platform staff change the people of another organisation. It is kept for good, so leave out names, numbers and other personal details.
   * @minLength 5
   * @maxLength 300
   */
  reason: string;
  /** In order of precedence: the first role a person holds is the one history records. */
  role: Role;
}

/**
 * NewTill
 * version is 0 when there is none yet.
 */
export interface NewTill {
  /**
   * Is Pochi
   * The seller says that this phone number receives payments with Pochi la Biashara. Nobody can look that up.
   * @default false
   */
  is_pochi?: boolean;
  /**
   * POCHI is Pochi la Biashara: a phone number that receives business payments, which the payer
   * chooses in a menu of its own.
   * @default "TILL"
   */
  kind?: PayeeKind;
  /**
   * Registered Name
   * The name M-Pesa shows to who pays. The buyer compares it. Needed for a Pochi number, and asked for with a till.
   */
  registered_name?: string | null;
  /**
   * Till
   * The till number, or the phone number of the Pochi la Biashara.
   * @minLength 1
   * @maxLength 20
   */
  till: string;
  /**
   * Version
   * @min 0
   * @max 2147483646
   */
  version: number;
}

/** NextTermsItem */
export interface NextTermsItem {
  agreed: AgreedTermsItem;
  /** Approved By */
  approved_by: string | null;
  /**
   * Proposed By
   * @format uuid
   */
  proposed_by: string;
}

/** NotAsked */
export interface NotAsked {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
}

/** ObjectionView */
export interface ObjectionView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Correction Id
   * @format uuid
   */
  correction_id: string;
  objection: ExceptionStatus;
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

/** OldDeviceModel */
export interface OldDeviceModel {
  /** Alg */
  alg: "ed25519" | "p256";
  /**
   * Deviceid
   * @format uuid
   */
  deviceId: string;
  /**
   * Keyid
   * @pattern ^[0-9a-f]{32}$
   */
  keyId: string;
  /**
   * Lastsequence
   * Null when the old log is gone as well.
   */
  lastSequence: number | null;
  /** Reason */
  reason: "KEY_LOST";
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

/** OrganisationBesides */
export interface OrganisationBesides {
  /**
   * Has Administrator
   * When not, staff remove its people, with a reason. Else its administrator does.
   */
  has_administrator: boolean;
  /**
   * Id
   * @format uuid
   */
  id: string;
  kind: OrganisationKind;
  /** Name */
  name: string;
  /**
   * Only Administrator
   * This person is. Somebody else needs that role before they can leave.
   */
  only_administrator: boolean;
  /** Roles */
  roles: Role[];
  status: OrganisationStatus;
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

/** Pairing */
export interface Pairing {
  /** Appversion */
  appVersion?: string | null;
  /** Where the signing key lives, in the device's own words. */
  claimedProtection: KeyProtection;
  key: KeyModel;
  /** @default "field_phone" */
  kind?: DeviceKind;
  /**
   * Locationid
   * The device speaks for this location, not for the person.
   */
  locationId?: string | null;
  /** Model */
  model?: string | null;
  replaces: OldDeviceModel | null;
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
  /** Pay On Delivery Status */
  pay_on_delivery_status:
    | "EXPECTED"
    | "CLAIMED_PAID"
    | "CONFIRMED"
    | "DISPUTED"
    | "WAIVED"
    | null;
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

/** ParcelOnBill */
export interface ParcelOnBill {
  /** Amount */
  amount: string;
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
  /** Tracking Number */
  tracking_number: string;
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
  /**
   * Pay On Delivery Available
   * Whether your organisation can book with pay on delivery now. False until its till is on file.
   */
  pay_on_delivery_available: boolean;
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
  /**
   * Deadline Paused Since
   * Set while the time to collect stands still, because the recipient says they paid and the seller has not answered.
   */
  deadline_paused_since: string | null;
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
  /** As the quote said. Null on a parcel booked before this was kept. */
  liability_cap: AppFeaturesParcelsRouterViewsLiabilityCap | null;
  /** Pay On Delivery */
  pay_on_delivery: string;
  /**
   * Pay On Delivery Available
   * Whether your organisation can book with pay on delivery now. False until its till is on file.
   */
  pay_on_delivery_available: boolean;
  /**
   * Pay On Delivery Status
   * Null when nothing is to be paid on delivery.
   */
  pay_on_delivery_status:
    | "EXPECTED"
    | "CLAIMED_PAID"
    | "CONFIRMED"
    | "DISPUTED"
    | "WAIVED"
    | null;
  /**
   * Pickup Area
   * None on a parcel booked before it was stored.
   */
  pickup_area: string | null;
  /** Pickup Deadline */
  pickup_deadline: string | null;
  price: PriceView;
  /**
   * Our own staff get neither the number nor the email here. With `contact_withheld`, a read of
   * /parcels/{parcel_id}/recipient-contact gives them, and leaves a record.
   */
  recipient: RecipientOnParcel;
  /** Refusal Reason */
  refusal_reason: "NOT_ORDERED" | "DAMAGED" | "CHANGED_MIND" | null;
  /**
   * Refused At
   * The recipient did not take it. With a reason, it goes back by itself.
   */
  refused_at: string | null;
  /** Refused Goods Version */
  refused_goods_version: number | null;
  /**
   * Return Asked By
   * Who asked for the way back. Empty when nobody did, as after a refusal.
   */
  return_asked_by: "SELLER" | "OUR_STAFF" | null;
  /**
   * Return Staff Reason
   * Why our own staff sent it back. After `SELLER_ASKED` a seller who did not ask says so with `POST /parcels/{parcel_id}/return/not-asked`.
   */
  return_staff_reason:
    | "SELLER_ASKED"
    | "SELLER_NOT_REACHED"
    | "PLACE_CLOSES"
    | "NOT_DELIVERABLE"
    | null;
  /** Returned At */
  returned_at: string | null;
  /**
   * Sealed Goods
   * Why the recipient may not look inside before they pay. Null: they may.
   */
  sealed_goods:
    | "COSMETICS"
    | "UNDERWEAR"
    | "FOOD_SUPPLEMENTS"
    | "HYGIENE"
    | null;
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
  /**
   * Uncounted Visits
   * Visits to the door that failed and were not the recipient's doing: it was not safe, or they had paid and the seller did not answer. They use up no try.
   */
  uncounted_visits: number;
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
 * PayByHand
 * For M-Pesa, Lipa na M-Pesa, Pay Bill.
 */
export interface PayByHand {
  /**
   * Account
   * What to type as the account number. Only digits.
   */
  account: string;
  /**
   * Amount
   * Exactly this. Another amount goes to a person first.
   */
  amount: string;
  /** Paybill */
  paybill: string;
}

/** PayClaim */
export interface PayClaim {
  /**
   * Part
   * `goods` goes to the seller's payout number. `price` is what the seller paid us and goes back to the number that paid.
   */
  part: "goods" | "price";
}

/** PayFrom */
export interface PayFrom {
  /**
   * Phone
   * The M-Pesa number that pays. The prompt goes there. It need not be the number of the person who asks.
   * @maxLength 30
   */
  phone: string;
}

/** PayeeInFull */
export interface PayeeInFull {
  /**
   * POCHI is Pochi la Biashara: a phone number that receives business payments, which the payer
   * chooses in a menu of its own.
   */
  kind: PayeeKind;
  /**
   * Number
   * Show it to who pays. Do not keep it on the device.
   */
  number: string;
  /**
   * Registered Name
   * Ask the buyer to compare it with the name M-Pesa shows. Nobody checked it.
   */
  registered_name: string | null;
}

/**
 * PayeeShown
 * Where recipients pay the seller. The seller typed it, and nobody has checked it.
 */
export interface PayeeShown {
  /**
   * Ends In
   * The last two digits, to tell two apart.
   */
  ends_in: string;
  /**
   * POCHI is Pochi la Biashara: a phone number that receives business payments, which the payer
   * chooses in a menu of its own.
   */
  kind: PayeeKind;
  /**
   * Public Number
   * The till. Null for a Pochi number, which is somebody's phone number.
   */
  public_number: string | null;
  /**
   * Registered Name
   * As the seller typed it. Null on a till that was set without one.
   */
  registered_name: string | null;
}

/** PayeeView */
export interface PayeeView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Payout Id
   * @format uuid
   */
  payout_id: string;
  /** Phone */
  phone: string;
  /**
   * Registered Name
   * Compare it with what M-Pesa shows before you send. Stop when it differs.
   */
  registered_name: string;
}

/** PayerView */
export interface PayerView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Phone
   * The number that paid. Null for a payment by hand: M-Pesa tells us only a part of it, so that one can only be reversed.
   */
  phone: string | null;
  /**
   * Refund Id
   * @format uuid
   */
  refund_id: string;
}

/**
 * PaymentAnswered
 * Kept whole for a repeat, so it has nothing personal in it.
 */
export interface PaymentAnswered {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Confirmed At */
  confirmed_at: string | null;
  /** Disputed At */
  disputed_at: string | null;
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
  /** Repaid At */
  repaid_at: string | null;
  /** Settled At */
  settled_at: string | null;
  settlement: Settlement | null;
  status: CodStatus;
  /** Version */
  version: number;
  waive_reason: WaiveReason | null;
  /** Waived At */
  waived_at: string | null;
}

/** PaymentHere */
export interface PaymentHere {
  /** Amount */
  amount: string;
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Currency */
  currency: string;
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
  /** Null once somebody said that it was paid, so that nobody pays twice, and on a parcel that was booked before payees were kept. */
  payee: PayeeInFull | null;
  /**
   * Sealed Goods
   * Null: let the buyer look inside before they pay. Else say why they cannot, and that they may refuse it unopened.
   */
  sealed_goods: string | null;
  status: CodStatus;
}

/**
 * PaymentItem
 * A recipient pays `payee`, which is the seller's own as it was at booking.
 */
export interface PaymentItem {
  /** Amount */
  amount: string;
  /**
   * Claim Made At
   * When the recipient said it, by the clock of the phone that wrote it down. It is earlier than `claimed_at` when that phone was offline. No time is counted from it.
   */
  claim_made_at: string | null;
  /**
   * Claimed At
   * When we heard that the recipient says they paid. It proves nothing.
   */
  claimed_at: string | null;
  /**
   * Claims
   * How often the recipient said that they paid.
   */
  claims: number;
  /** Confirmed At */
  confirmed_at: string | null;
  /** Confirmed By */
  confirmed_by: string | null;
  confirmed_by_kind: ConfirmedBy | null;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Currency */
  currency: string;
  /** Disputed At */
  disputed_at: string | null;
  /** Disputed By */
  disputed_by: string | null;
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
  /** Parcel Status */
  parcel_status: string;
  /** Null on a parcel that was booked before payees were kept. */
  payee: PayeeShown | null;
  /**
   * Payee Till
   * The older form of `payee`: null for a Pochi number too.
   */
  payee_till: string | null;
  /** Pickup Deadline */
  pickup_deadline: string | null;
  /** Recipient Name */
  recipient_name: string;
  /**
   * Recipient Told At
   * When the recipient was told to wait or leave. Their time to collect stands still from then until the answer.
   */
  recipient_told_at: string | null;
  /**
   * Repaid At
   * When the seller said that they paid it back. The recipient may not agree.
   */
  repaid_at: string | null;
  /** Repaid By */
  repaid_by: string | null;
  /**
   * Seller Ask Failed At
   * Nobody at the seller could be told so far. Null again once somebody was.
   */
  seller_ask_failed_at: string | null;
  /**
   * Seller Asked At
   * When a message about this claim was handed to a provider for somebody who can answer. Null until then: do not say that the seller was asked.
   */
  seller_asked_at: string | null;
  seller_asked_by: Channel | null;
  /**
   * Seller Id
   * @format uuid
   */
  seller_id: string;
  /** Settled At */
  settled_at: string | null;
  /** Settled By */
  settled_by: string | null;
  settlement: Settlement | null;
  /** Settlement Note */
  settlement_note: string | null;
  /** Settlement With Support Since */
  settlement_with_support_since: string | null;
  status: CodStatus;
  /**
   * To Settle Since
   * The parcel ended without a delivery, and somebody said that it was paid. It stays in the list until `settled_at`.
   */
  to_settle_since: string | null;
  /** Tracking Number */
  tracking_number: string;
  /** Version */
  version: number;
  /**
   * Wait Ended At
   * When we gave up waiting for the seller. The time to collect goes on since.
   */
  wait_ended_at: string | null;
  /** Waive Note */
  waive_note: string | null;
  waive_reason: WaiveReason | null;
  /** Waived At */
  waived_at: string | null;
  /** Waived By */
  waived_by: string | null;
  /** With Support Since */
  with_support_since: string | null;
}

/** PaymentPage */
export interface PaymentPage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: PaymentItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** PaymentView */
export interface PaymentView {
  /** Amount */
  amount: string;
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Claim Made At
   * When the recipient said it, by the clock of the phone that wrote it down. It is earlier than `claimed_at` when that phone was offline. No time is counted from it.
   */
  claim_made_at: string | null;
  /**
   * Claimed At
   * When we heard that the recipient says they paid. It proves nothing.
   */
  claimed_at: string | null;
  /**
   * Claims
   * How often the recipient said that they paid.
   */
  claims: number;
  /** Confirmed At */
  confirmed_at: string | null;
  /** Confirmed By */
  confirmed_by: string | null;
  confirmed_by_kind: ConfirmedBy | null;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Currency */
  currency: string;
  /** Disputed At */
  disputed_at: string | null;
  /** Disputed By */
  disputed_by: string | null;
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
  /** Parcel Status */
  parcel_status: string;
  /** Null on a parcel that was booked before payees were kept. */
  payee: PayeeShown | null;
  /**
   * Payee Till
   * The older form of `payee`: null for a Pochi number too.
   */
  payee_till: string | null;
  /** Pickup Deadline */
  pickup_deadline: string | null;
  /** Recipient Name */
  recipient_name: string;
  /**
   * Recipient Told At
   * When the recipient was told to wait or leave. Their time to collect stands still from then until the answer.
   */
  recipient_told_at: string | null;
  /**
   * Repaid At
   * When the seller said that they paid it back. The recipient may not agree.
   */
  repaid_at: string | null;
  /** Repaid By */
  repaid_by: string | null;
  /**
   * Seller Ask Failed At
   * Nobody at the seller could be told so far. Null again once somebody was.
   */
  seller_ask_failed_at: string | null;
  /**
   * Seller Asked At
   * When a message about this claim was handed to a provider for somebody who can answer. Null until then: do not say that the seller was asked.
   */
  seller_asked_at: string | null;
  seller_asked_by: Channel | null;
  /**
   * Seller Id
   * @format uuid
   */
  seller_id: string;
  /** Settled At */
  settled_at: string | null;
  /** Settled By */
  settled_by: string | null;
  settlement: Settlement | null;
  /** Settlement Note */
  settlement_note: string | null;
  /** Settlement With Support Since */
  settlement_with_support_since: string | null;
  status: CodStatus;
  /**
   * To Settle Since
   * The parcel ended without a delivery, and somebody said that it was paid. It stays in the list until `settled_at`.
   */
  to_settle_since: string | null;
  /** Tracking Number */
  tracking_number: string;
  /** Version */
  version: number;
  /**
   * Wait Ended At
   * When we gave up waiting for the seller. The time to collect goes on since.
   */
  wait_ended_at: string | null;
  /** Waive Note */
  waive_note: string | null;
  waive_reason: WaiveReason | null;
  /** Waived At */
  waived_at: string | null;
  /** Waived By */
  waived_by: string | null;
  /** With Support Since */
  with_support_since: string | null;
}

/**
 * PayoutItem
 * What a claim decided for the goods. `waits_for_second`: the seller's number is newer than the
 * claim. Call an administrator of theirs on a number that was known before.
 */
export interface PayoutItem {
  /** Amount */
  amount: string;
  /** Asked By Id */
  asked_by_id: string | null;
  /** Asked By Name */
  asked_by_name: string | null;
  /**
   * Claim Id
   * @format uuid
   */
  claim_id: string;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Currency */
  currency: string;
  /** Decided By Id */
  decided_by_id: string | null;
  /** Decided By Name */
  decided_by_name: string | null;
  /** Ended At */
  ended_at: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Number Is Newer Than Claim */
  number_is_newer_than_claim: boolean;
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
  /** Phone Ends In */
  phone_ends_in: string;
  /** Receipt */
  receipt: string | null;
  /**
   * Seller Id
   * @format uuid
   */
  seller_id: string;
  standing: RefundStanding;
  /** Steps */
  steps: RefundStep[];
  /** Tracking Number */
  tracking_number: string | null;
  /** `by_hand`: a person returns it in the provider's own portal and writes down the receipt. */
  way: RefundWay;
}

/** PayoutNumberItem */
export interface PayoutNumberItem {
  /** Ended At */
  ended_at: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Phone Ends In */
  phone_ends_in: string;
  /** Registered Name */
  registered_name: string;
  /**
   * Set At
   * @format date-time
   */
  set_at: string;
  /** Set By Name */
  set_by_name: string | null;
  /**
   * Usable From
   * Nothing is paid on it before.
   * @format date-time
   */
  usable_from: string;
}

/**
 * PayoutNumberView
 * The whole number is never read back.
 */
export interface PayoutNumberView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Before
   * The newest first.
   */
  before: PayoutNumberItem[];
  current: PayoutNumberItem | null;
  /**
   * Version
   * 0 while there is none.
   */
  version: number;
}

/** PayoutPage */
export interface PayoutPage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: PayoutItem[];
  /** Next Cursor */
  next_cursor: string | null;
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

/** PlatformKey */
export interface PlatformKey {
  /** Alg */
  alg: "ed25519" | "p256";
  /** Publickey */
  publicKey: string;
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
  /** What was proposed. It starts on its day once a second person approved it. */
  next: NextTermsItem | null;
  /** Version */
  version: number;
}

/** PortalFileBody */
export interface PortalFileBody {
  /**
   * Month
   * As 2026-12.
   * @pattern ^20[0-9]{2}-(0[1-9]|1[0-2])$
   */
  month: string;
  /**
   * Text
   * The CSV file as text. Names and phones in it are not kept.
   * @minLength 1
   * @maxLength 2000000
   */
  text: string;
}

/** PortalFileItem */
export interface PortalFileItem {
  /**
   * Begins At
   * @format date-time
   */
  begins_at: string;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Differences */
  differences: number;
  /**
   * Ends At
   * @format date-time
   */
  ends_at: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /**
   * Is Unbroken
   * Each balance follows from the one before. False: a row is missing or was changed, or there is no balance. Then the file closes no difference.
   */
  is_unbroken: boolean;
  /** Lines */
  lines: number;
  /**
   * Month
   * @format date
   */
  month: string;
  /** Not Completed */
  not_completed: number;
  /** Open Differences */
  open_differences: number;
  /** Read By Id */
  read_by_id: string | null;
  /** Read By Name */
  read_by_name: string | null;
  /**
   * Repeated
   * Rows that were there twice, counted once.
   */
  repeated: number;
}

/** PortalFilePage */
export interface PortalFilePage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: PortalFileItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** PortalFileView */
export interface PortalFileView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Begins At
   * @format date-time
   */
  begins_at: string;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Differences */
  differences: number;
  /**
   * Ends At
   * @format date-time
   */
  ends_at: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /**
   * Is Unbroken
   * Each balance follows from the one before. False: a row is missing or was changed, or there is no balance. Then the file closes no difference.
   */
  is_unbroken: boolean;
  /** Lines */
  lines: number;
  /**
   * Month
   * @format date
   */
  month: string;
  /** Not Completed */
  not_completed: number;
  /** Open Differences */
  open_differences: number;
  /** Read By Id */
  read_by_id: string | null;
  /** Read By Name */
  read_by_name: string | null;
  /**
   * Repeated
   * Rows that were there twice, counted once.
   */
  repeated: number;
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

/** PresentMember */
export interface PresentMember {
  /**
   * Id
   * @format uuid
   */
  id: string;
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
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

/** PutDownPage */
export interface PutDownPage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: PutDownView[];
  /** Next Cursor */
  next_cursor: string | null;
}

/**
 * PutDownView
 * `objection` is empty while nobody said that this is wrong. `resolved` means that somebody
 * who had no part in it has looked at it.
 */
export interface PutDownView {
  /**
   * Applied At
   * @format date-time
   */
  applied_at: string;
  /**
   * Happened At
   * @format date-time
   */
  happened_at: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  objection: ExceptionStatus | null;
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
  /**
   * To Id
   * @format uuid
   */
  to_id: string;
  /** To Kind */
  to_kind: string;
}

/** QuoteView */
export interface QuoteView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** The most we pay for one lost or damaged parcel. A booking made with this quote keeps it. */
  liability_cap: AppFeaturesPricingRouterLiabilityCap;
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
 * ReceiptItem
 * `where` says what `id` is: a payment, received money, a refund, a payout, or a line of a
 * portal file, which also names receipts that it is about.
 */
export interface ReceiptItem {
  /** Amount */
  amount: string;
  /**
   * At
   * @format date-time
   */
  at: string;
  /** Bill Id */
  bill_id: string | null;
  /** Currency */
  currency: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Receipt */
  receipt: string;
  /** Seller Id */
  seller_id: string | null;
  /** Status */
  status: string | null;
  where: Whereabouts;
}

/** ReceiptView */
export interface ReceiptView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Items
   * Empty when nobody here knows this receipt.
   */
  items: ReceiptItem[];
}

/** ReceivedItem */
export interface ReceivedItem {
  /** Amount */
  amount: string;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Currency */
  currency: string;
  /** Happened At */
  happened_at: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /**
   * Is Listed
   * False while only a callback says so, which anybody could have made up.
   */
  is_listed: boolean;
  /** The payer typed the number of this parcel. */
  meant: MeantParcel | null;
  /** Receipt */
  receipt: string;
  /**
   * Typed Account
   * As the payer typed it. It can be a phone or a name.
   */
  typed_account: string;
}

/** ReceivedPage */
export interface ReceivedPage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: ReceivedItem[];
  /** Next Cursor */
  next_cursor: string | null;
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

/** RecipientContact */
export interface RecipientContact {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Email */
  email: string | null;
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
  /** Phone */
  phone: string;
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

/**
 * RecipientOnParcel
 * Our own staff get neither the number nor the email here. With `contact_withheld`, a read of
 * /parcels/{parcel_id}/recipient-contact gives them, and leaves a record.
 */
export interface RecipientOnParcel {
  /** Contact Withheld */
  contact_withheld: boolean;
  /**
   * Email
   * Null when the parcel has none, or when `contact_withheld` is set.
   */
  email: string | null;
  /** Name */
  name: string;
  /**
   * Phone
   * Null only when `contact_withheld` is set.
   */
  phone: string | null;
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

/** RecordReturn */
export interface RecordReturn {
  /**
   * Receipt
   * The receipt that M-Pesa made for the return, not the one of the payment.
   * @pattern ^[A-Z0-9]{8,14}$
   */
  receipt: string;
}

/**
 * RefundAsked
 * Load the list again for how it stands.
 */
export interface RefundAsked {
  /**
   * Id
   * @format uuid
   */
  id: string;
  standing: RefundStanding;
}

/**
 * RefundItem
 * `by_hand`: a person returns it in M-Pesa's own portal, by the receipt in `paid_receipt`, and
 * then records the receipt of that. `provider`: M-Pesa was asked for it and answers by itself.
 */
export interface RefundItem {
  /** Amount */
  amount: string;
  /**
   * Asked By Id
   * Null when the system asked.
   */
  asked_by_id: string | null;
  /** Asked By Name */
  asked_by_name: string | null;
  /** Bill Id */
  bill_id: string | null;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Currency */
  currency: string;
  /** Decided By Id */
  decided_by_id: string | null;
  /** Decided By Name */
  decided_by_name: string | null;
  /**
   * Due At
   * @format date-time
   */
  due_at: string;
  /** Ended At */
  ended_at: string | null;
  /** What the one who asks gave back to this seller in the 30 days before. Show it to whoever agrees. */
  given_before: GivenBeforeItem | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Is Late */
  is_late: boolean;
  /**
   * Paid Amount
   * The whole payment, which can be more than `amount`.
   */
  paid_amount: string;
  /** Paid Receipt */
  paid_receipt: string | null;
  /** Parcel Id */
  parcel_id: string | null;
  reason: RefundReason;
  /** Receipt */
  receipt: string | null;
  /** Seller Id */
  seller_id: string | null;
  standing: RefundStanding;
  /** Steps */
  steps: RefundStep[];
  /** Tracking Number */
  tracking_number: string | null;
  /** `by_hand`: a person returns it in the provider's own portal and writes down the receipt. */
  way: RefundWay;
}

/** RefundPage */
export interface RefundPage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: RefundItem[];
  /** Next Cursor */
  next_cursor: string | null;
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

/**
 * Registration
 * Exactly what the field app expects, so nothing may be added here.
 */
export interface Registration {
  /**
   * Deviceid
   * @format uuid
   */
  deviceId: string;
  platformKey: PlatformKey;
  /** Verifierkey */
  verifierKey: string;
}

/** Removal */
export interface Removal {
  /**
   * Reason
   * Needed when platform staff change the people of another organisation. It is kept for good, so leave out names, numbers and other personal details.
   */
  reason?: string | null;
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** ReplaceRequest */
export interface ReplaceRequest {
  /**
   * Approval Id
   * An approval of kind extra_code for this code. Needed as well above the declared value in grants.second_person_above_value.
   */
  approval_id?: string | null;
  /**
   * Person Checked
   * Whoever asks confirms that they checked who the code is for. Needed once grants.max_codes codes of the hand-off had a wrong try.
   * @default false
   */
  person_checked?: boolean;
  reason: ReplaceReason;
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** ReportedEventView */
export interface ReportedEventView {
  /**
   * Device Id
   * @format uuid
   */
  device_id: string;
  /** Facts */
  facts: Record<string, any> | null;
  /** Flags */
  flags: string[];
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Kind */
  kind: string | null;
  /**
   * Occurred At
   * The device's clock, which may be wrong.
   */
  occurred_at: string | null;
  /** Reason */
  reason: string | null;
  /**
   * Received At
   * @format date-time
   */
  received_at: string;
  /** Sequence */
  sequence: number | null;
  /** State */
  state: string;
}

/** RequestVersion */
export interface RequestVersion {
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** ResendRequest */
export interface ResendRequest {
  reason: ResendReason;
}

/** Resolution */
export interface Resolution {
  /**
   * Approval Id
   * For a hand-over without a code that was checked: the approval of this exception.
   */
  approval_id?: string | null;
  /**
   * Resolution
   * @minLength 3
   * @maxLength 1000
   * @pattern \S
   */
  resolution: string;
  /** accepted applies the refused event now, rejected leaves the chain as it is. resumed lets goods that were put back be handed over again, and sent_back sends them to their seller. noted ends anything else, such as a quarantined event. settled is what the server writes when nothing is left to decide. */
  ruling: Ruling;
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
   * Staff Reason
   * Why our own staff send it back. They have to give one.
   */
  staff_reason?:
    | "SELLER_ASKED"
    | "SELLER_NOT_REACHED"
    | "PLACE_CLOSES"
    | "NOT_DELIVERABLE"
    | null;
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
  /**
   * Will Pay Back
   * The seller promises to send the recipient's money back. Needed when they have it: the platform never does, so it cannot pay it back.
   * @default false
   */
  will_pay_back?: boolean;
}

/** RevokeDevice */
export interface RevokeDevice {
  /**
   * After Sequence
   * Events after this number go to review. By default the last one held.
   */
  after_sequence?: number | null;
  /** Reason */
  reason: "REPORTED_LOST" | "RETIRED" | "COMPROMISED";
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** RiderChoice */
export interface RiderChoice {
  /**
   * Rider Id
   * The person's id. They must ride for an active carrier.
   * @format uuid
   */
  rider_id: string;
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** RoleChange */
export interface RoleChange {
  /**
   * Reason
   * Needed when platform staff change the people of another organisation. It is kept for good, so leave out names, numbers and other personal details.
   */
  reason?: string | null;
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

/** SentEventResult */
export interface SentEventResult {
  /** Outcome */
  outcome: string;
  /** Reason */
  reason: string | null;
  /** Sequence */
  sequence: number | null;
}

/** SentPassword */
export interface SentPassword {
  /**
   * Code
   * Platform staff need one. Leave it out first: when the password is right, the refusal is code_needed and a code is on its way. Send both then, under a new key.
   */
  code?: string | null;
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

/** SentToSeller */
export interface SentToSeller {
  /**
   * Expires At
   * @format date-time
   */
  expires_at: string;
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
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
  /** Approved By */
  approved_by: string | null;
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
   * Needs Two People
   * A change is asked for at `/setting-requests`, and a colleague approves it.
   */
  needs_two_people: boolean;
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
 * SettingRequestItem
 * Two people agreed once `status` is `approved`: `requested_by` and `decided_by`.
 */
export interface SettingRequestItem {
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Decided At */
  decided_at: string | null;
  /** Decided By */
  decided_by: string | null;
  /** Decided By Name */
  decided_by_name: string | null;
  /**
   * Effective From
   * Null for at once.
   */
  effective_from: string | null;
  /**
   * Expires At
   * @format date-time
   */
  expires_at: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Location Id */
  location_id: string | null;
  /** Name */
  name: string;
  /** Organisation Id */
  organisation_id: string | null;
  /** Reason */
  reason: string;
  /**
   * Requested By
   * @format uuid
   */
  requested_by: string;
  /** Requested By Name */
  requested_by_name: string | null;
  /** Setting Version */
  setting_version: number;
  status: RequestStatus;
  /** Value */
  value: boolean | number | string;
  /** Version */
  version: number;
}

/** SettingRequestPage */
export interface SettingRequestPage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: SettingRequestItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** SettingRequestView */
export interface SettingRequestView {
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
  /** Decided By Name */
  decided_by_name: string | null;
  /**
   * Effective From
   * Null for at once.
   */
  effective_from: string | null;
  /**
   * Expires At
   * @format date-time
   */
  expires_at: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Location Id */
  location_id: string | null;
  /** Name */
  name: string;
  /** Organisation Id */
  organisation_id: string | null;
  /** Reason */
  reason: string;
  /**
   * Requested By
   * @format uuid
   */
  requested_by: string;
  /** Requested By Name */
  requested_by_name: string | null;
  /** Setting Version */
  setting_version: number;
  status: RequestStatus;
  /** Value */
  value: boolean | number | string;
  /** Version */
  version: number;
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
  /**
   * Reason
   * Kept with the change for good.
   */
  reason?: string | null;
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
   * Needs Two People
   * A change is asked for at `/setting-requests`, and a colleague approves it.
   */
  needs_two_people: boolean;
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

/**
 * Settled
 * Load the list again for how things stand.
 */
export interface Settled {
  /**
   * Id
   * @format uuid
   */
  id: string;
}

/** SettlementRequest */
export interface SettlementRequest {
  /**
   * Note
   * Who told you, and when.
   * @minLength 1
   * @maxLength 500
   */
  note: string;
  /** How support found the money of a parcel that ended without a delivery. */
  settlement: Settlement;
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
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

/** StaffConflictItem */
export interface StaffConflictItem {
  /** Full Name */
  full_name: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Organisations */
  organisations: OrganisationBesides[];
  /** Staff Roles */
  staff_roles: StaffRoleItem[];
}

/** StaffConflictPageView */
export interface StaffConflictPageView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: StaffConflictItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** StaffDecisionBody */
export interface StaffDecisionBody {
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** StaffHistoryView */
export interface StaffHistoryView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: StaffStepItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** StaffNoticeItem */
export interface StaffNoticeItem {
  /**
   * Can Put Away
   * False for whoever took part in it: somebody else has to see it. Then it stays until there is a third person.
   */
  can_put_away: boolean;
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
  /** `emergency_admin`: somebody on the server made this person an administrator. `first_colleague`: this person brought in the first colleague alone. `many_parcels` and `many_parcels_in_a_day`: this person saw far more buyers in an hour, or in 24 hours, than the work needs. `new_approver`: two people gave this person the role of administrator or operations. */
  kind: StaffNoticeKind;
  /**
   * Person Id
   * @format uuid
   */
  person_id: string;
  /** Person Name */
  person_name: string;
  /**
   * Request Id
   * In `GET /staff-requests/{id}`: who, and why.
   */
  request_id: string | null;
  /** Seen At */
  seen_at: string | null;
  /** Seen By */
  seen_by: string | null;
  /** Seen By Name */
  seen_by_name: string | null;
  /** Version */
  version: number;
}

/** StaffNoticePageView */
export interface StaffNoticePageView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: StaffNoticeItem[];
  /** Next Cursor */
  next_cursor: string | null;
  /**
   * Waiting
   * How many nobody has seen yet, up to 100, for a home page.
   */
  waiting: number;
}

/** StaffNoticeView */
export interface StaffNoticeView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Can Put Away
   * False for whoever took part in it: somebody else has to see it. Then it stays until there is a third person.
   */
  can_put_away: boolean;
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
  /** `emergency_admin`: somebody on the server made this person an administrator. `first_colleague`: this person brought in the first colleague alone. `many_parcels` and `many_parcels_in_a_day`: this person saw far more buyers in an hour, or in 24 hours, than the work needs. `new_approver`: two people gave this person the role of administrator or operations. */
  kind: StaffNoticeKind;
  /**
   * Person Id
   * @format uuid
   */
  person_id: string;
  /** Person Name */
  person_name: string;
  /**
   * Request Id
   * In `GET /staff-requests/{id}`: who, and why.
   */
  request_id: string | null;
  /** Seen At */
  seen_at: string | null;
  /** Seen By */
  seen_by: string | null;
  /** Seen By Name */
  seen_by_name: string | null;
  /** Version */
  version: number;
}

/** StaffPageView */
export interface StaffPageView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: StaffPersonItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** StaffPersonItem */
export interface StaffPersonItem {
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
  /**
   * Last Sign In At
   * Null for an invited person.
   */
  last_sign_in_at: string | null;
  /** Phone */
  phone: string | null;
  /**
   * Roles
   * Those that ended too.
   */
  roles: StaffRoleItem[];
  state: StaffState;
}

/** StaffPersonView */
export interface StaffPersonView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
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
  /**
   * Last Sign In At
   * Null for an invited person.
   */
  last_sign_in_at: string | null;
  /** Phone */
  phone: string | null;
  /**
   * Roles
   * Those that ended too.
   */
  roles: StaffRoleItem[];
  state: StaffState;
}

/** StaffRequestItem */
export interface StaffRequestItem {
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Decided At */
  decided_at: string | null;
  /** Decided By */
  decided_by: string | null;
  /** Decided By Name */
  decided_by_name: string | null;
  /**
   * Expires At
   * @format date-time
   */
  expires_at: string;
  /** Full Name */
  full_name: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Member Id */
  member_id: string | null;
  /** Phone */
  phone: string | null;
  /**
   * Present Roles
   * What the person has with the platform now.
   */
  present_roles: Role[];
  /** Reason */
  reason: string;
  /** Requested By */
  requested_by: string | null;
  /** Requested By Name */
  requested_by_name: string | null;
  /** In order of precedence: the first role a person holds is the one history records. */
  role: Role;
  /** `alone` and `emergency` are records of a role that nobody else agreed to. */
  status: StaffRequestStatus;
  /** Version */
  version: number;
}

/** StaffRequestPageView */
export interface StaffRequestPageView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: StaffRequestItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** StaffRequestView */
export interface StaffRequestView {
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
  /** Decided By Name */
  decided_by_name: string | null;
  /**
   * Expires At
   * @format date-time
   */
  expires_at: string;
  /** Full Name */
  full_name: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Member Id */
  member_id: string | null;
  /** Phone */
  phone: string | null;
  /**
   * Present Roles
   * What the person has with the platform now.
   */
  present_roles: Role[];
  /** Reason */
  reason: string;
  /** Requested By */
  requested_by: string | null;
  /** Requested By Name */
  requested_by_name: string | null;
  /** In order of precedence: the first role a person holds is the one history records. */
  role: Role;
  /** `alone` and `emergency` are records of a role that nobody else agreed to. */
  status: StaffRequestStatus;
  /** Version */
  version: number;
}

/** StaffRoleItem */
export interface StaffRoleItem {
  /**
   * Invitation Ends At
   * Until when an invited person can accept. In the past it has ended: ask again.
   */
  invitation_ends_at: string | null;
  /**
   * Member Id
   * @format uuid
   */
  member_id: string;
  /** In order of precedence: the first role a person holds is the one history records. */
  role: Role;
  /**
   * Since
   * When it got this status.
   * @format date-time
   */
  since: string;
  status: MemberStatus;
  /** Version */
  version: number;
}

/** StaffStepItem */
export interface StaffStepItem {
  /** Action */
  action: string;
  /**
   * By Id
   * Null when it was done on the server itself.
   */
  by_id: string | null;
  /** By Name */
  by_name: string | null;
  by_role: Role | null;
  /**
   * Happened At
   * @format date-time
   */
  happened_at: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Reason */
  reason: string | null;
  /** In order of precedence: the first role a person holds is the one history records. */
  role: Role;
}

/** StatementItem */
export interface StatementItem {
  /** Amount */
  amount: string;
  /**
   * Created At
   * When the money came or went.
   * @format date-time
   */
  created_at: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  kind: LineKind;
  /** Parcel Id */
  parcel_id: string | null;
  /** Parts */
  parts: StatementPart[];
  /** Receipt */
  receipt: string | null;
  /** Tracking Number */
  tracking_number: string | null;
}

/** StatementLines */
export interface StatementLines {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: StatementItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** StatementPart */
export interface StatementPart {
  /** Amount */
  amount: string;
  /** Label */
  label: string;
}

/**
 * StatementView
 * This is no invoice and no receipt for tax. Say so on the page.
 */
export interface StatementView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Begins On
   * @format date
   */
  begins_on: string;
  /** Currency */
  currency: string;
  /**
   * Ends Before
   * @format date
   */
  ends_before: string;
  /** Given Back */
  given_back: string;
  /**
   * Is Closed
   * The month is over and its last day was compared with M-Pesa's list. Before that, lines can still be added.
   */
  is_closed: boolean;
  /** Month */
  month: string;
  /**
   * Not Used
   * It came and paid nothing: twice, or another amount.
   */
  not_used: string;
  /** Paid */
  paid: string;
  /**
   * Parts
   * What the paid prices are made of. It does not say whose money a part is.
   */
  parts: StatementPart[];
  /**
   * Remains
   * Paid and not used, less given back. Can be below zero.
   */
  remains: string;
  /**
   * Seller Id
   * @format uuid
   */
  seller_id: string;
}

/** SuspendDevice */
export interface SuspendDevice {
  /**
   * Note
   * What happened. The person can ask.
   * @minLength 1
   * @maxLength 500
   */
  note: string;
  /** Reason */
  reason:
    | "LOST"
    | "STOLEN"
    | "THEFT"
    | "WRONG_RECORDS"
    | "COMPLAINT"
    | "SAFETY"
    | "OTHER";
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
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

/** TermsVersion */
export interface TermsVersion {
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** TillView */
export interface TillView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Changed At */
  changed_at: string | null;
  /**
   * Pay On Delivery Available
   * Whether your organisation can book with pay on delivery now.
   */
  pay_on_delivery_available: boolean;
  payee: PayeeShown | null;
  /**
   * Till
   * As it was typed. Null for a Pochi number: `payee` says how it ends.
   */
  till: string | null;
  /**
   * Version
   * 0 while there is no till.
   */
  version: number;
}

/** WaiverRequest */
export interface WaiverRequest {
  /**
   * Note
   * Needed when the reason is `OTHER`.
   * @maxLength 500
   * @default ""
   */
  note?: string;
  reason: WaiveReason;
  /**
   * Version
   * @min 1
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

/**
 * LiabilityCap
 * The most we pay when the parcel is lost or damaged, also when a higher value was declared.
 */
export interface AppFeaturesParcelsRouterViewsLiabilityCap {
  /** Amount */
  amount: string;
  /** Currency */
  currency: string;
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

/** LiabilityCap */
export interface AppFeaturesPricingRouterLiabilityCap {
  /** Amount */
  amount: string;
  /** Currency */
  currency: string;
}

export namespace AccessGrants {
  /**
   * @description Makes a new code and sends it to the party that holds it. The old one stops working. Answers with the new grant. A device that is offline may accept the old code until it hears of this. Past the limit the answer is `too_many_codes` until the person was checked, and `second_person_needed` when two people have to agree.
   * @tags access grants
   * @name ReplaceAccessGrantsGrantIdReplacePost
   * @summary Replace
   * @request POST:/access-grants/{grant_id}/replace
   * @secure
   */
  export namespace ReplaceAccessGrantsGrantIdReplacePost {
    export type RequestParams = {
      /**
       * Grant Id
       * @format uuid
       */
      grantId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = ReplaceRequest;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = GrantItem;
  }

  /**
   * @description Sends the same code to the party that holds it.
   * @tags access grants
   * @name ResendAccessGrantsGrantIdResendPost
   * @summary Resend
   * @request POST:/access-grants/{grant_id}/resend
   * @secure
   */
  export namespace ResendAccessGrantsGrantIdResendPost {
    export type RequestParams = {
      /**
       * Grant Id
       * @format uuid
       */
      grantId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = ResendRequest;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = GrantItem;
  }
}

export namespace Account {
  /**
   * @description For a rider, or somebody who works at a shop: the parcels that our staff wrote down as theirs, newest first.
   * @tags custody
   * @name ReadWhatWasPutDownToMeAccountCorrectionsGet
   * @summary Read What Was Put Down To Me
   * @request GET:/account/corrections
   * @secure
   */
  export namespace ReadWhatWasPutDownToMeAccountCorrectionsGet {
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = PutDownPage;
  }

  /**
   * No description
   * @tags account
   * @name ReadEmergencyContactAccountEmergencyContactGet
   * @summary Read Emergency Contact
   * @request GET:/account/emergency-contact
   * @secure
   */
  export namespace ReadEmergencyContactAccountEmergencyContactGet {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = EmergencyContactView;
  }

  /**
   * @description Whom we call when you fall silent at work and do not answer. It is used for nothing else, and only shown to who looks for you then. Tell them that you named them.
   * @tags account
   * @name SetEmergencyContactAccountEmergencyContactPut
   * @summary Set Emergency Contact
   * @request PUT:/account/emergency-contact
   * @secure
   */
  export namespace SetEmergencyContactAccountEmergencyContactPut {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = EmergencyContactChange;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = EmergencyContactView;
  }

  /**
   * @description Every sign-in ends, this one included. Sign in again with the new password. The answer is the same when the email belongs to another account: a message to the person's phone tells.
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = ActivationRequestView;
  }

  /**
   * @description Refused for whoever asked (`second_person_needed`), and once that person has left (`asker_left`).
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = AddressView;
  }
}

export namespace Approvals {
  /**
   * No description
   * @tags approvals
   * @name ListApprovalsApprovalsGet
   * @summary List Approvals
   * @request GET:/approvals
   * @secure
   */
  export namespace ListApprovalsApprovalsGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /** Status */
      status?: ApprovalStatus | null;
      /** Kind */
      kind?: ApprovalKind | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = ApprovalPage;
  }

  /**
   * @description The person who asks is the first of the two. Someone else has to approve it.
   * @tags approvals
   * @name AskApprovalsPost
   * @summary Ask
   * @request POST:/approvals
   * @secure
   */
  export namespace AskApprovalsPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = NewApproval;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = ApprovalView;
  }

  /**
   * No description
   * @tags approvals
   * @name ReadApprovalApprovalsApprovalIdGet
   * @summary Read Approval
   * @request GET:/approvals/{approval_id}
   * @secure
   */
  export namespace ReadApprovalApprovalsApprovalIdGet {
    export type RequestParams = {
      /**
       * Approval Id
       * @format uuid
       */
      approvalId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = ApprovalView;
  }

  /**
   * @description Refused for the person who asked.
   * @tags approvals
   * @name ApproveApprovalsApprovalIdApprovePost
   * @summary Approve
   * @request POST:/approvals/{approval_id}/approve
   * @secure
   */
  export namespace ApproveApprovalsApprovalIdApprovePost {
    export type RequestParams = {
      /**
       * Approval Id
       * @format uuid
       */
      approvalId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = ApprovalVersion;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = ApprovalView;
  }

  /**
   * No description
   * @tags approvals
   * @name DeclineApprovalsApprovalIdDeclinePost
   * @summary Decline
   * @request POST:/approvals/{approval_id}/decline
   * @secure
   */
  export namespace DeclineApprovalsApprovalIdDeclinePost {
    export type RequestParams = {
      /**
       * Approval Id
       * @format uuid
       */
      approvalId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = ApprovalVersion;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = ApprovalView;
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = CollectionAddressView;
  }
}

export namespace CustodyCorrections {
  /**
   * @description Writes down who really has a parcel, when its record is lost or was refused for good. It changes nothing until a second person approved it (`correct_holder`, with its id) and it is applied.
   * @tags custody
   * @name WriteCorrectionCustodyCorrectionsPost
   * @summary Write Correction
   * @request POST:/custody-corrections
   * @secure
   */
  export namespace WriteCorrectionCustodyCorrectionsPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = NewCorrection;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = CorrectionView;
  }

  /**
   * @description Read it before you approve it.
   * @tags custody
   * @name ReadCorrectionCustodyCorrectionsCorrectionIdGet
   * @summary Read Correction
   * @request GET:/custody-corrections/{correction_id}
   * @secure
   */
  export namespace ReadCorrectionCustodyCorrectionsCorrectionIdGet {
    export type RequestParams = {
      /**
       * Correction Id
       * @format uuid
       */
      correctionId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = CorrectionView;
  }

  /**
   * @description Moves the parcel by a new entry in its chain. Refused with `holder_moved_on` when the parcel went elsewhere since, and with `movement_refused` when a payment is still open.
   * @tags custody
   * @name ApplyCorrectionCustodyCorrectionsCorrectionIdApplyPost
   * @summary Apply Correction
   * @request POST:/custody-corrections/{correction_id}/apply
   * @secure
   */
  export namespace ApplyCorrectionCustodyCorrectionsCorrectionIdApplyPost {
    export type RequestParams = {
      /**
       * Correction Id
       * @format uuid
       */
      correctionId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = CorrectionApplied;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = CorrectionView;
  }

  /**
   * @description For whoever is written down as having the parcel. Somebody who had no part in the correction looks at it, and until then nobody is charged for the parcel. Refused with `already_said` the second time.
   * @tags custody
   * @name SayItWasNeverWithMeCustodyCorrectionsCorrectionIdObjectionPost
   * @summary Say It Was Never With Me
   * @request POST:/custody-corrections/{correction_id}/objection
   * @secure
   */
  export namespace SayItWasNeverWithMeCustodyCorrectionsCorrectionIdObjectionPost {
    export type RequestParams = {
      /**
       * Correction Id
       * @format uuid
       */
      correctionId: string;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = ObjectionView;
  }
}

export namespace CustodyExceptions {
  /**
   * @description `sort=oldest` starts with what waits longest. A `next_cursor` belongs to the order it was given in.
   * @tags custody
   * @name ListExceptionsCustodyExceptionsGet
   * @summary List Exceptions
   * @request GET:/custody-exceptions
   * @secure
   */
  export namespace ListExceptionsCustodyExceptionsGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /** Status */
      status?: ExceptionStatus | null;
      /** Kind */
      kind?: ExceptionKind | null;
      /** Device Id */
      device_id?: string | null;
      /** Parcel Id */
      parcel_id?: string | null;
      /** @default "newest" */
      sort?: ExceptionOrder;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = ExceptionPageView;
  }

  /**
   * No description
   * @tags custody
   * @name ReadExceptionCustodyExceptionsExceptionIdGet
   * @summary Read Exception
   * @request GET:/custody-exceptions/{exception_id}
   * @secure
   */
  export namespace ReadExceptionCustodyExceptionsExceptionIdGet {
    export type RequestParams = {
      /**
       * Exception Id
       * @format uuid
       */
      exceptionId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = ExceptionView;
  }

  /**
   * @description For a rider who fell silent: whom to call, in this order, until somebody has heard of them. The person they named is for this and nothing else. Who read it is written down.
   * @tags custody
   * @name ReadWhomToCallCustodyExceptionsExceptionIdCallsGet
   * @summary Read Whom To Call
   * @request GET:/custody-exceptions/{exception_id}/calls
   * @secure
   */
  export namespace ReadWhomToCallCustodyExceptionsExceptionIdCallsGet {
    export type RequestParams = {
      /**
       * Exception Id
       * @format uuid
       */
      exceptionId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = CallsView;
  }

  /**
   * No description
   * @tags custody
   * @name EscalateExceptionCustodyExceptionsExceptionIdEscalatePost
   * @summary Escalate Exception
   * @request POST:/custody-exceptions/{exception_id}/escalate
   * @secure
   */
  export namespace EscalateExceptionCustodyExceptionsExceptionIdEscalatePost {
    export type RequestParams = {
      /**
       * Exception Id
       * @format uuid
       */
      exceptionId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = ExceptionStep;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = ExceptionView;
  }

  /**
   * @description Final. The decision is added to the parcel's chain, and no earlier entry changes. To accept a hand-over without a code that was checked, a second person approves this exception first (`accept_hand_over`), else `approval_needed`. Goods that were put back are `resumed` or `sent_back`.
   * @tags custody
   * @name ResolveExceptionCustodyExceptionsExceptionIdResolvePost
   * @summary Resolve Exception
   * @request POST:/custody-exceptions/{exception_id}/resolve
   * @secure
   */
  export namespace ResolveExceptionCustodyExceptionsExceptionIdResolvePost {
    export type RequestParams = {
      /**
       * Exception Id
       * @format uuid
       */
      exceptionId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = Resolution;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = ExceptionView;
  }

  /**
   * No description
   * @tags custody
   * @name ReviewExceptionCustodyExceptionsExceptionIdReviewPost
   * @summary Review Exception
   * @request POST:/custody-exceptions/{exception_id}/review
   * @secure
   */
  export namespace ReviewExceptionCustodyExceptionsExceptionIdReviewPost {
    export type RequestParams = {
      /**
       * Exception Id
       * @format uuid
       */
      exceptionId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = ExceptionStep;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = ExceptionView;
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = DestinationList;
  }
}

export namespace DeviceEvents {
  /**
   * @description Takes a batch from a device's log. Sending it again changes nothing. A batch without events says that the device is alive. When the service is busy it answers 503 for the whole batch, and the device sends it again.
   * @tags custody
   * @name ReceiveDeviceEventsDeviceEventsPost
   * @summary Receive Device Events
   * @request POST:/device-events
   */
  export namespace ReceiveDeviceEventsDeviceEventsPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = {
      /**
       * Batch Id
       * @minLength 1
       * @maxLength 200
       * @pattern ^[\x20-\x7e]+$
       */
      batch_id: string;
      /**
       * Device Id
       * @pattern ^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$
       */
      device_id: string;
      /**
       * Events
       * Signed device events, as packages/rules/vectors/signed_event fixes them.
       * @maxItems 100
       */
      events: any[];
      /**
       * Sent At Ms
       * @min 0
       * @max 9007199254740991
       */
      sent_at_ms: number;
    };
    export type RequestHeaders = {
      /**
       * Device-Signature
       * Over 'easylocker/device-request/v1', a new line, 'sync', a new line and the body as it is sent, with the device's key, in lower-case hexadecimal.
       */
      "device-signature"?: string | null;
    };
    export type ResponseBody = BatchAnswer;
  }
}

export namespace DeviceGrants {
  /**
   * @description What a phone or a desk needs to check codes without network: the codes of parcels on their way to it, or that its rider has or fetches next, and which ones to forget. Asking again changes nothing. A recipient's code comes only once a payment on delivery was confirmed or waived. `unknown_batch` means that the device names a message it was never sent.
   * @tags access grants
   * @name SendCodesToDeviceDeviceGrantsPost
   * @summary Send Codes To Device
   * @request POST:/device-grants
   */
  export namespace SendCodesToDeviceDeviceGrantsPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = {
      /**
       * Device Id
       * @format uuid
       */
      device_id: string;
      /**
       * Held Through
       * @min 0
       * @max 9007199254740991
       */
      held_through: number;
    };
    export type RequestHeaders = {
      /**
       * Device-Signature
       * Over 'easylocker/device-request/v1', a new line, 'grants', a new line and the body as it is sent, with the device's key, in lower-case hexadecimal.
       */
      "device-signature"?: string | null;
    };
    export type ResponseBody = CodesForDevice;
  }
}

export namespace DeviceHandOns {
  /**
   * @description A rider gives parcels to a colleague of the same organisation. The colleague is sent one code, and how many parcels it is for. They count them and say the code. The giver's phone gets what it checks the code with from `/device-grants`, and records a hand-off for each parcel. Asking again ends the code from before. `not_a_colleague` for every other number.
   * @tags access grants
   * @name AskColleagueDeviceHandOnsPost
   * @summary Ask Colleague
   * @request POST:/device-hand-ons
   */
  export namespace AskColleagueDeviceHandOnsPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = {
      /**
       * Colleague Phone
       * @minLength 1
       * @maxLength 30
       */
      colleague_phone: string;
      /**
       * Device Id
       * @format uuid
       */
      device_id: string;
      /**
       * Parcel Ids
       * @maxItems 50
       * @minItems 1
       */
      parcel_ids: string[];
    };
    export type RequestHeaders = {
      /**
       * Device-Signature
       * Over 'easylocker/device-request/v1', a new line, 'hand-on', a new line and the body as it is sent, with the device's key, in lower-case hexadecimal.
       */
      "device-signature"?: string | null;
    };
    export type ResponseBody = ColleagueAsked;
  }
}

export namespace Devices {
  /**
   * No description
   * @tags devices
   * @name ListDevicesDevicesGet
   * @summary List Devices
   * @request GET:/devices
   * @secure
   */
  export namespace ListDevicesDevicesGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /** Kind */
      kind?: DeviceKind | null;
      /** Status */
      status?: DeviceStatus | null;
      /**
       * Flagged
       * @default false
       */
      flagged?: boolean;
      /**
       * Silent Hours
       * Active, but not heard from for so long.
       */
      silent_hours?: number | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = DevicePageView;
  }

  /**
   * @description Registers a device key. The request is signed with that key, and the same key sent again by the same person returns the same device. The first device of a person or location works at once. Any other one, and every replacement, waits until someone else approves it.
   * @tags devices
   * @name PairDeviceDevicesPost
   * @summary Pair Device
   * @request POST:/devices
   * @secure
   */
  export namespace PairDeviceDevicesPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = Pairing;
    export type RequestHeaders = {
      /**
       * Device-Signature
       * @pattern ^[0-9a-f]{128}$
       */
      "device-signature": string;
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = Registration;
  }

  /**
   * No description
   * @tags devices
   * @name ReadDeviceDevicesDeviceIdGet
   * @summary Read Device
   * @request GET:/devices/{device_id}
   * @secure
   */
  export namespace ReadDeviceDevicesDeviceIdGet {
    export type RequestParams = {
      /**
       * Device Id
       * @format uuid
       */
      deviceId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = DeviceView;
  }

  /**
   * @description Never by the person who paired it or uses it. A replacement retires the old record in the same step, and what the old phone still held is refused from then on.
   * @tags devices
   * @name ApproveDeviceDevicesDeviceIdApprovePost
   * @summary Approve Device
   * @request POST:/devices/{device_id}/approve
   * @secure
   */
  export namespace ApproveDeviceDevicesDeviceIdApprovePost {
    export type RequestParams = {
      /**
       * Device Id
       * @format uuid
       */
      deviceId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = DeviceStep;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = DeviceView;
  }

  /**
   * @description Gives up on numbers that will never come, so the events behind them are judged. It cannot be undone: a missing event that arrives later is only kept for review.
   * @tags custody
   * @name CloseGapDevicesDeviceIdCloseGapPost
   * @summary Close Gap
   * @request POST:/devices/{device_id}/close-gap
   * @secure
   */
  export namespace CloseGapDevicesDeviceIdCloseGapPost {
    export type RequestParams = {
      /**
       * Device Id
       * @format uuid
       */
      deviceId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = CloseGapRequest;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = GapClosed;
  }

  /**
   * @description By one person, who is recorded, and never by whoever uses the phone. After `STOLEN` and `THEFT` it takes somebody else than who put it on hold (`second_person_needed`). Refused with `work_ended` when the person has no role there any more.
   * @tags devices
   * @name ReactivateDeviceDevicesDeviceIdReactivatePost
   * @summary Reactivate Device
   * @request POST:/devices/{device_id}/reactivate
   * @secure
   */
  export namespace ReactivateDeviceDevicesDeviceIdReactivatePost {
    export type RequestParams = {
      /**
       * Device Id
       * @format uuid
       */
      deviceId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = DeviceStep;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = DeviceView;
  }

  /**
   * @description Final. Events the device numbered after the revocation point go to review and move nothing.
   * @tags devices
   * @name RevokeDeviceDevicesDeviceIdRevokePost
   * @summary Revoke Device
   * @request POST:/devices/{device_id}/revoke
   * @secure
   */
  export namespace RevokeDeviceDevicesDeviceIdRevokePost {
    export type RequestParams = {
      /**
       * Device Id
       * @format uuid
       */
      deviceId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = RevokeDevice;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = DeviceView;
  }

  /**
   * @description One person can do it. The person who uses it is told, and has to be heard within a day. A phone in the wrong hands also loses its codes. What it recorded and sends later is kept for support to look at.
   * @tags devices
   * @name SuspendDeviceDevicesDeviceIdSuspendPost
   * @summary Suspend Device
   * @request POST:/devices/{device_id}/suspend
   * @secure
   */
  export namespace SuspendDeviceDevicesDeviceIdSuspendPost {
    export type RequestParams = {
      /**
       * Device Id
       * @format uuid
       */
      deviceId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = SuspendDevice;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = DeviceView;
  }
}

export namespace FeeBills {
  /**
   * @description The newest first.
   * @tags fees
   * @name ListBillsFeeBillsGet
   * @summary List Bills
   * @request GET:/fee-bills
   * @secure
   */
  export namespace ListBillsFeeBillsGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /**
       * Seller Id
       * For our staff, who say whose. A seller always gets their own.
       */
      seller_id?: string | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = BillPage;
  }

  /**
   * @description Asks for the fee of one parcel or of up to 50 together, with a prompt on a phone. `payment_underway` names the bill in `details.bill_id` that already holds one of the parcels: show that one. `nothing_due` names the parcels that need no payment now.
   * @tags fees
   * @name AskForFeesFeeBillsPost
   * @summary Ask For Fees
   * @request POST:/fee-bills
   * @secure
   */
  export namespace AskForFeesFeeBillsPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = NewBill;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = BillView;
  }

  /**
   * @description Ask every few seconds while somebody waits for the prompt.
   * @tags fees
   * @name ShowBillFeeBillsBillIdGet
   * @summary Show Bill
   * @request GET:/fee-bills/{bill_id}
   * @secure
   */
  export namespace ShowBillFeeBillsBillIdGet {
    export type RequestParams = {
      /**
       * Bill Id
       * @format uuid
       */
      billId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = BillView;
  }

  /**
   * @description Another prompt for a bill that was `not_paid`, to the same phone or to another.
   * @tags fees
   * @name AskAgainFeeBillsBillIdPromptsPost
   * @summary Ask Again
   * @request POST:/fee-bills/{bill_id}/prompts
   * @secure
   */
  export namespace AskAgainFeeBillsBillIdPromptsPost {
    export type RequestParams = {
      /**
       * Bill Id
       * @format uuid
       */
      billId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = PayFrom;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = BillView;
  }
}

export namespace FeeStatements {
  /**
   * @description What a seller paid us in a month and what went back, by the days of Nairobi.
   * @tags fees
   * @name ShowStatementFeeStatementsMonthGet
   * @summary Show Statement
   * @request GET:/fee-statements/{month}
   * @secure
   */
  export namespace ShowStatementFeeStatementsMonthGet {
    export type RequestParams = {
      /**
       * Month
       * As 2026-12.
       * @pattern ^20[0-9]{2}-(0[1-9]|1[0-2])$
       */
      month: string;
    };
    export type RequestQuery = {
      /**
       * Seller Id
       * For our staff, who say whose. A seller always gets their own.
       */
      seller_id?: string | null;
    };
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = StatementView;
  }

  /**
   * @description The oldest first.
   * @tags fees
   * @name ListStatementLinesFeeStatementsMonthLinesGet
   * @summary List Statement Lines
   * @request GET:/fee-statements/{month}/lines
   * @secure
   */
  export namespace ListStatementLinesFeeStatementsMonthLinesGet {
    export type RequestParams = {
      /**
       * Month
       * As 2026-12.
       * @pattern ^20[0-9]{2}-(0[1-9]|1[0-2])$
       */
      month: string;
    };
    export type RequestQuery = {
      /**
       * Seller Id
       * For our staff, who say whose. A seller always gets their own.
       */
      seller_id?: string | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = StatementLines;
  }
}

export namespace Fees {
  /**
   * @description The seller's parcels that wait for our fee, the oldest first.
   * @tags fees
   * @name ListDueFeesDueGet
   * @summary List Due
   * @request GET:/fees/due
   * @secure
   */
  export namespace ListDueFeesDueGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /**
       * Seller Id
       * For our staff, who say whose. A seller always gets their own.
       */
      seller_id?: string | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = DuePage;
  }
}

export namespace Finance {
  /**
   * @description Payments that a person has to settle, the oldest first.
   * @tags finance
   * @name ListCasesFinanceCasesGet
   * @summary List Cases
   * @request GET:/finance/cases
   * @secure
   */
  export namespace ListCasesFinanceCasesGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /**
       * Is Open
       * @default true
       */
      is_open?: boolean;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = CasePage;
  }

  /**
   * @description Money that came after we had given up pays the bill, when it is exactly right.
   * @tags finance
   * @name AcceptLateMoneyFinanceCasesCaseIdAcceptPost
   * @summary Accept Late Money
   * @request POST:/finance/cases/{case_id}/accept
   * @secure
   */
  export namespace AcceptLateMoneyFinanceCasesCaseIdAcceptPost {
    export type RequestParams = {
      /**
       * Case Id
       * @format uuid
       */
      caseId: string;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = Settled;
  }

  /**
   * @description Another round of questions to M-Pesa about a payment that stayed unknown.
   * @tags finance
   * @name AskProviderAgainFinanceCasesCaseIdAskAgainPost
   * @summary Ask Provider Again
   * @request POST:/finance/cases/{case_id}/ask-again
   * @secure
   */
  export namespace AskProviderAgainFinanceCasesCaseIdAskAgainPost {
    export type RequestParams = {
      /**
       * Case Id
       * @format uuid
       */
      caseId: string;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = Settled;
  }

  /**
   * @description All of a payment that is of no use: it came twice, too late, or as another amount.
   * @tags finance
   * @name GiveBackForCaseFinanceCasesCaseIdGiveBackPost
   * @summary Give Back For Case
   * @request POST:/finance/cases/{case_id}/give-back
   * @secure
   */
  export namespace GiveBackForCaseFinanceCasesCaseIdGiveBackPost {
    export type RequestParams = {
      /**
       * Case Id
       * @format uuid
       */
      caseId: string;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = RefundAsked;
  }

  /**
   * @description Pays one part of a decided claim. Not by anybody who prepared or decided it, and only right after signing in. A `price` is then in the list of refunds.
   * @tags finance
   * @name PayClaimFinanceClaimsClaimIdPayoutsPost
   * @summary Pay Claim
   * @request POST:/finance/claims/{claim_id}/payouts
   * @secure
   */
  export namespace PayClaimFinanceClaimsClaimIdPayoutsPost {
    export type RequestParams = {
      /**
       * Claim Id
       * @format uuid
       */
      claimId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = PayClaim;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = RefundAsked;
  }

  /**
   * @description The oldest first. Load `refund_by_hand` before the others.
   * @tags finance
   * @name ListDifferencesFinanceDifferencesGet
   * @summary List Differences
   * @request GET:/finance/differences
   * @secure
   */
  export namespace ListDifferencesFinanceDifferencesGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /** Kind */
      kind?: Difference | null;
      /**
       * Is Open
       * @default true
       */
      is_open?: boolean;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = DifferencePage;
  }

  /**
   * No description
   * @tags finance
   * @name CountDifferencesFinanceDifferencesSummaryGet
   * @summary Count Differences
   * @request GET:/finance/differences/summary
   * @secure
   */
  export namespace CountDifferencesFinanceDifferencesSummaryGet {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = DifferenceSummary;
  }

  /**
   * @description Somebody looked in M-Pesa's portal.
   * @tags finance
   * @name RecordFindingFinanceDifferencesDifferenceIdFindingPost
   * @summary Record Finding
   * @request POST:/finance/differences/{difference_id}/finding
   * @secure
   */
  export namespace RecordFindingFinanceDifferencesDifferenceIdFindingPost {
    export type RequestParams = {
      /**
       * Difference Id
       * @format uuid
       */
      differenceId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = Looked;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = Settled;
  }

  /**
   * @description Every movement of a month for the accountant, without phone numbers. It leaves a record. It is no invoice and does not say whose money a part is.
   * @tags finance
   * @name TakeLedgerFinanceLedgerMonthGet
   * @summary Take Ledger
   * @request GET:/finance/ledger/{month}
   * @secure
   */
  export namespace TakeLedgerFinanceLedgerMonthGet {
    export type RequestParams = {
      /**
       * Month
       * As 2026-12.
       * @pattern ^20[0-9]{2}-(0[1-9]|1[0-2])$
       */
      month: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = void;
  }

  /**
   * @description Each day of M-Pesa's list against our records, the newest first.
   * @tags finance
   * @name ListMatchedDaysFinanceMatchesGet
   * @summary List Matched Days
   * @request GET:/finance/matches
   * @secure
   */
  export namespace ListMatchedDaysFinanceMatchesGet {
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = MatchedDays;
  }

  /**
   * @description Our service failed after the parcel had left. All or a part of what was paid for it. `cancel_it_first`: it has not left, and cancelling returns the money by itself.
   * @tags finance
   * @name GiveBackForParcelFinanceParcelsParcelIdGiveBackPost
   * @summary Give Back For Parcel
   * @request POST:/finance/parcels/{parcel_id}/give-back
   * @secure
   */
  export namespace GiveBackForParcelFinanceParcelsParcelIdGiveBackPost {
    export type RequestParams = {
      /**
       * Parcel Id
       * @format uuid
       */
      parcelId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = GiveBack;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = RefundAsked;
  }

  /**
   * No description
   * @tags finance
   * @name ListPayoutsFinancePayoutsGet
   * @summary List Payouts
   * @request GET:/finance/payouts
   * @secure
   */
  export namespace ListPayoutsFinancePayoutsGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /**
       * Is Open
       * @default true
       */
      is_open?: boolean;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = PayoutPage;
  }

  /**
   * @description You called the seller on a number that was known before, and the new one is theirs.
   * @tags finance
   * @name ApprovePayoutFinancePayoutsPayoutIdApprovePost
   * @summary Approve Payout
   * @request POST:/finance/payouts/{payout_id}/approve
   * @secure
   */
  export namespace ApprovePayoutFinancePayoutsPayoutIdApprovePost {
    export type RequestParams = {
      /**
       * Payout Id
       * @format uuid
       */
      payoutId: string;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = Settled;
  }

  /**
   * @description The claim can then be paid anew.
   * @tags finance
   * @name DeclinePayoutFinancePayoutsPayoutIdDeclinePost
   * @summary Decline Payout
   * @request POST:/finance/payouts/{payout_id}/decline
   * @secure
   */
  export namespace DeclinePayoutFinancePayoutsPayoutIdDeclinePost {
    export type RequestParams = {
      /**
       * Payout Id
       * @format uuid
       */
      payoutId: string;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = Settled;
  }

  /**
   * @description The seller's whole number, to send it by hand. Reading it leaves a record.
   * @tags finance
   * @name ShowThePayeeFinancePayoutsPayoutIdPayeeGet
   * @summary Show The Payee
   * @request GET:/finance/payouts/{payout_id}/payee
   * @secure
   */
  export namespace ShowThePayeeFinancePayoutsPayoutIdPayeeGet {
    export type RequestParams = {
      /**
       * Payout Id
       * @format uuid
       */
      payoutId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = PayeeView;
  }

  /**
   * @description Somebody sent it in M-Pesa's portal.
   * @tags finance
   * @name RecordPayoutFinancePayoutsPayoutIdSentPost
   * @summary Record Payout
   * @request POST:/finance/payouts/{payout_id}/sent
   * @secure
   */
  export namespace RecordPayoutFinancePayoutsPayoutIdSentPost {
    export type RequestParams = {
      /**
       * Payout Id
       * @format uuid
       */
      payoutId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = RecordReturn;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = Settled;
  }

  /**
   * No description
   * @tags finance
   * @name ListPortalFilesFinancePortalStatementsGet
   * @summary List Portal Files
   * @request GET:/finance/portal-statements
   * @secure
   */
  export namespace ListPortalFilesFinancePortalStatementsGet {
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = PortalFilePage;
  }

  /**
   * @description The statement that you exported from M-Pesa's portal, for one month. All of it is taken or nothing: `portal_wrong_month`, `portal_unreadable_rows` and others name rows in `details.rows`. The same file again changes nothing. It never makes, places or returns money; it shows where to look.
   * @tags finance
   * @name ReadPortalFileFinancePortalStatementsPost
   * @summary Read Portal File
   * @request POST:/finance/portal-statements
   * @secure
   */
  export namespace ReadPortalFileFinancePortalStatementsPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = PortalFileBody;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = PortalFileView;
  }

  /**
   * @description Everything that is known here under one M-Pesa receipt.
   * @tags finance
   * @name FindReceiptFinanceReceiptsGet
   * @summary Find Receipt
   * @request GET:/finance/receipts
   * @secure
   */
  export namespace FindReceiptFinanceReceiptsGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /**
       * Receipt
       * All of it. Small letters are fine.
       * @pattern ^[A-Za-z0-9]{8,14}$
       */
      receipt: string;
    };
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = ReceiptView;
  }

  /**
   * @description Money that came in and names no bill. Reading it leaves a record.
   * @tags finance
   * @name ListNobodysMoneyFinanceReceivedGet
   * @summary List Nobodys Money
   * @request GET:/finance/received
   * @secure
   */
  export namespace ListNobodysMoneyFinanceReceivedGet {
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = ReceivedPage;
  }

  /**
   * @description The payer meant that bill and typed something else. Only money that M-Pesa's own list has, and only exactly what the bill comes to.
   * @tags finance
   * @name AssignMoneyFinanceReceivedReceivedIdAssignPost
   * @summary Assign Money
   * @request POST:/finance/received/{received_id}/assign
   * @secure
   */
  export namespace AssignMoneyFinanceReceivedReceivedIdAssignPost {
    export type RequestParams = {
      /**
       * Received Id
       * @format uuid
       */
      receivedId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = AssignMoney;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = Settled;
  }

  /**
   * @description Money that fits no bill. Only once M-Pesa's own list has it.
   * @tags finance
   * @name GiveBackReceivedFinanceReceivedReceivedIdGiveBackPost
   * @summary Give Back Received
   * @request POST:/finance/received/{received_id}/give-back
   * @secure
   */
  export namespace GiveBackReceivedFinanceReceivedReceivedIdGiveBackPost {
    export type RequestParams = {
      /**
       * Received Id
       * @format uuid
       */
      receivedId: string;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = RefundAsked;
  }

  /**
   * @description Money that goes back, the oldest first. Closed ones have the newest first.
   * @tags finance
   * @name ListRefundsFinanceRefundsGet
   * @summary List Refunds
   * @request GET:/finance/refunds
   * @secure
   */
  export namespace ListRefundsFinanceRefundsGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /**
       * Is Open
       * @default true
       */
      is_open?: boolean;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = RefundPage;
  }

  /**
   * @description By somebody else than the one who asked.
   * @tags finance
   * @name ApproveRefundFinanceRefundsRefundIdApprovePost
   * @summary Approve Refund
   * @request POST:/finance/refunds/{refund_id}/approve
   * @secure
   */
  export namespace ApproveRefundFinanceRefundsRefundIdApprovePost {
    export type RequestParams = {
      /**
       * Refund Id
       * @format uuid
       */
      refundId: string;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = Settled;
  }

  /**
   * No description
   * @tags finance
   * @name DeclineRefundFinanceRefundsRefundIdDeclinePost
   * @summary Decline Refund
   * @request POST:/finance/refunds/{refund_id}/decline
   * @secure
   */
  export namespace DeclineRefundFinanceRefundsRefundIdDeclinePost {
    export type RequestParams = {
      /**
       * Refund Id
       * @format uuid
       */
      refundId: string;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = Settled;
  }

  /**
   * @description For a refund that cannot be a reversal. It goes to this number and to no other. Reading it leaves a record.
   * @tags finance
   * @name ShowThePayerFinanceRefundsRefundIdPayerGet
   * @summary Show The Payer
   * @request GET:/finance/refunds/{refund_id}/payer
   * @secure
   */
  export namespace ShowThePayerFinanceRefundsRefundIdPayerGet {
    export type RequestParams = {
      /**
       * Refund Id
       * @format uuid
       */
      refundId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = PayerView;
  }

  /**
   * @description Somebody returned it in M-Pesa's portal.
   * @tags finance
   * @name RecordReturnFinanceRefundsRefundIdReturnedPost
   * @summary Record Return
   * @request POST:/finance/refunds/{refund_id}/returned
   * @secure
   */
  export namespace RecordReturnFinanceRefundsRefundIdReturnedPost {
    export type RequestParams = {
      /**
       * Refund Id
       * @format uuid
       */
      refundId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = RecordReturn;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = Settled;
  }

  /**
   * No description
   * @tags finance
   * @name ShowSummaryFinanceSummaryGet
   * @summary Show Summary
   * @request GET:/finance/summary
   * @secure
   */
  export namespace ShowSummaryFinanceSummaryGet {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = FinanceSummaryView;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = PointTermsView;
  }

  /**
   * @description Before a location opens, these are its terms at once. Later they are only proposed, as `next`, until somebody else approves them. Terms that are worse for the shop start `points.terms_notice_days` after that at the earliest, else `terms_notice_too_short`. A new proposal takes the place of the one before.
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = PointTermsView;
  }

  /**
   * @description Never by whoever proposed them (`second_person_needed`), and not once that person has left (`asker_left`). The people of the shop are told.
   * @tags locations
   * @name ApproveTermsLocationsLocationIdTermsApprovePost
   * @summary Approve Terms
   * @request POST:/locations/{location_id}/terms/approve
   * @secure
   */
  export namespace ApproveTermsLocationsLocationIdTermsApprovePost {
    export type RequestParams = {
      /**
       * Location Id
       * @format uuid
       */
      locationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = TermsVersion;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = PointTermsView;
  }

  /**
   * @description The terms in force stay as they are.
   * @tags locations
   * @name WithdrawTermsLocationsLocationIdTermsWithdrawPost
   * @summary Withdraw Terms
   * @request POST:/locations/{location_id}/terms/withdraw
   * @secure
   */
  export namespace WithdrawTermsLocationsLocationIdTermsWithdrawPost {
    export type RequestParams = {
      /**
       * Location Id
       * @format uuid
       */
      locationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = TermsVersion;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = MemberView;
  }
}

export namespace Parcels {
  /**
   * @description Newest first. `search` takes a tracking number, a phone number, its last four digits, or words of the recipient's name. Our own staff get at most 25 to a page, and each name counts: `too_many_parcels` says when they may go on.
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
      /**
       * Held By Rider
       * What this rider has now, by the record.
       */
      held_by_rider?: string | null;
    };
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = ParcelPage;
  }

  /**
   * @description Refused with `price_changed` when the price moved: `details` then holds the new quote_id and option_id, and the amounts before and after. Refused with `recipient_must_prepay` when the recipient may not pay on delivery, and with `pay_on_delivery_paused` once a seller was told that too often. Refused with `till_needed` when the seller has no till or Pochi number on file yet. A new seller also hears `daily_parcel_limit`, `declared_value_too_high` and `staffed_point_needed`. `details` then holds the limit. `contents_refused` names the categories, and `pickup_area_mismatch` the two areas.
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = ParcelView;
  }

  /**
   * @description Newest first.
   * @tags access grants
   * @name ListGrantsParcelsParcelIdAccessGrantsGet
   * @summary List Grants
   * @request GET:/parcels/{parcel_id}/access-grants
   * @secure
   */
  export namespace ListGrantsParcelsParcelIdAccessGrantsGet {
    export type RequestParams = {
      /**
       * Parcel Id
       * @format uuid
       */
      parcelId: string;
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = GrantPage;
  }

  /**
   * @description Only before collection. Refused with `pay_back_first` when the recipient has paid already and `will_pay_back` is not set. `details.owed` then holds the amount.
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = ParcelStanding;
  }

  /**
   * @description Sends the seller their own code for the rider who collects. No other code can be asked for here: the recipient's goes to the recipient.
   * @tags access grants
   * @name ResendCollectCodeParcelsParcelIdCollectCodeResendPost
   * @summary Resend Collect Code
   * @request POST:/parcels/{parcel_id}/collect-code/resend
   * @secure
   */
  export namespace ResendCollectCodeParcelsParcelIdCollectCodeResendPost {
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = SentToSeller;
  }

  /**
   * @description For support. The parcel is at a shop that is not its destination, for example because nobody was at the door. The recipient agreed to collect it there, and gets a new code. Refused with `not_at_a_point` when nobody can collect where it is.
   * @tags parcels
   * @name LetRecipientCollectHereParcelsParcelIdCollectHerePost
   * @summary Let Recipient Collect Here
   * @request POST:/parcels/{parcel_id}/collect-here
   * @secure
   */
  export namespace LetRecipientCollectHereParcelsParcelIdCollectHerePost {
    export type RequestParams = {
      /**
       * Parcel Id
       * @format uuid
       */
      parcelId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = CollectionHere;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = PlaceView;
  }

  /**
   * @description Ask for it only when somebody wants to call or write. For our own staff each one is written down with who saw it and when, and counts: `too_many_parcels` says when they may go on.
   * @tags parcels
   * @name ReadRecipientContactParcelsParcelIdRecipientContactGet
   * @summary Read Recipient Contact
   * @request GET:/parcels/{parcel_id}/recipient-contact
   * @secure
   */
  export namespace ReadRecipientContactParcelsParcelIdRecipientContactGet {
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
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = RecipientContact;
  }

  /**
   * @description The server decides from its own facts whether a return is possible, and why. A seller hears `answer_payment_first` while the recipient says that they paid and nobody answered, and `pay_back_first` when the money came and `will_pay_back` is not set. Our own staff give `staff_reason`, and hear `answer_awaited` while the seller is still being asked.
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = ParcelStanding;
  }

  /**
   * @description For the seller of a parcel that our staff sent back with `SELLER_ASKED`. Somebody else of support looks at it. Refused with `nobody_said_so` when that is not what was written, and with `already_said` the second time.
   * @tags parcels
   * @name SayThatNobodyAskedParcelsParcelIdReturnNotAskedPost
   * @summary Say That Nobody Asked
   * @request POST:/parcels/{parcel_id}/return/not-asked
   * @secure
   */
  export namespace SayThatNobodyAskedParcelsParcelIdReturnNotAskedPost {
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = NotAsked;
  }

  /**
   * @description Says who fetches or carries the parcel on the next part of its way. Their phone then gets the code they have to check there. Refused with `no_leg_to_give` when a rider is already on the last part, or none is left.
   * @tags parcels
   * @name GiveToRiderParcelsParcelIdRiderPost
   * @summary Give To Rider
   * @request POST:/parcels/{parcel_id}/rider
   * @secure
   */
  export namespace GiveToRiderParcelsParcelIdRiderPost {
    export type RequestParams = {
      /**
       * Parcel Id
       * @format uuid
       */
      parcelId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = RiderChoice;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = ParcelStanding;
  }
}

export namespace PayOnDelivery {
  /**
   * @description Payments that are not settled, oldest booking first. `status=CLAIMED_PAID` are the ones a recipient waits for. `with_support` leaves those that support has taken over.
   * @tags pay on delivery
   * @name ListPaymentsPayOnDeliveryGet
   * @summary List Payments
   * @request GET:/pay-on-delivery
   * @secure
   */
  export namespace ListPaymentsPayOnDeliveryGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /**
       * Status
       * @maxItems 5
       * @default []
       */
      status?: CodStatus[];
      /**
       * With Support
       * @default false
       */
      with_support?: boolean;
      /**
       * To Settle
       * True leaves only parcels that ended without a delivery whose payment is still open. False leaves only parcels on their way.
       */
      to_settle?: boolean | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = PaymentPage;
  }

  /**
   * @description What a phone at a counter or a door shows a buyer who has to pay: how much, to whom, and under which name. Only for the parcel's holder, while it waits for its recipient. It changes nothing and needs the network, as the seller's answer does.
   * @tags pay on delivery
   * @name ShowWhereToPayPayOnDeliveryPayToPost
   * @summary Show Where To Pay
   * @request POST:/pay-on-delivery/pay-to
   */
  export namespace ShowWhereToPayPayOnDeliveryPayToPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = {
      /**
       * Device Id
       * @format uuid
       */
      device_id: string;
      /**
       * Parcel Id
       * @format uuid
       */
      parcel_id: string;
    };
    export type RequestHeaders = {
      /**
       * Device-Signature
       * Over 'easylocker/device-request/v1', a new line, 'pay-to', a new line and the body as it is sent, with the device's key, in lower-case hexadecimal.
       */
      "device-signature"?: string | null;
    };
    export type ResponseBody = PaymentHere;
  }

  /**
   * @description Ask this before you offer pay on delivery.
   * @tags pay on delivery
   * @name ReadTillPayOnDeliveryTillGet
   * @summary Read Till
   * @request GET:/pay-on-delivery/till
   * @secure
   */
  export namespace ReadTillPayOnDeliveryTillGet {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = TillView;
  }

  /**
   * @description Where buyers pay for later bookings. Booked parcels keep the payee they were booked with. Refused with `proof_needed` unless you signed in within the last 15 minutes, and with `invalid_till`, `invalid_pochi` or `invalid_payee_name` when it does not look like one. A phone number is accepted only as a Pochi la Biashara, and only when `is_pochi` says so, else `pochi_not_declared`. Every administrator is told.
   * @tags pay on delivery
   * @name SetTillPayOnDeliveryTillPut
   * @summary Set Till
   * @request PUT:/pay-on-delivery/till
   * @secure
   */
  export namespace SetTillPayOnDeliveryTillPut {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = NewTill;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = TillView;
  }

  /**
   * No description
   * @tags pay on delivery
   * @name ReadPaymentPayOnDeliveryParcelIdGet
   * @summary Read Payment
   * @request GET:/pay-on-delivery/{parcel_id}
   * @secure
   */
  export namespace ReadPaymentPayOnDeliveryParcelIdGet {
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
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = PaymentView;
  }

  /**
   * @description You see the money in your till. The parcel can then be handed over, and this cannot be taken back.
   * @tags pay on delivery
   * @name ConfirmPayOnDeliveryParcelIdConfirmPost
   * @summary Confirm
   * @request POST:/pay-on-delivery/{parcel_id}/confirm
   * @secure
   */
  export namespace ConfirmPayOnDeliveryParcelIdConfirmPost {
    export type RequestParams = {
      /**
       * Parcel Id
       * @format uuid
       */
      parcelId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = AnswerRequest;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = PaymentAnswered;
  }

  /**
   * @description The recipient says they paid, and you did not receive it. The parcel stays where it is. You can still confirm it when the money comes, or waive it.
   * @tags pay on delivery
   * @name DisputePayOnDeliveryParcelIdDisputePost
   * @summary Dispute
   * @request POST:/pay-on-delivery/{parcel_id}/dispute
   * @secure
   */
  export namespace DisputePayOnDeliveryParcelIdDisputePost {
    export type RequestParams = {
      /**
       * Parcel Id
       * @format uuid
       */
      parcelId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = AnswerRequest;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = PaymentAnswered;
  }

  /**
   * @description You sent the recipient their money back, from your own till or phone. We ask them. Refused with `nothing_to_settle` unless the parcel ended without a delivery.
   * @tags pay on delivery
   * @name SayRepaidPayOnDeliveryParcelIdRepaidPost
   * @summary Say Repaid
   * @request POST:/pay-on-delivery/{parcel_id}/repaid
   * @secure
   */
  export namespace SayRepaidPayOnDeliveryParcelIdRepaidPost {
    export type RequestParams = {
      /**
       * Parcel Id
       * @format uuid
       */
      parcelId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = AnswerRequest;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = PaymentAnswered;
  }

  /**
   * @description For support, after asking both sides how the money of a parcel that ended without a delivery was settled. It leaves the list, and this cannot be taken back.
   * @tags pay on delivery
   * @name SettlePayOnDeliveryParcelIdSettlePost
   * @summary Settle
   * @request POST:/pay-on-delivery/{parcel_id}/settle
   * @secure
   */
  export namespace SettlePayOnDeliveryParcelIdSettlePost {
    export type RequestParams = {
      /**
       * Parcel Id
       * @format uuid
       */
      parcelId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = SettlementRequest;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = PaymentAnswered;
  }

  /**
   * @description You let the parcel go without this payment. This cannot be taken back.
   * @tags pay on delivery
   * @name WaivePayOnDeliveryParcelIdWaivePost
   * @summary Waive
   * @request POST:/pay-on-delivery/{parcel_id}/waive
   * @secure
   */
  export namespace WaivePayOnDeliveryParcelIdWaivePost {
    export type RequestParams = {
      /**
       * Parcel Id
       * @format uuid
       */
      parcelId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = WaiverRequest;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = PaymentAnswered;
  }
}

export namespace PayoutNumber {
  /**
   * @description Where we pay the seller what a claim decided, and every number before it.
   * @tags fees
   * @name ReadPayoutNumberPayoutNumberGet
   * @summary Read Payout Number
   * @request GET:/payout-number
   * @secure
   */
  export namespace ReadPayoutNumberPayoutNumberGet {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = PayoutNumberView;
  }

  /**
   * @description `proof_needed`: sign in again first. Every administrator hears of it. A new number waits until `usable_from`, and a claim that was opened before it takes a second person of ours.
   * @tags fees
   * @name SetPayoutNumberPayoutNumberPut
   * @summary Set Payout Number
   * @request PUT:/payout-number
   * @secure
   */
  export namespace SetPayoutNumberPayoutNumberPut {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = NewPayoutNumber;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = PayoutNumberView;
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = SellerLimitsView;
  }

  /**
   * @description may_be_raised advises. It does not stop you, and the audit trail keeps what it said. One person changes `parcels_per_day`, and sends `max_declared_value` as it is. Another value for that takes two people (`second_person_needed`): ask for the setting `sellers.max_declared_value` of this seller at `/setting-requests`.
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = SignInsEnded;
  }
}

export namespace SettingRequests {
  /**
   * No description
   * @tags settings
   * @name ListSettingRequestsSettingRequestsGet
   * @summary List Setting Requests
   * @request GET:/setting-requests
   * @secure
   */
  export namespace ListSettingRequestsSettingRequestsGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /** Status */
      status?: RequestStatus | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = SettingRequestPage;
  }

  /**
   * @description For a setting with `needs_two_people`. Needs a sign-in of the last minutes, else `proof_needed`. One request for a setting can wait at a time.
   * @tags settings
   * @name AskForSettingSettingRequestsPost
   * @summary Ask For Setting
   * @request POST:/setting-requests
   * @secure
   */
  export namespace AskForSettingSettingRequestsPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = NewSettingRequest;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = SettingRequestView;
  }

  /**
   * No description
   * @tags settings
   * @name ReadSettingRequestSettingRequestsRequestIdGet
   * @summary Read Setting Request
   * @request GET:/setting-requests/{request_id}
   * @secure
   */
  export namespace ReadSettingRequestSettingRequestsRequestIdGet {
    export type RequestParams = {
      /**
       * Request Id
       * @format uuid
       */
      requestId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = SettingRequestView;
  }

  /**
   * @description Sets the value at once, or plans it. Refused for whoever asked (`second_person_needed`), once that person has left (`asker_left`), and without a sign-in of the last minutes (`proof_needed`).
   * @tags settings
   * @name ApproveSettingSettingRequestsRequestIdApprovePost
   * @summary Approve Setting
   * @request POST:/setting-requests/{request_id}/approve
   * @secure
   */
  export namespace ApproveSettingSettingRequestsRequestIdApprovePost {
    export type RequestParams = {
      /**
       * Request Id
       * @format uuid
       */
      requestId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = RequestVersion;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = SettingRequestView;
  }

  /**
   * @description Whoever asked may take it back this way.
   * @tags settings
   * @name DeclineSettingSettingRequestsRequestIdDeclinePost
   * @summary Decline Setting
   * @request POST:/setting-requests/{request_id}/decline
   * @secure
   */
  export namespace DeclineSettingSettingRequestsRequestIdDeclinePost {
    export type RequestParams = {
      /**
       * Request Id
       * @format uuid
       */
      requestId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = RequestVersion;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = SettingRequestView;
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = SettingView;
  }

  /**
   * @description Refused with `second_person_needed` for a setting with `needs_two_people`.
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = SettingChangePage;
  }
}

export namespace SignIn {
  /**
   * @description Platform staff are refused with password_needed, even when the code is right.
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

export namespace Staff {
  /**
   * @description Everyone who works for the platform or is invited to, one item for each person. `search` looks at the name, and at the phone from four digits on. `state=left` lists those who have no staff role any more.
   * @tags members
   * @name ListStaffStaffGet
   * @summary List Staff
   * @request GET:/staff
   * @secure
   */
  export namespace ListStaffStaffGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /** Search */
      search?: string | null;
      /** Role */
      role?: Role | null;
      /** State */
      state?: StaffState | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = StaffPageView;
  }

  /**
   * No description
   * @tags members
   * @name ReadStaffStaffPersonIdGet
   * @summary Read Staff
   * @request GET:/staff/{person_id}
   * @secure
   */
  export namespace ReadStaffStaffPersonIdGet {
    export type RequestParams = {
      /**
       * Person Id
       * @format uuid
       */
      personId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = StaffPersonView;
  }

  /**
   * @description Who gave, changed or took away their roles, newest first. Who asked is in `GET /staff-requests`.
   * @tags members
   * @name ReadStaffHistoryStaffPersonIdHistoryGet
   * @summary Read Staff History
   * @request GET:/staff/{person_id}/history
   * @secure
   */
  export namespace ReadStaffHistoryStaffPersonIdHistoryGet {
    export type RequestParams = {
      /**
       * Person Id
       * @format uuid
       */
      personId: string;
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = StaffHistoryView;
  }
}

export namespace StaffConflicts {
  /**
   * @description Staff who also belong to a seller, carrier or host, listed in `organisations`, and those who are both administrator and operations. Neither can begin any more, and nobody loses a role by themselves. End one of the two: take away a staff role, or have the organisation's administrator remove them.
   * @tags members
   * @name ListStaffConflictsStaffConflictsGet
   * @summary List Staff Conflicts
   * @request GET:/staff-conflicts
   * @secure
   */
  export namespace ListStaffConflictsStaffConflictsGet {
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
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = StaffConflictPageView;
  }
}

export namespace StaffNotices {
  /**
   * @description What somebody else has to know, newest first. Nobody is shown what is about themselves.
   * @tags members
   * @name ListStaffNoticesStaffNoticesGet
   * @summary List Staff Notices
   * @request GET:/staff-notices
   * @secure
   */
  export namespace ListStaffNoticesStaffNoticesGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /** Seen */
      seen?: boolean | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = StaffNoticePageView;
  }

  /**
   * @description Puts it away for everybody, and keeps who did. `already_seen` when a colleague was first, `about_yourself` for whoever took part in it.
   * @tags members
   * @name SeeStaffNoticeStaffNoticesNoticeIdSeenPost
   * @summary See Staff Notice
   * @request POST:/staff-notices/{notice_id}/seen
   * @secure
   */
  export namespace SeeStaffNoticeStaffNoticesNoticeIdSeenPost {
    export type RequestParams = {
      /**
       * Notice Id
       * @format uuid
       */
      noticeId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = StaffDecisionBody;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = StaffNoticeView;
  }
}

export namespace StaffRequests {
  /**
   * @description How every staff role came about, newest first.
   * @tags members
   * @name ListStaffRequestsStaffRequestsGet
   * @summary List Staff Requests
   * @request GET:/staff-requests
   * @secure
   */
  export namespace ListStaffRequestsStaffRequestsGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /** Status */
      status?: StaffRequestStatus | null;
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
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = StaffRequestPageView;
  }

  /**
   * @description Asks for a staff role. Somebody else has to agree, who may be of operations or another administrator. Needs a sign-in of the last minutes, else `proof_needed`. Nobody asks for themselves (`not_for_yourself`).
   * @tags members
   * @name AskForStaffStaffRequestsPost
   * @summary Ask For Staff
   * @request POST:/staff-requests
   * @secure
   */
  export namespace AskForStaffStaffRequestsPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = NewStaffRequest;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = StaffRequestView;
  }

  /**
   * No description
   * @tags members
   * @name ReadStaffRequestStaffRequestsRequestIdGet
   * @summary Read Staff Request
   * @request GET:/staff-requests/{request_id}
   * @secure
   */
  export namespace ReadStaffRequestStaffRequestsRequestIdGet {
    export type RequestParams = {
      /**
       * Request Id
       * @format uuid
       */
      requestId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = StaffRequestView;
  }

  /**
   * @description Gives the role at once to somebody who works here, and invites anybody else. Refused for whoever asked (`second_person_needed`) or is to get the role (`not_for_yourself`), and once the first person has left (`asker_left`).
   * @tags members
   * @name ApproveStaffStaffRequestsRequestIdApprovePost
   * @summary Approve Staff
   * @request POST:/staff-requests/{request_id}/approve
   * @secure
   */
  export namespace ApproveStaffStaffRequestsRequestIdApprovePost {
    export type RequestParams = {
      /**
       * Request Id
       * @format uuid
       */
      requestId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = StaffDecisionBody;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = StaffRequestView;
  }

  /**
   * @description Whoever asked may take it back this way.
   * @tags members
   * @name DeclineStaffStaffRequestsRequestIdDeclinePost
   * @summary Decline Staff
   * @request POST:/staff-requests/{request_id}/decline
   * @secure
   */
  export namespace DeclineStaffStaffRequestsRequestIdDeclinePost {
    export type RequestParams = {
      /**
       * Request Id
       * @format uuid
       */
      requestId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = StaffDecisionBody;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = StaffRequestView;
  }
}
