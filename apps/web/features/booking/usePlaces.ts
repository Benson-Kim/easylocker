"use client";

import { useCallback, useState } from "react";

import { useLoad } from "../../lib/useLoad";
import { areasLike, type BookingRules } from "./model";
import type { BookingPort, PlaceKind } from "./port";

export interface PlacesOptions {
  places: BookingPort["places"];
  kind: PlaceKind;
  rules: BookingRules;
}

/** Points or lockers, a page at a time. The server wants whole names, so a part is settled here. */
export function usePlaces({ places, kind, rules }: PlacesOptions) {
  const [area, setArea] = useState("");
  const [search, setSearch] = useState("");
  const [choices, setChoices] = useState<readonly string[]>([]);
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
    choices,
    find: (text: string) => {
      const like = areasLike(text, rules);
      setChoices(like.length > 1 ? like : []);
      if (like.length > 1) return;
      const [only = text.trim()] = like;
      setSearch(only);
      setCursors([null]);
      setArea(only);
    },
    paging: {
      page: cursors.length,
      previous: cursors.length > 1 ? () => setCursors((opened) => opened.slice(0, -1)) : null,
      next: nextCursor ? () => setCursors((opened) => [...opened, nextCursor]) : null,
    },
  };
}
