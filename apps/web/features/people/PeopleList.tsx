"use client";

import { WarningOutlined } from "@ant-design/icons";
import { Input } from "antd";
import { useCallback, useState } from "react";

import { Announcement } from "../../components/Announcement";
import { Field } from "../../components/Field";
import { Notice } from "../../components/Notice";
import { RouteLink } from "../../components/RouteLink";
import { Section } from "../../components/Section";
import { OffWhy } from "../../components/staff/OffWhy";
import { RecordPage } from "../../components/staff/RecordPage";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { useRecord } from "../../components/staff/useRecord";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { roleList } from "../../lib/navigation/roles";
import { personHref } from "../../lib/navigation/staffPaths";
import { administratorsIn, inOrder, named, sharedIn } from "./model";
import { PersonTag } from "./PersonTag";
import type { PeoplePort } from "./port";

export function PeopleList({ port }: { port: PeoplePort }) {
  const messages = useLanguage();
  const { t, plural } = messages;
  const { online, onLoaded, isMe, may } = useStaff();
  const [text, setText] = useState("");
  const load = useCallback((signal: AbortSignal) => port.load(signal), [port]);
  const record = useRecord({ load, online, onLoaded });
  return (
    <RecordPage
      record={record}
      name={t("people.title")}
      head={() => ({
        title: t("people.title"),
        detail: <p className={styles.quiet}>{t("people.intro")}</p>,
      })}
    >
      {(all) => {
        const { people, isWhole, areBusinessesRead } = all;
        const shown = inOrder(named(people, text));
        const sharedNames = sharedIn(people);
        const administrators = administratorsIn(all);
        const [only] = administrators;
        const both = people.filter(({ businesses }) => businesses.length > 0).length;
        return (
          <>
            {isWhole && only && administrators.length === 1 ? (
              <Notice
                tone="attention"
                Icon={WarningOutlined}
                title={t("people.oneAdmin.title")}
                body={t(isMe(only.id) ? "people.oneAdmin.yours" : "people.oneAdmin.theirs")}
              />
            ) : null}
            {both > 0 ? (
              <Notice
                tone="attention"
                Icon={WarningOutlined}
                title={plural("people.both.title", both)}
                body={t("people.both.body")}
              />
            ) : null}
            {areBusinessesRead ? null : <OffWhy>{t("people.both.unread")}</OffWhy>}
            {may("staff.manage") ? <OffWhy>{t("people.noAdding")}</OffWhy> : null}
            <Field label={t("people.find")}>
              {(control) => (
                <Input
                  {...control}
                  type="search"
                  autoComplete="off"
                  value={text}
                  onChange={(event) => setText(event.target.value)}
                />
              )}
            </Field>
            <Announcement>{shown.length === 0 ? t("people.none") : ""}</Announcement>
            <Section title={plural("people.count", shown.length)}>
              {isWhole ? null : <OffWhy>{t("people.notAll")}</OffWhy>}
              {shown.length === 0 ? <p>{t("people.none")}</p> : null}
              <ul className={styles.rows}>
                {shown.map((person) => {
                  const name = person.name || t("people.unnamed");
                  return (
                    <li key={person.id} className={styles.row}>
                      <RouteLink href={personHref(person.id)} className={styles.link}>
                        {isMe(person.id) ? t("people.you", { name }) : name}
                      </RouteLink>
                      {sharedNames.has(person.name) && person.phone ? (
                        <span className={styles.quiet}>
                          {t("people.phoneEnds", { digits: person.phone.slice(-3) })}
                        </span>
                      ) : null}
                      <span>
                        {roleList(
                          person.roles.map(({ role }) => role),
                          messages,
                        )}
                      </span>
                      <span>
                        <PersonTag person={person} />
                      </span>
                    </li>
                  );
                })}
              </ul>
            </Section>
          </>
        );
      }}
    </RecordPage>
  );
}
