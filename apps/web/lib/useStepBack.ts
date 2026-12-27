"use client";

import { useCallback, useEffect, useEffectEvent, useRef } from "react";

const MARK = "openStep";
/** Some browsers say nothing when they go back. The person must not wait for them. */
const LONGEST_WAIT_MS = 500;

function depthIn(state: unknown): number {
  if (typeof state !== "object" || state === null || !(MARK in state)) return 0;
  return typeof state[MARK] === "number" ? state[MARK] : 0;
}

/**
 * Lets the phone's own Back close the step that is open, and not the whole page with what was typed.
 * `depth` is how many steps are open above the first. The booking form keeps a history of its own.
 */
export function useStepBack(depth: number, onBack: () => void) {
  /** How many entries of the browser's history belong to this page, above its own. */
  const entries = useRef(0);
  const back = useEffectEvent(onBack);
  useEffect(() => {
    const { history } = window;
    const more = depth - entries.current;
    // The router keeps its own values in the same place and reloads the page without them.
    const state = history.state as object | null;
    // Left there by this page before it was loaded again.
    if (entries.current === 0 && depthIn(state) > 0)
      history.replaceState({ ...state, [MARK]: 0 }, "");
    entries.current = depth;
    if (more > 0) history.pushState({ ...state, [MARK]: depth }, "");
    if (more < 0) history.go(more);
  }, [depth]);
  useEffect(() => {
    const travel = ({ state }: PopStateEvent) => {
      const before = entries.current;
      entries.current = depthIn(state);
      if (entries.current < before) back();
    };
    window.addEventListener("popstate", travel);
    return () => window.removeEventListener("popstate", travel);
  }, []);

  /** Goes on to another page, once no entry of these steps is left to come back to. */
  return useCallback((goOn: () => void) => {
    const added = entries.current;
    entries.current = 0;
    if (added === 0) return goOn();
    let hasGone = false;
    const once = () => {
      window.removeEventListener("popstate", once);
      if (hasGone) return;
      hasGone = true;
      goOn();
    };
    window.addEventListener("popstate", once);
    window.setTimeout(once, LONGEST_WAIT_MS);
    window.history.go(-added);
  }, []);
}
