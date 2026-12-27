"use client";

import { QRCode } from "antd";
import type { Ref } from "react";

import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { color } from "../../theme/tokens";
import styles from "./Label.module.css";
import { crowding, type LabelWords, type Paper } from "./model";

const SQUARE = 220;

export interface ParcelLabelProps {
  words: LabelWords;
  paper: Paper;
  ref: Ref<HTMLElement>;
}

/** The only part of the page that is printed. */
export function ParcelLabel({ words, paper, ref }: ParcelLabelProps) {
  const { t } = useLanguage();
  return (
    <article
      ref={ref}
      data-print={paper}
      data-crowding={crowding(words) ?? undefined}
      className={styles.label}
      aria-label={t("label.of", { code: words.code })}
    >
      <p className={styles.service}>
        <span>{words.service}</span>
        <span className={styles.mark} aria-hidden>
          {words.mark}
        </span>
      </p>
      <div className={styles.square} aria-hidden>
        <QRCode
          type="canvas"
          value={words.scanned}
          size={SQUARE}
          color={color.ink}
          bgColor={color.surface}
          bordered={false}
          errorLevel="M"
        />
      </div>
      <p className={styles.code}>{words.code}</p>
      <div className={styles.words}>
        <p className={styles.strong}>{words.recipient}</p>
        <p>{words.phone}</p>
      </div>
      <div>
        <p className={styles.strong}>{words.kind}</p>
        <p>{words.destination}</p>
      </div>
      <p>{words.size}</p>
    </article>
  );
}
