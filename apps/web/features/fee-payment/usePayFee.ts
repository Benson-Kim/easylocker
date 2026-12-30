"use client";

import { useCallback, useEffect, useState } from "react";

import { useMutation } from "../../lib/api/useMutation";
import { useNow } from "../../lib/clock/ClockProvider";
import type { Money } from "../../lib/format/values";
import { useOnlineLoad } from "../../lib/useOnlineLoad";
import { isPhone, methodsIn, startTrouble } from "./model";
import type { FeePayment, FeePaymentPort, MethodKind, Purpose } from "./port";

const STEP = "feeStep";

export interface PayFeeOptions {
  port: FeePaymentPort;
  purpose: Purpose;
  online: boolean;
  startsAt?: { method: MethodKind; way?: FeePayment["way"]; phone?: string };
}

const stepIn = (state: unknown): unknown =>
  typeof state === "object" && state !== null && STEP in state ? state[STEP] : null;

/** The method that is open, with an entry in the history so that Back leads to the choice. */
function useMethodStep(startsAt: MethodKind | null) {
  const [method, setMethod] = useState(startsAt);
  useEffect(() => {
    const travel = ({ state }: PopStateEvent) => {
      if (stepIn(state) === null) setMethod(null);
    };
    window.addEventListener("popstate", travel);
    return () => window.removeEventListener("popstate", travel);
  }, []);
  return {
    method,
    open: (next: MethodKind) => {
      setMethod(next);
      window.history.pushState({ ...(window.history.state as object | null), [STEP]: next }, "");
    },
    leave: () => {
      setMethod(null);
      if (stepIn(window.history.state) !== null) window.history.back();
    },
  };
}

export function usePayFee({ port, purpose, online, startsAt }: PayFeeOptions) {
  const load = useCallback((signal: AbortSignal) => port.offer(purpose, signal), [port, purpose]);
  const { state, reload, isLoading, staleAfter } = useOnlineLoad(load, online);
  const now = useNow();
  const offer = state.kind === "ready" ? state.value : null;
  const step = useMethodStep(startsAt?.method ?? null);
  const [choice, setChoice] = useState<MethodKind | null>(null);
  const [way, setWay] = useState<FeePayment["way"]>(startsAt?.way ?? "prompt");
  const [phone, setPhone] = useState<string | null>(startsAt?.phone ?? null);
  const [isPhoneBad, setIsPhoneBad] = useState(false);
  const [corrections, setCorrections] = useState(0);
  const [started, setStarted] = useState<FeePayment | null>(null);
  /** Settled without payment, and left behind for another try. */
  const [leftBehind, setLeftBehind] = useState<string | null>(null);
  /** The amount this person has looked at. Another one is pointed out before it can be paid. */
  const [seen, setSeen] = useState<Money | null>(null);
  if (offer && !seen) setSeen(offer.total);

  const starting = useMutation(port.start, setStarted);
  const trouble = startTrouble(starting.state);
  const isOutOfDate = trouble?.kind === "outOfDate";
  useEffect(() => {
    if (isOutOfDate) reload();
  }, [isOutOfDate, reload]);
  const isUnknown = trouble?.kind === "unknown";
  const hasLeftUnknown = isUnknown && step.method === null;
  const { reset } = starting;
  useEffect(() => {
    // Back in the browser. Only the server can say whether that payment began.
    if (!hasLeftUnknown) return;
    reset();
    reload();
  }, [hasLeftUnknown, reset, reload]);

  const offered = offer ? methodsIn(offer) : [];
  const usable = offered.filter(({ isTooMuch }) => !isTooMuch);
  const chosen = usable.find(({ method }) => method.kind === choice) ?? usable[0] ?? null;
  const open = offered.find(({ method }) => method.kind === step.method)?.method ?? null;
  const payerPhone = phone ?? offer?.payerPhone ?? "";
  const unfinished = offer?.unfinished ?? null;
  const payment = started ?? (unfinished?.id === leftBehind ? null : unfinished);
  const start = (method: MethodKind, by: FeePayment["way"]) => {
    // The fee may have been read again since. Another amount would be another payment.
    if (isUnknown) return void starting.again();
    if (!offer) return;
    if (by === "prompt" && !isPhone(payerPhone)) {
      setIsPhoneBad(true);
      return setCorrections((count) => count + 1);
    }
    setSeen(offer.total);
    void starting.run({
      purpose,
      amount: offer.total,
      method,
      way: by,
      phone: by === "prompt" ? payerPhone.trim() : null,
    });
  };

  return {
    state,
    reload,
    staleAfter,
    online,
    isStale: offer !== null && staleAfter !== undefined && now - offer.asOf > staleAfter,
    offer,
    offered,
    chosen: chosen?.method.kind ?? null,
    choose: setChoice,
    open,
    next: () => {
      if (!chosen || !offer) return;
      setSeen(offer.total);
      setWay(chosen.method.kind !== "bank" && chosen.method.takesPrompt ? "prompt" : "typed");
      step.open(chosen.method.kind);
    },
    back: () => {
      starting.reset();
      step.leave();
    },
    way,
    setWay: (next: FeePayment["way"]) => {
      setWay(next);
      if (trouble) starting.reset();
    },
    phone: payerPhone,
    setPhone: (next: string) => {
      setPhone(next);
      setIsPhoneBad(false);
      if (trouble && !isUnknown) starting.reset();
    },
    isPhoneBad: isPhoneBad || trouble?.kind === "badPhone",
    corrections,
    start,
    isBusy: starting.state.kind === "running" || (isOutOfDate && isLoading),
    isUnknown,
    trouble: isOutOfDate && isLoading ? null : trouble,
    /** What the amount was when this person last agreed to it. Null while it is the same. */
    amountBefore: offer && seen && seen.minor !== offer.total.minor ? seen : null,
    payment,
    payAgain: () => {
      setLeftBehind(payment?.id ?? null);
      setStarted(null);
      starting.reset();
      step.leave();
      reload();
    },
  };
}

export type PayFeeWorkflow = ReturnType<typeof usePayFee>;
