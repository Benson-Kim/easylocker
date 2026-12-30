"use client";

import { Button } from "antd";
import { type ReactNode, type RefObject, useEffect, useRef } from "react";

import { useLanguage } from "../lib/i18n/LanguageProvider";
import styles from "./DialogActions.module.css";

export interface DialogActionsProps {
  /** What the dialog is about, in the words of what it does. */
  confirm: string;
  icon?: ReactNode;
  /** Takes something away, so the way out is the main button. */
  isDanger?: boolean;
  /** The way out, which may promise that things stay as they are. */
  keep: string;
  isBusy: boolean;
  /** No answer came back, so nobody can say whether it happened. */
  isUnknown: boolean;
  /** Left out where the button sends the form around it. */
  onConfirm?: () => void;
  onClose: () => void;
  safeAction?: RefObject<HTMLButtonElement | null>;
}

/**
 * The two buttons of a dialog that asks the server for something. While nobody knows whether it
 * happened, asking again comes first, and the way out promises nothing.
 */
export function DialogActions(props: DialogActionsProps) {
  const { confirm, icon, isDanger = false, keep, isBusy, isUnknown, safeAction } = props;
  const { onConfirm, onClose } = props;
  const { t } = useLanguage();
  const again = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (isUnknown) again.current?.focus();
  }, [isUnknown]);
  const isKeepFirst = isDanger && !isUnknown;
  const leave = (
    <Button
      key="leave"
      ref={safeAction}
      type={isKeepFirst ? "primary" : "default"}
      disabled={isBusy}
      onClick={onClose}
    >
      {isUnknown ? t("action.close") : keep}
    </Button>
  );
  const ask = (
    <Button
      key="ask"
      ref={again}
      type={isKeepFirst ? "default" : "primary"}
      danger={isKeepFirst}
      icon={isUnknown ? null : icon}
      loading={isBusy}
      {...(onConfirm ? { onClick: onConfirm } : { htmlType: "submit" as const })}
    >
      {isUnknown ? t("parcel.action.checkAgain") : confirm}
    </Button>
  );
  return <div className={styles.actions}>{isKeepFirst ? [leave, ask] : [ask, leave]}</div>;
}
