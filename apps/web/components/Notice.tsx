"use client";

import { Alert } from "antd";
import type { ComponentType, ReactNode } from "react";

import styles from "./Notice.module.css";

export type NoticeTone = "neutral" | "moving" | "done" | "attention" | "failed" | "unknown";

export interface NoticeProps {
  tone: NoticeTone;
  Icon: ComponentType<{ className?: string; "aria-hidden"?: boolean }>;
  title: string;
  body: string;
  action?: ReactNode;
  /** Full width under the top bar, with an edge only below. */
  banner?: boolean;
}

const antTypes = {
  neutral: "info",
  moving: "info",
  done: "success",
  attention: "warning",
  failed: "error",
  unknown: "info",
} as const;

export function Notice({ tone, Icon, title, body, action, banner = false }: NoticeProps) {
  const className = [styles.notice, styles[tone], banner ? styles.banner : ""].join(" ");
  return (
    <Alert
      className={className}
      classNames={{
        icon: styles.iconBox ?? "",
        section: styles.section ?? "",
        title: styles.title ?? "",
        description: styles.body ?? "",
        actions: styles.action ?? "",
      }}
      type={antTypes[tone]}
      role={tone === "failed" ? "alert" : "status"}
      banner={banner}
      showIcon
      icon={<Icon aria-hidden className={styles.icon ?? ""} />}
      title={title}
      description={body}
      action={action}
    />
  );
}
