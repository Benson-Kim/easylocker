"use client";

import { ButtonLink } from "../../components/ButtonLink";
import { DetailList } from "../../components/DetailList";
import { Section } from "../../components/Section";
import { OffWhy } from "../../components/staff/OffWhy";
import { OldAndNew } from "../../components/staff/OldAndNew";
import { useStaff } from "../../components/staff/StaffContext";
import { momentWords } from "../../components/staff/words";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { settingRequestHref } from "../../lib/navigation/staffPaths";
import { dayWords } from "./History";
import { valueWords } from "./model";
import type { SettingDetails, WaitingChange } from "./port";

export interface WaitingNoticeProps {
  setting: SettingDetails;
  waiting: WaitingChange;
}

/** Takes the place of the form, because a second request for the same setting is refused. */
export function WaitingNotice({ setting, waiting }: WaitingNoticeProps) {
  const messages = useLanguage();
  const { t, language } = messages;
  const format = useTimeFormat();
  const { isMe, may } = useStaff();
  const isMine = isMe(waiting.by);
  return (
    <Section title={t("setting.waiting.title")}>
      <OldAndNew
        old={{ label: t("settings.now"), value: valueWords(setting.value, setting, messages) }}
        next={{
          label: t("setting.waiting.asked"),
          value: valueWords(waiting.value, setting, messages),
        }}
      />
      <DetailList
        items={[
          { label: t("approval.who"), value: t(isMine ? "staff.you" : "staff.colleague") },
          { label: t("approval.asked"), value: momentWords(waiting.askedAt, format, messages) },
          {
            label: t("setting.start"),
            value:
              waiting.from === null ? t("setting.start.agreed") : dayWords(waiting.from, language),
          },
          { label: t("approval.reason"), value: waiting.reason },
          {
            label: t("setting.waiting.ends"),
            value: momentWords(waiting.endsAt, format, messages),
          },
        ]}
      />
      <OffWhy>{t(isMine ? "setting.waiting.yours" : "setting.waiting.theirs")}</OffWhy>
      {may("settings.manage") ? (
        <div>
          <ButtonLink type="primary" href={settingRequestHref(waiting.id)}>
            {t(isMine ? "setting.waiting.look" : "setting.waiting.answer")}
          </ButtonLink>
        </div>
      ) : null}
    </Section>
  );
}
