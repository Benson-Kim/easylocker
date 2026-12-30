"use client";

import { useState } from "react";

import { useMutation } from "../../lib/api/useMutation";
import { useOnlineLoad } from "../../lib/useOnlineLoad";
import {
  type PasswordField,
  type PasswordProblems,
  passwordProblems,
  passwordTrouble,
} from "./model";
import type { AccountPort } from "./port";

export interface PasswordFormOptions {
  port: Pick<AccountPort, "read" | "setPassword">;
  online: boolean;
  /** Leads to sign-in and back to this page. */
  signInHref: string;
  /** Leads to sign-in and then to the account. */
  signInAfterHref: string;
  startsForgotten?: boolean;
}

const nothing: Record<PasswordField, string> = { email: "", current: "", next: "" };

/** What is typed here lives in this page only, and is dropped as soon as the server has it. */
export function usePasswordForm(options: PasswordFormOptions) {
  const { port, online, signInHref, signInAfterHref, startsForgotten = false } = options;
  const { state, reload } = useOnlineLoad(port.read, online);
  const [typed, setTyped] = useState(nothing);
  const [isForgotten, setIsForgotten] = useState(startsForgotten);
  const [problems, setProblems] = useState<PasswordProblems>({});
  const [corrections, setCorrections] = useState(0);
  const [isSaved, setIsSaved] = useState(false);
  const save = useMutation(port.setPassword, () => {
    setTyped(nothing);
    setIsSaved(true);
  });
  const trouble = passwordTrouble(save.state);
  const account = state.kind === "ready" ? state.value : null;
  const known = account?.email ?? null;
  const needsCurrent = account?.hasPassword === true && !isForgotten;
  const form = { ...typed, email: known ?? typed.email };
  const isUnknown = trouble?.kind === "unknown";
  return {
    state,
    reload,
    online,
    signInHref,
    signInAfterHref,
    form,
    hasPassword: account?.hasPassword ?? false,
    knowsEmail: known !== null,
    needsCurrent,
    isForgotten,
    isSaved,
    trouble,
    problems: {
      ...problems,
      ...(trouble?.kind === "field" ? { [trouble.field]: trouble.message } : {}),
    } satisfies PasswordProblems,
    corrections,
    isBusy: save.state.kind === "running",
    isUnknown,
    type: (field: PasswordField, value: string) => {
      setTyped((before) => ({ ...before, [field]: value }));
      setProblems((before) =>
        Object.fromEntries(Object.entries(before).filter(([name]) => name !== field)),
      );
      if (trouble && !isUnknown) save.reset();
    },
    forget: () => {
      setIsForgotten(true);
      setTyped((before) => ({ ...before, current: "" }));
      setProblems({});
      save.reset();
    },
    save: () => {
      const found = passwordProblems(form, needsCurrent);
      setProblems(found);
      if (Object.keys(found).length > 0) return setCorrections((count) => count + 1);
      void save.run({
        email: form.email.trim(),
        current: needsCurrent ? form.current : null,
        next: form.next,
      });
    },
  };
}

export type PasswordFormWorkflow = ReturnType<typeof usePasswordForm>;
