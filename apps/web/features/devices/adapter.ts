import type { ApiClient } from "../../lib/api/client";
import { type StaffApi, staffApi } from "../../lib/api/staffApi";
import { SILENT_HOURS } from "./model";
import type { Device, DeviceFilter, DevicesPort } from "./port";

const PAGE_SIZE = 25;
const PROBLEMS_SHOWN = 10;

type DeviceDto = Awaited<ReturnType<StaffApi["devices"]>>["items"][number];

const instant = (value: string | null) => (value === null ? null : Date.parse(value));

const deviceOf = (item: DeviceDto): Device => ({
  id: item.id,
  version: item.version,
  kind: item.kind,
  status: item.status,
  userId: item.user_id,
  placeId: item.location_id,
  appVersion: item.app_version,
  model: item.model,
  keyKept: item.verified_protection ?? item.claimed_protection,
  lastHeardAt: instant(item.last_contact_at),
  batteryPercent: item.battery_pct,
  lastNumber: item.last_sequence,
  completeThrough: item.acknowledged_through,
  replacesId: item.replaces_device_id,
  flag: item.flagged_at === null ? null : (item.flag_reason ?? ""),
  pairedAt: Date.parse(item.created_at),
  held:
    item.suspended_at === null || item.suspension_reason === null
      ? null
      : {
          at: Date.parse(item.suspended_at),
          reason: item.suspension_reason,
          note: item.suspension_note ?? "",
          by: item.suspended_by,
        },
  blocked:
    item.revoked_at === null
      ? null
      : {
          at: Date.parse(item.revoked_at),
          reason: item.revocation_reason ?? "",
          trusted: item.revoked_at_sequence ?? item.last_sequence,
        },
});

function queryOf({ show, kind }: DeviceFilter) {
  const of = kind ? { kind } : {};
  if (show === null) return of;
  if (show === "flagged") return { ...of, flagged: true };
  if (show === "silent") return { ...of, silent_hours: SILENT_HOURS };
  return { ...of, status: show };
}

export interface DeviceReader {
  seesPlaces: boolean;
  seesProblems: boolean;
}

export function devicesAdapter(api: ApiClient, reader: DeviceReader): DevicesPort {
  const staff = staffApi(api);
  return {
    list: async (filter, cursor, signal) => {
      const page = await staff.devices({ limit: PAGE_SIZE, cursor, ...queryOf(filter) }, signal);
      return {
        asOf: Date.parse(page.as_of),
        devices: page.items.map(deviceOf),
        nextCursor: page.next_cursor,
      };
    },
    load: async (deviceId, signal) => {
      const orElse = <Value, Other>(asked: Promise<Value>, other: Other) =>
        asked.catch(() => {
          signal.throwIfAborted();
          return other;
        });
      const found = await staff.device(deviceId, signal);
      const device = deviceOf(found);
      const [place, old, problems] = await Promise.all([
        device.placeId !== null && reader.seesPlaces
          ? orElse(staff.place(device.placeId, signal), null)
          : null,
        device.replacesId !== null && device.status === "registered"
          ? orElse(staff.device(device.replacesId, signal).then(deviceOf), "unread" as const)
          : null,
        reader.seesProblems
          ? orElse(
              staff.problems(
                { device_id: deviceId, status: "open", limit: PROBLEMS_SHOWN },
                signal,
              ),
              null,
            )
          : null,
      ]);
      return {
        ...device,
        asOf: Date.parse(found.as_of),
        placeName: place?.name ?? null,
        old,
        problems: problems && {
          items: problems.items.map((item) => ({
            id: item.id,
            title: {
              kind: item.kind,
              missing:
                item.first_missing !== null && item.last_missing !== null
                  ? { first: item.first_missing, last: item.last_missing }
                  : null,
            },
            raisedAt: Date.parse(item.created_at),
          })),
          hasMore: problems.next_cursor !== null,
        },
      };
    },
    approve: ({ deviceId, version }, key) => staff.approveDevice(deviceId, { version }, key),
    hold: ({ deviceId, version, reason, note }, key) =>
      staff.holdDevice(deviceId, { version, reason, note }, key),
    release: ({ deviceId, version }, key) => staff.releaseDevice(deviceId, { version }, key),
    block: ({ deviceId, version, reason, trusted }, key) =>
      staff.revokeDevice(deviceId, { version, reason, after_sequence: trusted }, key),
  };
}
