"use client";

import { ButtonLink } from "../../components/ButtonLink";
import { PageHeader } from "../../components/PageHeader";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { HOME_PATH } from "../../lib/navigation/returnPath";
import styles from "./Home.module.css";

/** A way in for people working on the product. Everyone else goes straight to their parcels. */
export function Home() {
  const { t } = useLanguage();
  return (
    <main className={styles.page}>
      <PageHeader title={t("app.name")} />
      <div>
        <ButtonLink type="primary" href={HOME_PATH}>
          {t("nav.parcels")}
        </ButtonLink>
      </div>
      <div>
        <ButtonLink href="/demo">{t("home.demo")}</ButtonLink>
      </div>
    </main>
  );
}
