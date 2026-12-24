"use client";

import { LogoutOutlined } from "@ant-design/icons";

import { ButtonLink } from "../../components/ButtonLink";
import { StateMessage } from "../../components/StateMessage";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./Demo.module.css";

export function DemoSignedOut({ again }: { again: string }) {
  const { t } = useLanguage();
  return (
    <main className={styles.page}>
      <StateMessage
        Icon={LogoutOutlined}
        title={t("demo.signedOut.title")}
        actions={
          <ButtonLink type="primary" href={again}>
            {t("demo.signedOut.again")}
          </ButtonLink>
        }
      >
        <p>{t("demo.signedOut.body")}</p>
      </StateMessage>
    </main>
  );
}
