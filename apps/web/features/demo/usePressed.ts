"use client";

import { useEffect } from "react";

const WAIT_MS = 50;
const MAIN_BUTTON = "main button.ant-btn-primary";

/** What to type, by the name of the field, before pressing the main button. */
export type DemoStep = Readonly<Record<string, string>>;

const pressOnly: readonly DemoStep[] = [{}];

function typeInto(field: HTMLInputElement, value: string): void {
  const write = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
  write?.call(field, value);
  field.dispatchEvent(new Event("input", { bubbles: true }));
}

/**
 * Fills in and presses the main button of the page as a person would, for states that only an
 * answer to it can show. Nothing leaves the demo.
 */
export function useSteps(steps: readonly DemoStep[]): void {
  useEffect(() => {
    let next = 0;
    const timer = setInterval(() => {
      const step = steps[next];
      if (!step) return clearInterval(timer);
      const main = document.querySelector<HTMLButtonElement>(MAIN_BUTTON);
      const fields = Object.entries(step).map(
        ([name, value]) =>
          [document.querySelector<HTMLInputElement>(`main input[name="${name}"]`), value] as const,
      );
      if (!main || main.disabled || fields.some(([field]) => field === null)) return;
      fields.forEach(([field, value]) => field && typeInto(field, value));
      next += 1;
      setTimeout(() => main.click());
    }, WAIT_MS);
    return () => clearInterval(timer);
  }, [steps]);
}

const nothing: readonly DemoStep[] = [];

export function usePressed(isWanted: boolean): void {
  useSteps(isWanted ? pressOnly : nothing);
}
