"use client";

import { Result } from "antd";
import type { ComponentType, ReactNode } from "react";

import styles from "./StateMessage.module.css";

export interface StateMessageProps {
  Icon: ComponentType<{ className?: string; "aria-hidden"?: boolean }>;
  isFailure?: boolean;
  title: string;
  children: ReactNode;
  actions?: ReactNode;
  /** Inside a page that already has its title. */
  isPart?: boolean;
}

/** A whole page that has nothing to list: empty, failed or not allowed. */
export function StateMessage(props: StateMessageProps) {
  const { Icon, isFailure = false, title, children, actions, isPart = false } = props;
  const Heading = isPart ? "h2" : "h1";
  return (
    <Result
      className={styles.message ?? ""}
      classNames={{ icon: styles.iconBox ?? "", extra: styles.actions ?? "" }}
      icon={<Icon aria-hidden className={`${styles.icon} ${isFailure ? styles.failed : ""}`} />}
      title={<Heading className={styles.title}>{title}</Heading>}
      subTitle={<div className={styles.body}>{children}</div>}
      extra={actions}
    />
  );
}
