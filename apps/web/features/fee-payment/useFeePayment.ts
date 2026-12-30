"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { isOpen, newer, waitBeforeLook } from "./model";
import type { FeePayment, FeePaymentPort } from "./port";

export type Look = "idle" | "looking" | "looked" | "failed";

function useIsVisible(): boolean {
  const [isVisible, setIsVisible] = useState(true);
  useEffect(() => {
    const read = () => setIsVisible(document.visibilityState === "visible");
    read();
    document.addEventListener("visibilitychange", read);
    return () => document.removeEventListener("visibilitychange", read);
  }, []);
  return isVisible;
}

/**
 * Follows one payment until it is settled. It only ever asks. While nobody looks at the page, or
 * there is no network, it waits, and asks at once when that is over.
 */
export function useFeePayment(
  port: Pick<FeePaymentPort, "read">,
  initial: FeePayment,
  online: boolean,
) {
  const [payment, setPayment] = useState(initial);
  const [look, setLook] = useState<Look>("idle");
  const [looks, setLooks] = useState(0);
  const running = useRef<AbortController | null>(null);
  const isVisible = useIsVisible();
  const wasAway = useRef(false);
  const { id } = payment;
  const isUnsettled = isOpen(payment);

  useEffect(
    () => () => {
      running.current?.abort();
      running.current = null;
    },
    [],
  );
  const lookNow = useCallback(async () => {
    if (running.current) return;
    const controller = new AbortController();
    running.current = controller;
    setLook("looking");
    try {
      const answer = await port.read(id, controller.signal);
      if (controller.signal.aborted) return;
      setPayment((known) => newer(known, answer));
      setLook("looked");
    } catch {
      if (controller.signal.aborted) return;
      setLook("failed");
    }
    running.current = null;
    setLooks((count) => count + 1);
  }, [port, id]);

  const isWatching = isUnsettled && online && isVisible;
  const wait = waitBeforeLook(payment, looks);
  useEffect(() => {
    if (!isWatching) {
      wasAway.current = isUnsettled;
      return;
    }
    const timer = setTimeout(() => void lookNow(), wasAway.current ? 0 : wait);
    wasAway.current = false;
    return () => clearTimeout(timer);
  }, [isWatching, isUnsettled, wait, looks, lookNow]);

  return { payment, look, lookNow: () => void lookNow() };
}
