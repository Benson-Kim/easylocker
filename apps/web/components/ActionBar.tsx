"use client";

import type { ReactNode } from "react";

import styles from "./ActionBar.module.css";
import { useBarHeight } from "./useBarHeight";

/** Keeps the main button of a long form in view on a phone, above the menu. */
export function ActionBar({ children }: { children: ReactNode }) {
  const bar = useBarHeight<HTMLDivElement>("action");
  return (
    <div ref={bar} className={styles.bar}>
      {children}
    </div>
  );
}
