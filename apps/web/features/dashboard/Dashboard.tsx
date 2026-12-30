"use client";

import {
  CheckCircleOutlined,
  QuestionCircleOutlined,
  RightOutlined,
  TeamOutlined,
} from "@ant-design/icons";
import { useCallback } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { Notice } from "../../components/Notice";
import { RouteLink } from "../../components/RouteLink";
import { Section } from "../../components/Section";
import { OffWhy } from "../../components/staff/OffWhy";
import { RecordPage } from "../../components/staff/RecordPage";
import staffStyles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { useRecord } from "../../components/staff/useRecord";
import { ageWords } from "../../components/staff/words";
import { useNow } from "../../lib/clock/ClockProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { NOTICES_PATH } from "../../lib/navigation/staffPaths";
import styles from "./Dashboard.module.css";
import type { Count, Counted, DashboardPort, Team } from "./port";

const lists: Record<Counted, string> = {
  calls: "/problems",
  notices: NOTICES_PATH,
  people: "/approvals?about=people",
  settings: "/approvals?about=settings",
  approvals: "/approvals",
  openings: "/approvals?about=places",
  passedUp: "/problems?show=escalated",
  problems: "/problems",
  sellers: "/sellers",
  devicesWaiting: "/devices?show=registered",
  devicesFlagged: "/devices?show=flagged",
  devicesSilent: "/devices?show=silent",
  placesFault: "/places?show=fault",
  placesOffline: "/places?show=offline",
  placesSuspended: "/places?show=suspended",
  placesClosing: "/places?show=draining",
};

function CountRow({ count: { of, count, hasMore, oldestAt } }: { count: Count }) {
  const messages = useLanguage();
  const { t } = messages;
  const now = useNow();
  return (
    <li className={count ? styles.row : `${styles.row} ${styles.none}`}>
      <span className={styles.count}>
        {count === null ? (
          <QuestionCircleOutlined role="img" aria-label={t("dashboard.unknown.short")} />
        ) : hasMore ? (
          `${count}+`
        ) : (
          count
        )}
      </span>
      <span className={styles.words}>
        <RouteLink href={lists[of]} className={staffStyles.link}>
          {t(`dashboard.${of}`)}
          <RightOutlined aria-hidden />
        </RouteLink>
        {count === null ? <span>{t("dashboard.unknown")}</span> : null}
        {oldestAt === null ? null : (
          <span className={staffStyles.quiet}>
            {t("dashboard.oldest", { age: ageWords(oldestAt, now, messages) })}
          </span>
        )}
      </span>
    </li>
  );
}

/** Said before the first real parcel, because later it is a parcel that nobody can decide about. */
function TooFew({ teams }: { teams: readonly Team[] }) {
  const { t } = useLanguage();
  return teams.map(({ team, people, needed }) => (
    <Notice
      key={team}
      tone="attention"
      Icon={TeamOutlined}
      title={t(`dashboard.tooFew.${team}`, { people, needed })}
      body={`${t(`dashboard.tooFew.${team}.${people < 2 ? "alone" : "pair"}`)} ${t("dashboard.tooFew.start")}`}
      action={<ButtonLink href="/users">{t("dashboard.tooFew.add")}</ButtonLink>}
    />
  ));
}

/** What needs a person now. Every number leads to the list behind it, and nothing else is shown. */
export function Dashboard({ port }: { port: DashboardPort }) {
  const { t } = useLanguage();
  const { online, onLoaded } = useStaff();
  const load = useCallback((signal: AbortSignal) => port.load(signal), [port]);
  const record = useRecord({ load, online, onLoaded });
  return (
    <RecordPage
      record={record}
      name={t("nav.dashboard")}
      head={() => ({ title: t("nav.dashboard") })}
    >
      {({ counts, tooFew }) => {
        const waiting = counts.filter(({ count }) => count !== 0);
        const none = counts.filter(({ count }) => count === 0);
        return (
          <>
            {tooFew ? <TooFew teams={tooFew} /> : null}
            {tooFew === null ? <OffWhy>{t("dashboard.tooFew.unread")}</OffWhy> : null}
            {waiting.length === 0 ? (
              <Notice
                tone="done"
                Icon={CheckCircleOutlined}
                title={t("dashboard.quiet.title")}
                body={t("dashboard.quiet.body")}
              />
            ) : (
              <Section title={t("dashboard.now")}>
                <ul className={styles.rows}>
                  {waiting.map((one) => (
                    <CountRow key={one.of} count={one} />
                  ))}
                </ul>
              </Section>
            )}
            {none.length > 0 ? (
              <Section title={t("dashboard.none")}>
                <ul className={styles.rows}>
                  {none.map((one) => (
                    <CountRow key={one.of} count={one} />
                  ))}
                </ul>
              </Section>
            ) : null}
            <OffWhy>{t("dashboard.notHere")}</OffWhy>
          </>
        );
      }}
    </RecordPage>
  );
}
