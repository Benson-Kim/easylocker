"use client";

import "../../lib/i18n/invited";

import { CheckCircleFilled, InfoCircleOutlined } from "@ant-design/icons";
import { Button, Input } from "antd";
import { type FormEvent, useState } from "react";

import { Field } from "../../components/Field";
import { FocusOnShow } from "../../components/FocusOnShow";
import { Notice } from "../../components/Notice";
import { Section } from "../../components/Section";
import { WriteProblem, type WriteTrouble } from "../../components/WriteProblem";
import { type MutationState, useMutation } from "../../lib/api/useMutation";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { roleLabel } from "../../lib/navigation/roles";
import type { Invitation } from "../session/port";
import styles from "./Invitations.module.css";
import { isEmail, needsPassword, passwordProblem } from "./model";
import type { InvitationsPort } from "./port";

export interface InvitationsProps {
  port: InvitationsPort;
  invitations: readonly Invitation[];
  online: boolean;
  /** Once one was answered, so that the account is read again. */
  onAnswered: () => void;
  /** A role of our own people works only after signing in with a password and a code. */
  onSignInAgain: () => void;
  /** Setting a password ends every sign-in. */
  onPasswordSet: () => void;
}

const known = [
  "password_needed",
  "leave_other_organisations_first",
  "staff_stay_outside",
  "invitation_ended",
] as const;

/** Why it was not done, in words for the invited person where the server gives a reason. */
function Trouble({ state }: { state: MutationState }) {
  const { t } = useLanguage();
  if (state.kind !== "failed") return null;
  const { problem, isRefusal } = state.failure;
  const code = known.find((one) => one === problem.code);
  if (code) {
    return (
      <Notice
        tone="attention"
        Icon={InfoCircleOutlined}
        title={t(`invited.refused.${code}.title`)}
        body={t(`invited.refused.${code}.body`)}
      />
    );
  }
  const trouble: WriteTrouble = !isRefusal
    ? { kind: "unknown" }
    : problem.status === 404 || problem.code === "stale_version"
      ? { kind: "gone" }
      : problem.status === 429
        ? { kind: "tooMany", until: problem.retryAt }
        : { kind: "broken", reference: problem.reference };
  return <WriteProblem problem={trouble} />;
}

function PasswordForm({ port, online, onPasswordSet }: Omit<InvitationsProps, "invitations">) {
  const { t } = useLanguage();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [again, setAgain] = useState("");
  const [isAsked, setIsAsked] = useState(false);
  const { state, run } = useMutation(port.setPassword, onPasswordSet);
  const weak = passwordProblem(password, email);
  const isWrong = weak !== null || !isEmail(email) || again !== password;
  const send = (event: FormEvent) => {
    event.preventDefault();
    setIsAsked(true);
    if (!isWrong) void run({ email: email.trim(), password });
  };
  return (
    <Section title={t("invited.password.title")}>
      <p>{t("invited.password.body")}</p>
      <form className={styles.form} noValidate onSubmit={send}>
        <Field
          label={t("signIn.email")}
          problem={isAsked && !isEmail(email) ? t("invited.email.problem") : null}
        >
          {(control) => (
            <Input
              {...control}
              type="email"
              autoComplete="username"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
            />
          )}
        </Field>
        <Field
          label={t("invited.password.new")}
          hint={t("invited.password.hint")}
          problem={isAsked && weak ? t(`invited.password.${weak}`) : null}
        >
          {(control) => (
            <Input.Password
              {...control}
              autoComplete="new-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
          )}
        </Field>
        <Field
          label={t("invited.password.again")}
          problem={isAsked && again !== password ? t("invited.password.differs") : null}
        >
          {(control) => (
            <Input.Password
              {...control}
              autoComplete="new-password"
              value={again}
              onChange={(event) => setAgain(event.target.value)}
            />
          )}
        </Field>
        <Trouble state={state} />
        <div>
          <Button
            type="primary"
            htmlType="submit"
            disabled={!online}
            loading={state.kind === "running"}
          >
            {t("invited.password.save")}
          </Button>
        </div>
      </form>
    </Section>
  );
}

/** Where somebody who was invited says yes or no, and gets ready to sign in as one of our people. */
export function Invitations(props: InvitationsProps) {
  const { port, invitations, online, onAnswered, onSignInAgain } = props;
  const { t } = useLanguage();
  const [isAccepted, setIsAccepted] = useState(false);
  const { state, run } = useMutation(port.answer, (_, { invitationId, accepts }) => {
    const role = invitations.find(({ id }) => id === invitationId)?.role ?? "";
    if (accepts && needsPassword(role)) setIsAccepted(true);
    else onAnswered();
  });
  const isMissingPassword =
    state.kind === "failed" && state.failure.problem.code === "password_needed";
  if (isAccepted) {
    return (
      <div className={styles.page}>
        <FocusOnShow>
          <Notice
            tone="done"
            Icon={CheckCircleFilled}
            title={t("invited.accepted.title")}
            body={t("invited.accepted.body")}
            action={
              <Button type="primary" onClick={onSignInAgain}>
                {t("invited.signInAgain")}
              </Button>
            }
          />
        </FocusOnShow>
      </div>
    );
  }
  return (
    <div className={styles.page}>
      {invitations.map(({ id, organisationName, role }) => (
        <Section key={id} title={organisationName}>
          <p>{t("invited.as", { role: t(roleLabel(role)) })}</p>
          {needsPassword(role) ? <p>{t("invited.staff")}</p> : null}
          <div className={styles.answers}>
            <Button
              type="primary"
              disabled={!online || state.kind === "running"}
              onClick={() => void run({ invitationId: id, accepts: true })}
            >
              {t("invited.accept")}
            </Button>
            <Button
              disabled={!online || state.kind === "running"}
              onClick={() => void run({ invitationId: id, accepts: false })}
            >
              {t("invited.decline")}
            </Button>
          </div>
        </Section>
      ))}
      <Trouble state={state} />
      {isMissingPassword ? <PasswordForm {...props} /> : null}
    </div>
  );
}
