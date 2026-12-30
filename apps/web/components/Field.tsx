"use client";

import { type ReactNode, useId } from "react";

import { excess } from "../lib/format/limits";
import { useLanguage } from "../lib/i18n/LanguageProvider";
import { ProblemText, WarningText } from "./ProblemText";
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
  /** Better changed, but nothing stops anybody. Null while there is none, so it is heard when it comes. */
  warning?: string | null | undefined;
  /**
   * What is in it, and the most the server takes. Nothing pasted is cut off: the end of an address
   * is often the part that leads to the door. The form has to refuse what is too long.
   */
  limit?: { value: string; longest: number };
  children: (control: FieldControl) => ReactNode;
}

/** A label, a control, a hint and the problem with it, tied together for screen readers. */
export function Field(props: FieldProps) {
  const { label, hint, warning, limit, children } = props;
  const { t, plural } = useLanguage();
  const id = useId();
  const tooMany = limit ? excess(limit.value, limit.longest) : 0;
  const problem =
    limit && tooMany > 0 ? t("field.tooLong", { longest: limit.longest }) : props.problem;
  const hintId = `${id}-hint`;
  const problemId = `${id}-problem`;
  const warningId = `${id}-warning`;
  const describedBy = [problem ? problemId : "", warning ? warningId : "", hint ? hintId : ""]
    .filter(Boolean)
    .join(" ");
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
      {problem ? <ProblemText id={problemId}>{problem}</ProblemText> : null}
      {warning === undefined ? null : (
        <div role="status" className={styles.said}>
          {warning ? <WarningText id={warningId}>{warning}</WarningText> : null}
        </div>
      )}
      {tooMany > 0 ? <p className={styles.hint}>{plural("field.tooMany", tooMany)}</p> : null}
    </div>
  );
}
