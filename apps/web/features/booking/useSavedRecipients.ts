"use client";

import { useCallback, useEffect, useState } from "react";

import type { ConflictChoice } from "../../components/ConflictField";
import { useMutation } from "../../lib/api/useMutation";
import { useLoad } from "../../lib/useLoad";
import { recipientInClash } from "./adapter";
import {
  type BookingForm,
  problemsIn,
  type RecipientField,
  recipientChanges,
  recipientClashes,
  settleRecipient,
  withRecipient,
} from "./model";
import type { BookingPort, RecipientChange, SavedRecipient } from "./port";

const WAIT_MS = 400;

/** Looks up saved recipients while the picker is open. */
export function useRecipientSearch(recipients: BookingPort["recipients"]) {
  const [text, setText] = useState("");
  const [asked, setAsked] = useState("");
  useEffect(() => {
    const timer = setTimeout(() => setAsked(text.trim()), WAIT_MS);
    return () => clearTimeout(timer);
  }, [text]);
  const load = useCallback((signal: AbortSignal) => recipients(asked, signal), [recipients, asked]);
  return { text, setText, ...useLoad(load) };
}

export type SavingState =
  | { kind: "idle" }
  | { kind: "running" }
  | { kind: "saved" }
  | { kind: "alreadySaved" }
  | { kind: "failed" }
  | {
      kind: "clash";
      fields: readonly RecipientField[];
      theirs: SavedRecipient;
      savedAt: number | null;
      role: string | null;
      choices: Partial<Record<RecipientField, ConflictChoice>>;
    };

export interface RecipientSavingOptions {
  port: Pick<BookingPort, "saveRecipient" | "changeRecipient">;
  form: BookingForm;
  onForm: (next: BookingForm) => void;
}

/** Keeps a recipient for next time. It never happens unless the person asks for it. */
export function useRecipientSaving({ port, form, onForm }: RecipientSavingOptions) {
  const [isSaved, setIsSaved] = useState(false);
  const [choices, setChoices] = useState<Partial<Record<RecipientField, ConflictChoice>>>({});
  const settled = (saved: SavedRecipient) => {
    setIsSaved(true);
    onForm(withRecipient(form, saved));
  };
  const save = useMutation(port.saveRecipient, settled);
  const change = useMutation(port.changeRecipient, settled);

  const changed = recipientChanges(form);
  const active = form.saved ? change.state : save.state;

  const state = ((): SavingState => {
    if (active.kind === "running") return { kind: "running" };
    if (active.kind === "failed") {
      const { problem } = active.failure;
      if (problem.code === "recipient_already_saved") return { kind: "alreadySaved" };
      const theirs = problem.code === "stale_version" ? recipientInClash(problem) : null;
      if (!theirs) return { kind: "failed" };
      const { clash } = problem;
      return {
        kind: "clash",
        theirs,
        fields: recipientClashes(form, theirs),
        savedAt: clash?.saved_at ? Date.parse(clash.saved_at) : null,
        role: clash?.saved_by?.role ?? null,
        choices,
      };
    }
    return isSaved && changed.length === 0 ? { kind: "saved" } : { kind: "idle" };
  })();

  const phone = { number: form.phone.trim(), again: form.phoneAgain.trim() };
  return {
    state,
    /** What the button would do. Null when there is nothing new to keep. */
    offer: form.saved ? (changed.length > 0 ? ("update" as const) : null) : ("save" as const),
    run: () => {
      if (Object.keys(problemsIn(form, ["recipient"])).length > 0) return false;
      const name = form.name.trim();
      const email = form.email.trim() || null;
      if (!form.saved) {
        void save.run({ name, phone: phone.number, phoneAgain: phone.again, email });
        return true;
      }
      const { id, version } = form.saved;
      const request: RecipientChange = { id, version };
      if (changed.includes("name")) request.name = name;
      if (changed.includes("phone")) request.phone = phone;
      if (changed.includes("email")) request.email = email;
      void change.run(request);
      return true;
    },
    choose: (field: RecipientField, choice: ConflictChoice) =>
      setChoices((before) => ({ ...before, [field]: choice })),
    /** Puts the newest saved values in the form, with only what the person chose to keep. */
    settle: () => {
      if (state.kind !== "clash") return;
      onForm(settleRecipient(form, state.theirs, (field) => choices[field] !== "theirs"));
      setChoices({});
      change.reset();
    },
  };
}

export type RecipientSaving = ReturnType<typeof useRecipientSaving>;
