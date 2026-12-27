"use client";

import { DetailList } from "../../components/DetailList";
import { ColleaguePhone } from "../../components/staff/ColleaguePhone";
import { OffWhy } from "../../components/staff/OffWhy";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { roleList } from "../../lib/navigation/roles";
import { RoleDifference } from "../people/RoleDifference";
import type { RoleFacts } from "./port";

export interface RoleEvidenceProps {
  role: RoleFacts;
  /** While somebody can still answer. */
  isOpen: boolean;
}

/** Who gets the role and what it lets them do, and how to make sure that it is them. */
export function RoleEvidence({ role, isOpen }: RoleEvidenceProps) {
  const messages = useLanguage();
  const { t } = messages;
  const { name, phone, before, after } = role;
  return (
    <>
      <DetailList
        items={[
          { label: t("approval.role.who"), value: name || t("people.unnamed") },
          {
            label: t("person.phone"),
            value: phone ? <ColleaguePhone phone={phone} /> : t("person.noPhone"),
          },
          {
            label: t("approval.role.now"),
            value: before.length > 0 ? roleList(before, messages) : t("approval.role.now.none"),
          },
        ]}
      />
      {isOpen && after ? <RoleDifference before={before} after={after} /> : null}
      {isOpen && !after ? <OffWhy>{t("approval.role.unclear")}</OffWhy> : null}
      {isOpen ? <OffWhy>{t("approval.role.check")}</OffWhy> : null}
    </>
  );
}
