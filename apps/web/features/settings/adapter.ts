import type { ApiClient } from "../../lib/api/client";
import { type StaffApi, staffApi } from "../../lib/api/staffApi";
import type { Setting, SettingsPort } from "./port";

const CURRENCY = "pricing.currency";
const HISTORY_SHOWN = 50;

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
      const [currency, history, place] = await Promise.all([
        found.kind === "amount" ? orNull(staff.setting(CURRENCY, {}, signal), signal) : null,
        orNull(
          staff.settingHistory(name, { ...at(placeId), limit: HISTORY_SHOWN }, signal),
          signal,
        ),
        placeName(placeId, signal),
      ]);
      return {
        ...settingOf(found),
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
          })),
          hasMore: history.next_cursor !== null,
        },
      };
    },
    change: ({ name, placeId, version, value, from }, key) =>
      staff.changeSetting(
        name,
        {
          version,
          value,
          effective_from: from === null ? null : new Date(from).toISOString(),
          ...at(placeId),
        },
        key,
      ),
  };
}
