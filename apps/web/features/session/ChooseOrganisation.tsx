"use client";

import { BankOutlined, LogoutOutlined } from "@ant-design/icons";
import { Button } from "antd";

import { StateMessage } from "../../components/StateMessage";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./ChooseOrganisation.module.css";
import { Invitations } from "./Invitations";
import type { SessionPort, SignedInSession } from "./port";

export interface ChooseOrganisationProps {
  session: SignedInSession;
  port: Pick<SessionPort, "answerInvitation">;
  online: boolean;
  isBusy: boolean;
  onChoose: (organisationId: string) => void;
  onSignOut: () => void;
  onRegister: () => void;
  /** Reads the session again, because an invitation was answered here or somewhere else. */
  onChanged: () => void;
}

/** Shown when the session works for no organisation, so there is nothing to list yet. */
export function ChooseOrganisation(props: ChooseOrganisationProps) {
  const { session, port, online, isBusy, onChoose, onSignOut, onRegister, onChanged } = props;
  const { t } = useLanguage();
  const { organisations, invitations } = session;
  const canChoose = organisations.length > 0;
  const isInvited = invitations.length > 0;
  return (
    <main className={styles.page}>
      <StateMessage
        Icon={BankOutlined}
        title={t(canChoose ? "organisation.which" : "session.noOrganisation.title")}
        actions={
          <>
            {organisations.map(({ id, name }) => (
              <Button key={id} type="primary" disabled={isBusy} onClick={() => onChoose(id)}>
                {name}
              </Button>
            ))}
            {canChoose ? null : (
              <Button
                {...(isInvited ? {} : { type: "primary" })}
                disabled={isBusy}
                onClick={onRegister}
              >
                {t("register.title")}
              </Button>
            )}
            <Button icon={<LogoutOutlined aria-hidden />} disabled={isBusy} onClick={onSignOut}>
              {t("action.signOut")}
            </Button>
          </>
        }
      >
        {canChoose ? null : (
          <p>{t(isInvited ? "session.noOrganisation.invited" : "session.noOrganisation.body")}</p>
        )}
      </StateMessage>
      <Invitations
        port={port}
        invitations={invitations}
        online={online}
        onAnswered={(answer) => {
          if (answer?.accepts && !canChoose) onChoose(answer.invitation.organisationId);
          else onChanged();
        }}
      />
    </main>
  );
}
