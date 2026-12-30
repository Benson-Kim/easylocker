"use client";

import Link from "next/link";

import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./Demo.module.css";

const sections = [
  { id: "screens", href: "/demo", label: "demo.showScreens" },
  { id: "recipient", href: "/demo/recipient", label: "demo.showRecipient" },
  { id: "statuses", href: "/demo/statuses", label: "demo.showStatuses" },
] as const;

export function DemoHeader({ current }: { current: (typeof sections)[number]["id"] }) {
  const { t } = useLanguage();
  return (
    <header className={styles.header}>
      <h1 className={styles.title}>{t("demo.title")}</h1>
      <p>{t("demo.intro")}</p>
      <p>{t("demo.swahiliNote")}</p>
      <nav className={styles.sections} aria-label={t("demo.title")}>
        {sections.map(({ id, href, label }) => (
          <Link
            key={id}
            href={href}
            className={styles.section}
            {...(id === current ? { "aria-current": "page" } : {})}
          >
            {t(label)}
          </Link>
        ))}
      </nav>
    </header>
  );
}
