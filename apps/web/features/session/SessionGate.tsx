"use client";

import { DisconnectOutlined } from "@ant-design/icons";
import { type ReactNode, useEffect, useRef, useState } from "react";

import { FailureState } from "../../components/FailureState";
import { Notice } from "../../components/Notice";
import type { MutationState } from "../../lib/api/useMutation";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { MessageKey } from "../../lib/i18n/translate";
import { ChooseOrganisation } from "./ChooseOrganisation";
import type { SignedInSession } from "./port";
import type { useSession } from "./useSession";

export interface CurrentSession extends SignedInSession {
  currentOrganisationId: string;
}

export interface SessionGateProps {
  session: ReturnType<typeof useSession>;
  /** Called when the server says nobody is signed in. */
  onSignedOut: () => void;
  /** The way in for someone who belongs to no organisation. */
  registration: (leave: () => void) => ReactNode;
  /** For somebody who was invited and belongs to nothing yet. */
  invited: (session: SignedInSession) => ReactNode;
  /** Offered when the server cannot be reached to sign out. */
  clearDevice: ReactNode;
  children: (session: CurrentSession, notice: ReactNode) => ReactNode;
}

function Loading() {
  const { t } = useLanguage();
  return (
    <main>
      <p role="status">{t("session.loading")}</p>
    </main>
  );
}

interface FailedNoticeProps {
  state: MutationState;
  title: MessageKey;
  body: MessageKey;
  action?: ReactNode;
}

function FailedNotice({ state, title, body, action }: FailedNoticeProps) {
  const { t } = useLanguage();
  if (state.kind !== "failed") return null;
  return (
    <Notice
      banner
      tone="failed"
      Icon={DisconnectOutlined}
      title={t(title)}
      body={t(body)}
      action={action}
    />
  );
}

export function SessionGate(props: SessionGateProps) {
  const { session, onSignedOut, registration, invited, clearDevice, children } = props;
  const { t } = useLanguage();
  const [isRegistering, setIsRegistering] = useState(false);
  const { state, switching, signingOut } = session;
  const isSignedOut = state.kind === "failed" && state.failure.kind === "signedOut";
  const leave = useRef(onSignedOut);
  useEffect(() => {
    leave.current = onSignedOut;
  });
  useEffect(() => {
    if (isSignedOut) leave.current();
  }, [isSignedOut]);

  const isBusy = switching.kind === "running" || signingOut.kind === "running";
  if (state.kind === "loading" || isSignedOut) return <Loading />;
  if (state.kind === "failed") {
    return (
      <main>
        <FailureState
          failure={state.failure}
          title={t("session.error.title")}
          body={t("session.error.body")}
          onRetry={session.reload}
        />
      </main>
    );
  }
  const notice = (
    <>
      <FailedNotice
        state={switching}
        title="session.switchFailed.title"
        body="session.changeFailed.body"
      />
      <FailedNotice
        state={signingOut}
        title="session.signOutFailed.title"
        body="session.signOutFailed.body"
        action={clearDevice}
      />
    </>
  );
  const { currentOrganisationId } = state.value;
  if (currentOrganisationId === null) {
    if (isRegistering) {
      return (
        <>
          {notice}
          {registration(() => setIsRegistering(false))}
        </>
      );
    }
    return (
      <>
        {notice}
        <ChooseOrganisation
          session={state.value}
          isBusy={isBusy}
          onChoose={(id) => void session.switchOrganisation(id)}
          onSignOut={() => void session.signOut()}
          onRegister={() => setIsRegistering(true)}
          invited={invited(state.value)}
        />
      </>
    );
  }
  if (switching.kind === "running") return <Loading />;
  return children({ ...state.value, currentOrganisationId }, notice);
}
