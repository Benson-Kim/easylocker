"use client";

import { useCallback, useState } from "react";

import { useLoad } from "../../lib/useLoad";
import type { BookingPort, PlaceKind } from "./port";

/** Points or lockers, a page at a time. The area is matched whole, so it is sent on asking. */
export function usePlaces(places: BookingPort["places"], kind: PlaceKind) {
  const [area, setArea] = useState("");
  const [search, setSearch] = useState("");
  const [cursors, setCursors] = useState<readonly (string | null)[]>([null]);
  const cursor = cursors.at(-1) ?? null;
  const load = useCallback(
    (signal: AbortSignal) => places({ kind, area, cursor }, signal),
    [places, kind, area, cursor],
  );
  const { state, reload } = useLoad(load);
  const nextCursor = state.kind === "ready" ? state.value.nextCursor : null;
  return {
    state,
    reload,
    area,
    search,
    setSearch,
    find: (text: string) => {
      setSearch(text);
      setCursors([null]);
      setArea(text.trim());
    },
    paging: {
      page: cursors.length,
      previous: cursors.length > 1 ? () => setCursors((opened) => opened.slice(0, -1)) : null,
      next: nextCursor ? () => setCursors((opened) => [...opened, nextCursor]) : null,
    },
  };
}
