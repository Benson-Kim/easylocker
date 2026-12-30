"use client";

import { useCallback, useEffect, useEffectEvent, useRef, useState } from "react";

import { useIsWide } from "../../theme/useIsWide";
import { type Step, STEPS } from "./model";

const MARK = "bookingStep";

interface Mark {
  /** The booking an entry belongs to. An entry of an earlier one says nothing about this one. */
  booking: string;
  step: Step;
  before: Step | null;
  /** How many entries this booking has added below this one. */
  depth: number;
}

function markIn(state: unknown, booking: string): Mark | null {
  if (typeof state !== "object" || state === null || !(MARK in state)) return null;
  const mark = state[MARK] as Partial<Mark> | null;
  const isOwn =
    mark?.booking === booking &&
    typeof mark.depth === "number" &&
    STEPS.some((step) => step === mark.step);
  return isOwn ? (mark as Mark) : null;
}

/** The router keeps its own values in the same place and reloads the page without them. */
const withMark = (mark: Mark) => ({ ...(window.history.state as object | null), [MARK]: mark });

export interface StepHistoryOptions {
  booking: string;
  startsAt: Step;
  /** While a booking is being sent the page stays on its last step. */
  isSending: boolean;
  /** The form has made way for what happened to it, so Back leaves the page. */
  isOver: boolean;
}

/** The step that is open, with an entry in the browser's history for every page of the form. */
export function useStepHistory({ booking, startsAt, isSending, isOver }: StepHistoryOptions) {
  const isWide = useIsWide();
  const [step, setStep] = useState<Step>(startsAt);
  const current = useRef<Mark>({ booking, step: startsAt, before: null, depth: 0 });
  /** Where a press on this page asked to go, when that is not what the entry remembers. */
  const asked = useRef<Step | null>(null);

  useEffect(() => {
    const { history } = window;
    const found = markIn(history.state, booking);
    current.current = {
      booking,
      step: startsAt,
      before: found?.before ?? null,
      depth: found?.depth ?? 0,
    };
    history.replaceState(withMark(current.current), "");
    const restoration = history.scrollRestoration;
    history.scrollRestoration = "manual";
    return () => {
      history.scrollRestoration = restoration;
    };
  }, [booking, startsAt]);

  const onTravel = useEffectEvent((state: unknown) => {
    const mark = markIn(state, booking);
    if (!mark) return;
    const to = asked.current ?? mark.step;
    asked.current = null;
    current.current = { ...mark, step: to };
    if (to !== mark.step) window.history.replaceState(withMark(current.current), "");
    if (!isSending && !isOver) setStep(to);
  });
  useEffect(() => {
    const travel = (event: PopStateEvent) => onTravel(event.state);
    window.addEventListener("popstate", travel);
    return () => window.removeEventListener("popstate", travel);
  }, []);

  useEffect(() => {
    if (isOver && current.current.depth > 0) window.history.go(-current.current.depth);
  }, [isOver]);

  /** On a wide screen every step but the last is on one page. */
  const isSamePage = useCallback(
    (one: Step | null, other: Step) =>
      one === other || (isWide && one !== null && one !== "review" && other !== "review"),
    [isWide],
  );
  const show = useCallback(
    (next: Step) => {
      const { history } = window;
      const { step: from, before, depth } = current.current;
      setStep(next);
      if (isSamePage(from, next)) {
        current.current = { ...current.current, step: next };
        history.replaceState(withMark(current.current), "");
      } else if (depth > 0 && isSamePage(before, next)) {
        current.current = { booking, step: next, before: null, depth: depth - 1 };
        asked.current = next;
        history.back();
      } else {
        current.current = { booking, step: next, before: from, depth: depth + 1 };
        history.pushState(withMark(current.current), "");
      }
    },
    [booking, isSamePage],
  );
  return { step, show };
}
