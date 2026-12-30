"use client";

import "./messages";

import { StatusTag } from "../../components/StatusTag";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { LANGUAGES } from "../../lib/i18n/translate";
import { STATUS_DOMAINS, statusCodes, statusEntry } from "../../lib/status/registry";
import styles from "./Demo.module.css";
import { DemoHeader } from "./DemoHeader";

export function DemoStatuses() {
  const { t } = useLanguage();
  return (
    <main className={styles.page}>
      <DemoHeader current="statuses" />
      {STATUS_DOMAINS.map((domain) => (
        <section key={domain} className={styles.domain}>
          <h2 className={styles.domainTitle}>{t(`demo.domain.${domain}`)}</h2>
          <div className={styles.statusScroll}>
            <table className={styles.statuses}>
              <thead>
                <tr>
                  {LANGUAGES.map((language) => (
                    <th key={language} scope="col">
                      {t(`language.${language}`)}
                    </th>
                  ))}
                  <th scope="col">{t("demo.statusMeaning")}</th>
                  <th scope="col">{t("demo.statusCode")}</th>
                </tr>
              </thead>
              <tbody>
                {statusCodes(domain).map((code) => (
                  <tr key={code}>
                    {LANGUAGES.map((language) => (
                      <td key={language}>
                        <StatusTag domain={domain} code={code} lang={language} />
                      </td>
                    ))}
                    <td>{t(statusEntry(domain, code).meaning)}</td>
                    <td>{code}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      ))}
    </main>
  );
}
