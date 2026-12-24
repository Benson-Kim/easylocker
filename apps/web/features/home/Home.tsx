"use client";

import { ButtonLink } from "../../components/ButtonLink";
import { PageHeader } from "../../components/PageHeader";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./Home.module.css";

export function Home({ showDemo }: { showDemo: boolean }) {
  const { t } = useLanguage();
  return (
    <main className={styles.page}>
      <PageHeader title={t("app.name")} />
      {showDemo ? (
        <div>
          <ButtonLink type="primary" href="/demo">
            {t("home.demo")}
          </ButtonLink>
        </div>
      ) : null}
    </main>
  );
}
