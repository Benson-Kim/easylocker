"use client";

import { BankOutlined, LogoutOutlined } from "@ant-design/icons";
import { Button } from "antd";

import { StateMessage } from "../../components/StateMessage";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { SignedInSession } from "./port";

export interface ChooseOrganisationProps {
  session: SignedInSession;
  isBusy: boolean;
  onChoose: (organisationId: string) => void;
  onSignOut: () => void;
  onRegister: () => void;
}

/** Shown when the session works for no organisation, so there is nothing to list yet. */
export function ChooseOrganisation(props: ChooseOrganisationProps) {
  const { session, isBusy, onChoose, onSignOut, onRegister } = props;
  const { t } = useLanguage();
  const { organisations, hasInvitations } = session;
  const canChoose = organisations.length > 0;
  return (
    <main>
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
              <Button type="primary" disabled={isBusy} onClick={onRegister}>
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
          <p>
            {t(hasInvitations ? "session.noOrganisation.invited" : "session.noOrganisation.body")}
          </p>
        )}
      </StateMessage>
    </main>
  );
}
