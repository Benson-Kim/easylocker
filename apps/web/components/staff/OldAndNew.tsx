import { BigValue } from "./BigValue";
import styles from "./Staff.module.css";

interface Named {
  label: string;
  value: string;
}

/** A value as it is beside the value as it would be. */
export function OldAndNew({ old, next }: { old: Named; next: Named }) {
  return (
    <div className={styles.oldNew}>
      <div className={styles.value}>
        <span className={styles.quiet}>{old.label}</span>
        <BigValue>{old.value}</BigValue>
      </div>
      <div className={`${styles.value} ${styles.valueNew}`}>
        <span className={styles.quiet}>{next.label}</span>
        <BigValue>{next.value}</BigValue>
      </div>
    </div>
  );
}
