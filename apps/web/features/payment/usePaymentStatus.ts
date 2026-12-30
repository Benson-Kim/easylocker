"use client";

import { useEffect, useRef, useState } from "react";

import type { PaymentSnapshot, PaymentStatusPort } from "./port";

export type CheckState = "idle" | "checking" | "checked" | "failed";

export function usePaymentStatus(port: PaymentStatusPort, initial: PaymentSnapshot) {
  const [payment, setPayment] = useState(initial);
  const [check, setCheck] = useState<CheckState>("idle");
  const running = useRef<AbortController | null>(null);
  useEffect(() => () => running.current?.abort(), []);

  const checkAgain = async () => {
    if (check === "checking") return;
    const controller = new AbortController();
    running.current = controller;
    setCheck("checking");
    try {
      const latest = await port.check(controller.signal);
      if (controller.signal.aborted) return;
      setPayment(latest);
      setCheck("checked");
    } catch {
      if (!controller.signal.aborted) setCheck("failed");
    }
  };
  return { payment, check, checkAgain };
}
