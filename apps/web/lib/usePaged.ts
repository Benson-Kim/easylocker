"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { useLoad } from "./useLoad";

export interface PageOf {
  asOf: number;
  nextCursor: string | null;
}

export interface PagedOptions<Page extends PageOf> {
  /** Asks for one page. A new function means a new question, which starts at the first page. */
  load: (cursor: string | null, signal: AbortSignal) => Promise<Page>;
  online: boolean;
  onLoaded?: ((asOf: number) => void) | undefined;
}

const first: readonly (string | null)[] = [null];

/** A list read page by page. It remembers the cursor of every page opened so far. */
export function usePaged<Page extends PageOf>({ load, online, onLoaded }: PagedOptions<Page>) {
  const [opened, setOpened] = useState({ load, cursors: first });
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

  const nextCursor = state.kind === "ready" ? state.value.nextCursor : null;
  const go = (next: readonly (string | null)[]) => setOpened({ load, cursors: next });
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
