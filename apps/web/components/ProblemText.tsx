import { CloseCircleFilled, WarningFilled } from "@ant-design/icons";
import type { ReactNode } from "react";

import styles from "./ProblemText.module.css";

/** What is wrong with one answer. The sign says so to anyone who cannot tell the red. */
export function ProblemText({ id, children }: { id?: string; children: ReactNode }) {
  return (
    <p id={id} role="alert" className={styles.problem}>
      <CloseCircleFilled aria-hidden className={styles.icon ?? ""} />
      <span>{children}</span>
    </p>
  );
}

/** Better changed, but it stops nobody. Said when the person pauses, and never over their typing. */
export function WarningText({ id, children }: { id: string; children: ReactNode }) {
  return (
    <p id={id} className={styles.warning}>
      <WarningFilled aria-hidden className={styles.icon ?? ""} />
      <span>{children}</span>
    </p>
  );
}
