import type { ReactNode } from "react";

import styles from "./DetailList.module.css";

export interface DetailItem {
  label: string;
  value: ReactNode;
  isTotal?: boolean;
  /** Not on paper, where others read it beside the rest. */
  isPrivate?: boolean;
}

/** Labels with their values. Lines up amounts at the end when `amounts` is set. */
export function DetailList({
  items,
  amounts = false,
}: {
  items: readonly DetailItem[];
  amounts?: boolean;
}) {
  return (
    <dl className={`${styles.list} ${amounts ? styles.amounts : ""}`}>
      {items.map(({ label, value, isTotal = false, isPrivate = false }, index) => (
        <div
          key={`${index}-${label}`}
          className={[
            styles.item,
            isTotal ? styles.total : "",
            isPrivate ? styles.private : "",
          ].join(" ")}
        >
          <dt className={styles.label}>{label}</dt>
          <dd className={styles.value}>{value}</dd>
        </div>
      ))}
    </dl>
  );
}
