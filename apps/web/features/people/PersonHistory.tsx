"use client";

import { Section } from "../../components/Section";
import { OffWhy } from "../../components/staff/OffWhy";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { momentWords } from "../../components/staff/words";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { hasMessage } from "../../lib/i18n/translate";
import { roleLabel } from "../../lib/navigation/roles";
import type { PersonDetails } from "./port";

export function PersonHistory({ history }: Pick<PersonDetails, "history">) {
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  const { isMe } = useStaff();
  if (!history) {
    return (
      <Section title={t("person.history")}>
        <OffWhy>{t("person.history.unread")}</OffWhy>
      </Section>
    );
  }
  return (
    <Section title={t("person.history")}>
      {history.steps.length === 0 ? <p>{t("person.history.none")}</p> : null}
      <ol className={styles.cards}>
        {history.steps.map(({ id, at, action, role, reason, byId, byName }) => {
          const key = `person.step.${action}`;
          const by =
            byId === null
              ? t("person.step.byServer")
              : isMe(byId)
                ? t("staff.you")
                : (byName ?? t("staff.colleague"));
          return (
            <li key={id} className={styles.card}>
              <span className={styles.strong}>
                {t(hasMessage(key) ? key : "person.step.changed", { role: t(roleLabel(role)) })}
              </span>
              <span className={styles.quiet}>
                {t("person.step.by", { when: momentWords(at, format, messages), who: by })}
              </span>
              {reason ? <span>{reason}</span> : null}
            </li>
          );
        })}
      </ol>
      {history.hasMore ? <OffWhy>{t("person.history.more")}</OffWhy> : null}
    </Section>
  );
}
