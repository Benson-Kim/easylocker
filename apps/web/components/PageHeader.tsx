"use client";

import { LeftOutlined } from "@ant-design/icons";
import type { ReactNode, Ref } from "react";

import { useBackTo } from "../lib/listPlace";
import styles from "./PageHeader.module.css";
import { RouteLink } from "./RouteLink";

export interface PageHeaderProps {
  title: string;
  /** The page this one was opened from. */
  back?: { href: string; label: string };
  /** Beside the title, such as a status. */
  tag?: ReactNode;
  detail?: ReactNode;
  action?: ReactNode;
  /** Lets a page move focus here when it opens. */
  headingRef?: Ref<HTMLHeadingElement> | undefined;
}

export function BackLink({ href, label }: { href: string; label: string }) {
  return (
    <RouteLink href={useBackTo(href)} className={styles.back}>
      <LeftOutlined aria-hidden />
      {label}
    </RouteLink>
  );
}

export function PageHeader(props: PageHeaderProps) {
  const { title, back, tag, detail, action, headingRef } = props;
  return (
    <div className={styles.header}>
      <div className={styles.words}>
        {back ? <BackLink {...back} /> : null}
        <div className={styles.heading}>
          <h1 ref={headingRef} tabIndex={-1} className={styles.title}>
            {title}
          </h1>
          {tag}
        </div>
        {detail}
      </div>
      {action}
    </div>
  );
}
