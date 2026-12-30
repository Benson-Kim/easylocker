import { DisconnectOutlined } from "@ant-design/icons";

import styles from "./OfflineNote.module.css";

/** What a page cannot do without a network. The banner already says that there is none. */
export function OfflineNote({ children }: { children: string }) {
  return (
    <p className={styles.note}>
      <DisconnectOutlined aria-hidden />
      <span>{children}</span>
    </p>
  );
}
