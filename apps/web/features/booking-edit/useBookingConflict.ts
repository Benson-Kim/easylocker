"use client";

import { useState } from "react";

import type { ConflictChoice } from "../../components/ConflictField";
import {
  type BookingEdit,
  type BookingValues,
  type Choices,
  conflictingFields,
  type EditableField,
  reloadDiscardingMine,
  reloadKeepingChoices,
} from "./model";

export type ConflictStage =
  { kind: "conflict" } | { kind: "reloaded"; kept: boolean; version: number };

export function useBookingConflict(initial: BookingEdit) {
  const [draft, setDraft] = useState<BookingValues>(initial.draft);
  const [choices, setChoices] = useState<Choices>({});
  const [stage, setStage] = useState<ConflictStage>({ kind: "conflict" });
  const edit = { ...initial, draft };
  const conflicts = stage.kind === "conflict" ? conflictingFields(initial) : [];

  const reload = (kept: boolean) => {
    const next = kept ? reloadKeepingChoices(edit, choices) : reloadDiscardingMine(edit);
    setDraft(next.values);
    setStage({ kind: "reloaded", kept, version: next.version });
  };

  return {
    edit,
    stage,
    conflicts,
    choiceFor: (field: EditableField): ConflictChoice => choices[field] ?? "mine",
    choose: (field: EditableField, choice: ConflictChoice) =>
      setChoices((current) => ({ ...current, [field]: choice })),
    type: (field: EditableField, value: string) =>
      setDraft((current) => ({ ...current, [field]: value })),
    keepMyChoice: () => reload(true),
    removeWhatITyped: () => reload(false),
  };
}
