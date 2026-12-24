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
  device: DeviceKind;
  onStay: () => void;
  onSignOut: () => void;
  onClosed: () => void;
}

export function SignOutDialog(props: SignOutDialogProps) {
  const { open, unsent, device, onStay, onSignOut, onClosed } = props;
  const { t, plural } = useLanguage();
  const stayButton = useRef<HTMLButtonElement>(null);
  return (
    <ResponsiveDialog
      open={open}
      title={plural("signOut.title", unsent)}
      safeAction={stayButton}
      onClose={onStay}
      onClosed={onClosed}
    >
      <p>{plural(`signOut.consequence.${device}`, unsent)}</p>
      <p>{plural(`signOut.advice.${device}`, unsent)}</p>
      <div className={styles.actions}>
        <Button ref={stayButton} type="primary" onClick={onStay}>
          {t("signOut.stay")}
        </Button>
        <Button danger icon={<DeleteOutlined aria-hidden />} onClick={onSignOut}>
          {plural("signOut.confirm", unsent)}
        </Button>
      </div>
    </ResponsiveDialog>
  );
}
