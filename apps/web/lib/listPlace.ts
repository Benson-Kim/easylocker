"use client";

import { createContext, useContext, useEffect, useLayoutEffect, useRef, useState } from "react";

export type Cursors = readonly (string | null)[];

/** Where somebody was in a list when they opened something from it. */
export interface ListPlace {
  /** The address of the list, with the group it showed. */
  list: string;
  /** The address of what was opened. */
  opened: string;
  /** What the list was asked for. Its pages mean nothing for another question. */
  question: string;
  cursors: Cursors;
  scrollY: number;
}

const pathOf = (address: string) => address.split("?")[0] ?? "";
const isUnder = (path: string, parent: string) => path === parent || path.startsWith(`${parent}/`);

/**
 * Holds one place, in memory only: a search can be somebody's phone number, and phones are shared.
 * It lasts while people stay with what they opened. From anywhere else a list starts at its top, so
 * that a new booking is never hidden behind page 4.
 */
export function createListPlaces() {
  let kept: ListPlace | null = null;
  return {
    keep: (place: ListPlace) => {
      kept = place;
    },
    at: (path: string) => (kept && pathOf(kept.list) === path ? kept : null),
    visit: (path: string) => {
      const isWithIt =
        kept !== null && (path === pathOf(kept.list) || isUnder(path, pathOf(kept.opened)));
      if (!isWithIt) kept = null;
    },
    forget: () => {
      kept = null;
    },
  };
}

export type ListPlaces = ReturnType<typeof createListPlaces>;

/**
 * `path` is the page being drawn, as the router has it. The address bar follows only afterwards.
 * Outside the signed-in pages nothing is remembered.
 */
export const ListPlacesContext = createContext<{ places: ListPlaces; path: string }>({
  places: { ...createListPlaces(), keep: () => undefined },
  path: "",
});

/** The place to go back to here, if this list was left by opening something from it. */
export function useKeptPlace(): ListPlace | null {
  const { places, path } = useContext(ListPlacesContext);
  const [kept] = useState(() => places.at(path));
  return kept;
}

/** The list as it was left, or the plain one. */
export function useBackTo(href: string): string {
  const { places } = useContext(ListPlacesContext);
  return places.at(href)?.list ?? href;
}

/** A page about one thing. A list or a form of its own is not one. */
const ABOUT_ONE = /^\/[^/?]+\/(?!new(?:[/?]|$))[^/?]+/;
const LONGEST_WAIT_MS = 700;

const linkTo = (href: string) =>
  [...document.querySelectorAll<HTMLElement>("main a[href]")].find(
    (link) => link.getAttribute("href") === href,
  );

interface Kept {
  kept: ListPlace | null;
  question: string;
  cursors: Cursors;
  isReady: boolean;
}

/** Notes the place when a row is opened, and goes back to it once the rows are there again. */
export function usePlaceInList({ kept, question, cursors, isReady }: Kept): void {
  const { places } = useContext(ListPlacesContext);
  const now = useRef({ question, cursors });
  useLayoutEffect(() => {
    now.current = { question, cursors };
  });
  useEffect(() => {
    const note = (event: MouseEvent) => {
      const link = event.target instanceof Element ? event.target.closest("main a[href]") : null;
      const opened = link?.getAttribute("href") ?? "";
      if (!ABOUT_ONE.test(opened)) return;
      const { pathname, search } = window.location;
      places.keep({
        list: `${pathname}${search}`,
        opened,
        scrollY: window.scrollY,
        ...now.current,
      });
    };
    document.addEventListener("click", note, true);
    return () => document.removeEventListener("click", note, true);
  }, [places]);

  const goesBack = useRef(kept !== null && kept.question === question ? kept : null);
  useEffect(() => {
    const place = goesBack.current;
    if (!isReady || !place) return;
    const until = performance.now() + LONGEST_WAIT_MS;
    let frame = 0;
    // A table comes a moment after its rows, because phones never load it.
    const settle = () => {
      const link = linkTo(place.opened);
      if (!link && performance.now() < until) {
        frame = requestAnimationFrame(settle);
        return;
      }
      goesBack.current = null;
      places.forget();
      // Something on the page may have asked for attention first, such as what was just saved.
      if (document.activeElement?.matches("main *")) return;
      window.scrollTo(0, place.scrollY);
      link?.focus({ preventScroll: true });
    };
    settle();
    return () => cancelAnimationFrame(frame);
  }, [isReady, places]);
}
