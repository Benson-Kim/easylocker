"use client";

import { Skeleton } from "antd";
import type { ReactNode } from "react";

import styles from "./RecordCard.module.css";
import { RouteLink } from "./RouteLink";

export interface RecordCardProps {
  title: string;
  amount: string;
  line: string;
  status: ReactNode;
  /** The parcel's code. Empty until it has one. */
  detail: string;
  extra?: string | undefined;
  note?: string | undefined;
  href: string;
}

export function RecordCard(props: RecordCardProps) {
  const { title, amount, line, status, detail, extra, note, href } = props;
  return (
    <RouteLink href={href} className={styles.card}>
      <span className={styles.heading}>
        <span className={styles.title}>{title}</span>
        <span className={styles.amount}>{amount}</span>
      </span>
      <span className={styles.line}>{line}</span>
      <span className={styles.status}>
        {status}
        <span className={styles.detail}>{detail}</span>
      </span>
      {extra ? <span className={styles.detail}>{extra}</span> : null}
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
