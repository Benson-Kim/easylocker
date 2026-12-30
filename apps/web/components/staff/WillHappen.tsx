"use client";

import { MessageOutlined, PauseCircleOutlined, SwapOutlined } from "@ant-design/icons";

import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./Staff.module.css";

export interface Consequence {
  changes: readonly string[];
  stays: readonly string[];
  /** Said also when nobody is told, because people assume that somebody is. */
  told: readonly string[];
}

const parts = [
  { part: "changes", Icon: SwapOutlined },
  { part: "stays", Icon: PauseCircleOutlined },
  { part: "told", Icon: MessageOutlined },
] as const;

/** What a decision does, before anyone makes it. */
export function WillHappen({ title, ...words }: Consequence & { title: string }) {
  const { t } = useLanguage();
  return (
    <div className={styles.happen} role="group" aria-label={title}>
      <h3 className={styles.strong}>{title}</h3>
      {parts.map(({ part, Icon }) =>
        words[part].length > 0 ? (
          <div key={part} className={styles.stack}>
            <p className={styles.happenPart}>{t(`staff.happen.${part}`)}</p>
            <ul className={styles.points}>
              {words[part].map((point) => (
                <li key={point} className={styles.point}>
                  <Icon aria-hidden />
                  <span>{point}</span>
                </li>
              ))}
            </ul>
          </div>
        ) : null,
      )}
    </div>
  );
}
