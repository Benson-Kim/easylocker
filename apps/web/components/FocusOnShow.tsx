"use client";

import { type ReactNode, useEffect, useRef } from "react";

import styles from "./FocusOnShow.module.css";
import { moveTo } from "./moveTo";

/** For what replaces the control that was just pressed, so nobody is left on nothing. */
export function FocusOnShow({ children }: { children: ReactNode }) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => moveTo(box.current), []);
  return (
    <div ref={box} tabIndex={-1} className={styles.box}>
      {children}
    </div>
  );
}
