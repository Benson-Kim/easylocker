"use client";

import { useEffect, useState } from "react";

import type { ApiClient } from "../../lib/api/client";
import { staffApi } from "../../lib/api/staffApi";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import type { MenuBadges } from "../shell/MenuList";

const MOST = 50;

export interface WaitingOptions {
  api: ApiClient;
  permissions: readonly string[];
  personId: string;
  pathname: string;
}

/** The part of the address that says whether approvals were just opened or just left. */
const isAtApprovals = (pathname: string) => pathname.startsWith(pages.approvals.path);

/**
 * How many requests of colleagues wait. The one number in the menu, read on arrival and around a visit
 * to the approvals, so that it is worth looking at. A failure shows nothing rather than a wrong number.
 */
export function useWaiting(options: WaitingOptions): MenuBadges {
  const { api, permissions, personId, pathname } = options;
  const { t, plural } = useLanguage();
  const [found, setFound] = useState<{ count: number; hasMore: boolean } | null>(null);
  const seesParcels = permissions.includes("approvals.decide");
  const seesPlaces = permissions.includes("locations.activate");
  const seesSettings = permissions.includes("settings.manage");
  const seesStaff = permissions.includes("staff.approve");
  const visit = isAtApprovals(pathname) ? pathname : "";

  useEffect(() => {
    if (!seesParcels && !seesPlaces && !seesSettings && !seesStaff) return;
    const controller = new AbortController();
    const { signal } = controller;
    const staff = staffApi(api);
    const query = { status: "open", limit: MOST };
    const none = { items: [], next_cursor: null };
    Promise.all([
      seesParcels ? staff.approvals(query, signal) : none,
      seesPlaces ? staff.openings(query, signal) : none,
      seesSettings ? staff.settingRequests(query, signal) : none,
      seesStaff ? staff.staffRequests(query, signal) : none,
    ]).then(
      ([approvals, openings, settings, people]) => {
        if (signal.aborted) return;
        const waiting = [
          ...approvals.items.filter(({ status }) => status === "open"),
          ...openings.items.filter(({ still_applies }) => still_applies),
          ...settings.items.filter(({ status }) => status === "open"),
          ...people.items.filter(({ status }) => status === "open"),
        ].filter(({ requested_by }) => requested_by !== personId);
        setFound({
          count: waiting.length,
          hasMore: [approvals, openings, settings, people].some(
            (page) => page.next_cursor !== null,
          ),
        });
      },
      () => {
        if (!signal.aborted) setFound(null);
      },
    );
    return () => controller.abort();
  }, [api, personId, seesParcels, seesPlaces, seesSettings, seesStaff, visit]);

  if (!found || found.count === 0) return {};
  const { count, hasMore } = found;
  return {
    approvals: {
      short: hasMore ? `${count}+` : String(count),
      words: hasMore ? t("nav.waitingMany", { count }) : plural("nav.waiting", count),
    },
  };
}
