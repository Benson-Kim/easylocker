"use client";

import { useCallback, useState } from "react";

import type { ConflictChoice } from "../../components/ConflictField";
import { useMutation } from "../../lib/api/useMutation";
import { useLoad } from "../../lib/useLoad";
import { recipientInClash } from "./adapter";
import {
  changedParts,
  clashingParts,
  emptyForm,
  type FormField,
  formOf,
  type FormProblems,
  newRecipient,
  type Part,
  problemsIn,
  recipientChange,
  type RecipientForm,
  saveProblem,
  settled,
} from "./model";
import type { RecipientDone } from "./useRecipientList";
import type { RecipientsPort, SavedRecipient } from "./port";

export interface RecipientFormOptions {
  port: RecipientsPort;
  /** Null for someone new. */
  recipientId: string | null;
  online: boolean;
  /** After it is saved or deleted. */
  onDone: (done: RecipientDone | null) => void;
  onOpen: (recipientId: string) => void;
  startsWith?: RecipientForm;
  startsAsking?: boolean;
}

export interface RecipientClash {
  parts: readonly Part[];
  /** What they changed and this person did not, which is taken over either way. */
  others: readonly Part[];
  theirs: SavedRecipient;
  savedAt: number | null;
  choices: Partial<Record<Part, ConflictChoice>>;
}

const nobody = () => Promise.resolve(null);

export function useRecipientForm(options: RecipientFormOptions) {
  const { port, recipientId, online, onDone, onOpen, startsWith } = options;
  const { startsAsking = false } = options;
  const load = useCallback(
    (signal: AbortSignal) => (recipientId === null ? nobody() : port.read(recipientId, signal)),
    [port, recipientId],
  );
  const { state, reload } = useLoad<SavedRecipient | null>(load);
  const areas = useLoad(port.areas);
  const known = areas.state.kind === "ready" ? areas.state.value : null;

  /** What the form started from. It moves on when a newer copy is taken over. */
  const [base, setBase] = useState<SavedRecipient | null>(null);
  const [form, setForm] = useState<RecipientForm | null>(
    recipientId === null ? (startsWith ?? emptyForm) : null,
  );
  if (state.kind === "ready" && state.value && !form) {
    setBase(state.value);
    setForm(startsWith ?? formOf(state.value));
  }
  const [problems, setProblems] = useState<FormProblems>({});
  const [corrections, setCorrections] = useState(0);
  const [choices, setChoices] = useState<RecipientClash["choices"]>({});
  const [isAsking, setIsAsking] = useState(startsAsking);
  const [reloaded, setReloaded] = useState<"kept" | "removed" | null>(null);

  const saved = () => onDone({ kind: "saved", name: form?.name.trim() ?? "" });
  const save = useMutation(port.save, saved);
  const change = useMutation(port.change, saved);
  const remove = useMutation(port.remove ?? nobody, () => onDone({ kind: "deleted" }));
  const [isNotFound, setIsNotFound] = useState(false);
  const find = useMutation(
    (phone: string) => port.list(phone, null, new AbortController().signal),
    ({ recipients: [first] }) => {
      if (first) onOpen(first.id);
      setIsNotFound(!first);
    },
  );
  const current = base ? change : save;
  const problem = saveProblem(current.state);
  const failed = current.state.kind === "failed" ? current.state.failure.problem : null;
  const theirs = problem?.kind === "changed" && failed ? recipientInClash(failed) : null;
  const clash: RecipientClash | null =
    theirs && base && form
      ? {
          theirs,
          parts: clashingParts(form, base, theirs),
          others: changedParts(formOf(theirs), base).filter(
            (part) => !changedParts(form, base).includes(part),
          ),
          savedAt: failed?.clash?.saved_at ? Date.parse(failed.clash.saved_at) : null,
          choices,
        }
      : null;

  const isBusy = [save, change, remove].some((one) => one.state.kind === "running");
  const takeOver = (next: RecipientForm, how: "kept" | "removed") => {
    if (!clash) return;
    setBase(clash.theirs);
    setForm(next);
    setChoices({});
    setProblems({});
    setReloaded(how);
    change.reset();
  };

  return {
    state,
    reload,
    online,
    isNew: recipientId === null,
    form,
    areas: known,
    problems: {
      ...problems,
      ...(problem?.kind === "field" ? { [problem.field]: problem.message } : {}),
      ...(problem?.kind === "alreadySaved" ? { phone: "recipients.duplicate" as const } : {}),
    } satisfies FormProblems,
    problem,
    clash,
    corrections,
    reloaded,
    isBusy,
    /** Asking again has to be about the very same change, or it clashes with itself. */
    isFixed: isBusy || problem?.kind === "unknown",
    asksPhoneAgain: !base || (form !== null && changedParts(form, base).includes("phone")),
    change: (field: FormField, value: string) => {
      setForm((before) => before && { ...before, [field]: value });
      setProblems((before) =>
        Object.fromEntries(Object.entries(before).filter(([name]) => name !== field)),
      );
      setReloaded(null);
      if (problem && problem.kind !== "unknown") current.reset();
    },
    save: () => {
      if (!form) return;
      const found = problemsIn(form, known);
      setProblems(found);
      if (Object.keys(found).length > 0) {
        setCorrections((count) => count + 1);
        return;
      }
      if (!base) return void save.run(newRecipient(form, known));
      if (changedParts(form, base).length === 0) return onDone(null);
      void change.run(recipientChange(form, base, known));
    },
    openSaved: () => {
      setIsNotFound(false);
      if (form) void find.run(form.phone.trim());
    },
    isOpening: find.state.kind === "running",
    /** Why the one that is saved did not open. */
    openTrouble: isNotFound
      ? ("gone" as const)
      : find.state.kind === "failed"
        ? ("error" as const)
        : null,
    choose: (part: Part, choice: ConflictChoice) =>
      setChoices((before) => ({ ...before, [part]: choice })),
    keepMine: () => {
      if (!clash || !form || !base) return;
      const next = settled(form, base, clash.theirs, (part) => choices[part] !== "theirs");
      takeOver(next, "kept");
    },
    discardMine: () => {
      if (clash) takeOver(formOf(clash.theirs), "removed");
    },
    removal:
      port.remove && base
        ? {
            isAsking,
            problem: saveProblem(remove.state),
            isBusy: remove.state.kind === "running",
            ask: () => {
              remove.reset();
              setIsAsking(true);
            },
            close: () => setIsAsking(false),
            confirm: () => void remove.run({ id: base.id, version: base.version }),
          }
        : null,
  };
}

export type RecipientFormWorkflow = ReturnType<typeof useRecipientForm>;
