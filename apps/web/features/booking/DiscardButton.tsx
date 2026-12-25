"use client";

import { DeleteOutlined } from "@ant-design/icons";
import { Button } from "antd";
import { useRef, useState } from "react";

import { ResponsiveDialog } from "../../components/ResponsiveDialog";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./Booking.module.css";

export interface DiscardButtonProps {
  /** A draft someone saved, or a form that was never finished. */
  of?: "discard" | "unfinished.discard";
  onDiscard: () => void;
}

/** Deletes a booking that exists only on this device, after saying so. */
export function DiscardButton({ of = "discard", onDiscard }: DiscardButtonProps) {
  const { t } = useLanguage();
  const [open, setOpen] = useState(false);
  const opener = useRef<HTMLButtonElement>(null);
  const keep = useRef<HTMLButtonElement>(null);
  return (
    <>
      <Button
        ref={opener}
        danger
        icon={<DeleteOutlined aria-hidden />}
        onClick={() => setOpen(true)}
      >
        {t(`book.${of}`)}
      </Button>
      <ResponsiveDialog
        open={open}
        title={t(`book.${of}.title`)}
        safeAction={keep}
        onClose={() => setOpen(false)}
        onClosed={() => opener.current?.focus()}
      >
        <p>{t(`book.${of}.consequence`)}</p>
        <div className={styles.actions}>
          <Button ref={keep} type="primary" onClick={() => setOpen(false)}>
            {t("book.discard.keep")}
          </Button>
          <Button danger onClick={onDiscard}>
            {t("book.discard.confirm")}
          </Button>
        </div>
      </ResponsiveDialog>
    </>
  );
}
