"use client";

import { useState } from "react";

import { DecisionDialog } from "../../components/staff/DecisionDialog";
import { NoteField } from "../../components/staff/NoteField";
import { Options } from "../../components/staff/Options";
import type { Decision } from "../../components/staff/useDecision";
import { useKept } from "../../components/staff/useKept";
import { useNote } from "../../components/staff/useNote";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { losesItsCodes } from "./model";
import { type Device, type Hold, HOLD_REASONS, type HoldReason } from "./port";

/** The server takes 500 letters. */
const LONGEST_NOTE = 500;

/** One person may do it at once. Whoever uses the phone is told, and has to be heard. */
export function HoldDevice({ device, decision }: { device: Device; decision: Decision<Hold> }) {
  const { t } = useLanguage();
  const here = `device:${device.id}:hold`;
  const [reason, setReason] = useKept<HoldReason | null>(`${here}:why`, null);
  const note = useNote(here);
  const [isChecked, setIsChecked] = useState(false);
  return (
    <DecisionDialog
      decision={decision}
      title={t("device.hold.title")}
      consequence={{
        changes: [
          t("device.hold.change"),
          t(reason && losesItsCodes(reason) ? "device.hold.codes.end" : "device.hold.codes.stay"),
        ],
        stays: [t("device.hold.stay2")],
        told: [t(device.userId === null ? "staff.happen.nobody" : "device.hold.told")],
      }}
      safe={t("device.hold.safe")}
      confirm={t("device.hold")}
      onConfirm={() => {
        setIsChecked(true);
        const said = note.checked();
        if (reason === null || said === null) return;
        decision.send({ deviceId: device.id, version: device.version, reason, note: said });
      }}
    >
      <Options
        legend={t("device.block.why")}
        value={reason}
        options={HOLD_REASONS.map((value) => ({
          value,
          label: t(`device.hold.reason.${value}`),
        }))}
        problem={isChecked && reason === null ? t("device.block.why.needed") : null}
        onChange={setReason}
      />
      <NoteField
        label={t("device.hold.note")}
        value={note.value}
        problem={note.problem}
        longest={LONGEST_NOTE}
        onChange={note.onChange}
      />
    </DecisionDialog>
  );
}
