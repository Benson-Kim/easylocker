"use client";

import "../../../lib/i18n/staff";

import { type ReactNode, useEffect, useMemo } from "react";

import { StaffProvider } from "../../../components/staff/StaffContext";
import { useLanguage } from "../../../lib/i18n/LanguageProvider";
import type { MessageKey } from "../../../lib/i18n/translate";
import { currentOrganisation } from "../../shell/model";
import { noAnswer, refusal } from "../outcomes";
import type { DemoScreenProps } from "../screens/types";

export const ME = "a1a1a1a1-0000-4000-8000-000000000001";
export const COLLEAGUE = "c0c0c0c0-0000-4000-8000-000000000002";

/** What a person does on the page, by the words they see. */
export type DemoAct =
  | { press: MessageKey }
  | { choose: MessageKey }
  | { write: string }
  | { fill: MessageKey; with: string }
  /** The beginning of a line in a list that opens. */
  | { pick: MessageKey; line: string }
  | { fillLast: "date" | "time" | "text"; with: string };

const WAIT_MS = 50;

function put(field: HTMLInputElement | HTMLTextAreaElement, value: string): void {
  const kind = field instanceof HTMLTextAreaElement ? HTMLTextAreaElement : HTMLInputElement;
  Object.getOwnPropertyDescriptor(kind.prototype, "value")?.set?.call(field, value);
  field.dispatchEvent(new Event("input", { bubbles: true }));
}

function perform(act: DemoAct, say: (key: MessageKey) => string): boolean {
  const all = <Found extends Element>(selector: string) => [
    ...document.querySelectorAll<Found>(selector),
  ];
  if ("press" in act) {
    const wanted = say(act.press);
    const button = all<HTMLButtonElement>("button")
      .filter((one) => one.textContent.trim() === wanted && !one.disabled)
      .at(-1);
    button?.click();
    return button !== undefined;
  }
  if ("choose" in act) {
    const wanted = say(act.choose);
    const choice = all<HTMLLabelElement>("label")
      .filter((one) => one.textContent.trim().startsWith(wanted))
      .at(-1)
      ?.querySelector<HTMLInputElement>("input");
    choice?.click();
    return Boolean(choice);
  }
  if ("pick" in act) {
    const wanted = say(act.pick);
    const list = all<HTMLLabelElement>("label[for]")
      .filter((one) => one.textContent.trim() === wanted)
      .map((one) => document.getElementById(one.htmlFor)?.closest(".ant-select"))
      .at(-1);
    if (list && !list.classList.contains("ant-select-open")) {
      list.dispatchEvent(new MouseEvent("mousedown", { bubbles: true }));
    }
    const line = all<HTMLElement>(".ant-select-item-option").find((one) =>
      one.textContent.trim().startsWith(act.line),
    );
    line?.click();
    return line !== undefined;
  }
  if ("fillLast" in act) {
    const last = all<HTMLInputElement>(`main input[type="${act.fillLast}"]`).at(-1);
    if (last) put(last, act.with);
    return last !== undefined;
  }
  if ("fill" in act) {
    const wanted = say(act.fill);
    const label = all<HTMLLabelElement>("label[for]")
      .filter((one) => one.textContent.trim() === wanted)
      .at(-1);
    const field = label && document.getElementById(label.htmlFor);
    if (field instanceof HTMLInputElement) put(field, act.with);
    return field instanceof HTMLInputElement;
  }
  const field = all<HTMLTextAreaElement>("textarea:not([aria-hidden])").at(-1);
  if (field) put(field, act.write);
  return field !== undefined;
}

/** Does these things one after the other, for states that only a person’s own steps lead to. */
export function useActs(acts: readonly DemoAct[]): void {
  const { t } = useLanguage();
  useEffect(() => {
    let next = 0;
    const timer = setInterval(() => {
      const act = acts[next];
      if (!act) return clearInterval(timer);
      if (perform(act, t)) next += 1;
    }, WAIT_MS);
    return () => clearInterval(timer);
  }, [acts, t]);
}

export interface StaffDemoProps extends Pick<DemoScreenProps, "session" | "online"> {
  /** Permissions this person has lost, or never had. */
  without?: readonly string[];
  /** Permissions of another role that this person holds as well. */
  extra?: readonly string[];
  children: ReactNode;
}

const noneOfThem: readonly string[] = [];

export function StaffDemo(props: StaffDemoProps) {
  const { session, online, without = noneOfThem, extra = noneOfThem, children } = props;
  const { permissions } = currentOrganisation(session);
  const left = [...permissions, ...extra].filter((one) => !without.includes(one)).join();
  const staff = useMemo(
    () => ({
      personId: ME,
      permissions: left.split(","),
      online,
      onRightsLost: () => undefined,
    }),
    [left, online],
  );
  return <StaffProvider value={staff}>{children}</StaffProvider>;
}

/** How a decision ends in a state of the demo. Any other state ends well. */
export function decisionIn(
  state: string,
  more: Readonly<Record<string, string>> = {},
): Promise<null> {
  const code = more[state];
  if (code) return Promise.reject(refusal(409, code));
  if (state === "answerLost" || state === "lostSame" || state === "lostMoved") {
    return Promise.reject(noAnswer());
  }
  if (state === "changed") return Promise.reject(refusal(409, "stale_version"));
  if (state === "rightsGone") return Promise.reject(refusal(403, "missing_permission"));
  if (state === "signInAgain") return Promise.reject(refusal(403, "proof_needed"));
  if (state === "broken") return Promise.reject(refusal(500, "unexpected"));
  return Promise.resolve(null);
}

export const NOTE = "Both shops looked at the shelf. Only one has it.";
