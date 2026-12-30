"use client";

import { Tag } from "antd";
import type { ReactNode } from "react";

import type { StatusLook } from "../../lib/status/registry";
import styles from "../StatusTag.module.css";

/** A tag in the look of the status tags, for words that only the staff pages use. */
export function ToneTag({ tone, Icon, children }: StatusLook & { children: ReactNode }) {
  return (
    <Tag
      className={`${styles.tag} ${styles[tone]}`}
      icon={<Icon className={styles.icon ?? ""} aria-hidden />}
    >
      {children}
    </Tag>
  );
}
