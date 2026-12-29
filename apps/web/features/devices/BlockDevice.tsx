"use client";

import { useState } from "react";

import { DecisionDialog } from "../../components/staff/DecisionDialog";
import { OffWhy } from "../../components/staff/OffWhy";
import { Options } from "../../components/staff/Options";
import type { Decision } from "../../components/staff/useDecision";
import { useKept } from "../../components/staff/useKept";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { hasMissing } from "./model";
import type { Block, BlockReason, Device } from "./port";

const REASONS = ["REPORTED_LOST", "COMPROMISED", "RETIRED"] as const satisfies BlockReason[];
const LATE = ["check", "trust"] as const;

/**
 * The server takes a number after which nothing counts by itself. It only matters for numbers that
 * never came, because what counts already stays, so that is what the person is asked.
 */
export function BlockDevice({ device, decision }: { device: Device; decision: Decision<Block> }) {
  const { t } = useLanguage();
  const [reason, setReason] = useKept<BlockReason | null>(`device:${device.id}:why`, null);
  const [late, setLate] = useKept<(typeof LATE)[number] | null>(`device:${device.id}:late`, null);
  const [isChecked, setIsChecked] = useState(false);
  const isAsked = hasMissing(device);
  const { lastNumber } = device;
  const trusted = isAsked && late === "check" ? device.completeThrough : null;
  const last = trusted ?? lastNumber;
  return (
    <DecisionDialog
      decision={decision}
      title={t("device.block.title")}
      consequence={{
        changes: [
          t("device.block.change"),
          last === 0 ? t("device.block.change.all") : t("device.block.change.after", { last }),
          t("device.block.change.codes"),
        ],
        stays: [t("device.block.stay"), t("device.block.stay2")],
        told: [t("staff.happen.nobody")],
      }}
      safe={t("device.block.safe")}
      confirm={t("device.block")}
      isDangerous
      onConfirm={() => {
        setIsChecked(true);
        if (reason === null || (isAsked && late === null)) return;
        decision.send({ deviceId: device.id, version: device.version, reason, trusted });
      }}
    >
      <Options
        legend={t("device.block.why")}
        value={reason}
        options={REASONS.map((value) => ({ value, label: t(`device.block.reason.${value}`) }))}
        problem={isChecked && reason === null ? t("device.block.why.needed") : null}
        onChange={setReason}
      />
      {isAsked ? (
        <Options
          legend={t("device.block.late", { last: lastNumber })}
          value={late}
          options={LATE.map((value) => ({
            value,
            label: t(`device.block.late.${value}`),
            help: t(`device.block.late.${value}.help`),
          }))}
          problem={isChecked && late === null ? t("device.block.late.needed") : null}
          onChange={setLate}
        />
      ) : null}
      <OffWhy>{t("device.block.now")}</OffWhy>
    </DecisionDialog>
  );
}
