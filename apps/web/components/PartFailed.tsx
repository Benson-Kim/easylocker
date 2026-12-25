"use client";

import { Button } from "antd";

import type { LoadFailure } from "../lib/api/failure";
import { formatReference } from "../lib/format/reference";
import { useLanguage } from "../lib/i18n/LanguageProvider";
import styles from "./PartFailed.module.css";

export interface PartFailedProps {
  text: string;
  failure: LoadFailure;
  onRetry: () => void;
}

/** One part of a page that could not be loaded, with the reference to read out to support. */
export function PartFailed({ text, failure, onRetry }: PartFailedProps) {
  const { t } = useLanguage();
  const { reference } = failure;
  return (
    <div role="alert" className={styles.part}>
      <p>{text}</p>
      {reference ? (
        <p className={styles.reference}>
          {t("sync.refused.reference", { reference: formatReference(reference) })}
        </p>
      ) : null}
      <div>
        <Button onClick={onRetry}>{t("action.tryAgain")}</Button>
      </div>
    </div>
  );
}
