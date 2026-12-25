"use client";

import { LeftOutlined } from "@ant-design/icons";
import { Button } from "antd";
import type { ReactNode, Ref } from "react";

import { useLanguage } from "../lib/i18n/LanguageProvider";
import styles from "./StepHeader.module.css";

export interface StepHeaderProps {
  /** Counted from 1. */
  current: number;
  total: number;
  title: string;
  /** The page or step before this one. */
  back: ReactNode;
  /** Lets a workflow move focus here when the step opens. */
  headingRef?: Ref<HTMLHeadingElement>;
}

/** Where someone is in a form that takes several steps on a phone. */
export function StepHeader({ current, total, title, back, headingRef }: StepHeaderProps) {
  const { t } = useLanguage();
  const steps = Array.from({ length: total }, (_, index) => index + 1);
  return (
    <div className={styles.header}>
      {back}
      <p className={styles.position}>{t("book.step", { step: current, total })}</p>
      <div className={styles.bar} aria-hidden>
        {steps.map((step) => (
          <span key={step} className={step <= current ? styles.done : styles.open} />
        ))}
      </div>
      <h1 ref={headingRef} tabIndex={-1} className={styles.title}>
        {title}
      </h1>
    </div>
  );
}

export function StepBack({ label, onClick }: { label: string; onClick: () => void }) {
  return (
    <Button
      type="link"
      className={styles.back ?? ""}
      icon={<LeftOutlined aria-hidden />}
      onClick={onClick}
    >
      {label}
    </Button>
  );
}
