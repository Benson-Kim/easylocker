"use client";

import { AccountPage } from "../account/AccountPage";
import { Invitations } from "../session/Invitations";
import { useWorkspace } from "./WorkspaceContext";

export function MyAccountPage() {
  const { organisation, account, session, invitations, outbox, online } = useWorkspace();
  const { onSignedOutEverywhere, reloadSession } = useWorkspace();
  return (
    <AccountPage
      port={account}
      online={online}
      organisationName={organisation.name}
      roles={organisation.roles}
      holdings={outbox.holdings}
      onSignedOut={onSignedOutEverywhere}
      invitations={
        <Invitations
          port={session}
          invitations={invitations}
          online={online}
          onAnswered={reloadSession}
        />
      }
    />
  );
}
