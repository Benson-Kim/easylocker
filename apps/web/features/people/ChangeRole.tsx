"use client";

import { useCallback } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { OffWhy } from "../../components/staff/OffWhy";
import { RecordPage } from "../../components/staff/RecordPage";
import { useStaff } from "../../components/staff/StaffContext";
import { useRecord } from "../../components/staff/useRecord";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { roleLabel } from "../../lib/navigation/roles";
import { personHref, staffRequestHref } from "../../lib/navigation/staffPaths";
import { AskRole } from "./AskRole";
import type { PeoplePort, PersonDetails } from "./port";

export interface ChangeRoleProps {
  port: PeoplePort;
  personId: string;
  /** The role that is to be replaced. Null to give one more. */
  insteadId: string | null;
  onAsked: (requestId: string | null) => void;
}

export function ChangeRole({ port, personId, insteadId, onAsked }: ChangeRoleProps) {
  const { t } = useLanguage();
  const { online, onLoaded, isMe, may } = useStaff();
  const load = useCallback(
    (signal: AbortSignal) => port.person(personId, signal),
    [port, personId],
  );
  const record = useRecord<PersonDetails>({ load, online, onLoaded });
  return (
    <RecordPage
      record={record}
      name={t("person.name")}
      back={{ href: personHref(personId), label: t("person.name") }}
      head={({ person }) => ({
        title: t("ask.title", { name: person.name || t("people.unnamed") }),
      })}
    >
      {({ person, around, waiting }) => {
        const instead = person.roles.find(({ id }) => id === insteadId) ?? null;
        if (isMe(personId)) return <OffWhy>{t("person.ownRole")}</OffWhy>;
        if (!may("staff.manage")) return <OffWhy>{t("person.readOnly")}</OffWhy>;
        if (waiting !== null && waiting !== "unread") {
          return (
            <>
              <OffWhy>{t("person.waiting.body")}</OffWhy>
              <div>
                <ButtonLink type="primary" href={staffRequestHref(waiting.id)}>
                  {t("person.waiting.look")}
                </ButtonLink>
              </div>
            </>
          );
        }
        if (insteadId !== null && !instead) return <OffWhy>{t("ask.roleGone")}</OffWhy>;
        return (
          <>
            {instead ? (
              <p>{t("person.remove.what", { role: t(roleLabel(instead.role)) })}</p>
            ) : null}
            <AskRole
              port={port}
              around={around}
              person={person}
              instead={instead}
              onAsked={onAsked}
            />
          </>
        );
      }}
    </RecordPage>
  );
}
