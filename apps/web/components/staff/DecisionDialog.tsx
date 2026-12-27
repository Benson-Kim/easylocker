"use client";

import { SearchOutlined } from "@ant-design/icons";
import { Button } from "antd";
import { type ReactNode, useRef } from "react";

import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { ResponsiveDialog } from "../ResponsiveDialog";
import { FocusOnShow } from "../FocusOnShow";
import styles from "./Staff.module.css";
import { TroubleNotice } from "./TroubleNotice";
import type { ShownDecision } from "./useDecision";
import { type Consequence, WillHappen } from "./WillHappen";

export interface DecisionDialogProps {
  decision: ShownDecision;
  title: string;
  consequence: Consequence;
  /** The choice that changes nothing. It has the focus. */
  safe: string;
  /** Says what it does, never just yes. */
  confirm: string;
  isDangerous?: boolean;
  onConfirm: () => void;
  children?: ReactNode;
}

export function DecisionDialog(props: DecisionDialogProps) {
  const { decision, title, consequence, safe, confirm, isDangerous = false } = props;
  const { onConfirm, children } = props;
  const { problem, isBusy, lookAgain } = decision;
  const { t } = useLanguage();
  const safeButton = useRef<HTMLButtonElement>(null);
  const isUnknown = problem?.kind === "unknown";
  return (
    <ResponsiveDialog
      open={decision.isOpen}
      title={title}
      safeAction={safeButton}
      onClose={decision.close}
      onClosed={decision.onClosed}
    >
      {problem ? (
        <FocusOnShow key={problem.kind}>
          <TroubleNotice trouble={problem} />
        </FocusOnShow>
      ) : null}
      {isUnknown ? null : children}
      <WillHappen title={t("staff.happen.title")} {...consequence} />
      <div className={styles.actions}>
        <Button ref={safeButton} onClick={decision.close} disabled={isBusy}>
          {safe}
        </Button>
        {isUnknown && lookAgain ? (
          <Button type="primary" icon={<SearchOutlined aria-hidden />} onClick={lookAgain}>
            {t("staff.lost.look")}
          </Button>
        ) : (
          <Button type="primary" danger={isDangerous} loading={isBusy} onClick={onConfirm}>
            {isUnknown ? t("staff.lost.again") : confirm}
          </Button>
        )}
      </div>
    </ResponsiveDialog>
  );
}
