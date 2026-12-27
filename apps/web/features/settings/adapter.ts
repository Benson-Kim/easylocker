import type { ApiClient } from "../../lib/api/client";
import { type StaffApi, staffApi } from "../../lib/api/staffApi";
import type { Setting, SettingsPort } from "./port";

const CURRENCY = "pricing.currency";
const HISTORY_SHOWN = 50;
const WAITING_READ = 100;

type SettingDto = Awaited<ReturnType<StaffApi["settings"]>>["items"][number];

const settingOf = (item: SettingDto): Setting => ({
  name: item.name,
  description: item.description,
  kind: item.kind,
  least: item.minimum,
  most: item.maximum,
  value: item.value,
  source: item.source,
  isPerPlace: item.allowed_scopes.includes("location"),
  canDiffer: item.allowed_scopes.length > 1,
  isUsed: item.in_use,
  needsTwo: item.needs_two_people ?? false,
});

const text = (value: unknown) => (typeof value === "string" ? value : null);

export function settingsAdapter(
  api: ApiClient,
  { seesPlaces }: { seesPlaces: boolean },
): SettingsPort {
  const staff = staffApi(api);
  const orNull = <Value>(asked: Promise<Value>, signal: AbortSignal) =>
    asked.catch(() => {
      signal.throwIfAborted();
      return null;
    });
  const placeName = async (placeId: string | null, signal: AbortSignal) =>
    placeId !== null && seesPlaces
      ? ((await orNull(staff.place(placeId, signal), signal))?.name ?? null)
      : null;
  const waitingFor = async (name: string, placeId: string | null, signal: AbortSignal) => {
    const page = await orNull(
      staff.settingRequests({ status: "open", limit: WAITING_READ }, signal),
      signal,
    );
    if (!page) return "unread";
    const found = page.items.find(
      (one) =>
        one.name === name &&
        one.location_id === placeId &&
        one.organisation_id === null &&
        one.status === "open",
    );
    if (!found) return page.next_cursor === null ? null : "unread";
    return {
      id: found.id,
      value: found.value,
      from: found.effective_from === null ? null : Date.parse(found.effective_from),
      reason: found.reason,
      by: found.requested_by,
      askedAt: Date.parse(found.created_at),
      endsAt: Date.parse(found.expires_at),
    };
  };
  const at = (placeId: string | null) => (placeId === null ? {} : { location_id: placeId });
  return {
    list: async (placeId, signal) => {
      const [found, name] = await Promise.all([
        staff.settings(at(placeId), signal),
        placeName(placeId, signal),
      ]);
      const settings = found.items.map(settingOf);
      return {
        asOf: Date.parse(found.as_of),
        settings: placeId === null ? settings : settings.filter((one) => one.isPerPlace),
        currency: text(settings.find((one) => one.name === CURRENCY)?.value),
        placeName: name,
      };
    },
    load: async (name, placeId, signal) => {
      const found = await staff.setting(name, at(placeId), signal);
      const setting = settingOf(found);
      const [currency, history, place, waiting] = await Promise.all([
        found.kind === "amount" ? orNull(staff.setting(CURRENCY, {}, signal), signal) : null,
        orNull(
          staff.settingHistory(name, { ...at(placeId), limit: HISTORY_SHOWN }, signal),
          signal,
        ),
        placeName(placeId, signal),
        setting.needsTwo ? waitingFor(name, placeId, signal) : null,
      ]);
      return {
        ...setting,
        asOf: Date.parse(found.as_of),
        version: found.version,
        currency: text(currency?.value),
        placeName: place,
        history: history && {
          items: history.items.map((item) => ({
            id: item.id,
            revision: item.revision,
            value: item.value,
            from: Date.parse(item.effective_from),
            by: item.changed_by,
            savedAt: Date.parse(item.created_at),
            reason: item.reason,
            approvedBy: item.approved_by ?? null,
          })),
          hasMore: history.next_cursor !== null,
        },
        keepsReason: found.needs_two_people !== undefined,
        waiting,
      };
    },
    change: ({ name, placeId, version, value, from, reason, needsTwo }, key) => {
      const change = {
        version,
        value,
        effective_from: from === null ? null : new Date(from).toISOString(),
        ...at(placeId),
        ...(reason === null ? {} : { reason }),
      };
      return needsTwo
        ? staff.askSetting({ ...change, name, reason: reason ?? "" }, key)
        : staff.changeSetting(name, change, key);
    },
  };
}
