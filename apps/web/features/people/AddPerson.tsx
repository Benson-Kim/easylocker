"use client";

import { FailureState } from "../../components/FailureState";
import { OfflineNote } from "../../components/OfflineNote";
import { PageHeader } from "../../components/PageHeader";
import { SignedInAgain } from "../../components/staff/SignedInAgain";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import { useLoad } from "../../lib/useLoad";
import { AskRole } from "./AskRole";
import type { PeoplePort } from "./port";

export interface AddPersonProps {
  port: PeoplePort;
  onAsked: (requestId: string | null) => void;
}

export function AddPerson({ port, onAsked }: AddPersonProps) {
  const { t } = useLanguage();
  const { online, may } = useStaff();
  const { state, reload } = useLoad(port.around);
  const back = { href: pages.users.path, label: t("people.title") };
  if (!may("staff.manage")) {
    return (
      <PageHeader title={t("people.add")} back={back} detail={<p>{t("person.readOnly")}</p>} />
    );
  }
  return (
    <>
      <PageHeader
        title={t("people.add")}
        back={back}
        detail={
          <p className={styles.quiet}>
            {t(state.kind === "loading" ? "staff.loading" : "people.add.intro")}
          </p>
        }
      />
      <SignedInAgain version={null} />
      {online ? null : <OfflineNote>{t("staff.offline")}</OfflineNote>}
      {state.kind === "failed" ? (
        <FailureState
          failure={state.failure}
          title={t("staff.error.title")}
          body={t("staff.error.body")}
          onRetry={reload}
        />
      ) : null}
      {state.kind === "ready" ? (
        <div className={styles.page}>
          <AskRole
            port={port}
            around={state.value}
            person={null}
            instead={null}
            onAsked={onAsked}
          />
        </div>
      ) : null}
    </>
  );
}
