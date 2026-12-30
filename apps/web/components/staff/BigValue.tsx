import styles from "./Staff.module.css";

const LONG = 14;

/** The one value a decision is about. A long one gets smaller letters, so that it stays whole. */
export function BigValue({ children }: { children: string }) {
  const longest = Math.max(...children.split(" ").map((word) => word.length));
  return (
    <span className={styles.big} {...(longest > LONG ? { "data-long": true } : {})}>
      {children}
    </span>
  );
}
