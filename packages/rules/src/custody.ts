import { requireFlag, requireId, requireInteger, requireMember, requireOptionalId } from "./checks";

const PARCEL_STATES = [
  "BOOKED",
  "READY",
  "IN_TRANSIT",
  "AT_HUB",
  "OUT_FOR_DELIVERY",
  "AT_POINT",
  "IN_LOCKER",
  "DISPUTED",
  "EXPIRED",
  "RETURNING",
  "IN_CUSTODY",
  "DELIVERED",
  "RETURNED",
  "CANCELLED",
  "LOST",
  "DAMAGED",
  "DISPOSED",
  "SEIZED",
] as const;
const DEVICE_STATUSES = ["REGISTERED", "ACTIVE", "SUSPENDED", "REVOKED"] as const;
const SEQUENCE_STATUSES = ["NEW", "SAME_EVENT", "DIFFERENT_EVENT"] as const;
const PURPOSES = ["COLLECT", "TRANSFER", "DEPOSIT", "HANDOVER", "RETURN", "SERVICE"] as const;
const LEG_KINDS = ["COLLECT", "LINE_HAUL", "FINAL", "RETURN"] as const;
const HOLDER_KINDS = [
  "SELLER",
  "RIDER",
  "LOCATION",
  "COMPARTMENT",
  "RECIPIENT",
  "OPERATOR",
] as const;
const SIDES = ["RELEASING", "RECEIVING"] as const;
const MOVEMENT_KINDS = [
  "COLLECT",
  "TRANSFER",
  "DEPOSIT",
  "HANDOVER",
  "PUT_BACK",
  "RETURN",
  "RETURN_HANDOVER",
  "TAKE_CUSTODY",
] as const;

export type HolderKind = (typeof HOLDER_KINDS)[number];
export type MovementKind = (typeof MOVEMENT_KINDS)[number];
export type EventKind = MovementKind | "MANUAL";
export type LegKind = (typeof LEG_KINDS)[number];
export type Side = (typeof SIDES)[number];
export type GrantPurpose = (typeof PURPOSES)[number];
export type DeviceStatus = (typeof DEVICE_STATUSES)[number];
export type SequenceStatus = (typeof SEQUENCE_STATUSES)[number];
export type ParcelState = (typeof PARCEL_STATES)[number];
export type Outcome = "APPLY" | "DUPLICATE" | "PENDING" | "CONFLICT" | "QUARANTINED";
export type Reason =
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
  | "NOT_HOLDER";
export type Flag = "FLAG_DEVICE" | "CLOCK_SUSPECT" | "CONFIRMS_PAIR" | "UNCONFIRMED" | "KNOWN_RISK";

export interface Holder {
  readonly kind: HolderKind;
  readonly id: string;
}

export interface CustodyEvent {
  readonly kind: EventKind;
  readonly parcelId: string;
  readonly legId: string | null;
  readonly fromHolder: Holder;
  readonly toHolder: Holder;
  readonly handoverId: string;
  readonly grantId: string | null;
  readonly occurredAtMs: number;
}

export interface Device {
  readonly id: string;
  readonly statusAtReceipt: DeviceStatus;
  readonly revokedAtSequence: number | null;
  readonly riderId: string | null;
  readonly locationId: string | null;
  readonly compartmentIds: ReadonlySet<string>;
  readonly isOperations: boolean;
}

/** What the server established about the signed envelope when the event arrived. */
export interface Receipt {
  readonly sequence: number;
  readonly signatureValid: boolean;
  /** Compares with the stored event at `sequence - 1`, never the newest one. */
  readonly prevHashMatches: boolean;
  readonly sequenceStatus: SequenceStatus;
  readonly receivedAtMs: number;
  /** The `effectiveTimeMs` stored with the event at `sequence - 1`. */
  readonly previousEffectiveAtMs: number | null;
}

/** The applied HANDOVER that made the parcel DELIVERED. */
export interface Delivery {
  readonly deviceId: string;
  readonly fromHolder: Holder;
  readonly effectiveAtMs: number;
}

export interface Parcel {
  readonly state: ParcelState;
  readonly holder: Holder;
  readonly paymentOutstanding: boolean;
  readonly delivery: Delivery | null;
}

export interface Grant {
  readonly id: string;
  readonly parcelId: string;
  readonly legId: string | null;
  readonly purpose: GrantPurpose;
  readonly notBeforeMs: number;
  readonly expiresAtMs: number;
  readonly offlineCapMs: number;
  readonly boundRiderId: string | null;
  readonly consumed: boolean;
  readonly consumedHandoverId: string | null;
  readonly revoked: boolean;
  /** When the server recorded the lock, in server time. */
  readonly lockedAtMs: number | null;
  /** Whether the grant had been sent to the device that reports the event. */
  readonly sentToDevice: boolean;
}

/** The already applied event that carries the judged event's handoverId, if any. */
export interface AppliedHandover {
  /** The kind the event was recorded with, so MANUAL stays MANUAL. */
  readonly kind: EventKind;
  readonly handoverId: string;
  readonly parcelId: string;
  readonly deviceId: string;
  readonly reportedBy: Side;
  readonly fromHolder: Holder;
  readonly toHolder: Holder;
}

export interface CustodySettings {
  readonly clockSkewMs: number;
  readonly disputeWindowMs: number;
  readonly pendingWindowMs: number;
}

/** `parcel` is null while the server does not know it. `legKind` is that of the event's leg. */
export interface CustodyContext {
  readonly device: Device;
  readonly parcel: Parcel | null;
  readonly legKind: LegKind | null;
  readonly grant: Grant | null;
  readonly paperCodeValid: boolean;
  readonly appliedHandover: AppliedHandover | null;
  readonly settings: CustodySettings;
}

/** `movement` is what was judged, also for MANUAL. `reportedBy` is the reporting side. */
export interface Decision {
  readonly outcome: Outcome;
  readonly reason: Reason | null;
  readonly flags: readonly Flag[];
  readonly movement: MovementKind | null;
  readonly reportedBy: Side | null;
}

/** What a hand-off between two kinds of holder needs. `purpose` is null when no code exists. */
export interface Credential {
  readonly purpose: GrantPurpose | null;
  readonly required: boolean;
  readonly reporters: readonly Side[];
}

interface Route {
  readonly movement: MovementKind;
  readonly from: readonly HolderKind[];
  readonly to: readonly HolderKind[];
  readonly credential: Credential;
}

const TERMINAL_STATES: ReadonlySet<ParcelState> = new Set([
  "DELIVERED",
  "RETURNED",
  "CANCELLED",
  "LOST",
  "DAMAGED",
  "DISPOSED",
  "SEIZED",
]);
const CLOSED_TO_DELIVERY: ReadonlySet<ParcelState> = new Set([
  "BOOKED",
  "DISPUTED",
  "IN_CUSTODY",
  "RETURNING",
]);
const KEYED_FROM_PAPER: ReadonlySet<MovementKind> = new Set(["COLLECT", "TRANSFER", "RETURN"]);
const PROVED_BY_CODE_ALONE: ReadonlySet<MovementKind> = new Set(["HANDOVER", "RETURN_HANDOVER"]);
const KNOWN = {
  eventKinds: new Set<string>([...MOVEMENT_KINDS, "MANUAL"]),
  parcelStates: new Set<string>(PARCEL_STATES),
  deviceStatuses: new Set<string>(DEVICE_STATUSES),
  sequenceStatuses: new Set<string>(SEQUENCE_STATUSES),
  purposes: new Set<string>(PURPOSES),
  sides: new Set<string>(SIDES),
  legKinds: new Set<string>(LEG_KINDS),
  holderKinds: new Set<string>(HOLDER_KINDS),
};

function route(
  movement: MovementKind,
  from: readonly HolderKind[],
  to: readonly HolderKind[],
  credential: Credential,
): Route {
  return { movement, from, to, credential };
}

const EITHER_SIDE: Credential = { purpose: "TRANSFER", required: false, reporters: SIDES };
const EITHER_SIDE_WITH_CODE: Credential = { ...EITHER_SIDE, required: true };

const ROUTES: readonly Route[] = [
  route("COLLECT", ["SELLER"], ["RIDER"], {
    purpose: "COLLECT",
    required: true,
    reporters: ["RECEIVING"],
  }),
  route("COLLECT", ["SELLER"], ["LOCATION"], {
    purpose: "COLLECT",
    required: false,
    reporters: ["RECEIVING"],
  }),
  route("TRANSFER", ["RIDER"], ["RIDER"], EITHER_SIDE_WITH_CODE),
  route("TRANSFER", ["RIDER"], ["LOCATION"], EITHER_SIDE),
  route("TRANSFER", ["LOCATION"], ["RIDER", "LOCATION"], EITHER_SIDE),
  route("DEPOSIT", ["RIDER"], ["COMPARTMENT"], {
    purpose: "DEPOSIT",
    required: true,
    reporters: ["RECEIVING"],
  }),
  route("HANDOVER", ["RIDER", "LOCATION", "COMPARTMENT"], ["RECIPIENT"], {
    purpose: "HANDOVER",
    required: true,
    reporters: ["RELEASING"],
  }),
  route("PUT_BACK", ["RECIPIENT"], ["RIDER", "LOCATION", "COMPARTMENT"], {
    purpose: null,
    required: false,
    reporters: ["RECEIVING"],
  }),
  route("RETURN", ["RIDER"], ["RIDER"], EITHER_SIDE_WITH_CODE),
  route("RETURN", ["RIDER"], ["LOCATION"], EITHER_SIDE),
  route("RETURN", ["LOCATION", "COMPARTMENT", "OPERATOR"], ["RIDER", "LOCATION"], EITHER_SIDE),
  route("RETURN_HANDOVER", ["RIDER", "LOCATION"], ["SELLER"], {
    purpose: "RETURN",
    required: true,
    reporters: ["RELEASING"],
  }),
  route("TAKE_CUSTODY", ["SELLER", "RIDER", "LOCATION", "COMPARTMENT", "RECIPIENT"], ["OPERATOR"], {
    purpose: null,
    required: false,
    reporters: ["RECEIVING"],
  }),
];

function findRoute(kind: EventKind, from: HolderKind, to: HolderKind): Route | undefined {
  return ROUTES.find(
    (candidate) =>
      (kind === "MANUAL" || kind === candidate.movement) &&
      candidate.from.includes(from) &&
      candidate.to.includes(to),
  );
}

/** Null when no movement joins these kinds. A return leg needs the same as a transfer. */
export function credentialFor(from: HolderKind, to: HolderKind): Credential | null {
  return findRoute("MANUAL", from, to)?.credential ?? null;
}

function isPaired(movement: MovementKind): boolean {
  return movement === "TRANSFER" || movement === "RETURN";
}

function decide(outcome: Outcome, reason: Reason | null = null, flags: Flag[] = []): Decision {
  return { outcome, reason, flags, movement: null, reportedBy: null };
}

function sameHolder(a: Holder, b: Holder): boolean {
  return a.kind === b.kind && a.id === b.id;
}

/** A MANUAL event is judged as the movement its holders and leg describe. */
function routeOf(
  { kind, fromHolder, toHolder }: CustodyEvent,
  legKind: LegKind | null,
): Route | undefined {
  if (sameHolder(fromHolder, toHolder)) return undefined;
  if (kind === "MANUAL" && legKind === "RETURN") {
    const onReturnLeg = findRoute("RETURN", fromHolder.kind, toHolder.kind);
    if (onReturnLeg !== undefined) return onReturnLeg;
  }
  return findRoute(kind, fromHolder.kind, toHolder.kind);
}

function mayStandFor({ kind }: CustodyEvent, movement: MovementKind): boolean {
  return kind !== "MANUAL" || KEYED_FROM_PAPER.has(movement);
}

function requireServerHolder(holder: Holder): void {
  requireId(holder.id);
  requireMember(holder.kind, KNOWN.holderKinds);
}

function requireEvent(event: CustodyEvent): void {
  requireId(event.fromHolder.id);
  requireId(event.toHolder.id);
  requireId(event.parcelId);
  requireId(event.handoverId);
  requireOptionalId(event.legId);
  requireOptionalId(event.grantId);
  requireInteger(event.occurredAtMs);
}

function requireDevice(device: Device): void {
  requireId(device.id);
  requireOptionalId(device.riderId);
  requireOptionalId(device.locationId);
  requireMember(device.statusAtReceipt, KNOWN.deviceStatuses);
  requireFlag(device.isOperations);
  if (device.revokedAtSequence !== null) requireInteger(device.revokedAtSequence);
}

function requireReceipt(receipt: Receipt): void {
  requireInteger(receipt.sequence, 1);
  requireFlag(receipt.signatureValid);
  requireFlag(receipt.prevHashMatches);
  requireMember(receipt.sequenceStatus, KNOWN.sequenceStatuses);
  requireInteger(receipt.receivedAtMs);
  if (receipt.previousEffectiveAtMs !== null) requireInteger(receipt.previousEffectiveAtMs);
}

function requireContext(context: CustodyContext): void {
  const { device, parcel, grant, appliedHandover, settings } = context;
  requireDevice(device);
  requireFlag(context.paperCodeValid);
  requireInteger(settings.clockSkewMs);
  requireInteger(settings.disputeWindowMs);
  requireInteger(settings.pendingWindowMs);
  if (context.legKind !== null) requireMember(context.legKind, KNOWN.legKinds);
  if (parcel !== null) {
    requireServerHolder(parcel.holder);
    requireMember(parcel.state, KNOWN.parcelStates);
    requireFlag(parcel.paymentOutstanding);
    if (parcel.delivery !== null) {
      requireId(parcel.delivery.deviceId);
      requireServerHolder(parcel.delivery.fromHolder);
      requireInteger(parcel.delivery.effectiveAtMs);
    }
  }
  if (grant !== null) {
    requireId(grant.id);
    requireId(grant.parcelId);
    requireOptionalId(grant.legId);
    requireOptionalId(grant.boundRiderId);
    requireOptionalId(grant.consumedHandoverId);
    requireMember(grant.purpose, KNOWN.purposes);
    requireInteger(grant.notBeforeMs);
    requireInteger(grant.expiresAtMs, grant.notBeforeMs + 1);
    requireInteger(grant.offlineCapMs);
    requireFlag(grant.consumed);
    requireFlag(grant.revoked);
    requireFlag(grant.sentToDevice);
    if (grant.lockedAtMs !== null) requireInteger(grant.lockedAtMs);
  }
  if (appliedHandover !== null) {
    requireId(appliedHandover.handoverId);
    requireId(appliedHandover.parcelId);
    requireId(appliedHandover.deviceId);
    requireServerHolder(appliedHandover.fromHolder);
    requireServerHolder(appliedHandover.toHolder);
    requireMember(appliedHandover.reportedBy, KNOWN.sides);
    requireMember(appliedHandover.kind, KNOWN.eventKinds);
  }
}

function standingProblem(device: Device, sequence: number): Reason | null {
  if (device.statusAtReceipt === "ACTIVE") return null;
  if (device.statusAtReceipt !== "REVOKED") return "DEVICE_NOT_ACTIVE";
  if (device.revokedAtSequence !== null && sequence <= device.revokedAtSequence) return null;
  return "REVOKED_DEVICE";
}

function speaksFor(device: Device, holder: Holder): boolean {
  switch (holder.kind) {
    case "RIDER":
      return holder.id === device.riderId;
    case "LOCATION":
      return holder.id === device.locationId;
    case "COMPARTMENT":
      return device.compartmentIds.has(holder.id);
    case "OPERATOR":
      return device.isOperations;
    default:
      return false;
  }
}

function reportingSide(
  event: CustodyEvent,
  { reporters }: Credential,
  device: Device,
): Side | null {
  if (reporters.includes("RECEIVING") && speaksFor(device, event.toHolder)) return "RECEIVING";
  if (reporters.includes("RELEASING") && speaksFor(device, event.fromHolder)) return "RELEASING";
  return null;
}

/** A MANUAL event does not name its movement, so it matches any kind. */
function isReportedAgainBy(applied: AppliedHandover, event: CustodyEvent, device: Device): boolean {
  return (
    applied.deviceId !== device.id &&
    (applied.kind === event.kind || applied.kind === "MANUAL" || event.kind === "MANUAL") &&
    applied.handoverId === event.handoverId &&
    applied.parcelId === event.parcelId &&
    sameHolder(applied.fromHolder, event.fromHolder) &&
    sameHolder(applied.toHolder, event.toHolder)
  );
}

function covers(grant: Grant, event: CustodyEvent, purpose: GrantPurpose | null): boolean {
  const boundRiderTakesPart = [event.fromHolder, event.toHolder].some(
    ({ kind, id }) => kind === "RIDER" && id === grant.boundRiderId,
  );
  return (
    grant.id === event.grantId &&
    grant.parcelId === event.parcelId &&
    (grant.legId === null || grant.legId === event.legId) &&
    grant.purpose === purpose &&
    (grant.boundRiderId === null || boundRiderTakesPart)
  );
}

/** A device cannot know of a lock the server records after the code was used. */
function refusesAsLocked({ lockedAtMs, sentToDevice }: Grant, effectiveMs: number): boolean {
  return lockedAtMs !== null && (!sentToDevice || effectiveMs >= lockedAtMs);
}

function isInTime(grant: Grant, effectiveMs: number, receivedMs: number, skewMs: number): boolean {
  return (
    grant.notBeforeMs - skewMs <= effectiveMs &&
    effectiveMs < grant.expiresAtMs + skewMs &&
    receivedMs - effectiveMs <= grant.offlineCapMs
  );
}

/** A code spent twice on a recipient or seller is never a repeat: it must reach support. */
function judgeRepeat(
  event: CustodyEvent,
  movement: MovementKind,
  { appliedHandover: applied, device }: CustodyContext,
): Decision | null {
  if (
    applied === null ||
    PROVED_BY_CODE_ALONE.has(movement) ||
    !mayStandFor(event, movement) ||
    !isReportedAgainBy(applied, event, device)
  ) {
    return null;
  }
  const reporter = applied.reportedBy === "RELEASING" ? applied.fromHolder : applied.toHolder;
  return decide("DUPLICATE", null, speaksFor(device, reporter) ? [] : ["CONFIRMS_PAIR"]);
}

function credentialProblem(
  event: CustodyEvent,
  { movement, credential }: Route,
  effectiveMs: number,
  receipt: Receipt,
  { grant, paperCodeValid, settings }: CustodyContext,
): Reason | null {
  if (!mayStandFor(event, movement)) return "BAD_GRANT";
  if (event.grantId === null) {
    const paperMissing = event.kind === "MANUAL" && !paperCodeValid;
    return credential.required || paperMissing ? "BAD_GRANT" : null;
  }
  if (
    grant === null ||
    !covers(grant, event, credential.purpose) ||
    refusesAsLocked(grant, effectiveMs) ||
    !isInTime(grant, effectiveMs, receipt.receivedAtMs, settings.clockSkewMs)
  ) {
    return "BAD_GRANT";
  }
  const spentHere = isPaired(movement) && grant.consumedHandoverId === event.handoverId;
  return grant.consumed && !spentHere ? "GRANT_REUSED" : null;
}

function terminalProblem(
  event: CustodyEvent,
  movement: MovementKind,
  effectiveMs: number,
  { state, delivery }: Parcel,
  { device, settings }: CustodyContext,
): Reason | null {
  if (!TERMINAL_STATES.has(state)) return null;
  if (movement !== "PUT_BACK" || state !== "DELIVERED" || delivery === null) {
    return "AFTER_TERMINAL";
  }
  const elapsed = effectiveMs - delivery.effectiveAtMs;
  const mayPutBack =
    delivery.deviceId === device.id &&
    sameHolder(delivery.fromHolder, event.toHolder) &&
    elapsed >= 0 &&
    elapsed < settings.disputeWindowMs;
  return mayPutBack ? null : "AFTER_TERMINAL";
}

function forbids(parcel: Parcel, movement: MovementKind): boolean {
  if (movement === "HANDOVER" || movement === "DEPOSIT") {
    return CLOSED_TO_DELIVERY.has(parcel.state);
  }
  return movement === "COLLECT" && parcel.state === "BOOKED" && parcel.paymentOutstanding;
}

function stateForbids(movement: MovementKind, parcel: Parcel, legKind: LegKind | null): boolean {
  const offReturnLeg = movement === "RETURN" && legKind !== "RETURN";
  return offReturnLeg || forbids(parcel, movement);
}

function judgeReported(
  event: CustodyEvent,
  matched: Route,
  reportedBy: Side,
  receipt: Receipt,
  context: CustodyContext,
): Decision {
  const { parcel, grant, settings } = context;
  const { movement } = matched;
  if (isAhead(event.occurredAtMs, receipt, settings.clockSkewMs)) {
    return decide("CONFLICT", "BAD_TIME");
  }
  if (parcel === null) return decide("PENDING");
  const repeat = judgeRepeat(event, movement, context);
  if (repeat !== null) return repeat;
  const effectiveMs = notBeforePrevious(event.occurredAtMs, receipt);
  const refusal =
    credentialProblem(event, matched, effectiveMs, receipt, context) ??
    terminalProblem(event, movement, effectiveMs, parcel, context);
  if (refusal !== null) return decide("CONFLICT", refusal);
  if (!sameHolder(event.fromHolder, parcel.holder)) return decide("PENDING");
  if (stateForbids(movement, parcel, context.legKind)) return decide("CONFLICT", "WRONG_STATE");
  if (isPaired(movement) && reportedBy === "RELEASING" && event.grantId === null) {
    return decide("APPLY", null, ["UNCONFIRMED"]);
  }
  const knownRisk =
    event.grantId !== null && grant !== null && (grant.revoked || grant.lockedAtMs !== null);
  return decide("APPLY", null, knownRisk ? ["KNOWN_RISK"] : []);
}

function judgeMovement(event: CustodyEvent, receipt: Receipt, context: CustodyContext): Decision {
  const matched = routeOf(event, context.legKind);
  if (matched === undefined) return decide("QUARANTINED", "MALFORMED");
  const reportedBy = reportingSide(event, matched.credential, context.device);
  const decision =
    reportedBy === null
      ? decide("CONFLICT", "WRONG_DEVICE")
      : judgeReported(event, matched, reportedBy, receipt, context);
  const previous = receipt.previousEffectiveAtMs;
  const clockWentBack = previous !== null && event.occurredAtMs < previous;
  return {
    ...decision,
    flags: clockWentBack ? ["CLOCK_SUSPECT", ...decision.flags] : decision.flags,
    movement: matched.movement,
    reportedBy,
  };
}

function isAhead(occurredAtMs: number, receipt: Receipt, clockSkewMs: number): boolean {
  return occurredAtMs > receipt.receivedAtMs + clockSkewMs;
}

function notBeforePrevious(occurredAtMs: number, receipt: Receipt): number {
  return Math.max(occurredAtMs, receipt.previousEffectiveAtMs ?? occurredAtMs);
}

/**
 * The device's effective time after this event, to store with it whatever its outcome.
 *
 * A time too far ahead of receipt leaves it where it was, which is null before any usable time.
 */
export function effectiveTimeMs(
  occurredAtMs: number,
  receipt: Receipt,
  clockSkewMs: number,
): number | null {
  requireReceipt(receipt);
  requireInteger(occurredAtMs);
  requireInteger(clockSkewMs);
  if (isAhead(occurredAtMs, receipt, clockSkewMs)) return receipt.previousEffectiveAtMs;
  return notBeforePrevious(occurredAtMs, receipt);
}

/** Judge what every device event shares, custody or not. Null means it may be used. */
export function judgeEnvelope(receipt: Receipt, device: Device): Decision | null {
  requireReceipt(receipt);
  requireDevice(device);
  if (!receipt.signatureValid) return decide("QUARANTINED", "BAD_SIGNATURE", ["FLAG_DEVICE"]);
  if (!receipt.prevHashMatches) return decide("QUARANTINED", "BROKEN_CHAIN", ["FLAG_DEVICE"]);
  if (receipt.sequenceStatus === "SAME_EVENT") return decide("DUPLICATE");
  if (receipt.sequenceStatus === "DIFFERENT_EVENT") {
    return decide("QUARANTINED", "SEQUENCE_REUSED", ["FLAG_DEVICE"]);
  }
  const problem = standingProblem(device, receipt.sequence);
  return problem === null ? null : decide("CONFLICT", problem);
}

/** Judge a newly received event. `event` is null when its payload did not parse. */
export function judgeEvent(
  event: CustodyEvent | null,
  receipt: Receipt,
  context: CustodyContext,
): Decision {
  requireReceipt(receipt);
  requireContext(context);
  if (event !== null) requireEvent(event);
  if (event === null || routeOf(event, context.legKind) === undefined)
    return decide("QUARANTINED", "MALFORMED");
  return judgeEnvelope(receipt, context.device) ?? judgeMovement(event, receipt, context);
}

/** Judge a stored PENDING event again, with the receipt and device status it arrived with. */
export function rejudgePendingEvent(
  event: CustodyEvent,
  receipt: Receipt,
  context: CustodyContext,
  nowMs: number,
): Decision {
  requireReceipt(receipt);
  requireContext(context);
  requireEvent(event);
  requireInteger(nowMs);
  const decision = judgeMovement(event, receipt, context);
  const windowOver = nowMs - receipt.receivedAtMs >= context.settings.pendingWindowMs;
  return decision.outcome === "PENDING" && windowOver
    ? { ...decision, outcome: "CONFLICT", reason: "NOT_HOLDER" }
    : decision;
}
