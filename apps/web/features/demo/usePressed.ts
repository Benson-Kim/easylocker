"use client";

import { useEffect } from "react";

const WAIT_MS = 50;

/**
 * Presses the main button of the page once, as a person would, for states that only an answer to
 * it can show. Nothing leaves the demo.
 */
export function usePressed(isWanted: boolean): void {
  useEffect(() => {
    if (!isWanted) return;
    const timer = setInterval(() => {
      const main = document.querySelector<HTMLButtonElement>("main button.ant-btn-primary");
      if (!main || main.disabled) return;
      clearInterval(timer);
      main.click();
    }, WAIT_MS);
    return () => clearInterval(timer);
  }, [isWanted]);
}
