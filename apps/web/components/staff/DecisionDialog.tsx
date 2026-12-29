"use client";

import { SearchOutlined } from "@ant-design/icons";
import { Button } from "antd";
import { type ReactNode, useRef } from "react";

import { useNow } from "../../lib/clock/ClockProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { ButtonLink } from "../ButtonLink";
import { ResponsiveDialog } from "../ResponsiveDialog";
import { FocusOnShow } from "../FocusOnShow";
import styles from "./Staff.module.css";
import { isRefusedForGood } from "./trouble";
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
  /** Where to look for what was asked, when the record on this page cannot show it. */
  lookAt?: string;
  /** True once a refusal turned the question into the next step, which can still be taken. */
  isNextStep?: boolean;
  onConfirm: () => void;
  children?: ReactNode;
}

export function DecisionDialog(props: DecisionDialogProps) {
  const { decision, title, consequence, safe, confirm, isDangerous = false } = props;
  const { lookAt, isNextStep = false, onConfirm, children } = props;
  const { problem, isBusy, lookAgain, repeat } = decision;
  const { t } = useLanguage();
  const now = useNow();
  const safeButton = useRef<HTMLButtonElement>(null);
  const isUnknown = problem?.kind === "unknown";
  const isOver = !isNextStep && isRefusedForGood(problem, now);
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
      {isUnknown ? (
        <div className={styles.actions}>
          {lookAt ? (
            <ButtonLink type="primary" icon={<SearchOutlined aria-hidden />} href={lookAt}>
              {t("staff.lost.look")}
            </ButtonLink>
          ) : lookAgain ? (
            <Button type="primary" icon={<SearchOutlined aria-hidden />} onClick={lookAgain}>
              {t("staff.lost.look")}
            </Button>
          ) : null}
          {repeat ? <Button onClick={repeat}>{t("staff.lost.again")}</Button> : null}
          <Button ref={safeButton} onClick={decision.close}>
            {t("action.close")}
          </Button>
        </div>
      ) : (
        <>
          {children}
          {isOver ? null : <WillHappen title={t("staff.happen.title")} {...consequence} />}
          <div className={styles.actions}>
            <Button ref={safeButton} onClick={decision.close} disabled={isBusy}>
              {isOver ? t("action.close") : safe}
            </Button>
            {isOver ? null : (
              <Button type="primary" danger={isDangerous} loading={isBusy} onClick={onConfirm}>
                {confirm}
              </Button>
            )}
          </div>
        </>
      )}
    </ResponsiveDialog>
  );
}
