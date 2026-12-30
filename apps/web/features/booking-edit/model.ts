import type { ConflictChoice } from "../../components/ConflictField";
import type { Translator } from "../../lib/i18n/translate";
import { roleLabel } from "../../lib/navigation/roles";

export const EDITABLE_FIELDS = ["recipientPhone", "riderNote"] as const;
export type EditableField = (typeof EDITABLE_FIELDS)[number];
export type BookingValues = Record<EditableField, string>;

/** Someone outside the organisation is named by role and organisation only. */
export type Editor =
  | { kind: "colleague"; name: string }
  | { kind: "otherOrganisation"; role: string; organisationName: string };

export interface SavedVersion {
  version: number;
  values: BookingValues;
  savedAt: number;
  savedBy: Editor;
}

export interface BookingEdit {
  /** What the form was opened with. */
  base: { version: number; values: BookingValues };
  draft: BookingValues;
  /** The version the 409 answer carried. */
  saved: SavedVersion;
}

export type Choices = Partial<Record<EditableField, ConflictChoice>>;

export function fieldsTheyChanged({ base, saved }: BookingEdit): EditableField[] {
  return EDITABLE_FIELDS.filter((field) => saved.values[field] !== base.values[field]);
}

/** Fields where both sides moved away from the opened version, to different values. */
export function conflictingFields(edit: BookingEdit): EditableField[] {
  const { base, draft, saved } = edit;
  return fieldsTheyChanged(edit).filter(
    (field) => draft[field] !== base.values[field] && draft[field] !== saved.values[field],
  );
}

export function changedOnlyByMe(edit: BookingEdit): EditableField[] {
  const { base, draft, saved } = edit;
  return EDITABLE_FIELDS.filter(
    (field) => draft[field] !== base.values[field] && saved.values[field] === base.values[field],
  );
}

export interface ReloadedDraft {
  version: number;
  values: BookingValues;
}

/** Starts from the saved version, so nobody else's change is ever overwritten unseen. */
export function reloadKeepingChoices(edit: BookingEdit, choices: Choices): ReloadedDraft {
  const { draft, saved } = edit;
  const mine = [
    ...changedOnlyByMe(edit),
    ...conflictingFields(edit).filter((field) => (choices[field] ?? "mine") === "mine"),
  ];
  const values = { ...saved.values };
  for (const field of mine) values[field] = draft[field];
  return { version: saved.version, values };
}

export function reloadDiscardingMine({ saved }: BookingEdit): ReloadedDraft {
  return { version: saved.version, values: { ...saved.values } };
}

export function describeEditor(editor: Editor, { t }: Pick<Translator, "t">): string {
  return editor.kind === "colleague"
    ? editor.name
    : t("edit.conflict.otherOrganisation", {
        role: t(roleLabel(editor.role)),
        organisation: editor.organisationName,
      });
}
