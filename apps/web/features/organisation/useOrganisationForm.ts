"use client";

import { useCallback, useState } from "react";

import type { ConflictChoice } from "../../components/ConflictField";
import { useMutation } from "../../lib/api/useMutation";
import { useOnlineLoad } from "../../lib/useOnlineLoad";
import {
  changedParts,
  clashingParts,
  contactChange,
  type ContactField,
  type ContactForm,
  type ContactProblems,
  contactTrouble,
  formOf,
  type Part,
  problemsIn,
  settled,
} from "./model";
import type { OrganisationDetails, OrganisationPort } from "./port";

export interface OrganisationFormOptions {
  port: OrganisationPort;
  organisationId: string;
  online: boolean;
  /** Leads to sign-in and back to this page. */
  signInHref: string;
  /** After saving, or when there was nothing to save. */
  onDone: (isSaved: boolean) => void;
  startsWith?: Partial<ContactForm>;
}

export interface ContactClash {
  theirs: OrganisationDetails;
  savedAt: number | null;
  parts: readonly Part[];
  others: readonly Part[];
}

export function useOrganisationForm(options: OrganisationFormOptions) {
  const { port, organisationId, online, signInHref, onDone, startsWith } = options;
  const load = useCallback(
    (signal: AbortSignal) => port.read(organisationId, signal),
    [port, organisationId],
  );
  const { state, reload } = useOnlineLoad(load, online);
  /** What the form started from. It moves on only when a newer copy is taken over. */
  const [base, setBase] = useState<OrganisationDetails | null>(null);
  const [form, setForm] = useState<ContactForm | null>(null);
  if (state.kind === "ready" && !form) {
    setBase(state.value);
    setForm({ ...formOf(state.value), ...startsWith });
  }
  const [problems, setProblems] = useState<ContactProblems>({});
  const [corrections, setCorrections] = useState(0);
  const [choices, setChoices] = useState<Partial<Record<Part, ConflictChoice>>>({});
  const [reloaded, setReloaded] = useState<"kept" | "removed" | null>(null);

  const save = useMutation(port.change, () => onDone(true));
  const trouble = contactTrouble(save.state);
  const failed = save.state.kind === "failed" ? save.state.failure.problem : null;
  const theirs = trouble?.kind === "changed" && failed ? port.inClash(failed) : null;
  const clash: ContactClash | null =
    theirs && base && form
      ? {
          theirs,
          savedAt: failed?.clash?.saved_at ? Date.parse(failed.clash.saved_at) : null,
          parts: clashingParts(form, base, theirs),
          others: changedParts(formOf(theirs), base).filter(
            (part) => !changedParts(form, base).includes(part),
          ),
        }
      : null;

  const takeOver = (next: ContactForm, how: "kept" | "removed") => {
    if (!clash) return;
    setBase(clash.theirs);
    setForm(next);
    setChoices({});
    setProblems({});
    setReloaded(how);
    save.reset();
  };

  return {
    state,
    reload,
    online,
    signInHref,
    form,
    asksPhoneAgain: base !== null && form !== null && changedParts(form, base).includes("phone"),
    problems: {
      ...problems,
      ...(trouble?.kind === "field" ? { [trouble.part]: trouble.message } : {}),
    } satisfies ContactProblems,
    trouble,
    clash,
    choices,
    corrections,
    reloaded,
    isBusy: save.state.kind === "running",
    /** Asking again has to be about the very same change, or it clashes with itself. */
    isFixed: save.state.kind === "running" || trouble?.kind === "unknown",
    change: (field: ContactField, value: string) => {
      setForm((before) => before && { ...before, [field]: value });
      setProblems((before) =>
        Object.fromEntries(Object.entries(before).filter(([name]) => name !== field)),
      );
      setReloaded(null);
      if (trouble && trouble.kind !== "unknown") save.reset();
    },
    save: () => {
      if (!form || !base) return;
      const found = problemsIn(form, base);
      setProblems(found);
      if (Object.keys(found).length > 0) return setCorrections((count) => count + 1);
      if (changedParts(form, base).length === 0) return onDone(false);
      void save.run(contactChange(organisationId, form, base));
    },
    choose: (part: Part, choice: ConflictChoice) =>
      setChoices((before) => ({ ...before, [part]: choice })),
    keepMine: () => {
      if (!clash || !form || !base) return;
      takeOver(
        settled(form, base, clash.theirs, (part) => choices[part] !== "theirs"),
        "kept",
      );
    },
    discardMine: () => {
      if (clash) takeOver(formOf(clash.theirs), "removed");
    },
    cancel: () => onDone(false),
  };
}

export type OrganisationFormWorkflow = ReturnType<typeof useOrganisationForm>;
