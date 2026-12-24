"use client";

import { RecordCard, RecordCardLoading } from "../../components/RecordCard";
import { StatusTag } from "../../components/StatusTag";
import type { ParcelRow } from "./model";
import styles from "./ParcelList.module.css";

export function ParcelCards({ rows }: { rows: readonly ParcelRow[] }) {
  return (
    <ul className={styles.cards}>
      {rows.map((row) => (
        <li key={row.key}>
          <RecordCard
            title={row.recipient}
            amount={row.payOnDelivery}
            line={row.destination}
            status={<StatusTag {...row.status} />}
            detail={row.code ?? ""}
            extra={row.date}
            note={row.note ?? undefined}
            href={row.href}
          />
        </li>
      ))}
    </ul>
  );
}

const PLACEHOLDERS = ["first", "second", "third"];

export function ParcelCardsLoading() {
  return (
    <div className={styles.cards}>
      {PLACEHOLDERS.map((key) => (
        <RecordCardLoading key={key} />
      ))}
    </div>
  );
}
