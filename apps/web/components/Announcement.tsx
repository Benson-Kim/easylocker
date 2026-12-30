import styles from "./Announcement.module.css";

/**
 * Says to a screen reader what changed on the page. It has to be on the page before the words
 * change, so a page keeps one in all its states.
 */
export function Announcement({ children }: { children: string }) {
  return (
    <p role="status" className={styles.unseen}>
      {children}
    </p>
  );
}
