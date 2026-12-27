"use client";

import { MinusCircleOutlined, PlusCircleOutlined } from "@ant-design/icons";

import styles from "../../components/staff/Staff.module.css";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { difference } from "./model";

const parts = [
  { part: "gained", Icon: PlusCircleOutlined },
  { part: "lost", Icon: MinusCircleOutlined },
] as const;

export interface RoleDifferenceProps {
  before: readonly string[];
  after: readonly string[];
}

/** What somebody will newly be able to do, and what no longer. */
export function RoleDifference({ before, after }: RoleDifferenceProps) {
  const messages = useLanguage();
  const { t } = messages;
  const found = difference(before, after, messages);
  return (
    <>
      {parts.map(({ part, Icon }) => (
        <div key={part} className={styles.stack}>
          <p className={styles.strong}>{t(`person.${part}`)}</p>
          {found[part].length === 0 ? (
            <p>{t(`person.${part}.nothing`)}</p>
          ) : (
            <ul className={styles.points}>
              {found[part].map((line) => (
                <li key={line} className={styles.point}>
                  <Icon aria-hidden />
                  <span>{line}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      ))}
    </>
  );
}
