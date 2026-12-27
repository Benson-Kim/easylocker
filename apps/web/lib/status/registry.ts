import {
  CalendarOutlined,
  CheckCircleFilled,
  ClockCircleOutlined,
  CloseCircleFilled,
  CloudUploadOutlined,
  ClusterOutlined,
  DeleteOutlined,
  DisconnectOutlined,
  ExclamationCircleFilled,
  ExportOutlined,
  EyeInvisibleOutlined,
  FileSearchOutlined,
  FlagOutlined,
  FormOutlined,
  GiftOutlined,
  HourglassOutlined,
  ImportOutlined,
  InboxOutlined,
  LockOutlined,
  MessageOutlined,
  MinusCircleOutlined,
  MobileOutlined,
  PauseCircleOutlined,
  QuestionCircleOutlined,
  RiseOutlined,
  RollbackOutlined,
  SendOutlined,
  ShopOutlined,
  StopFilled,
  StopOutlined,
  SyncOutlined,
  ToolOutlined,
  TransactionOutlined,
  TruckOutlined,
  WalletOutlined,
  WarningOutlined,
} from "@ant-design/icons";
import type { ComponentType } from "react";

import type { MessageKey } from "../i18n/translate";
import type { Tone } from "../../theme/tokens";

export interface StatusLook {
  tone: Tone;
  Icon: ComponentType<{ className?: string; "aria-hidden"?: boolean }>;
}

export interface StatusEntry extends StatusLook {
  label: MessageKey;
  meaning: MessageKey;
}

const unknownLook: StatusLook = { tone: "unknown", Icon: QuestionCircleOutlined };

const looks = {
  payment: {
    PENDING: { tone: "moving", Icon: MobileOutlined },
    PAID: { tone: "done", Icon: CheckCircleFilled },
    FAILED: { tone: "failed", Icon: CloseCircleFilled },
    CANCELLED: { tone: "neutral", Icon: StopOutlined },
    EXPIRED: { tone: "attention", Icon: ClockCircleOutlined },
    UNKNOWN: unknownLook,
    PARTIALLY_REFUNDED: { tone: "neutral", Icon: TransactionOutlined },
    REFUNDED: { tone: "neutral", Icon: TransactionOutlined },
  },
  payOnDelivery: {
    EXPECTED: { tone: "neutral", Icon: WalletOutlined },
    CLAIMED_PAID: { tone: "attention", Icon: MessageOutlined },
    CONFIRMED: { tone: "done", Icon: CheckCircleFilled },
    DISPUTED: { tone: "attention", Icon: FlagOutlined },
    WAIVED: { tone: "neutral", Icon: GiftOutlined },
  },
  parcel: {
    BOOKED: { tone: "neutral", Icon: FormOutlined },
    READY: { tone: "moving", Icon: InboxOutlined },
    IN_TRANSIT: { tone: "moving", Icon: TruckOutlined },
    AT_HUB: { tone: "moving", Icon: ClusterOutlined },
    OUT_FOR_DELIVERY: { tone: "moving", Icon: SendOutlined },
    AT_POINT: { tone: "collect", Icon: ShopOutlined },
    IN_LOCKER: { tone: "collect", Icon: LockOutlined },
    DELIVERED: { tone: "done", Icon: CheckCircleFilled },
    DISPUTED: { tone: "attention", Icon: FlagOutlined },
    EXPIRED: { tone: "attention", Icon: HourglassOutlined },
    RETURNING: { tone: "moving", Icon: RollbackOutlined },
    RETURNED: { tone: "neutral", Icon: ImportOutlined },
    IN_CUSTODY: { tone: "attention", Icon: PauseCircleOutlined },
    DISPOSED: { tone: "neutral", Icon: DeleteOutlined },
    CANCELLED: { tone: "neutral", Icon: StopOutlined },
    LOST: { tone: "failed", Icon: EyeInvisibleOutlined },
    DAMAGED: { tone: "failed", Icon: WarningOutlined },
    UNKNOWN: unknownLook,
  },
  location: {
    PLANNED: { tone: "neutral", Icon: CalendarOutlined },
    ACTIVE: { tone: "done", Icon: CheckCircleFilled },
    OFFLINE: { tone: "attention", Icon: DisconnectOutlined },
    FAULT: { tone: "failed", Icon: ToolOutlined },
    DRAINING: { tone: "attention", Icon: ExportOutlined },
    INACTIVE: { tone: "neutral", Icon: MinusCircleOutlined },
    SUSPENDED: { tone: "attention", Icon: StopFilled },
    UNKNOWN: unknownLook,
  },
  custodyException: {
    OPEN: { tone: "attention", Icon: ExclamationCircleFilled },
    IN_REVIEW: { tone: "moving", Icon: FileSearchOutlined },
    ESCALATED: { tone: "attention", Icon: RiseOutlined },
    RESOLVED: { tone: "done", Icon: CheckCircleFilled },
  },
  case: {
    OPEN: { tone: "attention", Icon: ExclamationCircleFilled },
    IN_PROGRESS: { tone: "moving", Icon: FileSearchOutlined },
    WAITING_ON_CUSTOMER: { tone: "attention", Icon: MessageOutlined },
    RESOLVED: { tone: "done", Icon: CheckCircleFilled },
    CLOSED: { tone: "neutral", Icon: MinusCircleOutlined },
  },
  document: {
    WAITING: { tone: "moving", Icon: FileSearchOutlined },
    ACCEPTED: { tone: "done", Icon: CheckCircleFilled },
    REJECTED: { tone: "failed", Icon: CloseCircleFilled },
    EXPIRED: { tone: "attention", Icon: HourglassOutlined },
  },
  organisation: {
    pending: { tone: "moving", Icon: FileSearchOutlined },
    active: { tone: "done", Icon: CheckCircleFilled },
    suspended: { tone: "attention", Icon: StopFilled },
    closed: { tone: "neutral", Icon: MinusCircleOutlined },
  },
  member: {
    invited: { tone: "moving", Icon: SendOutlined },
    active: { tone: "done", Icon: CheckCircleFilled },
  },
  sync: {
    NOT_SENT: { tone: "attention", Icon: CloudUploadOutlined },
    SENDING: { tone: "moving", Icon: SyncOutlined },
    NO_REPLY: unknownLook,
    REFUSED: { tone: "failed", Icon: CloseCircleFilled },
  },
} satisfies Record<string, Record<string, StatusLook>>;

export type StatusDomain = keyof typeof looks;
export type StatusCode<Domain extends StatusDomain> = keyof (typeof looks)[Domain] & string;

type StatusWords = {
  [Domain in StatusDomain]: `status.${Domain}.${StatusCode<Domain>}.${"label" | "meaning"}`;
}[StatusDomain];
/** Fails to compile when a status above has no words in the catalogue. */
type StatusWithoutWords = Exclude<StatusWords, MessageKey>;
const everyStatusHasWords: [StatusWithoutWords] extends [never] ? true : StatusWithoutWords = true;
void everyStatusHasWords;

const unknownEntry: StatusEntry = {
  ...unknownLook,
  label: "status.unknown.label",
  meaning: "status.unknown.meaning",
};

export const STATUS_DOMAINS = Object.keys(looks) as StatusDomain[];

export function statusCodes(domain: StatusDomain): string[] {
  return Object.keys(looks[domain]);
}

export function statusEntry(domain: StatusDomain, code: string): StatusEntry {
  const domainLooks: Record<string, StatusLook> = looks[domain];
  const look = Object.hasOwn(domainLooks, code) ? domainLooks[code] : undefined;
  if (!look) return unknownEntry;
  return {
    ...look,
    label: `status.${domain}.${code}.label` as MessageKey,
    meaning: `status.${domain}.${code}.meaning` as MessageKey,
  };
}
