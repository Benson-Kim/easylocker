export type HolderKind = "SELLER" | "RIDER" | "LOCATION" | "COMPARTMENT" | "RECIPIENT" | "OPERATOR";
export type MovementKind =
  | "COLLECT"
  | "TRANSFER"
  | "DEPOSIT"
  | "HANDOVER"
  | "PUT_BACK"
  | "RETURN"
  | "RETURN_HANDOVER"
  | "TAKE_CUSTODY";
export type EventKind = MovementKind | "MANUAL";
export type GrantPurpose = "COLLECT" | "TRANSFER" | "DEPOSIT" | "HANDOVER" | "RETURN" | "SERVICE";
export type DeviceStatus = "REGISTERED" | "ACTIVE" | "SUSPENDED" | "REVOKED";
export type Outcome = "APPLY" | "DUPLICATE" | "PENDING" | "CONFLICT" | "QUARANTINED";
export type Reason =
  | "MALFORMED"
  | "BAD_SIGNATURE"
  | "BROKEN_CHAIN"
  | "REVOKED_DEVICE"
  | "WRONG_DEVICE"
  | "AFTER_TERMINAL"
  | "BAD_GRANT"
  | "GRANT_REUSED"
  | "NOT_HOLDER";
export type Flag = "FLAG_DEVICE" | "KNOWN_RISK";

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
  readonly status: DeviceStatus;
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
  readonly prevHashMatches: boolean;
  readonly sequenceSeen: boolean;
}

export interface Parcel {
  readonly state: string;
  readonly holder: Holder;
  readonly delivery: { readonly deviceId: string; readonly occurredAtMs: number } | null;
}

export interface Grant {
  readonly id: string;
  readonly parcelId: string;
  readonly legId: string | null;
  readonly purpose: GrantPurpose;
  readonly notBeforeMs: number;
  readonly expiresAtMs: number;
  readonly consumed: boolean;
  readonly consumedHandoverId: string | null;
  readonly revoked: boolean;
}

/** The already applied event that carries the judged event's handoverId, if any. */
export interface AppliedHandover {
  readonly handoverId: string;
  readonly deviceId: string;
  readonly fromHolder: Holder;
  readonly toHolder: Holder;
}

export interface CustodySettings {
  readonly clockSkewMs: number;
  readonly disputeWindowMs: number;
  readonly pendingWindowMs: number;
}

export interface CustodyContext {
  readonly device: Device;
  readonly parcel: Parcel;
  readonly grant: Grant | null;
  readonly appliedHandover: AppliedHandover | null;
  readonly settings: CustodySettings;
}

export interface Decision {
  readonly outcome: Outcome;
  readonly reason: Reason | null;
  readonly flags: readonly Flag[];
}

interface Movement {
  readonly kind: MovementKind;
  readonly from: readonly HolderKind[];
  readonly to: readonly HolderKind[];
  readonly purpose: GrantPurpose | null;
  readonly grantOptionalTo: readonly HolderKind[];
}

const TERMINAL_STATES: ReadonlySet<string> = new Set([
  "DELIVERED",
  "RETURNED",
  "CANCELLED",
  "LOST",
  "DAMAGED",
  "DISPOSED",
]);

const CARRIERS: readonly HolderKind[] = ["RIDER", "LOCATION"];
const STORES: readonly HolderKind[] = ["LOCATION", "COMPARTMENT"];
const KEEPERS: readonly HolderKind[] = ["RIDER", "LOCATION", "COMPARTMENT"];

function movement(
  kind: MovementKind,
  from: readonly HolderKind[],
  to: readonly HolderKind[],
  purpose: GrantPurpose | null = null,
  grantOptionalTo: readonly HolderKind[] = [],
): Movement {
  return { kind, from, to, purpose, grantOptionalTo };
}

const MOVEMENTS: readonly Movement[] = [
  movement("COLLECT", ["SELLER"], CARRIERS, "COLLECT", ["LOCATION"]),
  movement("TRANSFER", ["RIDER"], ["LOCATION"], "TRANSFER", CARRIERS),
  movement("TRANSFER", ["LOCATION"], CARRIERS, "TRANSFER", CARRIERS),
  movement("DEPOSIT", ["RIDER"], ["COMPARTMENT"], "DEPOSIT"),
  movement("HANDOVER", KEEPERS, ["RECIPIENT"], "HANDOVER"),
  movement("PUT_BACK", ["RECIPIENT"], STORES),
  movement("RETURN", [...KEEPERS, "OPERATOR"], CARRIERS, "TRANSFER", CARRIERS),
  movement("RETURN_HANDOVER", CARRIERS, ["SELLER"], "RETURN"),
  movement("TAKE_CUSTODY", [...KEEPERS, "SELLER", "RECIPIENT"], ["OPERATOR"]),
];

function decide(outcome: Outcome, reason: Reason | null = null, flags: Flag[] = []): Decision {
  return { outcome, reason, flags };
}

function sameHolder(a: Holder, b: Holder): boolean {
  return a.kind === b.kind && a.id === b.id;
}

/** A MANUAL event takes the rules of the movement its holders describe. */
function movementOf(event: CustodyEvent): Movement | undefined {
  if (sameHolder(event.fromHolder, event.toHolder)) return undefined;
  return MOVEMENTS.find(
    ({ kind, from, to }) =>
      (event.kind === kind || event.kind === "MANUAL") &&
      from.includes(event.fromHolder.kind) &&
      to.includes(event.toHolder.kind),
  );
}

function acceptsSequence(device: Device, sequence: number): boolean {
  if (device.status === "ACTIVE") return true;
  return device.revokedAtSequence !== null && sequence <= device.revokedAtSequence;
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

function mayReport(device: Device, event: CustodyEvent): boolean {
  if (event.toHolder.kind === "OPERATOR") return speaksFor(device, event.toHolder);
  return speaksFor(device, event.fromHolder) || speaksFor(device, event.toHolder);
}

function isOtherHalf(applied: AppliedHandover, event: CustodyEvent, deviceId: string): boolean {
  return (
    applied.deviceId !== deviceId &&
    applied.handoverId === event.handoverId &&
    sameHolder(applied.fromHolder, event.fromHolder) &&
    sameHolder(applied.toHolder, event.toHolder)
  );
}

function covers(
  grant: Grant,
  event: CustodyEvent,
  purpose: GrantPurpose | null,
  skewMs: number,
): boolean {
  return (
    grant.id === event.grantId &&
    grant.parcelId === event.parcelId &&
    (grant.legId === null || grant.legId === event.legId) &&
    grant.purpose === purpose &&
    grant.notBeforeMs - skewMs <= event.occurredAtMs &&
    event.occurredAtMs < grant.expiresAtMs + skewMs
  );
}

function grantRefusal(
  event: CustodyEvent,
  { purpose, grantOptionalTo }: Movement,
  { grant, settings }: CustodyContext,
): Reason | null {
  if (event.grantId === null) {
    return purpose === null || grantOptionalTo.includes(event.toHolder.kind) ? null : "BAD_GRANT";
  }
  if (grant === null || !covers(grant, event, purpose, settings.clockSkewMs)) return "BAD_GRANT";
  return grant.consumed && grant.consumedHandoverId !== event.handoverId ? "GRANT_REUSED" : null;
}

function terminalRefusal(
  kind: MovementKind,
  event: CustodyEvent,
  { parcel, device, settings }: CustodyContext,
): Reason | null {
  if (!TERMINAL_STATES.has(parcel.state)) return null;
  if (kind !== "PUT_BACK" || parcel.state !== "DELIVERED" || parcel.delivery === null) {
    return "AFTER_TERMINAL";
  }
  if (parcel.delivery.deviceId !== device.id) return "WRONG_DEVICE";
  const elapsed = event.occurredAtMs - parcel.delivery.occurredAtMs;
  return elapsed >= 0 && elapsed < settings.disputeWindowMs ? null : "AFTER_TERMINAL";
}

function judgeAgainstParcel(event: CustodyEvent, context: CustodyContext): Decision {
  const resolved = movementOf(event);
  if (resolved === undefined) return decide("QUARANTINED", "MALFORMED");
  const { device, parcel, grant, appliedHandover } = context;
  if (
    (resolved.kind === "TRANSFER" || resolved.kind === "RETURN") &&
    appliedHandover !== null &&
    isOtherHalf(appliedHandover, event, device.id)
  ) {
    return decide("DUPLICATE");
  }
  const refusal =
    grantRefusal(event, resolved, context) ?? terminalRefusal(resolved.kind, event, context);
  if (refusal !== null) return decide("CONFLICT", refusal);
  if (!sameHolder(event.fromHolder, parcel.holder)) return decide("PENDING");
  const usedRevoked = event.grantId !== null && grant?.revoked === true;
  return decide("APPLY", null, usedRevoked ? ["KNOWN_RISK"] : []);
}

/** Judge a newly received event. `event` is null when its payload did not parse. */
export function judgeEvent(
  event: CustodyEvent | null,
  receipt: Receipt,
  context: CustodyContext,
): Decision {
  if (event === null || movementOf(event) === undefined) return decide("QUARANTINED", "MALFORMED");
  if (!receipt.signatureValid) return decide("QUARANTINED", "BAD_SIGNATURE", ["FLAG_DEVICE"]);
  if (!receipt.prevHashMatches) return decide("QUARANTINED", "BROKEN_CHAIN", ["FLAG_DEVICE"]);
  if (receipt.sequenceSeen) return decide("DUPLICATE");
  if (!acceptsSequence(context.device, receipt.sequence)) {
    return decide("CONFLICT", "REVOKED_DEVICE");
  }
  if (!mayReport(context.device, event)) return decide("CONFLICT", "WRONG_DEVICE");
  return judgeAgainstParcel(event, context);
}

/** Judge a stored PENDING event again. Its receipt checks passed when it arrived. */
export function rejudgePendingEvent(
  event: CustodyEvent,
  context: CustodyContext,
  receivedAtMs: number,
  nowMs: number,
): Decision {
  const decision = judgeAgainstParcel(event, context);
  const windowOver = nowMs - receivedAtMs >= context.settings.pendingWindowMs;
  return decision.outcome === "PENDING" && windowOver ? decide("CONFLICT", "NOT_HOLDER") : decision;
}
