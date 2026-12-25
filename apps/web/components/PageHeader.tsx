import { LeftOutlined } from "@ant-design/icons";
import type { ReactNode } from "react";

import styles from "./PageHeader.module.css";
import { RouteLink } from "./RouteLink";

export interface PageHeaderProps {
  title: string;
  /** The page this one was opened from. */
  back?: { href: string; label: string };
  /** Beside the title, such as a status. */
  tag?: ReactNode;
  detail?: ReactNode;
  action?: ReactNode;
}

export function BackLink({ href, label }: { href: string; label: string }) {
  return (
    <RouteLink href={href} className={styles.back}>
      <LeftOutlined aria-hidden />
      {label}
    </RouteLink>
  );
}

export function PageHeader({ title, back, tag, detail, action }: PageHeaderProps) {
  return (
    <div className={styles.header}>
      <div className={styles.words}>
        {back ? <BackLink {...back} /> : null}
        <div className={styles.heading}>
          <h1 className={styles.title}>{title}</h1>
          {tag}
        </div>
        {detail}
      </div>
      {action}
    </div>
  );
}
