"use client";

import { DeleteOutlined } from "@ant-design/icons";
import { Button } from "antd";
import { useRef } from "react";

import { ResponsiveDialog } from "../../components/ResponsiveDialog";
import type { DeviceKind } from "../../components/syncNotices";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./SignOutDialog.module.css";

export interface SignOutDialogProps {
  open: boolean;
  unsent: number;
  unfinished: number;
  unanswered: number;
  device: DeviceKind;
  onStay: () => void;
  onSignOut: () => void;
  onClosed: () => void;
}

export function SignOutDialog(props: SignOutDialogProps) {
  const { open, unsent, unfinished, unanswered, device, onStay, onSignOut, onClosed } = props;
  const { t, plural } = useLanguage();
  const stayButton = useRef<HTMLButtonElement>(null);
  return (
    <ResponsiveDialog
      open={open}
      title={unsent > 0 ? plural("signOut.title", unsent) : t("signOut.unfinishedOnly.title")}
      safeAction={stayButton}
      onClose={onStay}
      onClosed={onClosed}
    >
      {unsent > 0 ? (
        <>
          <p>{plural(`signOut.consequence.${device}`, unsent)}</p>
          {unfinished > 0 ? <p>{t("signOut.unfinishedToo")}</p> : null}
          {unanswered > 0 ? <p>{t("signOut.unknown")}</p> : null}
          <p>{plural(`signOut.advice.${device}`, unsent)}</p>
        </>
      ) : (
        <p>{t(`signOut.unfinishedOnly.${device}`)}</p>
      )}
      <div className={styles.actions}>
        <Button ref={stayButton} type="primary" onClick={onStay}>
          {t("signOut.stay")}
        </Button>
        <Button danger icon={<DeleteOutlined aria-hidden />} onClick={onSignOut}>
          {plural("signOut.confirm", Math.max(unsent, 1))}
        </Button>
      </div>
    </ResponsiveDialog>
  );
}
