/** WayOut */
export type WayOut = "lift" | "hand_over";

/** WaiveReason */
export type WaiveReason =
  | "PAID_ANOTHER_WAY"
  | "AGREED_WITH_RECIPIENT"
  | "WRONG_AMOUNT"
  | "OTHER";

/** VehicleKind */
export type VehicleKind = "motorcycle" | "three_wheeler" | "light_vehicle";

/**
 * Unsent
 * Why nothing was sent, or nothing more.
 */
export type Unsent = "not_needed" | "stopped" | "nobody_to_tell";

/**
 * Tries
 * What the visit did to the recipient's tries. The parcel decides it, never this feature.
 */
export type Tries =
  | "USED"
  | "KEPT"
  | "SAME_VISIT"
  | "NOT_COUNTED"
  | "GIVEN_BACK";

/** TermsStatus */
export type TermsStatus = "draft" | "published" | "withdrawn";

/** TermsOf */
export type TermsOf = "ours" | "carrier";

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

/** SubjectKind */
export type SubjectKind = "location" | "organisation" | "rider";

/**
 * Standing
 * How well a browser has shown whose parcel it is, weakest first. Even `owner` knows only the
 * number and the digits, which a housemate, a rider or a shop may know too. Whether they hold the
 * phone is `Visit.holds_the_phone`.
 */
export type Standing = "link" | "reader" | "owner";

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
 * Side
 * Who says that something is wrong. SYSTEM: nothing was heard of the parcel for too long.
 */
export type Side = "seller" | "buyer" | "system";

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

/** SentTo */
export type SentTo = "recipient" | "earlier_recipient" | "seller" | "person";

/**
 * Said
 * What the people of a shop say about a parcel. NOT_FOUND is one they should have.
 */
export type Said = "NOT_FOUND" | "NOT_ORDERED" | "EMPTY" | "DAMAGED";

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
  | "claims.file"
  | "claims.prepare"
  | "claims.decide"
  | "claims.decide_grave"
  | "claims.pay"
  | "compliance.manage"
  | "holds.decide"
  | "holds.manage"
  | "compliance.read"
  | "terms.manage"
  | "terms.read"
  | "contracts.read"
  | "custody_exceptions.read"
  | "custody_exceptions.resolve"
  | "custody.take"
  | "dashboard.read"
  | "device_events.review"
  | "devices.manage"
  | "devices.pair"
  | "devices.read"
  | "invoices.read"
  | "locations.activate"
  | "locations.maintain"
  | "locations.manage"
  | "locations.operate"
  | "locations.read"
  | "manifests.dispatch"
  | "manifests.read"
  | "messages.read"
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
  | "vehicles.read"
  | "visits.decide"
  | "visits.read";

/**
 * PayeeKind
 * POCHI is Pochi la Biashara: a phone number that receives business payments, which the payer
 * chooses in a menu of its own.
 */
export type PayeeKind = "TILL" | "POCHI";

/**
 * Pay
 * Whether the rider is owed for it. How much is never said here. WITH_ANOTHER is a second
 * record of one parcel and one evening, WITH_STOP a further parcel of a stop that is paid.
 */
export type Pay = "DUE" | "NOT_DUE" | "LOOK" | "WITH_ANOTHER" | "WITH_STOP";

/**
 * Part
 * What is paid. PRICE is all that the seller paid for the parcel.
 */
export type Part = "goods" | "price";

/** PaperStatus */
export type PaperStatus = "waiting" | "checked" | "refused" | "withdrawn";

/**
 * PaperState
 * As of today. ENDING is in force and ends within papers.tell_before_days, with nothing
 * checked that follows it. UNCONFIRMED was not looked up with its issuer for a while.
 */
export type PaperState =
  | "waiting"
  | "in_force"
  | "ending"
  | "unconfirmed"
  | "over"
  | "ended_early";

/** PaperShown */
export type PaperShown = "court_order" | "warrant" | "written_demand" | "none";

/** PaperKind */
export type PaperKind =
  | "business_permit"
  | "hosting_agreement"
  | "courier_licence"
  | "carrier_agreement"
  | "liability_insurance"
  | "compliance_certificate"
  | "riding_licence"
  | "motor_insurance"
  | "no_motor";

/** OrganisationStatus */
export type OrganisationStatus = "pending" | "active" | "suspended" | "closed";

/** OrganisationKind */
export type OrganisationKind =
  | "operator"
  | "seller"
  | "carrier"
  | "point_host"
  | "site_host";

/** NotPaid */
export type NotPaid =
  | "refused_goods"
  | "false_contents"
  | "badly_packed"
  | "not_with_us"
  | "no_loss"
  | "not_shown";

/** NotOffered */
export type NotOffered =
  | "no_rate"
  | "no_route"
  | "location_unavailable"
  | "parcel_too_big"
  | "no_way_back"
  | "no_licensed_carrier";

/**
 * NoLimit
 * Why the most we pay does not count. A person states it, and a second one agrees.
 */
export type NoLimit =
  | "theft_by_our_side"
  | "on_purpose"
  | "gross_carelessness"
  | "no_right_code";

/** MessageStatus */
export type MessageStatus =
  | "waiting"
  | "accepted"
  | "delivered"
  | "not_delivered"
  | "unknown"
  | "withdrawn";

/** MemberStatus */
export type MemberStatus = "invited" | "active" | "removed";

/**
 * LookBecause
 * What somebody has to look at, though the claim itself goes on as it is.
 */
export type LookBecause =
  | "paid_in_doubt"
  | "told_after_payment"
  | "found_after_decision";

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

/** LicenceClass */
export type LicenceClass = "A1" | "A2" | "A3" | "B1" | "B2" | "B3" | "C1" | "C";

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

/** Language */
export type Language = "en" | "sw";

/** Kind */
export type Kind =
  | "coming"
  | "code_at_shop"
  | "code_for_door"
  | "code_replaced"
  | "pay_seller"
  | "last_day"
  | "late"
  | "going_back"
  | "fee_returned"
  | "code_locked"
  | "payment_waits"
  | "payment_wait_ended"
  | "payment_came"
  | "payment_not_found"
  | "payment_waived"
  | "money_to_come_back"
  | "money_said_repaid"
  | "sealed"
  | "refused"
  | "put_back"
  | "place_out"
  | "place_back"
  | "phone_check"
  | "more_time"
  | "not_sent"
  | "other_collector"
  | "taken_by_another"
  | "code_for_pick_up"
  | "code_for_return"
  | "code_for_hand_on"
  | "late_to_buyers"
  | "payment_asked"
  | "payment_reminder"
  | "money_to_pay_back"
  | "place_lost"
  | "refused_by_buyer"
  | "do_not_send"
  | "sign_in_code"
  | "password_changed"
  | "email_not_accepted"
  | "till_changed"
  | "phone_on_hold"
  | "terms_will_change"
  | "emergency_admin"
  | "many_parcels"
  | "new_approver"
  | "way_in_searched"
  | "many_phone_checks"
  | "hold_overdue"
  | "made_answerable"
  | "seller_terms"
  | "grave_claim"
  | "claims_wait"
  | "claim_answered";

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

/** HoldStep */
export type HoldStep =
  | "placed"
  | "agreed"
  | "declined"
  | "reviewed"
  | "asked_to_lift"
  | "asked_to_hand_over"
  | "taken_back"
  | "lifted"
  | "handed_over"
  | "told";

/**
 * HoldStatus
 * ASKED stops nothing yet. PLACED does, and still needs its second person. HANDED_OVER means
 * that an authority has the goods and that nobody has been told yet.
 */
export type HoldStatus =
  | "asked"
  | "placed"
  | "agreed"
  | "handed_over"
  | "declined"
  | "lifted"
  | "closed";

/**
 * HoldState
 * WAITING needs a second person: for the hold, or to end it. OVERDUE was not looked at in
 * time.
 */
export type HoldState = "open" | "waiting" | "overdue" | "over";

/**
 * HoldScope
 * PLACE is what lies there. EVERYTHING is every parcel of everybody.
 */
export type HoldScope = "parcel" | "seller" | "place" | "everything";

/** HoldKind */
export type HoldKind = "reserved" | "occupied" | "evidence";

/** Grounds */
export type Grounds =
  | "drugs"
  | "weapon"
  | "stolen"
  | "fake"
  | "wildlife"
  | "fraud"
  | "danger"
  | "asked_by_authority"
  | "other";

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

/**
 * GivenOutHow
 * CODE: the right code was checked, also when the parcel was not on record there and support
 * accepted it later. OLD_CODE: a shop without network took one that had been replaced. TWO_PEOPLE:
 * support accepted it without a right code. WRITTEN_LATER: no device recorded it, and two people
 * wrote it down.
 */
export type GivenOutHow = "code" | "old_code" | "two_people" | "written_later";

/**
 * Failure
 * Why a message did not get there, as far as anybody told us.
 */
export type Failure =
  | "phone_off"
  | "wrong_number"
  | "blocked"
  | "no_route"
  | "not_said"
  | "no_answer"
  | "no_report"
  | "no_credit"
  | "not_allowed"
  | "unreachable"
  | "provider_fault";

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
  | "released_in_fault"
  | "message_not_delivered"
  | "not_found_at_shop"
  | "shop_problem"
  | "refusal_in_doubt"
  | "released_on_hold";

/** DocumentKind */
export type DocumentKind =
  | "kyc"
  | "licence"
  | "insurance"
  | "permit"
  | "contract"
  | "evidence";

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
export type DecisionOutput =
  | "approved"
  | "rejected"
  | "suspended"
  | "reinstated";

/** CounterPlace */
export type CounterPlace = "HERE" | "EXPECTED";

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

/** ClaimStep */
export type ClaimStep =
  | "told"
  | "papers"
  | "prepared"
  | "sent_back"
  | "agreed"
  | "approved"
  | "refused"
  | "objected"
  | "closed"
  | "paid"
  | "looked";

/**
 * ClaimStatus
 * OPEN waits for papers, READY for somebody who prepares an answer, PREPARED for who decides,
 * HALF_DECIDED for the second one. CLOSED: found, or taken back.
 */
export type ClaimStatus =
  | "open"
  | "ready"
  | "prepared"
  | "half_decided"
  | "approved"
  | "refused"
  | "paid"
  | "closed";

/** ClaimKind */
export type ClaimKind = "lost" | "damaged" | "missing_goods";

/**
 * CheckedHow
 * What the person who checks looked at. A copy alone proves nothing.
 */
export type CheckedHow = "issuers_list" | "asked_issuer" | "original_seen";

/**
 * Channel
 * How a message left us. A line in a log is none.
 */
export type Channel = "sms" | "whatsapp" | "push";

/** CardStatus */
export type CardStatus = "draft" | "published" | "retired";

/** CardKind */
export type CardKind = "party" | "platform";

/**
 * AttemptStatus
 * REFUSED never left the provider. FAILED did, and somebody says that it did not arrive.
 * UNKNOWN may have arrived.
 */
export type AttemptStatus =
  | "sending"
  | "accepted"
  | "refused"
  | "delivered"
  | "failed"
  | "unknown";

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

/** AcceptanceItem */
export interface AcceptanceItem {
  /**
   * Accepted By
   * @format uuid
   */
  accepted_by: string;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Digest */
  digest: string;
  language: Language;
  /** Number */
  number: number;
  /**
   * Organisation Id
   * @format uuid
   */
  organisation_id: string;
  /**
   * Terms Id
   * @format uuid
   */
  terms_id: string;
}

/** AcceptancePage */
export interface AcceptancePage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: AcceptanceItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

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

/** AgreedView */
export interface AgreedView {
  /** Agreed */
  agreed: boolean;
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Terms Id
   * @format uuid
   */
  terms_id: string;
}

/** Agreement */
export interface Agreement {
  /**
   * Digest
   * @pattern ^[0-9a-f]{64}$
   */
  digest: string;
  language: Language;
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
 * AnswersFor
 * Who had it when it went wrong, by the record. Empty and `is_disputed` while somebody
 * objects: then nobody is charged.
 */
export interface AnswersFor {
  /** Id */
  id: string | null;
  /** Is Disputed */
  is_disputed: boolean;
  /** Kind */
  kind: string | null;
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

/** AskedWish */
export interface AskedWish {
  /** Language */
  language?: "en" | "sw" | null;
  /** Wish */
  wish: "other_collector" | "other_place" | "refuse" | "see";
}

/** AttemptItem */
export interface AttemptItem {
  /** Answered At */
  answered_at: string | null;
  because: Failure | null;
  /** Parts */
  parts: number | null;
  /** Provider */
  provider: string;
  /** Reported At */
  reported_at: string | null;
  /** Whose number it went to, never which. earlier_recipient is the number the parcel had before it was corrected. */
  sent_to: SentTo;
  /**
   * Started At
   * @format date-time
   */
  started_at: string;
  /**
   * REFUSED never left the provider. FAILED did, and somebody says that it did not arrive.
   * UNKNOWN may have arrived.
   */
  status: AttemptStatus;
}

/** AuthorityView */
export interface AuthorityView {
  /** Confirmed By */
  confirmed_by: string | null;
  /** Goods List Reference */
  goods_list_reference: string;
  /** May Tell */
  may_tell: boolean;
  /** Officer Name */
  officer_name: string;
  /** Officer Number */
  officer_number: string;
  paper: PaperShown;
  /** Paper Number */
  paper_number: string | null;
  /** Station */
  station: string;
  /** Taken Against Our Will */
  taken_against_our_will: boolean;
}

/** BatchAnswer */
export interface BatchAnswer {
  /**
   * Accepts
   * Newer forms this server can read. A device sends one only after it was told so here, and until then the older form.
   */
  accepts: (
    | "ATTEMPT_FAILED.visit"
    | "HANDOVER.taken_by"
    | "HANDOVER.id_seen"
    | "RECIPIENT_REFUSED"
    | "RECIPIENT_REFUSED.visit"
    | "position_hash"
  )[];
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
  device_status: "REGISTERED" | "ACTIVE" | "SUSPENDED" | "REVOKED";
  /** Results */
  results: SentEventResult[];
  /** Server Time Ms */
  server_time_ms: number;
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
  /** Carriers */
  carriers: CarrierView[];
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
    | "DISPOSED"
    | "SEIZED";
  /** Tracking Number */
  tracking_number: string;
  /** Version */
  version: number;
}

/** BuyerLinkView */
export interface BuyerLinkView {
  /**
   * Expires At
   * @format date-time
   */
  expires_at: string;
  /**
   * Link Token
   * Goes into the address the buyer gets. Shown only here.
   */
  link_token: string;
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
 * CarrierItem
 * Who carries the parcel, and under which courier licence. Show both.
 */
export interface CarrierItem {
  /** Licence Number */
  licence_number: string;
  /** Name */
  name: string;
}

/**
 * CarrierView
 * Show both, on the label too.
 */
export interface CarrierView {
  /** Licence Number */
  licence_number: string;
  /** Name */
  name: string;
}

/** CheckAnswer */
export interface CheckAnswer {
  /**
   * Code
   * @format password
   * @minLength 6
   * @maxLength 6
   */
  code: string;
}

/** CheckAskedView */
export interface CheckAskedView {
  /**
   * Check Token
   * Send it with the code. It says nothing about the number.
   */
  check_token: string;
}

/** ChosenMessages */
export interface ChosenMessages {
  /** Language */
  language: "en" | "sw";
  /**
   * Stopped
   * @maxItems 3
   */
  stopped: ("coming" | "last_day" | "late")[];
}

/** ClaimItem */
export interface ClaimItem {
  /**
   * Alarm At
   * @format date-time
   */
  alarm_at: string;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Decide By */
  decide_by: string | null;
  /** Due At */
  due_at: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Incident Id */
  incident_id: string | null;
  kind: ClaimKind;
  look_because: LookBecause | null;
  /**
   * Organisation Id
   * @format uuid
   */
  organisation_id: string;
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
  /** Pay By */
  pay_by: string | null;
  /**
   * OPEN waits for papers, READY for somebody who prepares an answer, PREPARED for who decides,
   * HALF_DECIDED for the second one. CLOSED: found, or taken back.
   */
  status: ClaimStatus;
  /**
   * Told At
   * @format date-time
   */
  told_at: string;
  /** Who says that something is wrong. SYSTEM: nothing was heard of the parcel for too long. */
  told_by: Side;
  /** Tracking Number */
  tracking_number: string | null;
  /** Version */
  version: number;
  /**
   * Wall At
   * @format date-time
   */
  wall_at: string;
}

/** ClaimPage */
export interface ClaimPage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: ClaimItem[];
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

/** CodeStateView */
export interface CodeStateView {
  /** Again At */
  again_at?: string | null;
  /**
   * Arrival
   * What the network said about the SMS.
   */
  arrival?: "arrived" | "failed" | "not_said" | null;
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Is Another
   * An earlier code has stopped working.
   * @default false
   */
  is_another?: boolean;
  /**
   * Is For A Place
   * False when a rider brings it to a door.
   * @default false
   */
  is_for_a_place?: boolean;
  /** Kind */
  kind:
    | "ready"
    | "sent"
    | "too_often"
    | "locked"
    | "not_yet"
    | "cannot_send"
    | "not_needed";
  /** Per */
  per?: "hour" | "day" | null;
  /** Reference */
  reference?: string | null;
  /** Sent At */
  sent_at?: string | null;
  /** Times */
  times?: number | null;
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
  device_status: "REGISTERED" | "ACTIVE" | "SUSPENDED" | "REVOKED";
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

/** CollectorName */
export interface CollectorName {
  /**
   * Name
   * First and last, as on the ID.
   * @minLength 1
   * @maxLength 200
   */
  name: string;
}

/** ContactView */
export interface ContactView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Closes Hour */
  closes_hour: number;
  /** Opens Hour */
  opens_hour: number;
  /**
   * Sender Names
   * The names our messages come from.
   */
  sender_names: string[];
  /**
   * Support Phone
   * Empty until a number has been chosen.
   */
  support_phone: string | null;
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

/**
 * CounterParcelItem
 * A parcel as the people of a shop see it: a first name, never a number.
 */
export interface CounterParcelItem {
  /**
   * Buyer Key
   * The same for all parcels of one buyer on this list. It says nothing else.
   * @format uuid
   */
  buyer_key: string;
  /** Only for the people of the place that has it now and gives it to its buyer. */
  collector: AppFeaturesCounterRouterCollectorView | null;
  /**
   * Contents
   * Only while this place has to look into it before it is sealed.
   */
  contents: string | null;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** First Name */
  first_name: string;
  /** Null when it is collected here. */
  goes_to: GoesToView | null;
  /**
   * Is Evidence
   * It was put back, and stays until somebody has decided.
   */
  is_evidence: boolean;
  /**
   * Is Sealed
   * It may not be opened before it is paid.
   */
  is_sealed: boolean;
  /**
   * Last Day
   * Null when nobody has to collect it here, or while its time stands still.
   */
  last_day: string | null;
  /** Who is to fetch it next, as planned. */
  leaves_with: LeavesWithView | null;
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
  /** What the buyer still has to pay the seller, before the code. */
  pay_on_delivery: OwedView | null;
  place: CounterPlace;
  /**
   * Search Number
   * Somebody of this place cannot find it.
   */
  search_number: string | null;
  /** Shelf */
  shelf: string | null;
  /** Tracking Number */
  tracking_number: string;
}

/** CounterParcelPage */
export interface CounterParcelPage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: CounterParcelItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** CounterReportItem */
export interface CounterReportItem {
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /**
   * Exception Id
   * @format uuid
   */
  exception_id: string;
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
  /** Number */
  number: string;
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
  /**
   * Said By
   * @format uuid
   */
  said_by: string;
  /** What the people of a shop say about a parcel. NOT_FOUND is one they should have. */
  what: Said;
  /** Words */
  words: string | null;
}

/** CounterReportPage */
export interface CounterReportPage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: CounterReportItem[];
  /** Next Cursor */
  next_cursor: string | null;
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

/** DayView */
export interface DayView {
  /**
   * Hours
   * Empty when it stays closed all day.
   */
  hours: HoursView[];
  /**
   * Is Unusual
   * Set for this date alone, as for a holiday.
   */
  is_unusual: boolean;
  /**
   * On
   * @format date
   */
  on: string;
}

/** Decision */
export interface DecisionInput {
  /**
   * Note
   * What was seen or said. Only staff read it. No phone and no identity number.
   * @minLength 5
   * @maxLength 1000
   */
  note: string;
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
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
  decision: DecisionOutput;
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

/** DoneView */
export interface DoneView {
  /**
   * Done
   * @default true
   */
  done?: true;
}

/** DoorView */
export interface DoorView {
  /** Area */
  area: string | null;
  /** Near */
  near: string;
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

/** Ended */
export interface Ended {
  /**
   * Reason
   * Kept here for good. Leave out numbers and personal details.
   * @minLength 5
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

/**
 * EnteredView
 * An unknown number and wrong digits are one answer: `no_match`.
 */
export interface EnteredView {
  /** Result */
  result: "matched" | "no_match";
  standing?: Standing | null;
  /**
   * Tries Left
   * With `no_match`. The answer to the last one is 429 `too_many_tries`.
   */
  tries_left?: number | null;
  /**
   * Visit Token
   * Send it as a bearer token to these routes. It is shown only here. Empty when the one that was sent goes on.
   */
  visit_token?: string | null;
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

/** Evidence */
export interface Evidence {
  /** Kind */
  kind: "PHOTO" | "SIGNATURE";
  /** Sha256 */
  sha256: string;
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

/** FoundRequest */
export type FoundRequest = object;

/** FoundView */
export interface FoundView {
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

/** GlimpseView */
export interface GlimpseView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Progress */
  progress: "moving" | "waiting" | "ended";
}

/** GoesToView */
export interface GoesToView {
  /** Kind */
  kind: "POINT" | "LOCKER" | "DOOR" | "SELLER";
  /**
   * Name
   * Of a door only the area.
   */
  name: string | null;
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
 * HandOverRequest
 * Nothing is given to somebody who only says who they are. Ask for a paper, call the station
 * on a number you looked up yourself, and make a list of the goods that both sides sign.
 */
export interface HandOverRequest {
  /**
   * Confirmed By
   * Who at the station confirmed it when you called.
   */
  confirmed_by?: string | null;
  /**
   * Goods List Reference
   * Where the signed list is kept. Never a link.
   * @minLength 2
   * @maxLength 200
   */
  goods_list_reference: string;
  /**
   * May Tell
   * Whether seller and recipient may know now. If not, they go on seeing a parcel that does not move, until somebody of operations says that they may.
   */
  may_tell: boolean;
  /**
   * Note
   * What was seen or said. Only staff read it. No phone and no identity number.
   * @minLength 5
   * @maxLength 1000
   */
  note: string;
  /**
   * Officer Name
   * @minLength 2
   * @maxLength 200
   */
  officer_name: string;
  /**
   * Officer Number
   * @minLength 2
   * @maxLength 40
   */
  officer_number: string;
  paper: PaperShown;
  /** Paper Number */
  paper_number?: string | null;
  /**
   * Station
   * @minLength 2
   * @maxLength 200
   */
  station: string;
  /**
   * Taken Against Our Will
   * They took it without a paper, or before anybody could ask. Nobody has to stop them. Write down what you know.
   * @default false
   */
  taken_against_our_will?: boolean;
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** HandPayment */
export interface HandPayment {
  /**
   * Paid At
   * @format date-time
   */
  paid_at: string;
  /** What is paid. PRICE is all that the seller paid for the parcel. */
  part: Part;
  /**
   * Reference
   * @minLength 4
   * @maxLength 64
   * @pattern ^[A-Za-z0-9-]+$
   */
  reference: string;
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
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

/** HoldView */
export interface HoldView {
  /** Agreed By */
  agreed_by: string | null;
  /** Agreed By Name */
  agreed_by_name: string | null;
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  authority: AuthorityView | null;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /**
   * Due At
   * By when somebody has to agree, or to look again. Nothing ends by itself.
   * @format date-time
   */
  due_at: string;
  /** Ended At */
  ended_at: string | null;
  /** Ended By */
  ended_by: string | null;
  /** Ended By Name */
  ended_by_name: string | null;
  grounds: Grounds;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** In Force Since */
  in_force_since: string | null;
  /** Notes */
  notes: AppFeaturesHoldsRouterNoteView[];
  /**
   * Placed By
   * @format uuid
   */
  placed_by: string;
  /** Placed By Name */
  placed_by_name: string | null;
  /** PLACE is what lies there. EVERYTHING is every parcel of everybody. */
  scope: HoldScope;
  /** `asked` stops nothing yet. `placed` stops one parcel and waits for its second person. `handed_over`: an authority has it, and nobody was told. */
  status: HoldStatus;
  /**
   * Subject
   * A tracking number, or a name.
   */
  subject: string | null;
  /** Subject Id */
  subject_id: string | null;
  /** Version */
  version: number;
  /** How somebody asked to end it, or how it ended. */
  way_out: WayOut | null;
  /** Way Out Asked By */
  way_out_asked_by: string | null;
  /** Way Out Asked By Name */
  way_out_asked_by_name: string | null;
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

/** HoursView */
export interface HoursView {
  /**
   * Closes
   * `00:00` is the end of that day.
   */
  closes: string;
  /**
   * Opens
   * As `08:00`, by the clock of the place.
   */
  opens: string;
}

/** Incident */
export interface Incident {
  kind: ClaimKind;
  /**
   * Note
   * @minLength 3
   * @maxLength 2000
   */
  note: string;
  /**
   * Parcel Ids
   * @maxItems 50
   * @minItems 1
   */
  parcel_ids: string[];
}

/** IncidentView */
export interface IncidentView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Claims */
  claims: number;
  /**
   * Incident Id
   * @format uuid
   */
  incident_id: string;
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

/** LastDayOnThePage */
export interface LastDayOnThePage {
  /**
   * Last Day
   * As the page showed it, so that two presses are one.
   * @format date-time
   */
  last_day: string;
}

/** LaterEventResult */
export interface LaterEventResult {
  /**
   * Awaits Other Side
   * It counts, and the one who gave stays liable until the other side says so too.
   */
  awaits_other_side: boolean;
  /**
   * Corrected At Ms
   * When a person at the platform last wrote down that the parcel is with someone else than the devices had said.
   */
  corrected_at_ms: number | null;
  /**
   * Left While Stopped
   * We had stopped the parcel when this was recorded, which a phone without network cannot know. The record stands. Whoever gave it out calls us, until a person settled it. It is never said why a parcel was stopped.
   */
  left_while_stopped: boolean;
  /** Outcome */
  outcome:
    | "RECEIVED"
    | "APPLIED"
    | "DUPLICATE"
    | "PENDING"
    | "CONFLICT"
    | "QUARANTINED"
    | "RESOLVED";
  /**
   * Reason
   * With RESOLVED it still says what the problem was.
   */
  reason:
    | "MALFORMED"
    | "BAD_SIGNATURE"
    | "BROKEN_CHAIN"
    | "SEQUENCE_REUSED"
    | "REVOKED_DEVICE"
    | "DEVICE_NOT_ACTIVE"
    | "WRONG_DEVICE"
    | "BAD_TIME"
    | "BAD_GRANT"
    | "GRANT_REUSED"
    | "AFTER_TERMINAL"
    | "WRONG_STATE"
    | "NOT_HOLDER"
    | "UNKNOWN_PARCEL"
    | "WAITING_FOR_HOLDER"
    | "GAP_CLOSED"
    | "TOO_FAR_AHEAD"
    | null;
  /** Sequence */
  sequence: number;
  /**
   * With You
   * Whether the parcel is on record with the holder this device speaks for, now. Null for an event about no parcel, and while nothing has moved it.
   */
  with_you: boolean | null;
}

/** LaterResults */
export interface LaterResults {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Log Of
   * @format uuid
   */
  log_of: string;
  /**
   * Next After
   * Null when there is no more.
   */
  next_after: number | null;
  /** Results */
  results: LaterEventResult[];
  /**
   * Through Ms
   * Send it as `changed_since_ms` next time.
   */
  through_ms: number;
}

/** LeavesWithView */
export interface LeavesWithView {
  /** Carrier */
  carrier: string | null;
  rider: WhoeverView | null;
}

/** LeftView */
export interface LeftView {
  /**
   * Left
   * @default true
   */
  left?: true;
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

/** LockedNumber */
export interface LockedNumber {
  /** Language */
  language?: "en" | "sw" | null;
  /**
   * Number
   * @minLength 1
   * @maxLength 600
   */
  number: string;
}

/** LockedNumberAnswer */
export interface LockedNumberAnswer {
  /**
   * Check Token
   * @format password
   * @minLength 20
   * @maxLength 100
   */
  check_token: string;
  /**
   * Code
   * @format password
   * @minLength 6
   * @maxLength 6
   */
  code: string;
}

/** Looked */
export interface Looked {
  /** What the person who checks looked at. A copy alone proves nothing. */
  how: CheckedHow;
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

/**
 * MessageItem
 * `text` is empty when the message holds a code, or the name of whom a recipient let collect:
 * nobody is shown either here.
 */
export interface MessageItem {
  /** Attempts */
  attempts: AttemptItem[];
  /**
   * Audience
   * recipient, or person for somebody with an account.
   */
  audience: string;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Delivered At */
  delivered_at: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  kind: Kind;
  language: Language;
  /**
   * Not Before
   * @format date-time
   */
  not_before: string;
  /** Parcel Id */
  parcel_id: string | null;
  status: MessageStatus;
  /** Template Version */
  template_version: number | null;
  /** Text */
  text: string | null;
  /** Why nothing was sent, or nothing more. */
  unsent: Unsent | null;
}

/** MessagePage */
export interface MessagePage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: MessageItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** MissedView */
export interface MissedView {
  /**
   * At
   * @format date-time
   */
  at: string;
  /** Reason */
  reason:
    | "NOT_ANSWERING"
    | "NOT_FOUND"
    | "UNSAFE"
    | "CLOSED"
    | "PAYMENT_NOT_ANSWERED"
    | "LEFT_EARLY";
}

/** MissingOptionItem */
export interface MissingOptionItem {
  destination_kind: DestinationKind | null;
  /** Location Id */
  location_id: string | null;
  reason: NotOffered;
  service: Service | null;
}

/** MoneyBackView */
export interface MoneyBackView {
  /**
   * Said Repaid At
   * The seller's word only.
   */
  said_repaid_at: string | null;
  /** Settled At */
  settled_at: string | null;
  /**
   * Since
   * @format date-time
   */
  since: string;
}

/** MoneyItem */
export interface MoneyItem {
  /** Amount */
  amount: string;
  /** Currency */
  currency: string;
}

/** MoneyView */
export interface MoneyView {
  /** Amount */
  amount: string;
  /** Currency */
  currency: string;
  /**
   * State
   * `said_paid` waits for the seller to say that it came: nobody pays twice.
   */
  state: "nothing" | "to_pay" | "said_paid" | "settled";
}

/**
 * MoreTimeView
 * It costs nothing. Either the three about the offer are set or `not_possible` is.
 */
export interface MoreTimeView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Last Day */
  last_day: string | null;
  /** New Last Day */
  new_last_day: string | null;
  /** Not Possible */
  not_possible:
    | "goes_back"
    | "not_waiting"
    | "refused"
    | "in_doubt"
    | "time_stands_still"
    | "place_is_closing"
    | "no_more_time"
    | "place_is_full"
    | null;
  /** Times Left */
  times_left: number;
  /** Was Given */
  was_given: boolean;
}

/** MyParcelView */
export interface MyParcelView {
  /** Accepted At */
  accepted_at: string | null;
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Contents */
  contents: string | null;
  /** Where it is brought. */
  door: DoorView | null;
  /** Expected On */
  expected_on: string | null;
  /** Goes Back */
  goes_back: boolean;
  /** Has Earlier Steps */
  has_earlier_steps: boolean;
  /**
   * Is Code Locked
   * Too many wrong codes were typed. Nobody is given it before a person checked.
   */
  is_code_locked: boolean;
  /**
   * Is In Doubt
   * Somebody looks into whether the place really has it. Do not send anyone there.
   */
  is_in_doubt: boolean;
  /** Is Late */
  is_late: boolean;
  /**
   * Is Sealed
   * Stays shut until the seller was paid.
   */
  is_sealed: boolean;
  missed: MissedView | null;
  /** What the recipient pays the seller. */
  money: MoneyView | null;
  /**
   * Names Withheld
   * The seller asked for it. `seller`, `contents` and `sealed_goods` are empty until the phone was checked, for which the wish is `see`.
   */
  names_withheld: boolean;
  /** Number */
  number: string;
  /**
   * Object Until
   * What the SMS about the refusal said. It goes back after that, unless they say on `/my-parcel/not-refused` or by phone that they did not refuse. Empty while nobody was told, and in doubt.
   */
  object_until: string | null;
  /** Where it is collected. */
  place: WaitingPlaceView | null;
  /** It is not wanted, by what they or whoever holds it said. It says more than `status`. Their code works until the parcel leaves. */
  refusal: RefusalView | null;
  /**
   * Refusal In Doubt
   * A person finds out first whether it is true. Until then it goes nowhere.
   */
  refusal_in_doubt: boolean;
  /**
   * Refused Early At
   * The recipient refused it here before it left the seller, so it is cancelled.
   */
  refused_early_at: string | null;
  /**
   * Sealed Goods
   * Why it is sealed.
   */
  sealed_goods: string | null;
  /** Seller */
  seller: string | null;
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
    | "DISPOSED"
    | "SEIZED";
  /**
   * Steps
   * Newest first.
   */
  steps: StepView[];
  /** While it waits at its place. */
  wait: WaitView | null;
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

/** NeededPaperItem */
export interface NeededPaperItem {
  /** In Force */
  in_force: boolean;
  kind: PaperKind;
  /**
   * Stops
   * Without it nothing new begins, whoever agrees.
   */
  stops: boolean;
  /** Valid To */
  valid_to: string | null;
  /**
   * Waiting
   * How many wait to be checked.
   */
  waiting: number;
}

/** NeedsView */
export interface NeedsView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: NeededPaperItem[];
  /** Stopped By */
  stopped_by: string[];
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
   * Is Discreet
   * Do not name the goods. Our messages and the recipient's page then name neither them nor you until the recipient has shown that they hold the phone. Support still sees both, and a counter names the payee to whoever pays there.
   * @default false
   */
  is_discreet?: boolean;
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

/** NewHold */
export interface NewHold {
  grounds: Grounds;
  /**
   * Note
   * What was seen or said. Only staff read it. No phone and no identity number.
   * @minLength 5
   * @maxLength 1000
   */
  note: string;
  /** PLACE is what lies there. EVERYTHING is every parcel of everybody. */
  scope: HoldScope;
  /**
   * Subject Id
   * The parcel, seller or place. Left out for `everything`.
   */
  subject_id?: string | null;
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

/** NewOwner */
export interface NewOwner {
  /**
   * Owner Id
   * @format uuid
   */
  owner_id: string;
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/**
 * NewPaper
 * What is written on the paper, as it is written there.
 */
export interface NewPaper {
  /**
   * Covers Delivery
   * Whether the policy says that the vehicle carries goods for others.
   */
  covers_delivery?: boolean | null;
  /**
   * File Reference
   * Where the copy is kept, such as a folder and a sheet. Never a link.
   * @minLength 2
   * @maxLength 200
   */
  file_reference: string;
  /**
   * Holder Name
   * The name on the paper.
   * @minLength 2
   * @maxLength 200
   */
  holder_name: string;
  /**
   * Issuer
   * @minLength 2
   * @maxLength 200
   */
  issuer: string;
  kind: PaperKind;
  /**
   * Licence Classes
   * @maxItems 8
   * @default []
   */
  licence_classes?: LicenceClass[];
  /**
   * Number
   * For `no_motor`, how it was seen that the rider walks or cycles.
   * @minLength 2
   * @maxLength 80
   */
  number: string;
  /**
   * Subject Id
   * The location, the organisation, or the rider's user id.
   * @format uuid
   */
  subject_id: string;
  subject_kind: SubjectKind;
  /**
   * Valid From
   * @format date
   */
  valid_from: string;
  /**
   * Valid To
   * The last day it counts. Read it from the paper.
   * @format date
   */
  valid_to: string;
  vehicle_kind?: VehicleKind | null;
  /** Vehicle Registration */
  vehicle_registration?: string | null;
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

/** NewTerms */
export interface NewTerms {
  /**
   * Approved Reference
   * Where the approval of this text is kept, and by whom it was given.
   * @minLength 1
   * @maxLength 300
   */
  approved_reference: string;
  /**
   * Starts At
   * Left out: as soon as the notice to sellers allows.
   */
  starts_at?: string | null;
  /**
   * Text En
   * @minLength 1
   * @maxLength 60000
   */
  text_en: string;
  /**
   * Text Sw
   * @minLength 1
   * @maxLength 60000
   */
  text_sw: string;
  /**
   * What Changed
   * @minLength 1
   * @maxLength 1000
   */
  what_changed: string;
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

/** NumberAndDigits */
export interface NumberAndDigits {
  /**
   * Digits
   * The last four of the phone the parcel was sent to.
   * @format password
   * @minLength 4
   * @maxLength 4
   */
  digits: string;
  /**
   * Number
   * The 13 digits, with or without spaces, or the whole message they came in.
   * @minLength 1
   * @maxLength 600
   */
  number: string;
}

/** Objection */
export interface Objection {
  /**
   * Note
   * @minLength 3
   * @maxLength 2000
   */
  note: string;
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
  status: LocationStatus;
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

/** OnlyDigits */
export interface OnlyDigits {
  /**
   * Digits
   * @format password
   * @minLength 4
   * @maxLength 4
   */
  digits: string;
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

/** OwedView */
export interface OwedView {
  /** Amount */
  amount: string;
  /** Currency */
  currency: string;
  /**
   * Said Paid At
   * When the buyer said that they paid, here or on their own page. Set while the seller has not answered. It lets nothing out: only the seller's answer brings the code.
   */
  said_paid_at: string | null;
}

/** OwnClaim */
export interface OwnClaim {
  kind: ClaimKind;
  /**
   * Note
   * What happened. No codes and no phone numbers.
   * @minLength 3
   * @maxLength 2000
   */
  note: string;
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
}

/**
 * OwnClaimItem
 * `buyer_told` is not said here: a seller hears what we answer, and not who else asked.
 */
export interface OwnClaimItem {
  /** Can Object */
  can_object: boolean;
  /** Currency */
  currency: string;
  /** Decide By */
  decide_by: string | null;
  /** Decided At */
  decided_at: string | null;
  /** Declared Value */
  declared_value: string | null;
  /**
   * Goods
   * Set once it is decided.
   */
  goods: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  kind: ClaimKind;
  /** Limit At Booking */
  limit_at_booking: string | null;
  not_paid: NotPaid | null;
  /** Paid */
  paid: PaidPart[];
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
  /** Pay By */
  pay_by: string | null;
  /** Price */
  price: string | null;
  /** Reason */
  reason: string | null;
  /**
   * OPEN waits for papers, READY for somebody who prepares an answer, PREPARED for who decides,
   * HALF_DECIDED for the second one. CLOSED: found, or taken back.
   */
  status: ClaimStatus;
  /**
   * Told At
   * @format date-time
   */
  told_at: string;
  /** Tracking Number */
  tracking_number: string | null;
  /** Version */
  version: number;
  /**
   * Wall At
   * The last day to pay it, if it is paid.
   * @format date-time
   */
  wall_at: string;
}

/** OwnClaimPage */
export interface OwnClaimPage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: OwnClaimItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** OwnClaimView */
export interface OwnClaimView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Can Object */
  can_object: boolean;
  /** Currency */
  currency: string;
  /** Decide By */
  decide_by: string | null;
  /** Decided At */
  decided_at: string | null;
  /** Declared Value */
  declared_value: string | null;
  /**
   * Goods
   * Set once it is decided.
   */
  goods: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  kind: ClaimKind;
  /** Limit At Booking */
  limit_at_booking: string | null;
  not_paid: NotPaid | null;
  /** Paid */
  paid: PaidPart[];
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
  /** Pay By */
  pay_by: string | null;
  /** Price */
  price: string | null;
  /** Reason */
  reason: string | null;
  /**
   * OPEN waits for papers, READY for somebody who prepares an answer, PREPARED for who decides,
   * HALF_DECIDED for the second one. CLOSED: found, or taken back.
   */
  status: ClaimStatus;
  /**
   * Told At
   * @format date-time
   */
  told_at: string;
  /** Tracking Number */
  tracking_number: string | null;
  /** Version */
  version: number;
  /**
   * Wall At
   * The last day to pay it, if it is paid.
   * @format date-time
   */
  wall_at: string;
}

/** PaidPart */
export interface PaidPart {
  /** By Name */
  by_name: string | null;
  /**
   * Paid At
   * @format date-time
   */
  paid_at: string;
  /** What is paid. PRICE is all that the seller paid for the parcel. */
  part: Part;
  /** Reference */
  reference: string;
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

/**
 * PaperItem
 * `number` is cut to its end for a place and for a rider. `GET /compliance-papers/{id}` has
 * it in full.
 */
export interface PaperItem {
  /**
   * Added By
   * @format uuid
   */
  added_by: string;
  /** Checked At */
  checked_at: string | null;
  /** Checked By */
  checked_by: string | null;
  checked_how: CheckedHow | null;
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
  /** Issuer */
  issuer: string;
  kind: PaperKind;
  /** Last Confirmed At */
  last_confirmed_at: string | null;
  /** Number */
  number: string;
  /**
   * Owner Id
   * Who sees to it that a new one comes in time.
   * @format uuid
   */
  owner_id: string;
  status: PaperStatus;
  /**
   * Subject Id
   * @format uuid
   */
  subject_id: string;
  subject_kind: SubjectKind;
  /**
   * Valid From
   * @format date
   */
  valid_from: string;
  /**
   * Valid To
   * @format date
   */
  valid_to: string;
  /** Version */
  version: number;
}

/** PaperPage */
export interface PaperPage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: PaperItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** PaperView */
export interface PaperView {
  /**
   * Added By
   * @format uuid
   */
  added_by: string;
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Checked At */
  checked_at: string | null;
  /** Checked By */
  checked_by: string | null;
  checked_how: CheckedHow | null;
  /** Covers Delivery */
  covers_delivery: boolean | null;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** End Reason */
  end_reason: string | null;
  /** Ended At */
  ended_at: string | null;
  /** Ended By */
  ended_by: string | null;
  /** File Reference */
  file_reference: string;
  /** Holder Name */
  holder_name: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Issuer */
  issuer: string;
  kind: PaperKind;
  /** Last Confirmed At */
  last_confirmed_at: string | null;
  /** Licence Classes */
  licence_classes: LicenceClass[];
  /** Number */
  number: string;
  /**
   * Owner Id
   * Who sees to it that a new one comes in time.
   * @format uuid
   */
  owner_id: string;
  status: PaperStatus;
  /**
   * Subject Id
   * @format uuid
   */
  subject_id: string;
  subject_kind: SubjectKind;
  /**
   * Valid From
   * @format date
   */
  valid_from: string;
  /**
   * Valid To
   * @format date
   */
  valid_to: string;
  vehicle_kind: VehicleKind | null;
  /** Vehicle Registration */
  vehicle_registration: string | null;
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
    | "DISPOSED"
    | "SEIZED";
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
    | "DISPOSED"
    | "SEIZED";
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
  /**
   * Buyer May Object Until
   * Somebody else wrote the refusal down, and the buyer was told that they can object until then. Nobody can send it back before.
   */
  buyer_may_object_until: string | null;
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
  /**
   * Carriers
   * Who carries it, and under which courier licence. Empty on a parcel booked before this was kept.
   */
  carriers: CarrierView[];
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
  /**
   * Is Discreet
   * The recipient reads who sent it and what it is only with the phone in hand.
   */
  is_discreet: boolean;
  /** As the quote said. Null on a parcel booked before this was kept. */
  liability_cap: AppFeaturesParcelsRouterViewsLiabilityCap | null;
  /**
   * On Hold
   * It does not move for now, and we do not say why. Its recipient loses no time by it. Our own staff find the reason at `/holds?parcel_id=`.
   */
  on_hold: boolean;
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
  /**
   * Refusal In Doubt
   * Nobody knows yet whether it is true: the rider's phone did not show it, or the recipient denies it. It goes nowhere until our staff have decided.
   */
  refusal_in_doubt: boolean;
  /** Refusal Reason */
  refusal_reason:
    | "NOT_ORDERED"
    | "DAMAGED"
    | "CHANGED_MIND"
    | "NOT_SAID"
    | null;
  /**
   * Refused At
   * The recipient did not take it. With a reason and without a doubt, it goes back by itself.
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
    | "DISPOSED"
    | "SEIZED";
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

/** PayToView */
export interface PayToView {
  /** Ends In */
  ends_in: string;
  /** Kind */
  kind: "TILL" | "POCHI";
  /**
   * Name
   * As the seller typed it. Nobody checked it.
   */
  name: string | null;
  /**
   * Number
   * Empty for Pochi la Biashara, which is a phone number: whoever has the parcel shows it.
   */
  number: string | null;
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
   * Said Paid At
   * When the buyer said that they paid, at the counter or on their own page. Set while the seller has not answered.
   */
  said_paid_at: string | null;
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

/** PreferencesView */
export interface PreferencesView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Can Be Stopped */
  can_be_stopped: string[];
  /** Language */
  language: "en" | "sw";
  /** Saved At */
  saved_at: string | null;
  /** Stopped */
  stopped: string[];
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
 * Proposal
 * What it was worth by the papers, or why it is not paid. The amounts follow from that and
 * from what was agreed at booking.
 */
export interface Proposal {
  /** Carrier Terms */
  carrier_terms?: string | null;
  /**
   * Evidence
   * Where it is kept. Needed for `no_limit`, `refused_goods` and `false_contents`. The seller does not read this.
   */
  evidence?: string | null;
  no_limit?: NoLimit | null;
  not_paid?: NotPaid | null;
  /** Proven */
  proven: number | string;
  /**
   * Reason
   * The seller reads this.
   * @minLength 3
   * @maxLength 2000
   */
  reason: string;
  /** Whose terms decide: the carrier's come first. */
  terms_of: TermsOf;
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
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
  /** Carriers */
  carriers: CarrierItem[];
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
 * ReceiptView
 * That a parcel was handed over, for a claim or a court. It does not say that the goods were
 * right or whole.
 */
export interface ReceiptView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * At
   * @format date-time
   */
  at: string;
  /** Clock In Doubt */
  clock_in_doubt: boolean;
  /** Correction Id */
  correction_id: string | null;
  /**
   * From Id
   * @format uuid
   */
  from_id: string;
  /** From Kind */
  from_kind: string;
  /**
   * Given By
   * The place. Empty for a rider, who is a person.
   */
  given_by: string | null;
  /**
   * CODE: the right code was checked, also when the parcel was not on record there and support
   * accepted it later. OLD_CODE: a shop without network took one that had been replaced. TWO_PEOPLE:
   * support accepted it without a right code. WRITTEN_LATER: no device recorded it, and two people
   * wrote it down.
   */
  how: GivenOutHow;
  /**
   * Id Seen
   * Whether they showed an ID. Empty when nobody was asked, which is not a no.
   */
  id_seen: boolean | null;
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
  /**
   * Recorded At
   * @format date-time
   */
  recorded_at: string;
  /**
   * Taken By
   * Who collected it, as the staff said. `NAMED` is whom the recipient let collect. Staff are asked only when somebody was named, so this is often empty. Empty is no answer: do not read it as the recipient.
   */
  taken_by: "RECIPIENT" | "NAMED" | "OTHER" | null;
  /** To Kind */
  to_kind: "RECIPIENT" | "SELLER";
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

/** RefusalView */
export interface RefusalView {
  /**
   * At
   * @format date-time
   */
  at: string;
  /**
   * By Themselves
   * False when whoever holds the parcel wrote it.
   */
  by_themselves: boolean;
}

/** RefusedBecause */
export interface RefusedBecause {
  /** Reason */
  reason: "NOT_ORDERED" | "CHANGED_MIND";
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
  contains: (
    | "CASH"
    | "MEDICINES"
    | "ALCOHOL"
    | "TOBACCO"
    | "PERISHABLES"
    | "WEAPONS"
    | "ILLEGAL_DRUGS"
    | "EXPLOSIVES"
    | "POISONS"
    | "LIVE_ANIMALS"
    | "WILDLIFE_GOODS"
    | "COUNTERFEITS"
    | "JEWELLERY"
    | "IDENTITY_AND_CARDS"
    | "LOOSE_BATTERIES"
    | "BARE_BLADES"
  )[];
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
  categories: (
    | "CASH"
    | "MEDICINES"
    | "ALCOHOL"
    | "TOBACCO"
    | "PERISHABLES"
    | "WEAPONS"
    | "ILLEGAL_DRUGS"
    | "EXPLOSIVES"
    | "POISONS"
    | "LIVE_ANIMALS"
    | "WILDLIFE_GOODS"
    | "COUNTERFEITS"
    | "JEWELLERY"
    | "IDENTITY_AND_CARDS"
    | "LOOSE_BATTERIES"
    | "BARE_BLADES"
  )[];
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

/**
 * ReportNumberView
 * Staff have it. Nobody has decided anything yet.
 */
export interface ReportNumberView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Number
   * To quote to support. The same while the case is open.
   */
  number: string;
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
}

/** ReportRequest */
export interface ReportRequest {
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
  /** What the people of a shop say about a parcel. NOT_FOUND is one they should have. */
  what: Said;
  /** Words */
  words?: string | null;
}

/** ReportedEventView */
export interface ReportedEventView {
  /**
   * Device Id
   * @format uuid
   */
  device_id: string;
  /**
   * Facts
   * What the device said. `position` is there for as long as it is kept.
   */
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
  /**
   * Position Is Gone
   * The device said where it was, and the exact position is deleted by now or never came.
   */
  position_is_gone: boolean;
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
  /** accepted applies the refused event now, rejected leaves the chain as it is. resumed lets goods that were put back be handed over again, and sent_back sends them to their seller. A refusal in doubt is `resumed` when the recipient wants the parcel, and sent_back when it was true. noted ends anything else, such as a quarantined event. settled is what the server writes when nothing is left to decide. */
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

/** RouteItem */
export interface RouteItem {
  because: Failure | null;
  /** Delivered */
  delivered: number;
  /** Handed Over */
  handed_over: number;
  /**
   * Is Distrusted
   * Few of its messages arrive, so it goes last.
   */
  is_distrusted: boolean;
  /** Is Resting */
  is_resting: boolean;
  /** No Report */
  no_report: number;
  /** Not Delivered */
  not_delivered: number;
  /** Provider */
  provider: string;
  /** Refused */
  refused: number;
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
  /**
   * Outcome
   * DUPLICATE for an event the server had already: `POST /device-outcomes` says what became of it.
   */
  outcome:
    | "RECEIVED"
    | "APPLIED"
    | "DUPLICATE"
    | "PENDING"
    | "CONFLICT"
    | "QUARANTINED"
    | "RESOLVED";
  /** Reason */
  reason:
    | "MALFORMED"
    | "BAD_SIGNATURE"
    | "BROKEN_CHAIN"
    | "SEQUENCE_REUSED"
    | "REVOKED_DEVICE"
    | "DEVICE_NOT_ACTIVE"
    | "WRONG_DEVICE"
    | "BAD_TIME"
    | "BAD_GRANT"
    | "GRANT_REUSED"
    | "AFTER_TERMINAL"
    | "WRONG_STATE"
    | "NOT_HOLDER"
    | "UNKNOWN_PARCEL"
    | "WAITING_FOR_HOLDER"
    | "GAP_CLOSED"
    | "TOO_FAR_AHEAD"
    | null;
  /** Sequence */
  sequence: number | null;
}

/** SentItem */
export interface SentItem {
  /**
   * At
   * @format date-time
   */
  at: string;
  /** Kind */
  kind: string;
}

/** SentLink */
export interface SentLink {
  /**
   * Link Token
   * @format password
   * @minLength 20
   * @maxLength 100
   */
  link_token: string;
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

/** SentView */
export interface SentView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Items
   * The newest 20 to the number the parcel has now.
   */
  items: SentItem[];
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

/** ShelfRequest */
export interface ShelfRequest {
  /**
   * Shelf
   * As the shop calls it. Null when it is on none.
   */
  shelf: string | null;
}

/** ShelfView */
export interface ShelfView {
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
  /** Shelf */
  shelf: string | null;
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

/** SpotView */
export interface SpotView {
  /** Area */
  area: string;
  /** Name */
  name: string;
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

/** Step */
export interface Step {
  /**
   * Note
   * @minLength 3
   * @maxLength 2000
   */
  note: string;
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** StepView */
export interface StepView {
  /**
   * At
   * @format date-time
   */
  at: string;
  /**
   * Is Confirmed
   * False when only one side has told us so far.
   */
  is_confirmed: boolean;
  /** Kind */
  kind:
    | "BOOKED"
    | "COLLECTED"
    | "AT_HUB"
    | "LEFT_FOR"
    | "AT_POINT"
    | "WITH_RIDER"
    | "TRIED"
    | "REFUSED"
    | "REFUSAL_DENIED"
    | "REFUSAL_TRUE"
    | "WANTED_AFTER_ALL"
    | "HANDED_OVER"
    | "REPORTED"
    | "TIME_ENDED"
    | "LEFT_FOR_SELLER"
    | "BACK_WITH_SELLER"
    | "IN_CUSTODY"
    | "CANCELLED"
    | "LOST"
    | "DAMAGED"
    | "DISPOSED";
  spot: SpotView | null;
}

/**
 * SummaryView
 * For the morning page. `slow` counts the messages that were not there within ten minutes,
 * out of the `judged` ones that are older than that.
 */
export interface SummaryView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Asked For */
  asked_for: number;
  /** Delivered */
  delivered: number;
  /**
   * Has A Provider
   * False when this server was given none: then nothing is sent and no report is taken.
   */
  has_a_provider: boolean;
  /** Judged */
  judged: number;
  /** Not Delivered */
  not_delivered: number;
  /** Nothing Gets Out Since */
  nothing_gets_out_since: string | null;
  /** Routes */
  routes: RouteItem[];
  /**
   * Since
   * @format date-time
   */
  since: string;
  /** Slow */
  slow: number;
  /** Support Phone Is Set */
  support_phone_is_set: boolean;
  /** Unknown */
  unknown: number;
  /** Waiting */
  waiting: number;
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

/** TermsItem */
export interface TermsItem {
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
  /** Number */
  number: number | null;
  /** Published At */
  published_at: string | null;
  /** Published By Name */
  published_by_name: string | null;
  /** Starts At */
  starts_at: string | null;
  status: TermsStatus;
  /** Version */
  version: number;
  /** Wanted Start */
  wanted_start: string | null;
  /** What Changed */
  what_changed: string;
  /** Withdrawn At */
  withdrawn_at: string | null;
  /** Written By Name */
  written_by_name: string | null;
}

/** TermsPage */
export interface TermsPage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: TermsItem[];
  /** Next Cursor */
  next_cursor: string | null;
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

/**
 * TermsShownView
 * `text` is plain text: show it as it is, and never as HTML. Send `digest` back to agree.
 */
export interface TermsShownView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Digest */
  digest: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  language: Language;
  /** Number */
  number: number;
  /**
   * Starts At
   * @format date-time
   */
  starts_at: string;
  /** Text */
  text: string;
  /** What Changed */
  what_changed: string;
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

/** TermsView */
export interface TermsView {
  /** Approved Reference */
  approved_reference: string;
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
   * Id
   * @format uuid
   */
  id: string;
  /** Number */
  number: number | null;
  /** Published At */
  published_at: string | null;
  /** Published By Name */
  published_by_name: string | null;
  /** Starts At */
  starts_at: string | null;
  status: TermsStatus;
  /** Text En */
  text_en: string;
  /** Text Sw */
  text_sw: string;
  /** Version */
  version: number;
  /** Wanted Start */
  wanted_start: string | null;
  /** What Changed */
  what_changed: string;
  /** Withdrawn At */
  withdrawn_at: string | null;
  /** Written By Name */
  written_by_name: string | null;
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

/** ToldClaim */
export interface ToldClaim {
  kind: ClaimKind;
  /**
   * Note
   * What happened. No codes and no phone numbers.
   * @minLength 3
   * @maxLength 2000
   */
  note: string;
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
  /** Side */
  side: "seller" | "buyer";
}

/** ToldObjection */
export interface ToldObjection {
  /**
   * Note
   * @minLength 3
   * @maxLength 2000
   */
  note: string;
  /** Side */
  side: "seller" | "buyer";
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** VisitDecision */
export interface VisitDecision {
  /** Pay */
  pay: "DUE" | "NOT_DUE";
  /**
   * Reason
   * @minLength 3
   * @maxLength 1000
   * @pattern \S
   */
  reason: string;
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
  /**
   * Was There
   * False gives the recipient the try back. It is then not paid.
   * @default true
   */
  was_there?: boolean;
}

/**
 * VisitItem
 * What a rider's phone told of a stop where nobody took the parcel. Times, wait, calls and
 * distance are as the phone said, unless the server could measure the distance itself.
 */
export interface VisitItem {
  /** Accuracy M */
  accuracy_m: number | null;
  /**
   * Arrived At
   * Null when the phone's clock said something that cannot be true.
   */
  arrived_at: string | null;
  /**
   * Call Results
   * What the rider said about each call. The app only opens the dialler.
   */
  call_results: ("CONNECTED" | "NO_ANSWER" | "OFF" | "DIALLER")[];
  /** Calls */
  calls: number | null;
  /**
   * Created At
   * When the server heard of it.
   * @format date-time
   */
  created_at: string;
  /** Decided At */
  decided_at: string | null;
  /** Decided Because */
  decided_because: string | null;
  /**
   * Distance M
   * From the place on the map. Null when not known.
   */
  distance_m: number | null;
  /**
   * Ended At
   * @format date-time
   */
  ended_at: string;
  /** Evidence */
  evidence: Evidence[];
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Left Because */
  left_because: "RAIN" | "LATE" | "OTHER" | null;
  /**
   * Missing
   * Why it is not simply due. `HANDED_ON`: somebody else had the parcel by then. `ONE_STOP`: another visit of the same rider at the same time is paid already, and nobody can tell from a map whether both were one stop.
   */
  missing:
    | (
        | "LEFT_EARLY"
        | "NO_CLAIM"
        | "NOT_SAID"
        | "WAIT"
        | "CALLS"
        | "FAR"
        | "HANDED_ON"
        | "ONE_STOP"
      )[]
    | null;
  /**
   * Paid With
   * The visit that is paid for this one too.
   */
  paid_with: string | null;
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
  /** `LOOK` waits for a person. `WITH_ANOTHER` is paid with a visit for the same parcel just before or after it, `WITH_STOP` with another parcel of the same stop. Not shown to the seller. Never an amount. */
  pay: Pay | null;
  /** Reason */
  reason:
    | "NOT_FOUND"
    | "NOT_ANSWERING"
    | "REFUSED"
    | "UNSAFE"
    | "CLOSED"
    | "PAYMENT_NOT_ANSWERED"
    | "LEFT_EARLY";
  /**
   * Rider Id
   * Not shown to the seller.
   */
  rider_id: string | null;
  /** `USED` and `KEPT` count for themselves. `SAME_VISIT` came right after another. `NOT_COUNTED` was no visit to a door, or came after the end. */
  tries: Tries;
  /** Version */
  version: number;
  /**
   * Visit Id
   * The same for every parcel of one stop. Null from an earlier app.
   */
  visit_id: string | null;
  /** Waited Ms */
  waited_ms: number | null;
}

/** VisitPage */
export interface VisitPage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: VisitItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/**
 * VisitTermsView
 * What a rider does before they leave, so that nobody has to ask afterwards.
 */
export interface VisitTermsView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Calls */
  calls: number;
  /** Near M */
  near_m: number;
  /** Seller Answer Ms */
  seller_answer_ms: number;
  /** Wait Ms */
  wait_ms: number;
}

/** VisitView */
export interface VisitView {
  /** Accuracy M */
  accuracy_m: number | null;
  /**
   * Arrived At
   * Null when the phone's clock said something that cannot be true.
   */
  arrived_at: string | null;
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Call Results
   * What the rider said about each call. The app only opens the dialler.
   */
  call_results: ("CONNECTED" | "NO_ANSWER" | "OFF" | "DIALLER")[];
  /** Calls */
  calls: number | null;
  /**
   * Created At
   * When the server heard of it.
   * @format date-time
   */
  created_at: string;
  /** Decided At */
  decided_at: string | null;
  /** Decided Because */
  decided_because: string | null;
  /**
   * Distance M
   * From the place on the map. Null when not known.
   */
  distance_m: number | null;
  /**
   * Ended At
   * @format date-time
   */
  ended_at: string;
  /** Evidence */
  evidence: Evidence[];
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Left Because */
  left_because: "RAIN" | "LATE" | "OTHER" | null;
  /**
   * Missing
   * Why it is not simply due. `HANDED_ON`: somebody else had the parcel by then. `ONE_STOP`: another visit of the same rider at the same time is paid already, and nobody can tell from a map whether both were one stop.
   */
  missing:
    | (
        | "LEFT_EARLY"
        | "NO_CLAIM"
        | "NOT_SAID"
        | "WAIT"
        | "CALLS"
        | "FAR"
        | "HANDED_ON"
        | "ONE_STOP"
      )[]
    | null;
  /**
   * Paid With
   * The visit that is paid for this one too.
   */
  paid_with: string | null;
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
  /** `LOOK` waits for a person. `WITH_ANOTHER` is paid with a visit for the same parcel just before or after it, `WITH_STOP` with another parcel of the same stop. Not shown to the seller. Never an amount. */
  pay: Pay | null;
  /** Reason */
  reason:
    | "NOT_FOUND"
    | "NOT_ANSWERING"
    | "REFUSED"
    | "UNSAFE"
    | "CLOSED"
    | "PAYMENT_NOT_ANSWERED"
    | "LEFT_EARLY";
  /**
   * Rider Id
   * Not shown to the seller.
   */
  rider_id: string | null;
  /** `USED` and `KEPT` count for themselves. `SAME_VISIT` came right after another. `NOT_COUNTED` was no visit to a door, or came after the end. */
  tries: Tries;
  /** Version */
  version: number;
  /**
   * Visit Id
   * The same for every parcel of one stop. Null from an earlier app.
   */
  visit_id: string | null;
  /** Waited Ms */
  waited_ms: number | null;
}

/** WaitView */
export interface WaitView {
  /**
   * Days Left
   * What is left of the time that stands still.
   */
  days_left: number | null;
  /**
   * Until
   * Empty while the time stands still.
   */
  until: string | null;
}

/** WaitingPlaceView */
export interface WaitingPlaceView {
  /** Area */
  area: string;
  /**
   * Days
   * Two weeks from today on.
   */
  days: DayView[];
  /**
   * Gives Out
   * False while no parcel can be collected there.
   */
  gives_out: boolean;
  /**
   * Is Silent
   * Nobody heard from it although it was open for hours, so the news may be old.
   */
  is_silent: boolean;
  /** Landmark */
  landmark: string | null;
  /** Last Heard At */
  last_heard_at: string | null;
  /** Name */
  name: string;
  /** Out Since */
  out_since: string | null;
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

/** WhoeverView */
export interface WhoeverView {
  /** First Name */
  first_name: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
}

/** ClaimView */
export interface AppFeaturesBuyersRouterClaimView {
  /**
   * At
   * @format date-time
   */
  at: string;
  /**
   * Remind At
   * @format date-time
   */
  remind_at: string;
  /**
   * Seller Asked At
   * Empty while nobody was reached.
   */
  seller_asked_at: string | null;
  /** Seller Reminded At */
  seller_reminded_at: string | null;
  /**
   * Support Asks At
   * @format date-time
   */
  support_asks_at: string;
  /**
   * Wait Ended At
   * The days count again since then.
   */
  wait_ended_at: string | null;
  /**
   * Wait Until
   * Then they wait or go, and the days stand still.
   * @format date-time
   */
  wait_until: string;
}

/** CollectorView */
export interface AppFeaturesBuyersRouterCollectorView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Can Be Named */
  can_be_named: boolean;
  /**
   * Code Was Replaced
   * With `removed_at`. When false the one who was named may still know the code.
   */
  code_was_replaced: boolean;
  /** Name */
  name: string | null;
  /** Removed At */
  removed_at: string | null;
  /** Since */
  since: string | null;
}

/** PaymentView */
export interface AppFeaturesBuyersRouterPaymentView {
  /** Amount */
  amount: string;
  /** Answered At */
  answered_at: string | null;
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** While the seller has not answered. */
  claim: AppFeaturesBuyersRouterClaimView | null;
  /** Currency */
  currency: string;
  /** May Say Paid */
  may_say_paid: boolean;
  /** The parcel never came to them, and the seller may have the money. */
  money_back: MoneyBackView | null;
  /**
   * Name Withheld
   * `pay_to` would name a seller who asked for no names. It comes once the phone was checked, and the counter shows it to whoever pays.
   */
  name_withheld: boolean;
  /** Only `now`, and not once they said they paid. */
  pay_to: PayToView | null;
  /** Status */
  status: "EXPECTED" | "CLAIMED_PAID" | "CONFIRMED" | "DISPUTED" | "WAIVED";
  /**
   * When
   * `now` while the parcel can be given to them.
   */
  when: "not_yet" | "now" | "over";
}

/** StandingView */
export interface AppFeaturesBuyersRouterStandingView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Holds The Phone
   * They typed a code we sent to it, so they may decide about the parcel.
   */
  holds_the_phone: boolean;
  /**
   * Standing
   * `link` sees that a parcel exists, `reader` may read, `owner` gave the digits.
   */
  standing: "nobody" | "link" | "reader" | "owner";
}

/** HoldItem */
export interface AppFeaturesCapacityRouterHoldItem {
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
export interface AppFeaturesCapacityRouterHoldPage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: AppFeaturesCapacityRouterHoldItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** ClaimView */
export interface AppFeaturesClaimsRouterClaimView {
  /**
   * Alarm At
   * @format date-time
   */
  alarm_at: string;
  /**
   * Who had it when it went wrong, by the record. Empty and `is_disputed` while somebody
   * objects: then nobody is charged.
   */
  answers: AnswersFor;
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Buyer Told
   * Tell them that the seller is paid and not they, and that we do not hold their money: they ask the seller for it.
   */
  buyer_told: boolean;
  /** Carrier Terms */
  carrier_terms: string | null;
  /** Counts As Lost */
  counts_as_lost: boolean;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Currency */
  currency: string;
  /** Decide By */
  decide_by: string | null;
  /** Decided At */
  decided_at: string | null;
  /** Decided By Name */
  decided_by_name: string | null;
  /** Declared Value */
  declared_value: string | null;
  /** Due At */
  due_at: string | null;
  /** Earlier Of Recipient */
  earlier_of_recipient: number;
  /**
   * Earlier Of Seller
   * Claims in 180 days. A sign, not a reason.
   */
  earlier_of_seller: number;
  /** Evidence */
  evidence: string | null;
  /** Goods */
  goods: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Incident Id */
  incident_id: string | null;
  /**
   * Is In Doubt
   * On hold or objected to. Nothing is paid until then.
   */
  is_in_doubt: boolean;
  /** Is Owners Matter */
  is_owners_matter: boolean;
  /**
   * Is Sealed
   * Nobody looked inside before it left.
   */
  is_sealed: boolean;
  kind: ClaimKind;
  /** Last Record At */
  last_record_at: string | null;
  /** Limit At Booking */
  limit_at_booking: string | null;
  look_because: LookBecause | null;
  no_limit: NoLimit | null;
  not_paid: NotPaid | null;
  /** Notes */
  notes: AppFeaturesClaimsRouterNoteView[];
  /**
   * Organisation Id
   * @format uuid
   */
  organisation_id: string;
  /** Paid */
  paid: PaidPart[];
  /** Papers At */
  papers_at: string | null;
  /**
   * Parcel Id
   * @format uuid
   */
  parcel_id: string;
  /** Pay By */
  pay_by: string | null;
  /** Prepared By Name */
  prepared_by_name: string | null;
  /** Price */
  price: string | null;
  /** Price Paid */
  price_paid: string;
  /** Proven Value */
  proven_value: string | null;
  /** Reason */
  reason: string | null;
  /** Second By Name */
  second_by_name: string | null;
  /**
   * OPEN waits for papers, READY for somebody who prepares an answer, PREPARED for who decides,
   * HALF_DECIDED for the second one. CLOSED: found, or taken back.
   */
  status: ClaimStatus;
  /** Terms Id */
  terms_id: string | null;
  terms_of: TermsOf | null;
  /**
   * Told At
   * @format date-time
   */
  told_at: string;
  /** Who says that something is wrong. SYSTEM: nothing was heard of the parcel for too long. */
  told_by: Side;
  /** Tracking Number */
  tracking_number: string | null;
  /** Version */
  version: number;
  /**
   * Wall At
   * @format date-time
   */
  wall_at: string;
}

/** NoteView */
export interface AppFeaturesClaimsRouterNoteView {
  /**
   * At
   * @format date-time
   */
  at: string;
  /** By */
  by: string | null;
  /** By Name */
  by_name: string | null;
  side: Side | null;
  step: ClaimStep;
  /** Text */
  text: string | null;
}

/**
 * CollectorView
 * Whom the buyer lets collect. The code is what opens the parcel, whoever brings it, and the
 * buyer may still come themselves. The place compares the name with an ID and writes no number
 * of it down.
 */
export interface AppFeaturesCounterRouterCollectorView {
  /** Name */
  name: string;
  /**
   * Since
   * @format date-time
   */
  since: string;
}

/** HoldItem */
export interface AppFeaturesHoldsRouterHoldItem {
  /** Agreed By */
  agreed_by: string | null;
  /** Agreed By Name */
  agreed_by_name: string | null;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /**
   * Due At
   * By when somebody has to agree, or to look again. Nothing ends by itself.
   * @format date-time
   */
  due_at: string;
  /** Ended At */
  ended_at: string | null;
  /** Ended By */
  ended_by: string | null;
  /** Ended By Name */
  ended_by_name: string | null;
  grounds: Grounds;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** In Force Since */
  in_force_since: string | null;
  /**
   * Placed By
   * @format uuid
   */
  placed_by: string;
  /** Placed By Name */
  placed_by_name: string | null;
  /** PLACE is what lies there. EVERYTHING is every parcel of everybody. */
  scope: HoldScope;
  /** `asked` stops nothing yet. `placed` stops one parcel and waits for its second person. `handed_over`: an authority has it, and nobody was told. */
  status: HoldStatus;
  /**
   * Subject
   * A tracking number, or a name.
   */
  subject: string | null;
  /** Subject Id */
  subject_id: string | null;
  /** Version */
  version: number;
  /** How somebody asked to end it, or how it ended. */
  way_out: WayOut | null;
  /** Way Out Asked By */
  way_out_asked_by: string | null;
  /** Way Out Asked By Name */
  way_out_asked_by_name: string | null;
}

/** HoldPage */
export interface AppFeaturesHoldsRouterHoldPage {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: AppFeaturesHoldsRouterHoldItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** NoteView */
export interface AppFeaturesHoldsRouterNoteView {
  /**
   * At
   * @format date-time
   */
  at: string;
  /**
   * By
   * @format uuid
   */
  by: string;
  /** By Name */
  by_name: string | null;
  step: HoldStep;
  /** Text */
  text: string;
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

/** PaymentView */
export interface AppFeaturesPayOnDeliveryRouterPaymentView {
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

/** LiabilityCap */
export interface AppFeaturesPricingRouterLiabilityCap {
  /** Amount */
  amount: string;
  /** Currency */
  currency: string;
}

/** StandingView */
export interface AppFeaturesTermsRouterStandingView {
  /** Agreed */
  agreed: boolean;
  /** Agreed To Coming */
  agreed_to_coming: boolean;
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Coming
   * These come next, and can be agreed to already.
   */
  coming: string | null;
  /**
   * In Force
   * Empty while there are none, and nobody can book.
   */
  in_force: string | null;
  /** Starts At */
  starts_at: string | null;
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

export namespace Claims {
  /**
   * No description
   * @tags claims
   * @name ListClaimsClaimsGet
   * @summary List Claims
   * @request GET:/claims
   * @secure
   */
  export namespace ListClaimsClaimsGet {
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
      status?: ClaimStatus | null;
      /** Parcel Id */
      parcel_id?: string | null;
      /** Incident Id */
      incident_id?: string | null;
      /**
       * Overdue
       * @default false
       */
      overdue?: boolean;
      /**
       * Wants A Look
       * @default false
       */
      wants_a_look?: boolean;
    };
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = ClaimPage;
  }

  /**
   * @description What a seller or a buyer told us. One parcel has one claim, whoever tells of it.
   * @tags claims
   * @name TellClaimClaimsPost
   * @summary Tell Claim
   * @request POST:/claims
   * @secure
   */
  export namespace TellClaimClaimsPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = ToldClaim;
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
    export type ResponseBody = AppFeaturesClaimsRouterClaimView;
  }

  /**
   * @description One robbery or accident with several parcels. Each has a claim of its own, found again at `GET /claims?incident_id=`.
   * @tags claims
   * @name TellIncidentClaimsIncidentPost
   * @summary Tell Incident
   * @request POST:/claims/incident
   * @secure
   */
  export namespace TellIncidentClaimsIncidentPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = Incident;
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
    export type ResponseBody = IncidentView;
  }

  /**
   * No description
   * @tags claims
   * @name ReadClaimClaimsClaimIdGet
   * @summary Read Claim
   * @request GET:/claims/{claim_id}
   * @secure
   */
  export namespace ReadClaimClaimsClaimIdGet {
    export type RequestParams = {
      /**
       * Claim Id
       * @format uuid
       */
      claimId: string;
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
    export type ResponseBody = AppFeaturesClaimsRouterClaimView;
  }

  /**
   * @description It was found, or whoever told us takes it back. Telling again opens it again.
   * @tags claims
   * @name CloseClaimClaimsClaimIdClosePost
   * @summary Close Claim
   * @request POST:/claims/{claim_id}/close
   * @secure
   */
  export namespace CloseClaimClaimsClaimIdClosePost {
    export type RequestParams = {
      /**
       * Claim Id
       * @format uuid
       */
      claimId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = Step;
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
    export type ResponseBody = AppFeaturesClaimsRouterClaimView;
  }

  /**
   * @description Agrees to exactly what was prepared, signed in just now. Finance, or for `is_owners_matter` two of finance or operations. `parcel_on_hold` while the parcel may not move.
   * @tags claims
   * @name DecideClaimClaimsClaimIdDecidePost
   * @summary Decide Claim
   * @request POST:/claims/{claim_id}/decide
   * @secure
   */
  export namespace DecideClaimClaimsClaimIdDecidePost {
    export type RequestParams = {
      /**
       * Claim Id
       * @format uuid
       */
      claimId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = Step;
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
    export type ResponseBody = AppFeaturesClaimsRouterClaimView;
  }

  /**
   * @description Ends `look_because`, by somebody who neither decided nor paid it.
   * @tags claims
   * @name LookedAtClaimClaimsClaimIdLookedPost
   * @summary Looked At Claim
   * @request POST:/claims/{claim_id}/looked
   * @secure
   */
  export namespace LookedAtClaimClaimsClaimIdLookedPost {
    export type RequestParams = {
      /**
       * Claim Id
       * @format uuid
       */
      claimId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = Step;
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
    export type ResponseBody = AppFeaturesClaimsRouterClaimView;
  }

  /**
   * @description What a seller or a buyer told us about our answer.
   * @tags claims
   * @name WriteObjectionDownClaimsClaimIdObjectionPost
   * @summary Write Objection Down
   * @request POST:/claims/{claim_id}/objection
   * @secure
   */
  export namespace WriteObjectionDownClaimsClaimIdObjectionPost {
    export type RequestParams = {
      /**
       * Claim Id
       * @format uuid
       */
      claimId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = ToldObjection;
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
    export type ResponseBody = AppFeaturesClaimsRouterClaimView;
  }

  /**
   * @description Paid by hand elsewhere, with the provider's reference. Never by who prepared or decided it (`other_person_pays`). `reference_used` when it paid something else, `claim_in_doubt` while the parcel is on hold or somebody objects.
   * @tags claims
   * @name WritePaymentDownClaimsClaimIdPaidPost
   * @summary Write Payment Down
   * @request POST:/claims/{claim_id}/paid
   * @secure
   */
  export namespace WritePaymentDownClaimsClaimIdPaidPost {
    export type RequestParams = {
      /**
       * Claim Id
       * @format uuid
       */
      claimId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = HandPayment;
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
    export type ResponseBody = AppFeaturesClaimsRouterClaimView;
  }

  /**
   * @description The days to decide start now.
   * @tags claims
   * @name PapersAreCompleteClaimsClaimIdPapersPost
   * @summary Papers Are Complete
   * @request POST:/claims/{claim_id}/papers
   * @secure
   */
  export namespace PapersAreCompleteClaimsClaimIdPapersPost {
    export type RequestParams = {
      /**
       * Claim Id
       * @format uuid
       */
      claimId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = Step;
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
    export type ResponseBody = AppFeaturesClaimsRouterClaimView;
  }

  /**
   * @description `evidence_needed` where people will fight about it. After an objection only by somebody who had no part before (`third_person_needed`).
   * @tags claims
   * @name PrepareAnswerClaimsClaimIdPreparePost
   * @summary Prepare Answer
   * @request POST:/claims/{claim_id}/prepare
   * @secure
   */
  export namespace PrepareAnswerClaimsClaimIdPreparePost {
    export type RequestParams = {
      /**
       * Claim Id
       * @format uuid
       */
      claimId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = Proposal;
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
    export type ResponseBody = AppFeaturesClaimsRouterClaimView;
  }

  /**
   * No description
   * @tags claims
   * @name SendAnswerBackClaimsClaimIdSendBackPost
   * @summary Send Answer Back
   * @request POST:/claims/{claim_id}/send-back
   * @secure
   */
  export namespace SendAnswerBackClaimsClaimIdSendBackPost {
    export type RequestParams = {
      /**
       * Claim Id
       * @format uuid
       */
      claimId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = Step;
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
    export type ResponseBody = AppFeaturesClaimsRouterClaimView;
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

export namespace ComplianceNeeds {
  /**
   * @description Every paper that should be on file for one place, carrier or rider. A rider who walks or cycles has `no_motor` instead of the two others. `stopped_by` says what keeps new parcels away today: papers by name, or `licence_for_this_vehicle` when the licence is for another class of vehicle than the insured one.
   * @tags compliance
   * @name ReadNeedsComplianceNeedsSubjectKindSubjectIdGet
   * @summary Read Needs
   * @request GET:/compliance-needs/{subject_kind}/{subject_id}
   * @secure
   */
  export namespace ReadNeedsComplianceNeedsSubjectKindSubjectIdGet {
    export type RequestParams = {
      subjectKind: SubjectKind;
      /**
       * Subject Id
       * @format uuid
       */
      subjectId: string;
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
    export type ResponseBody = NeedsView;
  }
}

export namespace CompliancePapers {
  /**
   * @description Newest first. `state=ending` lists what ends within `papers.tell_before_days` and has no successor, and `state=unconfirmed` the licences that nobody looked up for `papers.confirm_every_days`.
   * @tags compliance
   * @name ListPapersCompliancePapersGet
   * @summary List Papers
   * @request GET:/compliance-papers
   * @secure
   */
  export namespace ListPapersCompliancePapersGet {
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
      /** Subject Id */
      subject_id?: string | null;
      /** Subject Kind */
      subject_kind?: SubjectKind | null;
      /** Kind */
      kind?: PaperKind | null;
      /** State */
      state?: PaperState | null;
      /** Owner Id */
      owner_id?: string | null;
    };
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = PaperPage;
  }

  /**
   * @description It counts for nothing until somebody else has checked it. Refused with `other_name` when it is in another name than the subject's.
   * @tags compliance
   * @name AddPaperCompliancePapersPost
   * @summary Add Paper
   * @request POST:/compliance-papers
   * @secure
   */
  export namespace AddPaperCompliancePapersPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = NewPaper;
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
    export type ResponseBody = PaperView;
  }

  /**
   * @description With the whole number. That somebody read it is on record.
   * @tags compliance
   * @name ReadPaperCompliancePapersPaperIdGet
   * @summary Read Paper
   * @request GET:/compliance-papers/{paper_id}
   * @secure
   */
  export namespace ReadPaperCompliancePapersPaperIdGet {
    export type RequestParams = {
      /**
       * Paper Id
       * @format uuid
       */
      paperId: string;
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
    export type ResponseBody = PaperView;
  }

  /**
   * @description Never by whoever added it (`second_person_needed`). A courier licence is looked up with its issuer (`ask_the_issuer`). `number_used_elsewhere` when somebody else has a checked paper with this number.
   * @tags compliance
   * @name CheckPaperCompliancePapersPaperIdCheckPost
   * @summary Check Paper
   * @request POST:/compliance-papers/{paper_id}/check
   * @secure
   */
  export namespace CheckPaperCompliancePapersPaperIdCheckPost {
    export type RequestParams = {
      /**
       * Paper Id
       * @format uuid
       */
      paperId: string;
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
    export type ResponseBody = PaperView;
  }

  /**
   * @description Somebody looked it up again, and it is still in force.
   * @tags compliance
   * @name ConfirmPaperCompliancePapersPaperIdConfirmPost
   * @summary Confirm Paper
   * @request POST:/compliance-papers/{paper_id}/confirm
   * @secure
   */
  export namespace ConfirmPaperCompliancePapersPaperIdConfirmPost {
    export type RequestParams = {
      /**
       * Paper Id
       * @format uuid
       */
      paperId: string;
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
    export type ResponseBody = PaperView;
  }

  /**
   * No description
   * @tags compliance
   * @name GivePaperToCompliancePapersPaperIdOwnerPut
   * @summary Give Paper To
   * @request PUT:/compliance-papers/{paper_id}/owner
   * @secure
   */
  export namespace GivePaperToCompliancePapersPaperIdOwnerPut {
    export type RequestParams = {
      /**
       * Paper Id
       * @format uuid
       */
      paperId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = NewOwner;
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
    export type ResponseBody = PaperView;
  }

  /**
   * @description One that waits. Whoever added it may take it back this way.
   * @tags compliance
   * @name RefusePaperCompliancePapersPaperIdRefusePost
   * @summary Refuse Paper
   * @request POST:/compliance-papers/{paper_id}/refuse
   * @secure
   */
  export namespace RefusePaperCompliancePapersPaperIdRefusePost {
    export type RequestParams = {
      /**
       * Paper Id
       * @format uuid
       */
      paperId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = Ended;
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
    export type ResponseBody = PaperView;
  }

  /**
   * @description One that counted, and is no longer in force. One person is enough, and it stops at once. What is on its way goes on.
   * @tags compliance
   * @name WithdrawPaperCompliancePapersPaperIdWithdrawPost
   * @summary Withdraw Paper
   * @request POST:/compliance-papers/{paper_id}/withdraw
   * @secure
   */
  export namespace WithdrawPaperCompliancePapersPaperIdWithdrawPost {
    export type RequestParams = {
      /**
       * Paper Id
       * @format uuid
       */
      paperId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = Ended;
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
    export type ResponseBody = PaperView;
  }
}

export namespace CounterReports {
  /**
   * @description What shops said, in their own words, for the staff who look at the case.
   * @tags counter
   * @name ListCounterReportsCounterReportsGet
   * @summary List Counter Reports
   * @request GET:/counter-reports
   * @secure
   */
  export namespace ListCounterReportsCounterReportsGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /** Number */
      number?: string | null;
      /** Exception Id */
      exception_id?: string | null;
      /** Parcel Id */
      parcel_id?: string | null;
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
    export type ResponseBody = CounterReportPage;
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
       * Positions
       * Where the device was at events that hold a `position_hash`: `lat_e7`, `lon_e7`, `accuracy_m` and `salt`, as packages/rules/vectors/position fixes them. Kept apart from the events, and deleted after `custody.position_days`. Only for a server that names `position_hash` in `accepts`.
       * @maxItems 100
       */
      positions?: any[];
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

export namespace DeviceOutcomes {
  /**
   * @description What became of records the server has already, for those where something changed: one that waited was settled, the other side confirmed it, a person decided, or the parcel moved on. In the order of the device's log. The same record may be told twice. A phone on hold and one that was replaced or revoked are answered too: the records still say what they answer for.
   * @tags custody
   * @name TellWhatBecameDeviceOutcomesPost
   * @summary Tell What Became
   * @request POST:/device-outcomes
   */
  export namespace TellWhatBecameDeviceOutcomesPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = {
      /**
       * After
       * @min 0
       * @max 9007199254740991
       */
      after: number;
      /** Changed Since Ms */
      changed_since_ms: number | null;
      /**
       * Device Id
       * @format uuid
       */
      device_id: string;
      /**
       * Log Of
       * Whose records: its own, or those of a phone whose place it took.
       * @format uuid
       */
      log_of: string;
    };
    export type RequestHeaders = {
      /**
       * Device-Signature
       * Over 'easylocker/device-request/v1', a new line, 'outcomes', a new line and the body as it is sent, with the device's key, in lower-case hexadecimal.
       */
      "device-signature"?: string | null;
    };
    export type ResponseBody = LaterResults;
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

export namespace Holds {
  /**
   * @description Newest first. `parcel_id` lists every hold that covers this parcel: its own, its seller's, that of the place where it lies, and one on everything.
   * @tags holds
   * @name ListHoldsHoldsGet
   * @summary List Holds
   * @request GET:/holds
   * @secure
   */
  export namespace ListHoldsHoldsGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /** Parcel Id */
      parcel_id?: string | null;
      /**
       * Limit
       * @min 1
       * @max 100
       * @default 25
       */
      limit?: number;
      /** Cursor */
      cursor?: string | null;
      /** State */
      state?: HoldState | null;
      /** Scope */
      scope?: HoldScope | null;
      /** Subject Id */
      subject_id?: string | null;
    };
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = AppFeaturesHoldsRouterHoldPage;
  }

  /**
   * @description One parcel stops at once, and somebody else agrees within hours. A seller, a place or everything stops only when somebody of operations agrees. Refused with `already_on_hold`, and with `parcel_has_ended` when it has left us.
   * @tags holds
   * @name PlaceHoldHoldsPost
   * @summary Place Hold
   * @request POST:/holds
   * @secure
   */
  export namespace PlaceHoldHoldsPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = NewHold;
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
    export type ResponseBody = HoldView;
  }

  /**
   * No description
   * @tags holds
   * @name ReadHoldHoldsHoldIdGet
   * @summary Read Hold
   * @request GET:/holds/{hold_id}
   * @secure
   */
  export namespace ReadHoldHoldsHoldIdGet {
    export type RequestParams = {
      /**
       * Hold Id
       * @format uuid
       */
      holdId: string;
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
    export type ResponseBody = HoldView;
  }

  /**
   * @description The second person. For more than one parcel somebody of operations, with a sign-in of the last minutes (`proof_needed`).
   * @tags holds
   * @name AgreeToHoldHoldsHoldIdAgreePost
   * @summary Agree To Hold
   * @request POST:/holds/{hold_id}/agree
   * @secure
   */
  export namespace AgreeToHoldHoldsHoldIdAgreePost {
    export type RequestParams = {
      /**
       * Hold Id
       * @format uuid
       */
      holdId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = DecisionInput;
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
    export type ResponseBody = HoldView;
  }

  /**
   * @description The second person, of operations and with a sign-in of the last minutes. It goes on, or the parcel is recorded as with an authority, exactly as it was asked for.
   * @tags holds
   * @name AgreeWayOutHoldsHoldIdAgreeWayOutPost
   * @summary Agree Way Out
   * @request POST:/holds/{hold_id}/agree-way-out
   * @secure
   */
  export namespace AgreeWayOutHoldsHoldIdAgreeWayOutPost {
    export type RequestParams = {
      /**
       * Hold Id
       * @format uuid
       */
      holdId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = DecisionInput;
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
    export type ResponseBody = HoldView;
  }

  /**
   * @description One parcel goes to an authority. Refused without a paper and its number (`paper_needed`) and when nobody called the station (`station_not_asked`).
   * @tags holds
   * @name AskToHandOverHoldsHoldIdAskToHandOverPost
   * @summary Ask To Hand Over
   * @request POST:/holds/{hold_id}/ask-to-hand-over
   * @secure
   */
  export namespace AskToHandOverHoldsHoldIdAskToHandOverPost {
    export type RequestParams = {
      /**
       * Hold Id
       * @format uuid
       */
      holdId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = HandOverRequest;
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
    export type ResponseBody = HoldView;
  }

  /**
   * No description
   * @tags holds
   * @name AskToLiftHoldsHoldIdAskToLiftPost
   * @summary Ask To Lift
   * @request POST:/holds/{hold_id}/ask-to-lift
   * @secure
   */
  export namespace AskToLiftHoldsHoldIdAskToLiftPost {
    export type RequestParams = {
      /**
       * Hold Id
       * @format uuid
       */
      holdId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = DecisionInput;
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
    export type ResponseBody = HoldView;
  }

  /**
   * @description Before anybody agreed. Whoever stopped a parcel does not let it go again alone.
   * @tags holds
   * @name DeclineHoldHoldsHoldIdDeclinePost
   * @summary Decline Hold
   * @request POST:/holds/{hold_id}/decline
   * @secure
   */
  export namespace DeclineHoldHoldsHoldIdDeclinePost {
    export type RequestParams = {
      /**
       * Hold Id
       * @format uuid
       */
      holdId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = DecisionInput;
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
    export type ResponseBody = HoldView;
  }

  /**
   * @description Somebody looked again and says why it has to stay. It is due again after `holds.review_every_hours`.
   * @tags holds
   * @name ReviewHoldHoldsHoldIdReviewPost
   * @summary Review Hold
   * @request POST:/holds/{hold_id}/review
   * @secure
   */
  export namespace ReviewHoldHoldsHoldIdReviewPost {
    export type RequestParams = {
      /**
       * Hold Id
       * @format uuid
       */
      holdId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = DecisionInput;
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
    export type ResponseBody = HoldView;
  }

  /**
   * @description Nobody ends it for now. The hold stays.
   * @tags holds
   * @name TakeBackHoldsHoldIdTakeBackPost
   * @summary Take Back
   * @request POST:/holds/{hold_id}/take-back
   * @secure
   */
  export namespace TakeBackHoldsHoldIdTakeBackPost {
    export type RequestParams = {
      /**
       * Hold Id
       * @format uuid
       */
      holdId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = DecisionInput;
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
    export type ResponseBody = HoldView;
  }

  /**
   * @description From now on seller and recipient see that an authority has the parcel.
   * @tags holds
   * @name TellHoldsHoldIdTellPost
   * @summary Tell
   * @request POST:/holds/{hold_id}/tell
   * @secure
   */
  export namespace TellHoldsHoldIdTellPost {
    export type RequestParams = {
      /**
       * Hold Id
       * @format uuid
       */
      holdId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = DecisionInput;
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
    export type ResponseBody = HoldView;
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
    export type ResponseBody = AppFeaturesCapacityRouterHoldPage;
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
   * @description `HERE` is what the place has by the record. `EXPECTED` is on its way to be collected here, or is to be dropped off here by its seller.
   * @tags counter
   * @name ListParcelsAtPlaceLocationsLocationIdParcelsGet
   * @summary List Parcels At Place
   * @request GET:/locations/{location_id}/parcels
   * @secure
   */
  export namespace ListParcelsAtPlaceLocationsLocationIdParcelsGet {
    export type RequestParams = {
      /**
       * Location Id
       * @format uuid
       */
      locationId: string;
    };
    export type RequestQuery = {
      place: CounterPlace;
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
    export type ResponseBody = CounterParcelPage;
  }

  /**
   * @description Ends the search, and leaves the buyer enough time to come.
   * @tags counter
   * @name SayFoundLocationsLocationIdParcelsParcelIdFoundPost
   * @summary Say Found
   * @request POST:/locations/{location_id}/parcels/{parcel_id}/found
   * @secure
   */
  export namespace SayFoundLocationsLocationIdParcelsParcelIdFoundPost {
    export type RequestParams = {
      /**
       * Location Id
       * @format uuid
       */
      locationId: string;
      /**
       * Parcel Id
       * @format uuid
       */
      parcelId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = FoundRequest;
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
    export type ResponseBody = FoundView;
  }

  /**
   * @description The last word wins. It is forgotten when the parcel leaves.
   * @tags counter
   * @name PutOnShelfLocationsLocationIdParcelsParcelIdShelfPut
   * @summary Put On Shelf
   * @request PUT:/locations/{location_id}/parcels/{parcel_id}/shelf
   * @secure
   */
  export namespace PutOnShelfLocationsLocationIdParcelsParcelIdShelfPut {
    export type RequestParams = {
      /**
       * Location Id
       * @format uuid
       */
      locationId: string;
      /**
       * Parcel Id
       * @format uuid
       */
      parcelId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = ShelfRequest;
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
    export type ResponseBody = ShelfView;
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
   * @description `NOT_FOUND` is for a parcel that is here by the record. The buyer's last day waits while it is searched for. The others also reach staff after the parcel was handed over.
   * @tags counter
   * @name SaySomethingLocationsLocationIdReportsPost
   * @summary Say Something
   * @request POST:/locations/{location_id}/reports
   * @secure
   */
  export namespace SaySomethingLocationsLocationIdReportsPost {
    export type RequestParams = {
      /**
       * Location Id
       * @format uuid
       */
      locationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = ReportRequest;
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
    export type ResponseBody = ReportNumberView;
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

export namespace Messages {
  /**
   * No description
   * @tags messages
   * @name ListMessagesMessagesGet
   * @summary List Messages
   * @request GET:/messages
   * @secure
   */
  export namespace ListMessagesMessagesGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /** Status */
      status?: MessageStatus | null;
      /** Kind */
      kind?: Kind | null;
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
    export type ResponseBody = MessagePage;
  }

  /**
   * No description
   * @tags messages
   * @name SummariseMessagesMessagesSummaryGet
   * @summary Summarise Messages
   * @request GET:/messages/summary
   * @secure
   */
  export namespace SummariseMessagesMessagesSummaryGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /**
       * Hours
       * @min 1
       * @max 744
       * @default 24
       */
      hours?: number;
    };
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * X-Expected-Organisation
       * The organisation your page shows. When the person works for another one by now, the request is refused with `organisation_changed`. A write leaves no trace then, so the same idempotency key works after switching back. Send it with every request. It is not looked at where people see or change their own account, or choose an organisation.
       */
      "x-expected-organisation"?: string | null;
    };
    export type ResponseBody = SummaryView;
  }
}

export namespace MyParcel {
  /**
   * No description
   * @tags my-parcel
   * @name HowFarThisBrowserIsMyParcelGet
   * @summary How Far This Browser Is
   * @request GET:/my-parcel
   * @secure
   */
  export namespace HowFarThisBrowserIsMyParcelGet {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = AppFeaturesBuyersRouterStandingView;
  }

  /**
   * @description Before it leaves the seller. After that 409 `already_left`.
   * @tags my-parcel
   * @name SayThatItIsMineMyParcelAcceptPost
   * @summary Say That It Is Mine
   * @request POST:/my-parcel/accept
   * @secure
   */
  export namespace SayThatItIsMineMyParcelAcceptPost {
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
    export type ResponseBody = DoneView;
  }

  /**
   * @description Never the code itself. `not_needed` when nobody can be given this parcel now.
   * @tags my-parcel
   * @name WhatBecameOfMyCodeMyParcelCodeGet
   * @summary What Became Of My Code
   * @request GET:/my-parcel/code
   * @secure
   */
  export namespace WhatBecameOfMyCodeMyParcelCodeGet {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = CodeStateView;
  }

  /**
   * @description By SMS to the phone on the parcel. 409 `code_locked`, `not_there_yet` or `no_code_needed`, and 429 `asked_too_often` after 3 in an hour or 6 in a day. Within two minutes of the last one it succeeds and nothing more is sent.
   * @tags my-parcel
   * @name SendMyCodeAgainMyParcelCodePost
   * @summary Send My Code Again
   * @request POST:/my-parcel/code
   * @secure
   */
  export namespace SendMyCodeAgainMyParcelCodePost {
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
    export type ResponseBody = DoneView;
  }

  /**
   * No description
   * @tags my-parcel
   * @name WhoElseMayCollectMyParcelCollectorGet
   * @summary Who Else May Collect
   * @request GET:/my-parcel/collector
   * @secure
   */
  export namespace WhoElseMayCollectMyParcelCollectorGet {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = AppFeaturesBuyersRouterCollectorView;
  }

  /**
   * @description 409 `not_for_collecting` unless it waits at a shop or is on its way to one.
   * @tags my-parcel
   * @name LetSomebodyElseCollectMyParcelCollectorPost
   * @summary Let Somebody Else Collect
   * @request POST:/my-parcel/collector
   * @secure
   */
  export namespace LetSomebodyElseCollectMyParcelCollectorPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = CollectorName;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = DoneView;
  }

  /**
   * @description The code is replaced when it was sent already.
   * @tags my-parcel
   * @name LetNobodyElseCollectMyParcelCollectorRemovePost
   * @summary Let Nobody Else Collect
   * @request POST:/my-parcel/collector/remove
   * @secure
   */
  export namespace LetNobodyElseCollectMyParcelCollectorRemovePost {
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
    export type ResponseBody = DoneView;
  }

  /**
   * @description Makes the visit that is open one of the owner.
   * @tags my-parcel
   * @name GiveTheDigitsMyParcelDigitsPost
   * @summary Give The Digits
   * @request POST:/my-parcel/digits
   * @secure
   */
  export namespace GiveTheDigitsMyParcelDigitsPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = OnlyDigits;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = EnteredView;
  }

  /**
   * No description
   * @tags my-parcel
   * @name GlimpseMyParcelGlimpseGet
   * @summary Glimpse
   * @request GET:/my-parcel/glimpse
   * @secure
   */
  export namespace GlimpseMyParcelGlimpseGet {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = GlimpseView;
  }

  /**
   * @description Harmless when nothing is open.
   * @tags my-parcel
   * @name LeaveMyParcelMyParcelLeavePost
   * @summary Leave My Parcel
   * @request POST:/my-parcel/leave
   * @secure
   */
  export namespace LeaveMyParcelMyParcelLeavePost {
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
    export type ResponseBody = LeftView;
  }

  /**
   * @description Whoever sends it first may read, and everybody after them only sees that a parcel exists. Send it when a person pressed a button and never when a page is loaded: message apps load pages by themselves to show what is behind a link.
   * @tags my-parcel
   * @name OpenALinkMyParcelLinkPost
   * @summary Open A Link
   * @request POST:/my-parcel/link
   * @secure
   */
  export namespace OpenALinkMyParcelLinkPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = SentLink;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = EnteredView;
  }

  /**
   * @description For "is this SMS real?". When and of what kind, never what it said.
   * @tags my-parcel
   * @name WhatWeSentMyParcelMessagesGet
   * @summary What We Sent
   * @request GET:/my-parcel/messages
   * @secure
   */
  export namespace WhatWeSentMyParcelMessagesGet {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = SentView;
  }

  /**
   * No description
   * @tags my-parcel
   * @name WhetherThereIsMoreTimeMyParcelMoreTimeGet
   * @summary Whether There Is More Time
   * @request GET:/my-parcel/more-time
   * @secure
   */
  export namespace WhetherThereIsMoreTimeMyParcelMoreTimeGet {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = MoreTimeView;
  }

  /**
   * @description 409 with what `not_possible` would say when it is not possible any more.
   * @tags my-parcel
   * @name GiveMeMoreTimeMyParcelMoreTimePost
   * @summary Give Me More Time
   * @request POST:/my-parcel/more-time
   * @secure
   */
  export namespace GiveMeMoreTimeMyParcelMoreTimePost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = LastDayOnThePage;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = DoneView;
  }

  /**
   * @description The parcel goes nowhere until a person has spoken to them. Saying it twice changes nothing. 409 `not_refused` when nobody wrote a refusal down.
   * @tags my-parcel
   * @name SayThatIDidNotRefuseMyParcelNotRefusedPost
   * @summary Say That I Did Not Refuse
   * @request POST:/my-parcel/not-refused
   * @secure
   */
  export namespace SayThatIDidNotRefuseMyParcelNotRefusedPost {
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
    export type ResponseBody = DoneView;
  }

  /**
   * @description 429 `too_many_tries` comes after 5 wrong tries on a number in 15 minutes from one address, 6 in a day, or 10 in a day from everywhere, whether or not the number exists. An address with many wrong tries has one look at each number. A right try costs nothing, and neither does 422 `invalid_number`.
   * @tags my-parcel
   * @name OpenMyParcelMyParcelOpenPost
   * @summary Open My Parcel
   * @request POST:/my-parcel/open
   * @secure
   */
  export namespace OpenMyParcelMyParcelOpenPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = NumberAndDigits;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = EnteredView;
  }

  /**
   * @description 403 `digits_needed` for a browser that opened a link after somebody else had.
   * @tags my-parcel
   * @name SeeMyParcelMyParcelParcelGet
   * @summary See My Parcel
   * @request GET:/my-parcel/parcel
   * @secure
   */
  export namespace SeeMyParcelMyParcelParcelGet {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = MyParcelView;
  }

  /**
   * @description 409 `nothing_to_pay` when nothing was agreed.
   * @tags my-parcel
   * @name WhatIPayTheSellerMyParcelPaymentGet
   * @summary What I Pay The Seller
   * @request GET:/my-parcel/payment
   * @secure
   */
  export namespace WhatIPayTheSellerMyParcelPaymentGet {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = AppFeaturesBuyersRouterPaymentView;
  }

  /**
   * @description It releases nothing. 409 `not_to_be_paid_now` or `said_often_enough`.
   * @tags my-parcel
   * @name SayThatIPaidMyParcelPaymentSaidPaidPost
   * @summary Say That I Paid
   * @request POST:/my-parcel/payment/said-paid
   * @secure
   */
  export namespace SayThatIPaidMyParcelPaymentSaidPaidPost {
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
    export type ResponseBody = DoneView;
  }

  /**
   * @description To the phone on the parcel. The answer is the same when none is sent, after 3 in a day. A new one stops the one before it.
   * @tags my-parcel
   * @name SendACodeThatProvesThePhoneMyParcelPhoneChecksPost
   * @summary Send A Code That Proves The Phone
   * @request POST:/my-parcel/phone-checks
   * @secure
   */
  export namespace SendACodeThatProvesThePhoneMyParcelPhoneChecksPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = AskedWish;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = DoneView;
  }

  /**
   * @description Good for this browser and this parcel for 14 days. 429 `too_many_tries` after 5.
   * @tags my-parcel
   * @name TypeTheCodeThatProvesThePhoneMyParcelPhoneChecksAnswerPost
   * @summary Type The Code That Proves The Phone
   * @request POST:/my-parcel/phone-checks/answer
   * @secure
   */
  export namespace TypeTheCodeThatProvesThePhoneMyParcelPhoneChecksAnswerPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = CheckAnswer;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = EnteredView;
  }

  /**
   * @description For a number whose tries have run out. Only then is a code sent, and only when there is such a parcel. The answer never says so.
   * @tags my-parcel
   * @name AskForTheWayInPastALockMyParcelPhoneChecksLockedNumberPost
   * @summary Ask For The Way In Past A Lock
   * @request POST:/my-parcel/phone-checks/locked-number
   */
  export namespace AskForTheWayInPastALockMyParcelPhoneChecksLockedNumberPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = LockedNumber;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = CheckAskedView;
  }

  /**
   * No description
   * @tags my-parcel
   * @name GetInPastALockMyParcelPhoneChecksLockedNumberAnswerPost
   * @summary Get In Past A Lock
   * @request POST:/my-parcel/phone-checks/locked-number/answer
   * @secure
   */
  export namespace GetInPastALockMyParcelPhoneChecksLockedNumberAnswerPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = LockedNumberAnswer;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = EnteredView;
  }

  /**
   * No description
   * @tags my-parcel
   * @name WhichMessagesIWantMyParcelPreferencesGet
   * @summary Which Messages I Want
   * @request GET:/my-parcel/preferences
   * @secure
   */
  export namespace WhichMessagesIWantMyParcelPreferencesGet {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = PreferencesView;
  }

  /**
   * @description For every later message to the phone of this parcel. What somebody needs to get a parcel cannot be stopped.
   * @tags my-parcel
   * @name ChooseMyMessagesMyParcelPreferencesPost
   * @summary Choose My Messages
   * @request POST:/my-parcel/preferences
   * @secure
   */
  export namespace ChooseMyMessagesMyParcelPreferencesPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = ChosenMessages;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = DoneView;
  }

  /**
   * @description Before it leaves the seller it is cancelled, and at a shop it goes back. 409 on the road: then they tell whoever brings it. Saying it twice is harmless.
   * @tags my-parcel
   * @name RefuseMyParcelMyParcelRefusePost
   * @summary Refuse My Parcel
   * @request POST:/my-parcel/refuse
   * @secure
   */
  export namespace RefuseMyParcelMyParcelRefusePost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = RefusedBecause;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = DoneView;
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

export namespace OwnClaims {
  /**
   * No description
   * @tags claims
   * @name ListOwnClaimsOwnClaimsGet
   * @summary List Own Claims
   * @request GET:/own-claims
   * @secure
   */
  export namespace ListOwnClaimsOwnClaimsGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /** Parcel Id */
      parcel_id?: string | null;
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
    export type ResponseBody = OwnClaimPage;
  }

  /**
   * @description For the seller. Telling twice about one parcel makes no second claim. `call_about_it` when the parcel ended long ago.
   * @tags claims
   * @name TellOwnClaimOwnClaimsPost
   * @summary Tell Own Claim
   * @request POST:/own-claims
   * @secure
   */
  export namespace TellOwnClaimOwnClaimsPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = OwnClaim;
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
    export type ResponseBody = OwnClaimView;
  }

  /**
   * @description Against a refusal, or an amount that was not paid yet. Other people decide then.
   * @tags claims
   * @name ObjectToAnswerOwnClaimsClaimIdObjectionPost
   * @summary Object To Answer
   * @request POST:/own-claims/{claim_id}/objection
   * @secure
   */
  export namespace ObjectToAnswerOwnClaimsClaimIdObjectionPost {
    export type RequestParams = {
      /**
       * Claim Id
       * @format uuid
       */
      claimId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = Objection;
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
    export type ResponseBody = OwnClaimView;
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
       * @maxItems 18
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
        | "SEIZED"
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
   * @description For the seller to pass on. None of our own messages carries a link.
   * @tags my-parcel
   * @name MakeALinkForTheBuyerParcelsParcelIdBuyerLinksPost
   * @summary Make A Link For The Buyer
   * @request POST:/parcels/{parcel_id}/buyer-links
   * @secure
   */
  export namespace MakeALinkForTheBuyerParcelsParcelIdBuyerLinksPost {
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
    export type ResponseBody = BuyerLinkView;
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
   * @description What was sent about a parcel, the newest first.
   * @tags messages
   * @name ListMessagesOfParcelParcelsParcelIdMessagesGet
   * @summary List Messages Of Parcel
   * @request GET:/parcels/{parcel_id}/messages
   * @secure
   */
  export namespace ListMessagesOfParcelParcelsParcelIdMessagesGet {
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
    export type ResponseBody = MessagePage;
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
   * @description `not_given_out` while we have the parcel, also after its goods were put back.
   * @tags custody
   * @name ReadReceiptParcelsParcelIdReceiptGet
   * @summary Read Receipt
   * @request GET:/parcels/{parcel_id}/receipt
   * @secure
   */
  export namespace ReadReceiptParcelsParcelIdReceiptGet {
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
    export type ResponseBody = ReceiptView;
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
   * @description The recipient says that they never refused the parcel. It goes nowhere until the task that this answers with is `resumed` or `sent_back`. When it is on its way back already the task is made all the same.
   * @tags custody
   * @name DenyRefusalParcelsParcelIdRefusalDeniedPost
   * @summary Deny Refusal
   * @request POST:/parcels/{parcel_id}/refusal-denied
   * @secure
   */
  export namespace DenyRefusalParcelsParcelIdRefusalDeniedPost {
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
    export type ResponseBody = ExceptionView;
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
    export type ResponseBody = AppFeaturesPayOnDeliveryRouterPaymentView;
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

export namespace Recipient {
  /**
   * @description How to reach us, for every page a recipient sees.
   * @tags messages
   * @name ShowContactRecipientContactGet
   * @summary Show Contact
   * @request GET:/recipient/contact
   */
  export namespace ShowContactRecipientContactGet {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = ContactView;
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

export namespace Terms {
  /**
   * No description
   * @tags terms
   * @name ListTermsTermsGet
   * @summary List Terms
   * @request GET:/terms
   * @secure
   */
  export namespace ListTermsTermsGet {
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
    export type ResponseBody = TermsPage;
  }

  /**
   * @description Nobody sees it but our staff until somebody else publishes it.
   * @tags terms
   * @name WriteTermsTermsPost
   * @summary Write Terms
   * @request POST:/terms
   * @secure
   */
  export namespace WriteTermsTermsPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = NewTerms;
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
    export type ResponseBody = TermsView;
  }

  /**
   * @description What a seller agreed to, newest first. A seller reads its own.
   * @tags terms
   * @name ListAcceptancesTermsAcceptancesGet
   * @summary List Acceptances
   * @request GET:/terms/acceptances
   * @secure
   */
  export namespace ListAcceptancesTermsAcceptancesGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /** Organisation Id */
      organisation_id?: string | null;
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
    export type ResponseBody = AcceptancePage;
  }

  /**
   * No description
   * @tags terms
   * @name ReadTermsThatComeNextTermsComingGet
   * @summary Read Terms That Come Next
   * @request GET:/terms/coming
   */
  export namespace ReadTermsThatComeNextTermsComingGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /** @default "en" */
      language?: Language;
    };
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = TermsShownView;
  }

  /**
   * @description What a seller agrees to. `terms_missing` while there are none.
   * @tags terms
   * @name ReadTermsInForceTermsInForceGet
   * @summary Read Terms In Force
   * @request GET:/terms/in-force
   */
  export namespace ReadTermsInForceTermsInForceGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /** @default "en" */
      language?: Language;
    };
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = TermsShownView;
  }

  /**
   * @description Also a text that others have replaced.
   * @tags terms
   * @name ReadPublishedTermsTermsPublishedTermsIdGet
   * @summary Read Published Terms
   * @request GET:/terms/published/{terms_id}
   */
  export namespace ReadPublishedTermsTermsPublishedTermsIdGet {
    export type RequestParams = {
      /**
       * Terms Id
       * @format uuid
       */
      termsId: string;
    };
    export type RequestQuery = {
      /** @default "en" */
      language?: Language;
    };
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = TermsShownView;
  }

  /**
   * @description Whether the seller this person works for has agreed.
   * @tags terms
   * @name ReadOwnStandingTermsStandingGet
   * @summary Read Own Standing
   * @request GET:/terms/standing
   * @secure
   */
  export namespace ReadOwnStandingTermsStandingGet {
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
    export type ResponseBody = AppFeaturesTermsRouterStandingView;
  }

  /**
   * No description
   * @tags terms
   * @name ReadTermsTermsTermsIdGet
   * @summary Read Terms
   * @request GET:/terms/{terms_id}
   * @secure
   */
  export namespace ReadTermsTermsTermsIdGet {
    export type RequestParams = {
      /**
       * Terms Id
       * @format uuid
       */
      termsId: string;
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
    export type ResponseBody = TermsView;
  }

  /**
   * @description For an administrator of a seller. `other_text` when the digest is not that of these terms, and `terms_replaced` when others are in force.
   * @tags terms
   * @name AgreeToTermsTermsTermsIdAgreePost
   * @summary Agree To Terms
   * @request POST:/terms/{terms_id}/agree
   * @secure
   */
  export namespace AgreeToTermsTermsTermsIdAgreePost {
    export type RequestParams = {
      /**
       * Terms Id
       * @format uuid
       */
      termsId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = Agreement;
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
    export type ResponseBody = AgreedView;
  }

  /**
   * @description By somebody else than who wrote it, signed in just now. Every seller is told, and it starts `terms.notice_days` later. The first text of all starts at once.
   * @tags terms
   * @name PublishTermsTermsTermsIdPublishPost
   * @summary Publish Terms
   * @request POST:/terms/{terms_id}/publish
   * @secure
   */
  export namespace PublishTermsTermsTermsIdPublishPost {
    export type RequestParams = {
      /**
       * Terms Id
       * @format uuid
       */
      termsId: string;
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
    export type ResponseBody = TermsView;
  }

  /**
   * @description Only before it starts (`terms_in_force`).
   * @tags terms
   * @name WithdrawTermsTermsTermsIdWithdrawPost
   * @summary Withdraw Terms
   * @request POST:/terms/{terms_id}/withdraw
   * @secure
   */
  export namespace WithdrawTermsTermsTermsIdWithdrawPost {
    export type RequestParams = {
      /**
       * Terms Id
       * @format uuid
       */
      termsId: string;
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
    export type ResponseBody = TermsView;
  }
}

export namespace VisitTerms {
  /**
   * No description
   * @tags visits
   * @name ReadVisitTermsVisitTermsGet
   * @summary Read Visit Terms
   * @request GET:/visit-terms
   * @secure
   */
  export namespace ReadVisitTermsVisitTermsGet {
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
    export type ResponseBody = VisitTermsView;
  }
}

export namespace Visits {
  /**
   * @description A rider's own, those of a carrier's riders, those to a seller's buyers, or all.
   * @tags visits
   * @name ListVisitsVisitsGet
   * @summary List Visits
   * @request GET:/visits
   * @secure
   */
  export namespace ListVisitsVisitsGet {
    export type RequestParams = {};
    export type RequestQuery = {
      /** Parcel Id */
      parcel_id?: string | null;
      /** Pay */
      pay?: Pay | null;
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
    export type ResponseBody = VisitPage;
  }

  /**
   * No description
   * @tags visits
   * @name ReadVisitVisitsVisitIdGet
   * @summary Read Visit
   * @request GET:/visits/{visit_id}
   * @secure
   */
  export namespace ReadVisitVisitsVisitIdGet {
    export type RequestParams = {
      /**
       * Visit Id
       * @format uuid
       */
      visitId: string;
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
    export type ResponseBody = VisitView;
  }

  /**
   * @description For a visit that the phone could not settle, or one that somebody says never happened. It can be decided again, until a try was given back.
   * @tags visits
   * @name DecideVisitVisitsVisitIdDecidePost
   * @summary Decide Visit
   * @request POST:/visits/{visit_id}/decide
   * @secure
   */
  export namespace DecideVisitVisitsVisitIdDecidePost {
    export type RequestParams = {
      /**
       * Visit Id
       * @format uuid
       */
      visitId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = VisitDecision;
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
    export type ResponseBody = VisitView;
  }
}

export interface Answers {
  "GET /account/corrections": PutDownPage;
  "GET /account/emergency-contact": EmergencyContactView;
  "GET /activation-requests": ActivationRequestPage;
  "GET /activation-requests/{requestId}": ActivationRequestView;
  "GET /approvals": ApprovalPage;
  "GET /approvals/{approvalId}": ApprovalView;
  "GET /areas": AreaList;
  "GET /claims": ClaimPage;
  "GET /claims/{claimId}": AppFeaturesClaimsRouterClaimView;
  "GET /collection-address": CollectionAddressView;
  "GET /compliance-needs/{subjectKind}/{subjectId}": NeedsView;
  "GET /compliance-papers": PaperPage;
  "GET /compliance-papers/{paperId}": PaperView;
  "GET /counter-reports": CounterReportPage;
  "GET /custody-corrections/{correctionId}": CorrectionView;
  "GET /custody-exceptions": ExceptionPageView;
  "GET /custody-exceptions/{exceptionId}": ExceptionView;
  "GET /custody-exceptions/{exceptionId}/calls": CallsView;
  "GET /destinations": DestinationList;
  "GET /devices": DevicePageView;
  "GET /devices/{deviceId}": DeviceView;
  "GET /health/live": Record<string,string>;
  "GET /health/ready": Record<string,string>;
  "GET /holds": AppFeaturesHoldsRouterHoldPage;
  "GET /holds/{holdId}": HoldView;
  "GET /locations": LocationPage;
  "GET /locations/{locationId}": AppFeaturesLocationsRouterLocationView;
  "GET /locations/{locationId}/holds": AppFeaturesCapacityRouterHoldPage;
  "GET /locations/{locationId}/occupancy": OccupancyView;
  "GET /locations/{locationId}/opening-hours": ScheduleView;
  "GET /locations/{locationId}/parcels": CounterParcelPage;
  "GET /locations/{locationId}/terms": PointTermsView;
  "GET /messages": MessagePage;
  "GET /messages/summary": SummaryView;
  "GET /my-parcel": AppFeaturesBuyersRouterStandingView;
  "GET /my-parcel/code": CodeStateView;
  "GET /my-parcel/collector": AppFeaturesBuyersRouterCollectorView;
  "GET /my-parcel/glimpse": GlimpseView;
  "GET /my-parcel/messages": SentView;
  "GET /my-parcel/more-time": MoreTimeView;
  "GET /my-parcel/parcel": MyParcelView;
  "GET /my-parcel/payment": AppFeaturesBuyersRouterPaymentView;
  "GET /my-parcel/preferences": PreferencesView;
  "GET /organisations/{organisationId}": OrganisationView;
  "GET /organisations/{organisationId}/members": MemberPageView;
  "GET /own-claims": OwnClaimPage;
  "GET /parcels": ParcelPage;
  "GET /parcels/{parcelId}": ParcelView;
  "GET /parcels/{parcelId}/access-grants": GrantPage;
  "GET /parcels/{parcelId}/messages": MessagePage;
  "GET /parcels/{parcelId}/receipt": ReceiptView;
  "GET /parcels/{parcelId}/recipient-contact": RecipientContact;
  "GET /pay-on-delivery": PaymentPage;
  "GET /pay-on-delivery/till": TillView;
  "GET /pay-on-delivery/{parcelId}": AppFeaturesPayOnDeliveryRouterPaymentView;
  "GET /quotes": QuoteView;
  "GET /rate-cards": RateCardPage;
  "GET /rate-cards/published": PublishedRateCardPage;
  "GET /rate-cards/published/{cardId}": PublishedRateCardView;
  "GET /rate-cards/{cardId}": RateCardView;
  "GET /recipient/contact": ContactView;
  "GET /recipients": RecipientPage;
  "GET /recipients/{recipientId}": RecipientView;
  "GET /refused-goods": RefusedGoodsView;
  "GET /seller-limits/{sellerId}": SellerLimitsView;
  "GET /sellers": SellerPage;
  "GET /sellers/{organisationId}": SellerView;
  "GET /session": SessionView;
  "GET /setting-requests": SettingRequestPage;
  "GET /setting-requests/{requestId}": SettingRequestView;
  "GET /settings": SettingList;
  "GET /settings/{name}": SettingView;
  "GET /settings/{name}/history": SettingChangePage;
  "GET /staff": StaffPageView;
  "GET /staff-conflicts": StaffConflictPageView;
  "GET /staff-notices": StaffNoticePageView;
  "GET /staff-requests": StaffRequestPageView;
  "GET /staff-requests/{requestId}": StaffRequestView;
  "GET /staff/{personId}": StaffPersonView;
  "GET /staff/{personId}/history": StaffHistoryView;
  "GET /terms": TermsPage;
  "GET /terms/acceptances": AcceptancePage;
  "GET /terms/coming": TermsShownView;
  "GET /terms/in-force": TermsShownView;
  "GET /terms/published/{termsId}": TermsShownView;
  "GET /terms/standing": AppFeaturesTermsRouterStandingView;
  "GET /terms/{termsId}": TermsView;
  "GET /visit-terms": VisitTermsView;
  "GET /visits": VisitPage;
  "GET /visits/{visitId}": VisitView;
  "PATCH /locations/{locationId}": AppFeaturesLocationsRouterLocationView;
  "PATCH /organisations/{organisationId}": OrganisationView;
  "PATCH /recipients/{recipientId}": RecipientView;
  "POST /access-grants/{grantId}/replace": GrantItem;
  "POST /access-grants/{grantId}/resend": GrantItem;
  "POST /activation-requests/{requestId}/approve": ActivationRequestView;
  "POST /activation-requests/{requestId}/decline": ActivationRequestView;
  "POST /addresses": AddressView;
  "POST /approvals": ApprovalView;
  "POST /approvals/{approvalId}/approve": ApprovalView;
  "POST /approvals/{approvalId}/decline": ApprovalView;
  "POST /claims": AppFeaturesClaimsRouterClaimView;
  "POST /claims/incident": IncidentView;
  "POST /claims/{claimId}/close": AppFeaturesClaimsRouterClaimView;
  "POST /claims/{claimId}/decide": AppFeaturesClaimsRouterClaimView;
  "POST /claims/{claimId}/looked": AppFeaturesClaimsRouterClaimView;
  "POST /claims/{claimId}/objection": AppFeaturesClaimsRouterClaimView;
  "POST /claims/{claimId}/paid": AppFeaturesClaimsRouterClaimView;
  "POST /claims/{claimId}/papers": AppFeaturesClaimsRouterClaimView;
  "POST /claims/{claimId}/prepare": AppFeaturesClaimsRouterClaimView;
  "POST /claims/{claimId}/send-back": AppFeaturesClaimsRouterClaimView;
  "POST /compliance-papers": PaperView;
  "POST /compliance-papers/{paperId}/check": PaperView;
  "POST /compliance-papers/{paperId}/confirm": PaperView;
  "POST /compliance-papers/{paperId}/refuse": PaperView;
  "POST /compliance-papers/{paperId}/withdraw": PaperView;
  "POST /custody-corrections": CorrectionView;
  "POST /custody-corrections/{correctionId}/apply": CorrectionView;
  "POST /custody-corrections/{correctionId}/objection": ObjectionView;
  "POST /custody-exceptions/{exceptionId}/escalate": ExceptionView;
  "POST /custody-exceptions/{exceptionId}/resolve": ExceptionView;
  "POST /custody-exceptions/{exceptionId}/review": ExceptionView;
  "POST /device-events": BatchAnswer;
  "POST /device-grants": CodesForDevice;
  "POST /device-hand-ons": ColleagueAsked;
  "POST /device-outcomes": LaterResults;
  "POST /devices": Registration;
  "POST /devices/{deviceId}/approve": DeviceView;
  "POST /devices/{deviceId}/close-gap": GapClosed;
  "POST /devices/{deviceId}/reactivate": DeviceView;
  "POST /devices/{deviceId}/revoke": DeviceView;
  "POST /devices/{deviceId}/suspend": DeviceView;
  "POST /holds": HoldView;
  "POST /holds/{holdId}/agree": HoldView;
  "POST /holds/{holdId}/agree-way-out": HoldView;
  "POST /holds/{holdId}/ask-to-hand-over": HoldView;
  "POST /holds/{holdId}/ask-to-lift": HoldView;
  "POST /holds/{holdId}/decline": HoldView;
  "POST /holds/{holdId}/review": HoldView;
  "POST /holds/{holdId}/take-back": HoldView;
  "POST /holds/{holdId}/tell": HoldView;
  "POST /invitations/{invitationId}/accept": MemberView;
  "POST /invitations/{invitationId}/decline": MemberView;
  "POST /locations": AppFeaturesLocationsRouterLocationView;
  "POST /locations/{locationId}/activate": AppFeaturesLocationsRouterLocationView;
  "POST /locations/{locationId}/activation-requests": ActivationRequestView;
  "POST /locations/{locationId}/clear-fault": AppFeaturesLocationsRouterLocationView;
  "POST /locations/{locationId}/drain": OccupancyView;
  "POST /locations/{locationId}/parcels/{parcelId}/found": FoundView;
  "POST /locations/{locationId}/report-fault": AppFeaturesLocationsRouterLocationView;
  "POST /locations/{locationId}/reports": ReportNumberView;
  "POST /locations/{locationId}/terms/approve": PointTermsView;
  "POST /locations/{locationId}/terms/withdraw": PointTermsView;
  "POST /my-parcel/accept": DoneView;
  "POST /my-parcel/code": DoneView;
  "POST /my-parcel/collector": DoneView;
  "POST /my-parcel/collector/remove": DoneView;
  "POST /my-parcel/digits": EnteredView;
  "POST /my-parcel/leave": LeftView;
  "POST /my-parcel/link": EnteredView;
  "POST /my-parcel/more-time": DoneView;
  "POST /my-parcel/not-refused": DoneView;
  "POST /my-parcel/open": EnteredView;
  "POST /my-parcel/payment/said-paid": DoneView;
  "POST /my-parcel/phone-checks": DoneView;
  "POST /my-parcel/phone-checks/answer": EnteredView;
  "POST /my-parcel/phone-checks/locked-number": CheckAskedView;
  "POST /my-parcel/phone-checks/locked-number/answer": EnteredView;
  "POST /my-parcel/preferences": DoneView;
  "POST /my-parcel/refuse": DoneView;
  "POST /organisations": OrganisationView;
  "POST /organisations/{organisationId}/members": MemberView;
  "POST /organisations/{organisationId}/members/{memberId}/remove": MemberView;
  "POST /own-claims": OwnClaimView;
  "POST /own-claims/{claimId}/objection": OwnClaimView;
  "POST /parcels": BookingReceipt;
  "POST /parcels/{parcelId}/buyer-links": BuyerLinkView;
  "POST /parcels/{parcelId}/cancel": ParcelStanding;
  "POST /parcels/{parcelId}/collect-code/resend": SentToSeller;
  "POST /parcels/{parcelId}/collect-here": ParcelStanding;
  "POST /parcels/{parcelId}/place": PlaceView;
  "POST /parcels/{parcelId}/refusal-denied": ExceptionView;
  "POST /parcels/{parcelId}/return": ParcelStanding;
  "POST /parcels/{parcelId}/return/not-asked": NotAsked;
  "POST /parcels/{parcelId}/rider": ParcelStanding;
  "POST /pay-on-delivery/pay-to": PaymentHere;
  "POST /pay-on-delivery/{parcelId}/confirm": PaymentAnswered;
  "POST /pay-on-delivery/{parcelId}/dispute": PaymentAnswered;
  "POST /pay-on-delivery/{parcelId}/repaid": PaymentAnswered;
  "POST /pay-on-delivery/{parcelId}/settle": PaymentAnswered;
  "POST /pay-on-delivery/{parcelId}/waive": PaymentAnswered;
  "POST /rate-cards": RateCardView;
  "POST /rate-cards/{cardId}/publish": RateCardView;
  "POST /rate-cards/{cardId}/retire": RateCardView;
  "POST /recipients": RecipientView;
  "POST /sellers/{organisationId}/approve": SellerView;
  "POST /sellers/{organisationId}/documents/{documentId}/accept": DocumentView;
  "POST /sellers/{organisationId}/documents/{documentId}/reject": DocumentView;
  "POST /sellers/{organisationId}/reinstate": SellerView;
  "POST /sellers/{organisationId}/reject": SellerView;
  "POST /sellers/{organisationId}/suspend": SellerView;
  "POST /session/sign-out": SignInsEnded;
  "POST /session/sign-out-everywhere": SignInsEnded;
  "POST /setting-requests": SettingRequestView;
  "POST /setting-requests/{requestId}/approve": SettingRequestView;
  "POST /setting-requests/{requestId}/decline": SettingRequestView;
  "POST /sign-in/code": SignInView;
  "POST /sign-in/code-requests": CodeRequestView;
  "POST /sign-in/password": SignInView;
  "POST /staff-notices/{noticeId}/seen": StaffNoticeView;
  "POST /staff-requests": StaffRequestView;
  "POST /staff-requests/{requestId}/approve": StaffRequestView;
  "POST /staff-requests/{requestId}/decline": StaffRequestView;
  "POST /terms": TermsView;
  "POST /terms/{termsId}/agree": AgreedView;
  "POST /terms/{termsId}/publish": TermsView;
  "POST /terms/{termsId}/withdraw": TermsView;
  "POST /visits/{visitId}/decide": VisitView;
  "PUT /account/emergency-contact": EmergencyContactView;
  "PUT /account/password-sign-in": SignInsEnded;
  "PUT /collection-address": CollectionAddressView;
  "PUT /compliance-papers/{paperId}/owner": PaperView;
  "PUT /locations/{locationId}/opening-hours": ScheduleView;
  "PUT /locations/{locationId}/parcels/{parcelId}/shelf": ShelfView;
  "PUT /locations/{locationId}/terms": PointTermsView;
  "PUT /organisations/{organisationId}/members/{memberId}/role": MemberView;
  "PUT /pay-on-delivery/till": TillView;
  "PUT /rate-cards/{cardId}": RateCardView;
  "PUT /seller-limits/{sellerId}": SellerLimitsView;
  "PUT /session/organisation": SessionView;
  "PUT /settings/{name}": SettingView;
}

export interface Questions {
  "PATCH /locations/{locationId}": LocationChanges;
  "PATCH /organisations/{organisationId}": OrganisationChanges;
  "PATCH /recipients/{recipientId}": RecipientChanges;
  "POST /access-grants/{grantId}/replace": ReplaceRequest;
  "POST /access-grants/{grantId}/resend": ResendRequest;
  "POST /activation-requests/{requestId}/approve": LocationVersion;
  "POST /activation-requests/{requestId}/decline": LocationVersion;
  "POST /addresses": NewAddress;
  "POST /approvals": NewApproval;
  "POST /approvals/{approvalId}/approve": ApprovalVersion;
  "POST /approvals/{approvalId}/decline": ApprovalVersion;
  "POST /claims": ToldClaim;
  "POST /claims/incident": Incident;
  "POST /claims/{claimId}/close": Step;
  "POST /claims/{claimId}/decide": Step;
  "POST /claims/{claimId}/looked": Step;
  "POST /claims/{claimId}/objection": ToldObjection;
  "POST /claims/{claimId}/paid": HandPayment;
  "POST /claims/{claimId}/papers": Step;
  "POST /claims/{claimId}/prepare": Proposal;
  "POST /claims/{claimId}/send-back": Step;
  "POST /compliance-papers": NewPaper;
  "POST /compliance-papers/{paperId}/check": Looked;
  "POST /compliance-papers/{paperId}/confirm": Looked;
  "POST /compliance-papers/{paperId}/refuse": Ended;
  "POST /compliance-papers/{paperId}/withdraw": Ended;
  "POST /custody-corrections": NewCorrection;
  "POST /custody-corrections/{correctionId}/apply": CorrectionApplied;
  "POST /custody-exceptions/{exceptionId}/escalate": ExceptionStep;
  "POST /custody-exceptions/{exceptionId}/resolve": Resolution;
  "POST /custody-exceptions/{exceptionId}/review": ExceptionStep;
  "POST /device-events": {
  /**
   * Batch Id
   * @minLength 1
   * @maxLength 200
   * @pattern ^[\x20-\x7e]+$
   */
    batch_id: string,
  /**
   * Device Id
   * @pattern ^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$
   */
    device_id: string,
  /**
   * Events
   * Signed device events, as packages/rules/vectors/signed_event fixes them.
   * @maxItems 100
   */
    events: (any)[],
  /**
   * Positions
   * Where the device was at events that hold a `position_hash`: `lat_e7`, `lon_e7`, `accuracy_m` and `salt`, as packages/rules/vectors/position fixes them. Kept apart from the events, and deleted after `custody.position_days`. Only for a server that names `position_hash` in `accepts`.
   * @maxItems 100
   */
    positions?: (any)[],
  /**
   * Sent At Ms
   * @min 0
   * @max 9007199254740991
   */
    sent_at_ms: number,

};
  "POST /device-grants": {
  /**
   * Device Id
   * @format uuid
   */
    device_id: string,
  /**
   * Held Through
   * @min 0
   * @max 9007199254740991
   */
    held_through: number,

};
  "POST /device-hand-ons": {
  /**
   * Colleague Phone
   * @minLength 1
   * @maxLength 30
   */
    colleague_phone: string,
  /**
   * Device Id
   * @format uuid
   */
    device_id: string,
  /**
   * Parcel Ids
   * @maxItems 50
   * @minItems 1
   */
    parcel_ids: (string)[],

};
  "POST /device-outcomes": {
  /**
   * After
   * @min 0
   * @max 9007199254740991
   */
    after: number,
  /** Changed Since Ms */
    changed_since_ms: (number | null),
  /**
   * Device Id
   * @format uuid
   */
    device_id: string,
  /**
   * Log Of
   * Whose records: its own, or those of a phone whose place it took.
   * @format uuid
   */
    log_of: string,

};
  "POST /devices": Pairing;
  "POST /devices/{deviceId}/approve": DeviceStep;
  "POST /devices/{deviceId}/close-gap": CloseGapRequest;
  "POST /devices/{deviceId}/reactivate": DeviceStep;
  "POST /devices/{deviceId}/revoke": RevokeDevice;
  "POST /devices/{deviceId}/suspend": SuspendDevice;
  "POST /holds": NewHold;
  "POST /holds/{holdId}/agree": DecisionInput;
  "POST /holds/{holdId}/agree-way-out": DecisionInput;
  "POST /holds/{holdId}/ask-to-hand-over": HandOverRequest;
  "POST /holds/{holdId}/ask-to-lift": DecisionInput;
  "POST /holds/{holdId}/decline": DecisionInput;
  "POST /holds/{holdId}/review": DecisionInput;
  "POST /holds/{holdId}/take-back": DecisionInput;
  "POST /holds/{holdId}/tell": DecisionInput;
  "POST /locations": NewLocation;
  "POST /locations/{locationId}/activate": LocationVersion;
  "POST /locations/{locationId}/activation-requests": ActivationReason;
  "POST /locations/{locationId}/clear-fault": LocationVersion;
  "POST /locations/{locationId}/drain": LocationVersion;
  "POST /locations/{locationId}/parcels/{parcelId}/found": FoundRequest;
  "POST /locations/{locationId}/report-fault": LocationVersion;
  "POST /locations/{locationId}/reports": ReportRequest;
  "POST /locations/{locationId}/terms/approve": TermsVersion;
  "POST /locations/{locationId}/terms/withdraw": TermsVersion;
  "POST /my-parcel/collector": CollectorName;
  "POST /my-parcel/digits": OnlyDigits;
  "POST /my-parcel/link": SentLink;
  "POST /my-parcel/more-time": LastDayOnThePage;
  "POST /my-parcel/open": NumberAndDigits;
  "POST /my-parcel/phone-checks": AskedWish;
  "POST /my-parcel/phone-checks/answer": CheckAnswer;
  "POST /my-parcel/phone-checks/locked-number": LockedNumber;
  "POST /my-parcel/phone-checks/locked-number/answer": LockedNumberAnswer;
  "POST /my-parcel/preferences": ChosenMessages;
  "POST /my-parcel/refuse": RefusedBecause;
  "POST /organisations": NewSeller;
  "POST /organisations/{organisationId}/members": NewMember;
  "POST /organisations/{organisationId}/members/{memberId}/remove": Removal;
  "POST /own-claims": OwnClaim;
  "POST /own-claims/{claimId}/objection": Objection;
  "POST /parcels": NewBooking;
  "POST /parcels/{parcelId}/cancel": Cancellation;
  "POST /parcels/{parcelId}/collect-here": CollectionHere;
  "POST /parcels/{parcelId}/return": ReturnRequest;
  "POST /parcels/{parcelId}/rider": RiderChoice;
  "POST /pay-on-delivery/pay-to": {
  /**
   * Device Id
   * @format uuid
   */
    device_id: string,
  /**
   * Parcel Id
   * @format uuid
   */
    parcel_id: string,

};
  "POST /pay-on-delivery/{parcelId}/confirm": AnswerRequest;
  "POST /pay-on-delivery/{parcelId}/dispute": AnswerRequest;
  "POST /pay-on-delivery/{parcelId}/repaid": AnswerRequest;
  "POST /pay-on-delivery/{parcelId}/settle": SettlementRequest;
  "POST /pay-on-delivery/{parcelId}/waive": WaiverRequest;
  "POST /rate-cards": NewRateCard;
  "POST /rate-cards/{cardId}/publish": Publication;
  "POST /rate-cards/{cardId}/retire": RateCardVersion;
  "POST /recipients": NewRecipient;
  "POST /sellers/{organisationId}/approve": DecisionRequest;
  "POST /sellers/{organisationId}/documents/{documentId}/accept": DocumentReview;
  "POST /sellers/{organisationId}/documents/{documentId}/reject": DocumentReview;
  "POST /sellers/{organisationId}/reinstate": DecisionRequest;
  "POST /sellers/{organisationId}/reject": DecisionRequest;
  "POST /sellers/{organisationId}/suspend": DecisionRequest;
  "POST /setting-requests": NewSettingRequest;
  "POST /setting-requests/{requestId}/approve": RequestVersion;
  "POST /setting-requests/{requestId}/decline": RequestVersion;
  "POST /sign-in/code": SentCode;
  "POST /sign-in/code-requests": SentPhone;
  "POST /sign-in/password": SentPassword;
  "POST /staff-notices/{noticeId}/seen": StaffDecisionBody;
  "POST /staff-requests": NewStaffRequest;
  "POST /staff-requests/{requestId}/approve": StaffDecisionBody;
  "POST /staff-requests/{requestId}/decline": StaffDecisionBody;
  "POST /terms": NewTerms;
  "POST /terms/{termsId}/agree": Agreement;
  "POST /terms/{termsId}/publish": TermsVersion;
  "POST /terms/{termsId}/withdraw": TermsVersion;
  "POST /visits/{visitId}/decide": VisitDecision;
  "PUT /account/emergency-contact": EmergencyContactChange;
  "PUT /account/password-sign-in": NewPasswordSignIn;
  "PUT /collection-address": NewCollectionAddress;
  "PUT /compliance-papers/{paperId}/owner": NewOwner;
  "PUT /locations/{locationId}/opening-hours": ScheduleReplacement;
  "PUT /locations/{locationId}/parcels/{parcelId}/shelf": ShelfRequest;
  "PUT /locations/{locationId}/terms": TermsReplacement;
  "PUT /organisations/{organisationId}/members/{memberId}/role": RoleChange;
  "PUT /pay-on-delivery/till": NewTill;
  "PUT /rate-cards/{cardId}": RateCardReplacement;
  "PUT /seller-limits/{sellerId}": SellerLimitsChange;
  "PUT /session/organisation": OrganisationChoice;
  "PUT /settings/{name}": SettingUpdate;
}
