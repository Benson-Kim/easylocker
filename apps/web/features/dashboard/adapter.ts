import type { ApiClient } from "../../lib/api/client";
import { staffApi } from "../../lib/api/staffApi";
import { urgentProblems } from "../problems/urgent";
import type { Count, Counted, DashboardPort } from "./port";

const MOST = 50;
export const SILENT_HOURS = 24;

interface Listed {
  as_of: string;
  items: readonly { created_at: string }[];
  next_cursor: string | null;
}

export interface OverviewReader {
  personId: string;
  permissions: readonly string[];
}

/** Counts by reading one page of each list, because the server has no counts. */
export function dashboardAdapter(api: ApiClient, reader: OverviewReader): DashboardPort {
  const staff = staffApi(api);
  const { personId, permissions } = reader;
  const page = { limit: MOST };
  const others = <Item extends { requested_by: string | null }>(items: readonly Item[]) =>
    items.filter(({ requested_by }) => requested_by !== personId);
  const isOpen = ({ status }: { status: string }) => status === "open";
  const places = (status: string) => (signal: AbortSignal) =>
    staff.places({ ...page, status }, signal);

  const lists: Record<
    Counted,
    { needs: string; ask: (signal: AbortSignal) => Promise<Listed>; hasOldest?: true }
  > = {
    calls: {
      needs: "custody_exceptions.read",
      hasOldest: true,
      ask: (signal) => urgentProblems(staff, MOST, signal),
    },
    notices: {
      needs: "staff.approve",
      hasOldest: true,
      ask: (signal) => staff.staffNotices({ ...page, seen: false }, signal),
    },
    people: {
      needs: "staff.approve",
      hasOldest: true,
      ask: async (signal) => {
        const found = await staff.staffRequests({ ...page, status: "open" }, signal);
        return { ...found, items: others(found.items).filter(isOpen) };
      },
    },
    settings: {
      needs: "settings.manage",
      hasOldest: true,
      ask: async (signal) => {
        const found = await staff.settingRequests({ ...page, status: "open" }, signal);
        return { ...found, items: others(found.items).filter(isOpen) };
      },
    },
    approvals: {
      needs: "approvals.decide",
      hasOldest: true,
      ask: async (signal) => {
        const found = await staff.approvals({ ...page, status: "open" }, signal);
        const items = others(found.items).filter(isOpen);
        return { ...found, items };
      },
    },
    openings: {
      needs: "locations.activate",
      hasOldest: true,
      ask: async (signal) => {
        const found = await staff.openings({ ...page, status: "open" }, signal);
        return { ...found, items: others(found.items).filter((one) => one.still_applies) };
      },
    },
    passedUp: {
      needs: "custody_exceptions.read",
      hasOldest: true,
      ask: (signal) => staff.problems({ ...page, status: "escalated" }, signal),
    },
    problems: {
      needs: "custody_exceptions.read",
      hasOldest: true,
      ask: (signal) => staff.problems({ ...page, status: "open" }, signal),
    },
    sellers: {
      needs: "organisations.review",
      hasOldest: true,
      ask: (signal) => staff.sellers({ ...page, status: "pending" }, signal),
    },
    devicesWaiting: {
      needs: "devices.read",
      hasOldest: true,
      ask: (signal) => staff.devices({ ...page, status: "registered" }, signal),
    },
    devicesFlagged: {
      needs: "devices.read",
      ask: (signal) => staff.devices({ ...page, flagged: true }, signal),
    },
    devicesSilent: {
      needs: "devices.read",
      ask: (signal) => staff.devices({ ...page, silent_hours: SILENT_HOURS }, signal),
    },
    placesFault: { needs: "locations.read", ask: places("fault") },
    placesOffline: { needs: "locations.read", ask: places("offline") },
    placesSuspended: { needs: "locations.read", ask: places("suspended") },
    placesClosing: { needs: "locations.read", ask: places("draining") },
  };

  return {
    load: async (signal) => {
      const asked = (Object.keys(lists) as Counted[]).filter((of) =>
        permissions.includes(lists[of].needs),
      );
      const mayAdd = permissions.includes("staff.approve");
      const [found, teams] = await Promise.all([
        Promise.allSettled(asked.map((of) => lists[of].ask(signal))),
        mayAdd
          ? staff.staffTeams(signal).then(
              ({ items }) => items.filter((one) => !one.is_enough),
              () => null,
            )
          : undefined,
      ]);
      signal.throwIfAborted();
      const failed = found.find((one) => one.status === "rejected");
      const read = found.flatMap((one) => (one.status === "fulfilled" ? [one.value] : []));
      if (read.length === 0 && failed) throw failed.reason;
      const counts = asked.map((of, index): Count => {
        const one = found[index];
        if (one?.status !== "fulfilled") {
          return { of, count: null, hasMore: false, oldestAt: null };
        }
        const { items, next_cursor } = one.value;
        const times = items.map(({ created_at }) => Date.parse(created_at));
        const isKnown = lists[of].hasOldest && times.length > 0 && next_cursor === null;
        return {
          of,
          count: items.length,
          hasMore: next_cursor !== null,
          oldestAt: isKnown ? Math.min(...times) : null,
        };
      });
      return {
        asOf: Math.min(...read.map(({ as_of }) => Date.parse(as_of))),
        version: 1,
        counts,
        ...(teams === undefined ? {} : { tooFew: teams }),
      };
    },
  };
}
