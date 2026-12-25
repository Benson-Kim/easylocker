"use client";

import { ExclamationCircleOutlined } from "@ant-design/icons";
import { Skeleton } from "antd";

import { ButtonLink } from "../../components/ButtonLink";
import { PartFailed } from "../../components/PartFailed";
import { Section } from "../../components/Section";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { TILL_PATH } from "../../lib/navigation/entries";
import { useLoad } from "../../lib/useLoad";
import type { Till, TillPort } from "./port";
import styles from "./Till.module.css";

function Known({ till }: { till: Till }) {
  const { t } = useLanguage();
  const format = useTimeFormat();
  const { number, changedAt } = till;
  return (
    <>
      {number === null ? (
        <p>{t("till.none")}</p>
      ) : (
        <>
          <p className={styles.number}>{number}</p>
          <p>{t("till.direct")}</p>
          <p className={styles.unchecked}>
            <ExclamationCircleOutlined aria-hidden />
            <span>{t("till.unchecked")}</span>
          </p>
          {changedAt === null ? null : (
            <p className={styles.quiet}>
              {t("till.changedAt", {
                when: t("reference.at", {
                  date: format.date(changedAt),
                  time: format.time(changedAt),
                }),
              })}
            </p>
          )}
        </>
      )}
      <div>
        <ButtonLink {...(number === null ? { type: "primary" } : {})} href={TILL_PATH}>
          {t(number === null ? "home.task.till.open" : "till.change")}
        </ButtonLink>
      </div>
    </>
  );
}

/** The till on the page of the organisation. Shown only to whoever may change it. */
export function TillSection({ port }: { port: TillPort }) {
  const { t } = useLanguage();
  const { state, reload } = useLoad(port.read);
  return (
    <Section title={t("till.title")}>
      {state.kind === "ready" ? (
        <Known till={state.value} />
      ) : state.kind === "failed" ? (
        <PartFailed text={t("till.error.title")} failure={state.failure} onRetry={reload} />
      ) : (
        <>
          <p role="status">{t("till.loading")}</p>
          <div aria-hidden>
            <Skeleton active={false} title={false} paragraph={{ rows: 2 }} />
          </div>
        </>
      )}
    </Section>
  );
}
