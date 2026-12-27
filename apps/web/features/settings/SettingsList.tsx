"use client";

import { SearchOutlined } from "@ant-design/icons";
import { Input } from "antd";
import { useCallback, useState } from "react";

import { Announcement } from "../../components/Announcement";
import { Field } from "../../components/Field";
import { RouteLink } from "../../components/RouteLink";
import { Section } from "../../components/Section";
import { OffWhy } from "../../components/staff/OffWhy";
import { RecordPage } from "../../components/staff/RecordPage";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { useRecord } from "../../components/staff/useRecord";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { hasMessage } from "../../lib/i18n/translate";
import { placeHref } from "../../lib/navigation/staffPaths";
import { found, grouped, oneSettingHref, settingName, valueWords } from "./model";
import type { SettingsPort } from "./port";
import { UsedTag } from "./UsedTag";

export interface SettingsListProps {
  port: SettingsPort;
  /** The rules of one place, or of everywhere. */
  placeId: string | null;
}

export function SettingsList({ port, placeId }: SettingsListProps) {
  const messages = useLanguage();
  const { t } = messages;
  const { online, onLoaded } = useStaff();
  const [text, setText] = useState("");
  const load = useCallback((signal: AbortSignal) => port.list(placeId, signal), [port, placeId]);
  const record = useRecord({ load, online, onLoaded });
  return (
    <RecordPage
      record={record}
      name={t("nav.settings")}
      {...(placeId === null
        ? {}
        : { back: { href: placeHref(placeId), label: t("places.place") } })}
      head={({ placeName }) => ({
        title:
          placeId === null
            ? t("nav.settings")
            : t("settings.forPlace", { place: placeName ?? t("settings.thisPlace") }),
        detail: <p className={styles.quiet}>{t("settings.note")}</p>,
      })}
    >
      {({ settings, currency }) => {
        const groups = grouped(found(settings, text, messages));
        return (
          <>
            {placeId === null ? null : <OffWhy>{t("settings.forPlace.note")}</OffWhy>}
            <Field label={t("settings.find")} hint={t("settings.find.hint")}>
              {(control) => (
                <Input
                  {...control}
                  type="search"
                  autoComplete="off"
                  prefix={<SearchOutlined aria-hidden />}
                  value={text}
                  onChange={(event) => setText(event.target.value)}
                />
              )}
            </Field>
            {groups.length === 0 ? <p>{t("settings.none")}</p> : null}
            <Announcement>{groups.length === 0 ? t("settings.none") : ""}</Announcement>
            {groups.map(({ group, settings: inGroup }) => (
              <Section key={group} title={t(`settings.group.${group}`)}>
                <ul className={styles.rows}>
                  {inGroup.map((setting) => {
                    const source = `settings.from.${setting.source}`;
                    return (
                      <li key={setting.name} className={styles.row}>
                        <RouteLink
                          href={oneSettingHref(setting.name, placeId)}
                          className={styles.link}
                        >
                          {settingName(setting, messages)}
                        </RouteLink>
                        <span className={styles.strong}>
                          {valueWords(setting.value, { ...setting, currency }, messages)}
                        </span>
                        <span className={styles.quiet}>
                          {hasMessage(source) ? t(source) : t("staff.notKnown")}
                        </span>
                        <UsedTag isUsed={setting.isUsed} />
                      </li>
                    );
                  })}
                </ul>
              </Section>
            ))}
          </>
        );
      }}
    </RecordPage>
  );
}
