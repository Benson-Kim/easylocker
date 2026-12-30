import { InfoCircleOutlined } from "@ant-design/icons";

import styles from "./Staff.module.css";

/** Beside a step that is not offered: why, and who can take it. */
export function OffWhy({ children }: { children: string }) {
  return (
    <p className={styles.point}>
      <InfoCircleOutlined aria-hidden />
      <span>{children}</span>
    </p>
  );
}
