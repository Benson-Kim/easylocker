import "../../lib/i18n/settingNames";

import { amountFrom, wholeFrom } from "../../components/staff/typed";
import type { Words } from "../../components/staff/words";
import { formatMoney } from "../../lib/format/values";
import { hasMessage } from "../../lib/i18n/translate";
import { settingHref } from "../../lib/navigation/staffPaths";
import type { PastValue, Setting, SettingDetails, SettingValue } from "./port";

const OPENING_HOURS = new Set(["pickup.staffed_window_hours", "pickup.minimum_notice_hours"]);
const UNITS = ["hours", "minutes", "seconds", "days"] as const;
export type Unit = (typeof UNITS)[number] | "openHours";

/** The server puts the unit only into the name. */
export function unitOf(name: string): Unit | null {
  if (OPENING_HOURS.has(name)) return "openHours";
  return UNITS.find((unit) => name.endsWith(`_${unit}`)) ?? null;
}

export function settingName(
  { name, description }: Pick<Setting, "name" | "description">,
  { t }: Pick<Words, "t">,
): string {
  const key = `setting.name.${name}`;
  return hasMessage(key) ? t(key) : description;
}

export interface Shown {
  name: string;
  kind: string;
  currency: string | null;
}

/** A value as people say it. One of a kind this page does not know is shown as it came. */
export function valueWords(value: SettingValue, shown: Shown, words: Words): string {
  const { t, plural } = words;
  if (typeof value === "boolean") return t(value ? "setting.on" : "setting.off");
  if (typeof value === "number") {
    const unit = unitOf(shown.name);
    return unit ? plural(`setting.unit.${unit}`, value) : value.toLocaleString("en-KE");
  }
  const money = shown.kind === "amount" ? amountFrom(value, shown.currency ?? "") : null;
  return money ? formatMoney(money).trim() : value;
}

/** What a person typed as the server takes it. Null when this setting cannot have it. */
export function typedValue(setting: Setting, text: string): SettingValue | null {
  const { kind, least, most } = setting;
  if (kind === "whole_number") return wholeFrom(text, least ?? 0, most ?? 9_999_999_999);
  if (kind === "amount") {
    const money = amountFrom(text);
    return money && (money.minor / 100).toFixed(2);
  }
  if (kind === "currency") return /^[A-Z]{3}$/.test(text.trim()) ? text.trim() : null;
  if (kind === "switch") return text === "on" ? true : text === "off" ? false : null;
  return null;
}

/** For comparing sizes. Null for what has no size. */
export const sizeOf = ({ kind }: Pick<Setting, "kind">, value: SettingValue): number | null =>
  kind === "amount" ? Number(value) : typeof value === "number" ? value : null;

const GROUPS = {
  pickup: "collect",
  capacity: "collect",
  grants: "codes",
  bookings: "sellers",
  sellers: "sellers",
  pricing: "money",
  liability: "money",
  pay_on_delivery: "money",
  payment: "money",
  custody: "records",
  locations: "places",
  approvals: "people",
  staff: "people",
} as const;
const ORDER = [
  "collect",
  "codes",
  "sellers",
  "money",
  "records",
  "places",
  "people",
  "rest",
] as const;

/** In groups that people look in. A setting this page has never heard of comes last, not away. */
export function grouped(settings: readonly Setting[]) {
  const groupOf = ({ name }: Setting) => {
    const [first = ""] = name.split(".");
    return Object.hasOwn(GROUPS, first) ? GROUPS[first as keyof typeof GROUPS] : "rest";
  };
  return ORDER.map((group) => ({
    group,
    settings: settings.filter((one) => groupOf(one) === group),
  })).filter((one) => one.settings.length > 0);
}

export function found(settings: readonly Setting[], text: string, words: Words) {
  const parts = text.toLowerCase().split(/\s+/).filter(Boolean);
  return settings.filter((setting) => {
    const said = `${settingName(setting, words)} ${setting.name} ${setting.description}`;
    return parts.every((part) => said.toLowerCase().includes(part));
  });
}

const byStart = (a: PastValue, b: PastValue) => a.from - b.from || a.revision - b.revision;

/** The value that counts just before a moment, as the server works it out. */
export function valueBefore(items: readonly PastValue[], at: number): PastValue | null {
  return (
    items
      .filter((one) => one.from < at)
      .sort(byStart)
      .at(-1) ?? null
  );
}

/** What is still to come. Of two for the same moment the later one counts. */
export function plannedIn(items: readonly PastValue[], now: number): readonly PastValue[] {
  return items
    .filter(
      (one) =>
        one.from > now &&
        !items.some((other) => other.from === one.from && other.revision > one.revision),
    )
    .sort(byStart);
}

export function settingsHref(placeId: string | null): string {
  return placeId === null ? "/settings" : `/settings?place=${encodeURIComponent(placeId)}`;
}
export function oneSettingHref(name: string, placeId: string | null): string {
  const path = settingHref(name);
  return placeId === null ? path : `${path}?place=${encodeURIComponent(placeId)}`;
}

/** Differs once a change was made or asked for. Null when a waiting one could not be looked for. */
export function changeMark({ version, waiting }: SettingDetails): number | null {
  if (waiting === "unread") return null;
  return waiting ? -1 - version : version;
}
