"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { type Cursors, useKeptPlace, usePlaceInList } from "../../lib/listPlace";
import { useLoad } from "../../lib/useLoad";
import { cursorsOf } from "../../lib/usePaged";
import {
  filterCount,
  isFiltered,
  LIST_STALE_AFTER,
  noFilters,
  noMatchWords,
  parcelRow,
  unsentRow,
} from "./model";
import type { ParcelFilters, ParcelListPort, UnsentBooking } from "./port";

export interface ParcelListOptions {
  port: ParcelListPort;
  unsent: readonly UnsentBooking[];
  online: boolean;
  /** Kept by the caller, so coming back from a parcel shows the same list. */
  filters: ParcelFilters;
  onFilter: (filters: ParcelFilters) => void;
  canBook: boolean;
  onLoaded?: ((asOf: number) => void) | undefined;
  /** Opens with the filters showing, on a phone. */
  startsFiltering?: boolean;
}

export function useParcelList(options: ParcelListOptions) {
  const { port, unsent, online, filters, onFilter, canBook, onLoaded } = options;
  const { startsFiltering = false } = options;
  const messages = useLanguage();
  const format = useTimeFormat();
  /** The cursor of every page opened so far. The first page has none. */
  const kept = useKeptPlace();
  const question = JSON.stringify(filters);
  const [cursors, setCursors] = useState<Cursors>(() => cursorsOf(kept, question));
  const cursor = cursors.at(-1) ?? null;
  const load = useCallback(
    (signal: AbortSignal) => port.load(filters, cursor, signal),
    [port, filters, cursor],
  );
  const { state, reload } = useLoad(load);
  usePlaceInList({ kept, question, cursors, isReady: state.kind === "ready" });

  const wasOnline = useRef(online);
  useEffect(() => {
    if (online && !wasOnline.current) reload();
    wasOnline.current = online;
  }, [online, reload]);

  const asOf = state.kind === "ready" ? state.value.asOf : null;
  useEffect(() => {
    if (asOf !== null) onLoaded?.(asOf);
  }, [asOf, onLoaded]);

  const isFirstPage = cursors.length === 1;
  const filtered = isFiltered(filters);
  const rows = useMemo(() => {
    const parcels = state.kind === "ready" ? state.value.parcels : [];
    return parcels.map((parcel) => parcelRow(parcel, messages, format));
  }, [state, messages, format]);
  const unsentRows = useMemo(
    () => unsent.map((booking) => unsentRow(booking, messages, format)),
    [unsent, messages, format],
  );

  const filter = (change: Partial<ParcelFilters>) => {
    setCursors([null]);
    onFilter({ ...filters, ...change });
  };
  const nextCursor = state.kind === "ready" ? state.value.nextCursor : null;
  return {
    state,
    rows: isFirstPage && !filtered ? [...unsentRows, ...rows] : rows,
    /** Bookings on this device stay visible when the list itself cannot be loaded. */
    unsentRows,
    reload,
    online,
    canBook,
    startsFiltering,
    noMatch: noMatchWords(filters, messages),
    staleAfter: online ? LIST_STALE_AFTER : undefined,
    filters,
    filter,
    filterCount: filterCount(filters),
    isFiltered: filtered,
    clearFilters: () => {
      setCursors([null]);
      onFilter(noFilters);
    },
    paging: {
      page: cursors.length,
      previous: isFirstPage ? null : () => setCursors((opened) => opened.slice(0, -1)),
      next: nextCursor ? () => setCursors((opened) => [...opened, nextCursor]) : null,
    },
  };
}
