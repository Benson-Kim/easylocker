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

/** Fills in the fields of the open question, in their order, as a person would. */
export function useDialogTyped(values: readonly string[] | null): void {
  useEffect(() => {
    if (!values) return;
    const timer = setInterval(() => {
      const fields = document.querySelectorAll<HTMLInputElement>("[role=dialog] input.ant-input");
      if (fields.length < values.length) return;
      clearInterval(timer);
      values.forEach((value, index) => {
        const field = fields[index];
        if (field) typeInto(field, value);
      });
    }, WAIT_MS / 2);
    return () => clearInterval(timer);
  }, [values]);
}

const DIALOG_BUTTON = "[role=dialog] button.ant-btn-primary";

/** Presses the first thing that matches, once it can be pressed, as a person would. */
export function useClicked(selector: string | null): void {
  useEffect(() => {
    if (!selector) return;
    const timer = setInterval(() => {
      const target = document.querySelector<HTMLButtonElement>(selector);
      if (!target || target.disabled) return;
      clearInterval(timer);
      setTimeout(() => target.click());
    }, WAIT_MS);
    return () => clearInterval(timer);
  }, [selector]);
}

/** Says yes in the open question, once, as a person would. */
export function useAnsweredYes(isWanted: boolean): void {
  useEffect(() => {
    if (!isWanted) return;
    const timer = setInterval(() => {
      const yes = document.querySelector<HTMLButtonElement>(DIALOG_BUTTON);
      if (!yes) return;
      clearInterval(timer);
      setTimeout(() => yes.click());
    }, WAIT_MS);
    return () => clearInterval(timer);
  }, [isWanted]);
}
