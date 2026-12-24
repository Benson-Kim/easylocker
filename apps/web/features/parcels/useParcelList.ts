"use client";

import { useMemo } from "react";

import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { useLoad } from "../../lib/useLoad";
import { LIST_STALE_AFTER, parcelRow, unsentRow } from "./model";
import type { ParcelListPort, UnsentBooking } from "./port";

export interface ParcelListOptions {
  port: ParcelListPort;
  unsent: readonly UnsentBooking[];
  online: boolean;
}

export function useParcelList({ port, unsent, online }: ParcelListOptions) {
  const messages = useLanguage();
  const format = useTimeFormat();
  const { state, reload } = useLoad(port.load);
  const rows = useMemo(() => {
    if (state.kind !== "ready") return [];
    return [
      ...unsent.map((booking) => unsentRow(booking, messages, format)),
      ...state.value.parcels.map((parcel) => parcelRow(parcel, messages)),
    ];
  }, [state, unsent, messages, format]);
  return {
    state,
    rows,
    reload,
    staleAfter: online ? LIST_STALE_AFTER : undefined,
  };
}
