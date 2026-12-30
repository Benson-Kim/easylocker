"use client";

import { AlertOutlined, WarningOutlined } from "@ant-design/icons";

import { Notice } from "../../components/Notice";
import { OffWhy } from "../../components/staff/OffWhy";
import { useStaff } from "../../components/staff/StaffContext";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { administratorsIn } from "./model";
import type { Around } from "./port";

/** What is wrong with the team as a whole, above the list. */
export function AroundNotices({ around }: { around: Around }) {
  const { t, plural } = useLanguage();
  const { isMe } = useStaff();
  const { approvers, businesses, unagreed } = around;
  const administrators = administratorsIn(around);
  const isMine = approvers?.some(({ id, isAdministrator }) => isAdministrator && isMe(id));
  const both = Object.values(businesses ?? {}).filter((list) => list.length > 0).length;
  const emergencies = (unagreed ?? []).filter(({ how }) => how === "emergency").length;
  return (
    <>
      {emergencies > 0 ? (
        <Notice
          tone="failed"
          Icon={AlertOutlined}
          title={t("people.emergency.title")}
          body={t("people.emergency.body")}
        />
      ) : null}
      {administrators === 1 ? (
        <Notice
          tone="attention"
          Icon={WarningOutlined}
          title={t("people.oneAdmin.title")}
          body={t(isMine ? "people.oneAdmin.yours" : "people.oneAdmin.theirs")}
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
      {businesses && unagreed && approvers ? null : <OffWhy>{t("people.around.unread")}</OffWhy>}
    </>
  );
}
