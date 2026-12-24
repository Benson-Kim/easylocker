import type { ReactNode } from "react";

import styles from "./PageHeader.module.css";

export interface PageHeaderProps {
  title: string;
  detail?: ReactNode;
  action?: ReactNode;
}

export function PageHeader({ title, detail, action }: PageHeaderProps) {
  return (
    <div className={styles.header}>
      <div className={styles.words}>
        <h1 className={styles.title}>{title}</h1>
        {detail}
      </div>
      {action}
    </div>
  );
}
