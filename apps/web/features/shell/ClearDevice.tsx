"use client";

import { DeleteOutlined } from "@ant-design/icons";
import { Button } from "antd";
import { useRef, useState } from "react";

import { ResponsiveDialog } from "../../components/ResponsiveDialog";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { Holdings } from "./model";
import styles from "./SignOutDialog.module.css";

export interface ClearDeviceProps {
  /** Read when the question is asked, because it changes while people type. */
  holdings: () => Holdings;
  onClear: () => void;
}

/**
 * For someone who cannot sign out because the server is out of reach. What is on the device can
 * still go; the session cannot, and the words say so.
 */
export function ClearDevice({ holdings, onClear }: ClearDeviceProps) {
  const { t, plural } = useLanguage();
  const [asked, setAsked] = useState<Holdings | null>(null);
  const [isOpen, setIsOpen] = useState(false);
  const [isDone, setIsDone] = useState(false);
  const opener = useRef<HTMLButtonElement>(null);
  const said = useRef<HTMLParagraphElement>(null);
  const keep = useRef<HTMLButtonElement>(null);
  const { drafts = 0, unfinished = 0, unanswered = 0 } = asked ?? {};
  return (
    <>
      {isDone ? (
        <p ref={said} role="status" tabIndex={-1}>
          {t("device.clear.done")}
        </p>
      ) : (
        <Button
          ref={opener}
          danger
          icon={<DeleteOutlined aria-hidden />}
          onClick={() => {
            setAsked(holdings());
            setIsOpen(true);
          }}
        >
          {t("device.clear")}
        </Button>
      )}
      <ResponsiveDialog
        open={isOpen}
        title={t("device.clear.title")}
        safeAction={keep}
        onClose={() => setIsOpen(false)}
        onClosed={() => (said.current ?? opener.current)?.focus()}
      >
        {drafts > 0 ? <p>{plural("device.clear.drafts", drafts)}</p> : null}
        {unfinished > 0 ? <p>{t("device.clear.unfinished")}</p> : null}
        {drafts + unfinished === 0 ? <p>{t("device.clear.nothing")}</p> : null}
        {unanswered > 0 ? <p>{t("signOut.unknown")}</p> : null}
        <p>{t("device.clear.consequence")}</p>
        <div className={styles.actions}>
          <Button ref={keep} type="primary" onClick={() => setIsOpen(false)}>
            {t("device.clear.keep")}
          </Button>
          <Button
            danger
            onClick={() => {
              onClear();
              setIsDone(true);
              setIsOpen(false);
            }}
          >
            {t("device.clear.confirm")}
          </Button>
        </div>
      </ResponsiveDialog>
    </>
  );
}
