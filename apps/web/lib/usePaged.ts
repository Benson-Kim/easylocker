"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { type Cursors, type ListPlace, usePlaceInList } from "./listPlace";
import { useLoad } from "./useLoad";

export interface PageOf {
  asOf: number;
  nextCursor: string | null;
}

export interface PagedOptions<Page extends PageOf> {
  /** Asks for one page. A new function means a new question, which starts at the first page. */
  load: (cursor: string | null, signal: AbortSignal) => Promise<Page>;
  online: boolean;
  /** Where this list was left, and what it is asked for, in words that stay the same. */
  kept?: ListPlace | null;
  question?: string;
  onLoaded?: ((asOf: number) => void) | undefined;
}

const first: Cursors = [null];

/** The pages that were open when the list was left, if it is still asked the same thing. */
export const cursorsOf = (kept: ListPlace | null, question: string): Cursors =>
  kept?.question === question ? kept.cursors : first;

/** A list read page by page. It remembers the cursor of every page opened so far. */
export function usePaged<Page extends PageOf>(options: PagedOptions<Page>) {
  const { load, online, onLoaded, kept = null, question = "" } = options;
  const [opened, setOpened] = useState({ load, cursors: cursorsOf(kept, question) });
  const cursors = opened.load === load ? opened.cursors : first;
  const cursor = cursors.at(-1) ?? null;
  const loadPage = useCallback((signal: AbortSignal) => load(cursor, signal), [load, cursor]);
  const { state, isLoading, reload } = useLoad(loadPage);

  const wasOnline = useRef(online);
  useEffect(() => {
    if (online && !wasOnline.current) reload();
    wasOnline.current = online;
  }, [online, reload]);

  const asOf = state.kind === "ready" ? state.value.asOf : null;
  useEffect(() => {
    if (asOf !== null) onLoaded?.(asOf);
  }, [asOf, onLoaded]);

  usePlaceInList({ kept, question, cursors, isReady: state.kind === "ready" });

  const nextCursor = state.kind === "ready" ? state.value.nextCursor : null;
  const go = (next: Cursors) => setOpened({ load, cursors: next });
  return {
    state,
    isLoading,
    reload,
    online,
    paging: {
      page: cursors.length,
      previous: cursors.length > 1 ? () => go(cursors.slice(0, -1)) : null,
      next: nextCursor ? () => go([...cursors, nextCursor]) : null,
    },
  };
}

export type Paged<Page extends PageOf> = ReturnType<typeof usePaged<Page>>;
