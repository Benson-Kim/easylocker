"use client";

import { SwapOutlined } from "@ant-design/icons";

import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { useIsWide } from "../../theme/useIsWide";
import styles from "./Staff.module.css";

export interface VersusRow {
  label: string;
  /** One value for each side, in the order of `sides`. */
  values: readonly string[];
}

export interface VersusProps {
  label: string;
  sides: readonly string[];
  rows: readonly VersusRow[];
}

const differs = ({ values }: VersusRow) => new Set(values).size > 1;

/** What two or more sides recorded. A row that differs says so in words. It never says who is right. */
export function Versus({ label, sides, rows }: VersusProps) {
  const { t } = useLanguage();
  const isWide = useIsWide();
  const mark = (
    <span className={styles.differs}>
      <SwapOutlined aria-hidden /> {t("staff.differs")}
    </span>
  );
  if (!isWide) {
    return (
      <dl className={styles.sides} aria-label={label}>
        {rows.map((row) => (
          <div key={row.label} className={styles.side}>
            <dt className={styles.strong}>
              {row.label} {differs(row) ? mark : null}
            </dt>
            {row.values.map((value, index) => (
              <dd key={sides[index]}>
                {sides.length > 1 ? <span className={styles.quiet}>{sides[index]}: </span> : null}
                {value}
              </dd>
            ))}
          </div>
        ))}
      </dl>
    );
  }
  return (
    <table className={styles.versus} aria-label={label}>
      <thead>
        <tr>
          <td />
          {sides.map((side) => (
            <th key={side} scope="col">
              {side}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row.label}>
            <th scope="row">
              {row.label}
              {differs(row) ? <div>{mark}</div> : null}
            </th>
            {row.values.map((value, index) => (
              <td key={sides[index]}>{value}</td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
