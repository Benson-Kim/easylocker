"use client";

import { Skeleton } from "antd";
import type { ReactNode } from "react";

import styles from "./RecordCard.module.css";
import { RouteLink } from "./RouteLink";

export interface RecordCardProps {
  title: string;
  lines: readonly string[];
  status: ReactNode;
  /** The parcel's code. Empty until it has one. */
  detail: string;
  note?: string | undefined;
  href: string;
}

export function RecordCard(props: RecordCardProps) {
  const { title, lines, status, detail, note, href } = props;
  return (
    <RouteLink href={href} className={styles.card}>
      <span className={styles.title}>{title}</span>
      {lines.map((line) => (
        <span key={line} className={styles.line}>
          {line}
        </span>
      ))}
      <span className={styles.status}>
        {status}
        <span className={styles.detail}>{detail}</span>
      </span>
      {note ? <span>{note}</span> : null}
    </RouteLink>
  );
}

export function RecordCardLoading() {
  return (
    <div className={styles.card} aria-hidden>
      <Skeleton
        active={false}
        title={{ width: "60%" }}
        paragraph={{ rows: 2, width: ["85%", "40%"] }}
      />
    </div>
  );
}
