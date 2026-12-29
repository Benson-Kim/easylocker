import { ageWords, shortId, type Words } from "../../components/staff/words";
import { hasMessage } from "../../lib/i18n/translate";
import {
  DEVICE_KINDS,
  DEVICE_VIEWS,
  type Device,
  type DeviceFilter,
  type DeviceStatus,
} from "./port";

export const SILENT_HOURS = 24;
const HOUR = 3_600_000;

/** The values come from the address bar, so anything unexpected falls back. */
export function deviceFilterFrom(query: { show?: unknown; kind?: unknown }): DeviceFilter {
  return {
    show: DEVICE_VIEWS.find((one) => one === query.show) ?? null,
    kind: DEVICE_KINDS.find((one) => one === query.kind) ?? null,
  };
}

export function devicesHref({ show, kind }: DeviceFilter): string {
  const query = new URLSearchParams();
  if (show) query.set("show", show);
  if (kind) query.set("kind", kind);
  const text = query.toString();
  return text ? `/devices?${text}` : "/devices";
}

export const deviceName = ({ kind, id }: Pick<Device, "kind" | "id">, { t }: Words) =>
  t("device.name", { kind: t(`device.kind.${kind}`), id: shortId(id) });

export function whoseWords(
  { userId, placeId }: Pick<Device, "userId" | "placeId">,
  isMe: (id: string | null) => boolean,
  { t }: Words,
): string {
  if (userId !== null) {
    return isMe(userId) ? t("device.who.you") : t("device.who.person", { id: shortId(userId) });
  }
  return placeId === null ? t("staff.notKnown") : t("device.who.place", { id: shortId(placeId) });
}

export function flagWords(flag: string, { t }: Words): string {
  const key = `device.flag.${flag}`;
  return t(hasMessage(key) ? key : "device.flag.unknown");
}

/** Null while it is quiet for less than a day, and for a device that is not meant to work. */
export function silentFor(device: Device, now: number, words: Words): string | null {
  const { status, lastHeardAt, pairedAt } = device;
  const since = lastHeardAt ?? pairedAt;
  if (status !== "active" || now - since < SILENT_HOURS * HOUR) return null;
  return ageWords(since, now, words);
}

/** Some number below the last one never came. */
export const hasMissing = ({ completeThrough, lastNumber }: Device) => completeThrough < lastNumber;

/** Why it was blocked. Two reasons are the server's own and nobody can choose them. */
export function blockedWords({ blocked }: Pick<Device, "blocked">, { t }: Words): string {
  const reason = blocked?.reason ?? "";
  const keys = [`device.blocked.reason.${reason}`, `device.block.reason.${reason}`];
  return t(keys.find(hasMessage) ?? "staff.notKnown");
}

/** The one thing to know before opening it: what is wrong first, then what is only unusual. */
export function whatToKnow(device: Device, now: number, words: Words): string {
  const { t } = words;
  if (device.status === "registered") {
    return t(device.replacesId ? "device.know.replaces" : "device.know.more");
  }
  if (device.status === "revoked") return blockedWords(device, words);
  if (device.flag !== null) return flagWords(device.flag, words);
  const age = silentFor(device, now, words);
  if (age !== null) return t("device.know.silent", { age });
  return t(hasMissing(device) ? "device.know.missing" : "device.know.nothing");
}

const IN_WRONG_HANDS: ReadonlySet<string> = new Set(["LOST", "STOLEN", "THEFT", "LEFT"]);
/** In wrong hands the codes on it end as well. */
export const losesItsCodes = (reason: string) => IN_WRONG_HANDS.has(reason);

const TAKES_TWO_TO_LIFT: ReadonlySet<string> = new Set(["STOLEN", "THEFT"]);
/** After a theft somebody else than whoever put it on hold lets it work again. */
export const needsAnother = (
  { held }: Pick<Device, "held">,
  isMe: (id: string | null) => boolean,
): boolean => held !== null && TAKES_TWO_TO_LIFT.has(held.reason) && isMe(held.by);

export type DeviceAct = "approve" | "reject" | "hold" | "release" | "block";

const POSSIBLE: Record<DeviceStatus, readonly DeviceAct[]> = {
  registered: ["approve", "reject"],
  active: ["hold", "block"],
  suspended: ["release", "block"],
  revoked: [],
};
/** Two steps never fall to the person who uses the device. Stopping it always may. */
export function possibleActs({ status }: Pick<Device, "status">, isOwn: boolean) {
  return POSSIBLE[status].filter((act) => !isOwn || (act !== "approve" && act !== "release"));
}
