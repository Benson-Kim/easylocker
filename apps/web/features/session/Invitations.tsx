"use client";

import type { ProblemCode } from "../../lib/api/problem";
import { CheckCircleFilled, LockOutlined, StopOutlined } from "@ant-design/icons";
import { Button } from "antd";
import { useEffect, useRef, useState } from "react";

import { moveTo } from "../../components/moveTo";
import { Notice } from "../../components/Notice";
import { Section } from "../../components/Section";
import { WriteProblem, type WriteTrouble } from "../../components/WriteProblem";
import { type MutationState, useMutation } from "../../lib/api/useMutation";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { roleLabel } from "../../lib/navigation/roles";
import styles from "./Invitations.module.css";
import type { InvitationAnswer, OpenInvitation, SessionPort } from "./port";

export interface InvitationsProps {
  port: Pick<SessionPort, "answerInvitation">;
  invitations: readonly OpenInvitation[];
  online: boolean;
  /** Called once the server has taken the answer, or has said that it is too late for one. */
  onAnswered: (answer: InvitationAnswer | null) => void;
}

type Trouble = WriteTrouble | { kind: "tooLate" | "passwordNeeded" | "staff" | "leaveOthers" };

const known: Readonly<Partial<Record<ProblemCode, Trouble>>> = {
  invitation_answered: { kind: "tooLate" },
  not_found: { kind: "tooLate" },
  password_needed: { kind: "passwordNeeded" },
  staff_stay_outside: { kind: "staff" },
  leave_other_organisations_first: { kind: "leaveOthers" },
};

function troubleOf(state: MutationState): Trouble | null {
  if (state.kind !== "failed") return null;
  const { problem, isRefusal } = state.failure;
  if (!isRefusal) return { kind: "unknown" };
  if (problem.status === 404) return { kind: "tooLate" };
  const found = Object.hasOwn(known, problem.code) ? known[problem.code] : undefined;
  return found ?? { kind: "broken", reference: problem.reference };
}

function TroubleNotice({ trouble }: { trouble: Trouble }) {
  const { t } = useLanguage();
  switch (trouble.kind) {
    case "tooLate":
    case "passwordNeeded":
    case "staff":
    case "leaveOthers":
      return (
        <Notice
          tone="attention"
          Icon={trouble.kind === "passwordNeeded" ? LockOutlined : StopOutlined}
          title={t(`invitation.${trouble.kind}.title`)}
          body={t(`invitation.${trouble.kind}.body`)}
        />
      );
    default:
      return <WriteProblem problem={trouble} />;
  }
}

/** Asks for this person's own yes or no. Nobody is put to work without it. */
export function Invitations({ port, invitations, online, onAnswered }: InvitationsProps) {
  const { t } = useLanguage();
  const [asked, setAsked] = useState<InvitationAnswer | null>(null);
  const [done, setDone] = useState<InvitationAnswer | null>(null);
  const news = useRef<HTMLDivElement>(null);
  const answering = useMutation(port.answerInvitation, (_, answer) => {
    setDone(answer);
    onAnswered(answer);
  });
  const trouble = troubleOf(answering.state);
  const isTooLate = trouble?.kind === "tooLate";
  const leave = useRef(onAnswered);
  useEffect(() => {
    leave.current = onAnswered;
  });
  useEffect(() => {
    if (isTooLate) leave.current(null);
  }, [isTooLate]);
  const hasNews = done !== null || trouble !== null;
  useEffect(() => {
    if (hasNews) moveTo(news.current);
  }, [hasNews]);

  const isBusy = answering.state.kind === "running";
  const isUnknown = trouble?.kind === "unknown";
  const answer = (invitation: OpenInvitation, accepts: boolean) => {
    const given = { invitation, accepts };
    setAsked(given);
    setDone(null);
    void answering.run(given);
  };
  const open = invitations.filter(({ id }) => id !== done?.invitation.id);
  if (open.length === 0 && !hasNews) return null;
  return (
    <Section title={t("invitation.title")}>
      <div ref={news} tabIndex={-1} className={styles.news}>
        {trouble ? <TroubleNotice trouble={trouble} /> : null}
        {done && !trouble ? (
          <Notice
            tone={done.accepts ? "done" : "neutral"}
            Icon={done.accepts ? CheckCircleFilled : StopOutlined}
            title={t(done.accepts ? "invitation.accepted.title" : "invitation.declined.title", {
              organisation: done.invitation.organisationName,
            })}
            body={t(done.accepts ? "invitation.accepted.body" : "invitation.declined.body")}
          />
        ) : null}
      </div>
      {open.length > 0 ? (
        <>
          <ul className={styles.list}>
            {open.map((invitation) => {
              const { id, organisationName: organisation, role } = invitation;
              const isThis = asked?.invitation.id === id;
              /** Asking again has to be about the very same answer. */
              const isAskedAgain = (accepts: boolean) =>
                isUnknown && isThis && asked.accepts === accepts;
              const isFixed = (accepts: boolean) =>
                !online || isBusy || (isUnknown && !isAskedAgain(accepts));
              const named = (accepts: boolean) =>
                isAskedAgain(accepts)
                  ? undefined
                  : t(accepts ? "invitation.accept.named" : "invitation.decline.named", {
                      organisation,
                    });
              return (
                <li key={id} className={styles.invitation}>
                  <p className={styles.words}>
                    <span className={styles.strong}>{organisation}</span>
                    <span>{t("invitation.role", { role: t(roleLabel(role)) })}</span>
                  </p>
                  <div className={styles.actions}>
                    <Button
                      type="primary"
                      disabled={isFixed(true)}
                      loading={isBusy && isThis && asked.accepts}
                      aria-label={named(true)}
                      onClick={() => answer(invitation, true)}
                    >
                      {t(isAskedAgain(true) ? "parcel.action.checkAgain" : "invitation.accept")}
                    </Button>
                    <Button
                      type={isAskedAgain(false) ? "primary" : "default"}
                      disabled={isFixed(false)}
                      loading={isBusy && isThis && !asked.accepts}
                      aria-label={named(false)}
                      onClick={() => answer(invitation, false)}
                    >
                      {t(isAskedAgain(false) ? "parcel.action.checkAgain" : "invitation.decline")}
                    </Button>
                  </div>
                </li>
              );
            })}
          </ul>
          <p className={styles.quiet}>{t("invitation.consequence")}</p>
        </>
      ) : null}
    </Section>
  );
}
