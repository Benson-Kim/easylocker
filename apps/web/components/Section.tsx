import { type ReactNode, type Ref, useId } from "react";

import styles from "./Section.module.css";

export interface SectionProps {
  title: string;
  action?: ReactNode;
  children: ReactNode;
  /** Lets a workflow move focus here, so a screen reader starts at the title. */
  headingRef?: Ref<HTMLHeadingElement>;
}

export function Section({ title, action, children, headingRef }: SectionProps) {
  const id = useId();
  return (
    <section className={styles.section} aria-labelledby={id}>
      <div className={styles.heading}>
        <h2 id={id} ref={headingRef} tabIndex={-1} className={styles.title}>
          {title}
        </h2>
        {action}
      </div>
      {children}
    </section>
  );
}
