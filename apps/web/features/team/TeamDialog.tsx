"use client";

import { DeleteOutlined, UserOutlined } from "@ant-design/icons";
import { Button, Input, type InputRef } from "antd";
import { type RefObject, useEffect, useRef } from "react";

import { EditConflict } from "../../components/EditConflict";
import { Field } from "../../components/Field";
import { Notice } from "../../components/Notice";
import { ResponsiveDialog } from "../../components/ResponsiveDialog";
import { SignInAgain } from "../../components/SignInAgain";
import { WriteProblem } from "../../components/WriteProblem";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { rolesInWords, type TeamRow } from "./model";
import { RoleChoice } from "./RoleChoice";
import styles from "./Team.module.css";
import type { TeamWorkflow } from "./useTeam";

type SafeAction = RefObject<HTMLButtonElement | null>;
interface PartProps {
  workflow: TeamWorkflow;
  safeAction: SafeAction;
}

function Trouble({ workflow }: { workflow: TeamWorkflow }) {
  const { t } = useLanguage();
  const { trouble } = workflow.dialog;
  if (!trouble) return null;
  switch (trouble.kind) {
    case "badPhone":
      return null;
    case "alreadyHere":
      return (
        <Notice
          tone="attention"
          Icon={UserOutlined}
          title={t("team.alreadyHere.title")}
          body={t("team.alreadyHere.body")}
        />
      );
    case "signInAgain":
      return <SignInAgain body={t("admin.signInAgain.body")} href={workflow.signInHref} />;
    default:
      return <WriteProblem problem={trouble} />;
  }
}

interface InviteProps {
  workflow: TeamWorkflow;
  firstField: RefObject<InputRef | null>;
}

function Invite({ workflow, firstField }: InviteProps) {
  const { dialog } = workflow;
  const { invitation, problems, corrections, isBusy, isUnknown, type } = dialog;
  const { t } = useLanguage();
  const form = useRef<HTMLFormElement>(null);
  const isPhoneBad = dialog.trouble?.kind === "badPhone";
  useEffect(() => {
    if (corrections > 0 || isPhoneBad) {
      form.current?.querySelector<HTMLElement>("[aria-invalid=true]")?.focus();
    }
  }, [corrections, isPhoneBad]);
  const isFixed = isBusy || isUnknown;
  return (
    <form
      ref={form}
      noValidate
      autoComplete="off"
      className={styles.form}
      onSubmit={(event) => {
        event.preventDefault();
        dialog.confirm();
      }}
    >
      <Field label={t("team.invite.name")} problem={problems.name && t(problems.name)}>
        {(control) => (
          <Input
            {...control}
            ref={firstField}
            autoComplete="off"
            maxLength={200}
            disabled={isFixed}
            value={invitation.name}
            onChange={(event) => type("name", event.target.value)}
          />
        )}
      </Field>
      <Field
        label={t("signIn.phone")}
        hint={t("team.invite.phoneHint")}
        problem={problems.phone && t(problems.phone)}
      >
        {(control) => (
          <Input
            {...control}
            type="tel"
            autoComplete="off"
            maxLength={32}
            disabled={isFixed}
            value={invitation.phone}
            onChange={(event) => type("phone", event.target.value)}
          />
        )}
      </Field>
      <RoleChoice value={invitation.role} isDisabled={isFixed} onChange={dialog.setInvitedRole} />
      <p>{t("team.invite.noMessage")}</p>
      <Trouble workflow={workflow} />
      <div className={styles.dialogActions}>
        <Button type="primary" htmlType="submit" loading={isBusy}>
          {t(isUnknown ? "parcel.action.checkAgain" : "team.invite.send")}
        </Button>
        <Button onClick={dialog.close}>{t("action.close")}</Button>
      </div>
    </form>
  );
}

function ChangeRole({ workflow, safeAction, row }: PartProps & { row: TeamRow }) {
  const { dialog } = workflow;
  const { role, isBusy, isUnknown, clash } = dialog;
  const messages = useLanguage();
  const { t } = messages;
  if (clash) {
    const words = (one: string) => rolesInWords([one], messages);
    return (
      <EditConflict
        title={t("team.clash.title")}
        body={(time) => t("team.clash.body", { time })}
        savedAt={clash.savedAt}
        parts={[
          {
            part: "role",
            label: t("team.clash.role", { name: row.name }),
            mine: words(role),
            theirs: words(clash.theirs.role),
          },
        ]}
        choices={{ role: clash.choice }}
        sources={(time) => ({
          mine: t("admin.youChose"),
          theirs: t("edit.conflict.savedBy", { name: t("person.inTeam.inSentence"), time }),
        })}
        discard={t("admin.discardChoice")}
        onChoose={(_, choice) => dialog.setChoice(choice)}
        onKeep={dialog.keepMine}
        onDiscard={dialog.discardMine}
      />
    );
  }
  const who = row.isYou ? "you" : "other";
  return (
    <>
      <RoleChoice value={role} isDisabled={isBusy || isUnknown} onChange={dialog.setRole} />
      <p>{t(`team.change.${who}.${role}`, { name: row.name })}</p>
      <Trouble workflow={workflow} />
      <div className={styles.dialogActions}>
        <Button type="primary" loading={isBusy} onClick={dialog.confirm}>
          {t(isUnknown ? "parcel.action.checkAgain" : "recipients.save")}
        </Button>
        <Button ref={safeAction} onClick={dialog.close}>
          {t("action.close")}
        </Button>
      </div>
    </>
  );
}

function Remove({ workflow, safeAction, row }: PartProps & { row: TeamRow }) {
  const { dialog, organisationName } = workflow;
  const { isBusy, isUnknown } = dialog;
  const { t } = useLanguage();
  const what = row.status === "invited" ? "withdraw" : "remove";
  const params = { name: row.name, organisation: organisationName };
  return (
    <>
      <p>{t(`team.${what}.access`, params)}</p>
      {what === "remove" ? (
        <>
          <p>{t("team.remove.work", params)}</p>
          <p>{t("team.remove.records", params)}</p>
        </>
      ) : null}
      <Trouble workflow={workflow} />
      <div className={styles.dialogActions}>
        <Button ref={safeAction} type="primary" onClick={dialog.close}>
          {t(`team.${what}.keep`)}
        </Button>
        <Button
          danger
          icon={<DeleteOutlined aria-hidden />}
          loading={isBusy}
          onClick={dialog.confirm}
        >
          {t(isUnknown ? "parcel.action.checkAgain" : `team.${what}.confirm`)}
        </Button>
      </div>
    </>
  );
}

export function TeamDialog({
  workflow,
  onClosed,
}: {
  workflow: TeamWorkflow;
  onClosed: () => void;
}) {
  const { asking, isOpen, close } = workflow.dialog;
  const { t } = useLanguage();
  const safeAction = useRef<HTMLButtonElement>(null);
  const firstField = useRef<InputRef>(null);
  if (!asking) return null;
  const title =
    asking.kind === "invite"
      ? t("team.invite")
      : asking.kind === "role"
        ? asking.row.isYou
          ? t("team.change.own")
          : t("team.change.named", { name: asking.row.name })
        : t(asking.row.status === "invited" ? "team.withdraw.title" : "team.remove.title", {
            name: asking.row.name,
          });
  const part = { workflow, safeAction };
  return (
    <ResponsiveDialog
      open={isOpen}
      title={title}
      safeAction={asking.kind === "invite" ? firstField : safeAction}
      onClose={close}
      onClosed={onClosed}
    >
      {asking.kind === "invite" ? (
        <Invite workflow={workflow} firstField={firstField} />
      ) : asking.kind === "role" ? (
        <ChangeRole {...part} row={asking.row} />
      ) : (
        <Remove {...part} row={asking.row} />
      )}
    </ResponsiveDialog>
  );
}
