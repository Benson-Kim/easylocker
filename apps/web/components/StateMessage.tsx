"use client";

import { Result } from "antd";
import type { ComponentType, ReactNode } from "react";

import styles from "./StateMessage.module.css";

export interface StateMessageProps {
  Icon: ComponentType<{ className?: string }>;
  isFailure?: boolean;
  title: string;
  children: ReactNode;
  actions?: ReactNode;
}

/** A whole page that has nothing to list: empty, failed or not allowed. */
export function StateMessage(props: StateMessageProps) {
  const { Icon, isFailure = false, title, children, actions } = props;
  return (
    <Result
      className={styles.message ?? ""}
      classNames={{ icon: styles.iconBox ?? "", extra: styles.actions ?? "" }}
      icon={<Icon className={`${styles.icon} ${isFailure ? styles.failed : ""}`} />}
      title={<h1 className={styles.title}>{title}</h1>}
      subTitle={<div className={styles.body}>{children}</div>}
      extra={actions}
    />
  );
}
