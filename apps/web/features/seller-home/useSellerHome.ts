"use client";

import { useEffect, useMemo, useRef } from "react";

import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { useLoad } from "../../lib/useLoad";
import { homeScreen, type Seller } from "./model";
import type { SellerHomePort } from "./port";

const MINUTE = 60_000;
const STALE_AFTER = 15 * MINUTE;

export interface SellerHomeOptions {
  port: SellerHomePort;
  online: boolean;
  seller: Seller;
  /** Bookings kept on this device. */
  drafts: number;
  onLoaded?: ((asOf: number) => void) | undefined;
}

export function useSellerHome({ port, online, seller, drafts, onLoaded }: SellerHomeOptions) {
  const messages = useLanguage();
  const { state, reload } = useLoad(port.load);

  const wasOnline = useRef(online);
  useEffect(() => {
    if (online && !wasOnline.current) reload();
    wasOnline.current = online;
  }, [online, reload]);

  const summary = state.kind === "ready" ? state.value : null;
  const asOf = summary?.asOf ?? null;
  useEffect(() => {
    if (asOf !== null) onLoaded?.(asOf);
  }, [asOf, onLoaded]);

  const { status, canBook, isAdministrator, registrationHref } = seller;
  const screen = useMemo(
    () =>
      summary &&
      homeScreen(summary, { status, canBook, isAdministrator, registrationHref }, messages),
    [summary, status, canBook, isAdministrator, registrationHref, messages],
  );
  return {
    state,
    screen,
    reload,
    online,
    drafts,
    isActive: status === "active",
    canBook,
    staleAfter: online ? STALE_AFTER : undefined,
  };
}

export type SellerHomeWorkflow = ReturnType<typeof useSellerHome>;
