"use client";

import { type ReactNode, useId } from "react";

import styles from "./Field.module.css";

export interface FieldControl {
  id: string;
  "aria-invalid"?: true;
  "aria-describedby"?: string;
  status?: "error";
}

export interface FieldProps {
  label: string;
  hint?: string | undefined;
  /** What is wrong with the value, already in the person's language. */
  problem?: string | null | undefined;
  children: (control: FieldControl) => ReactNode;
}

/** A label, a control, a hint and the problem with it, tied together for screen readers. */
export function Field({ label, hint, problem, children }: FieldProps) {
  const id = useId();
  const hintId = `${id}-hint`;
  const problemId = `${id}-problem`;
  const describedBy = [problem ? problemId : "", hint ? hintId : ""].filter(Boolean).join(" ");
  return (
    <div className={styles.field}>
      <label htmlFor={id} className={styles.label}>
        {label}
      </label>
      {hint ? (
        <p id={hintId} className={styles.hint}>
          {hint}
        </p>
      ) : null}
      {children({
        id,
        ...(describedBy ? { "aria-describedby": describedBy } : {}),
        ...(problem ? { "aria-invalid": true, status: "error" } : {}),
      })}
      {problem ? (
        <p id={problemId} className={styles.problem} role="alert">
          {problem}
        </p>
      ) : null}
    </div>
  );
}
