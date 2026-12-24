"use client";

import { DeleteOutlined } from "@ant-design/icons";
import { Button } from "antd";
import { useRef, useState } from "react";

import { ResponsiveDialog } from "../../components/ResponsiveDialog";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./Booking.module.css";

/** Deletes a booking that exists only on this device, after saying so. */
export function DiscardButton({ onDiscard }: { onDiscard: () => void }) {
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
        {t("book.discard")}
      </Button>
      <ResponsiveDialog
        open={open}
        title={t("book.discard.title")}
        safeAction={keep}
        onClose={() => setOpen(false)}
        onClosed={() => opener.current?.focus()}
      >
        <p>{t("book.discard.consequence")}</p>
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
