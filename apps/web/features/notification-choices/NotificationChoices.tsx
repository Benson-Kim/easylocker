"use client";

import "../../lib/i18n/admin";

import { CheckCircleFilled, ExclamationCircleFilled } from "@ant-design/icons";
import { Button, Checkbox, Skeleton } from "antd";
import { useState } from "react";

import { AsOf } from "../../components/AsOf";
import type { ConflictChoice } from "../../components/ConflictField";
import { EditConflict } from "../../components/EditConflict";
import { FailureState } from "../../components/FailureState";
import { FocusOnShow } from "../../components/FocusOnShow";
import { Notice } from "../../components/Notice";
import { OfflineNote } from "../../components/OfflineNote";
import { BackLink, PageHeader } from "../../components/PageHeader";
import { RouteLink } from "../../components/RouteLink";
import { WriteProblem } from "../../components/WriteProblem";
import { useMutation } from "../../lib/api/useMutation";
import { formatPhone } from "../../lib/format/phone";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import { useOnlineLoad } from "../../lib/useOnlineLoad";
import { changedEvents, channelsInWords, settled } from "./model";
import styles from "./NotificationChoices.module.css";
import {
  type Channel,
  CHANNELS,
  CHOICE_EVENTS,
  type ChoiceEvent,
  type Choices,
  type NotificationChoices as Saved,
  type NotificationChoicesPort,
} from "./port";

export interface NotificationChoicesProps {
  port: NotificationChoicesPort;
  online: boolean;
  startsWith?: (choices: Choices) => Choices;
}

function useChoices({ port, online, startsWith }: NotificationChoicesProps) {
  const { state, reload, staleAfter } = useOnlineLoad(port.read, online);
  const [base, setBase] = useState<Saved | null>(null);
  const [mine, setMine] = useState<Choices | null>(null);
  const [picks, setPicks] = useState<Partial<Record<ChoiceEvent, ConflictChoice>>>({});
  const [said, setSaid] = useState<"choices.saved" | "edit.reloaded" | "edit.discarded" | null>(
    null,
  );
  // A newer answer is taken over only while nothing here was changed.
  const isUntouched = !base || !mine || changedEvents(mine, base.choices).length === 0;
  if (state.kind === "ready" && isUntouched && state.value.asOf !== base?.asOf) {
    const isNewer = !base || state.value.version >= base.version;
    if (isNewer) {
      setBase(state.value);
      setMine(startsWith && !base ? startsWith(state.value.choices) : state.value.choices);
    }
  }
  const saving = useMutation(port.save, (saved) => {
    setBase(saved);
    setMine(saved.choices);
    setSaid("choices.saved");
  });
  const failure = saving.state.kind === "failed" ? saving.state.failure : null;
  const theirs = failure?.problem.code === "stale_version" ? port.inClash(failure.problem) : null;
  const takeOver = (keepsMine: (event: ChoiceEvent) => boolean, how: typeof said) => {
    if (!theirs || !base || !mine) return;
    setMine(settled(mine, base.choices, theirs.choices, keepsMine));
    setBase(theirs);
    setPicks({});
    setSaid(how);
    saving.reset();
  };
  return {
    state,
    reload,
    staleAfter,
    base,
    mine,
    said,
    failure,
    theirs,
    picks,
    isBusy: saving.state.kind === "running",
    /** Asking again has to be about the very same choices, or they clash with themselves. */
    isFixed: saving.state.kind === "running" || (failure !== null && !failure.isRefusal),
    pick: (event: ChoiceEvent, choice: ConflictChoice) =>
      setPicks((before) => ({ ...before, [event]: choice })),
    keepMine: () => takeOver((event) => picks[event] !== "theirs", "edit.reloaded"),
    discardMine: () => takeOver(() => false, "edit.discarded"),
    set: (event: ChoiceEvent, channel: Channel, isOn: boolean) => {
      setMine((before) => before && { ...before, [event]: { ...before[event], [channel]: isOn } });
      setSaid(null);
      if (failure?.isRefusal) saving.reset();
    },
    save: () => {
      if (!base || !mine) return;
      if (changedEvents(mine, base.choices).length === 0) return setSaid("choices.saved");
      void saving.run({ version: base.version, choices: mine });
    },
  };
}

type Workflow = ReturnType<typeof useChoices>;

function Rows({ workflow, online }: { workflow: Workflow; online: boolean }) {
  const { base, mine, isFixed, set } = workflow;
  const { t } = useLanguage();
  if (!base || !mine) return null;
  const reachable: Record<Channel, boolean> = {
    sms: base.phone !== null,
    email: base.email !== null,
  };
  return (
    <ul className={styles.rows}>
      {CHOICE_EVENTS.map((event) => {
        const name = t(`choices.event.${event}`);
        return (
          <li key={event} className={styles.row}>
            <h2 className={styles.name}>{name}</h2>
            <div className={styles.channels}>
              {CHANNELS.map((channel) => {
                const label = t(`choices.channel.${channel}`);
                return (
                  <Checkbox
                    key={channel}
                    className={styles.channel ?? ""}
                    aria-label={t("choices.of", { channel: label, event: name })}
                    checked={mine[event][channel] && reachable[channel]}
                    disabled={!online || isFixed || !reachable[channel]}
                    onChange={(change) => set(event, channel, change.target.checked)}
                  >
                    {label}
                  </Checkbox>
                );
              })}
              <Checkbox
                className={styles.channel ?? ""}
                aria-label={t("choices.of", { channel: t("choices.channel.portal"), event: name })}
                checked
                disabled
              >
                {t("choices.channel.portal")}
              </Checkbox>
            </div>
          </li>
        );
      })}
    </ul>
  );
}

function Form({ workflow, online }: { workflow: Workflow; online: boolean }) {
  const messages = useLanguage();
  const { t } = messages;
  const { base, mine, theirs, failure, said, picks, isBusy } = workflow;
  if (!base || !mine) return null;
  if (theirs) {
    const savedAt = failure?.problem.clash?.saved_at;
    return (
      <EditConflict
        title={t("choices.clash.title")}
        body={(time) => t("choices.clash.body", { time })}
        savedAt={savedAt ? Date.parse(savedAt) : null}
        parts={changedEvents(mine, base.choices).map((event) => ({
          part: event,
          label: t(`choices.event.${event}`),
          mine: channelsInWords(mine, event, messages),
          theirs: channelsInWords(theirs.choices, event, messages),
        }))}
        choices={picks}
        sources={(time) => ({
          mine: t("admin.youChose"),
          theirs: t("admin.savedAt", { time }),
        })}
        discard={t("admin.discardChoice")}
        onChoose={workflow.pick}
        onKeep={workflow.keepMine}
        onDiscard={workflow.discardMine}
      />
    );
  }
  const isUnknown = failure !== null && !failure.isRefusal;
  return (
    <>
      {said ? (
        <FocusOnShow key={said}>
          <p role="status" className={styles.said}>
            <CheckCircleFilled aria-hidden /> {t(said)}
          </p>
        </FocusOnShow>
      ) : null}
      <p>{t("choices.intro")}</p>
      <Rows workflow={workflow} online={online} />
      {mine.PAYMENT_CLAIMED.sms ? null : (
        <p className={styles.warning}>
          <ExclamationCircleFilled aria-hidden />
          <span>{t("choices.claimedOff")}</span>
        </p>
      )}
      <div>
        <p>
          {base.phone
            ? t("choices.sms.to", { phone: formatPhone(base.phone) })
            : t("choices.sms.none")}{" "}
          {base.email ? t("choices.email.to", { email: base.email }) : t("choices.email.none")}
        </p>
        <RouteLink className={styles.link} href={pages.account.path}>
          {t("choices.account")}
        </RouteLink>
      </div>
      {failure ? (
        <WriteProblem
          problem={
            isUnknown
              ? { kind: "unknown" }
              : { kind: "broken", reference: failure.problem.reference }
          }
        />
      ) : null}
      <div>
        <Button type="primary" loading={isBusy} disabled={!online} onClick={workflow.save}>
          {t(isUnknown ? "parcel.action.checkAgain" : "recipients.save")}
        </Button>
      </div>
    </>
  );
}

/** What reaches one person outside the portal, and how. */
export function NotificationChoices(props: NotificationChoicesProps) {
  const { online } = props;
  const workflow = useChoices(props);
  const { state, reload, staleAfter, base } = workflow;
  const { t } = useLanguage();
  const back = { href: pages.notifications.path, label: t("nav.notifications") };
  if (state.kind === "failed") {
    return (
      <>
        <BackLink {...back} />
        <FailureState
          failure={state.failure}
          title={t("choices.error.title")}
          body={t("choices.error.body")}
          onRetry={reload}
        />
      </>
    );
  }
  return (
    <div className={styles.page}>
      <PageHeader
        back={back}
        title={t("choices.title")}
        detail={
          base ? (
            <AsOf at={base.asOf} staleAfter={staleAfter} onRefresh={reload} subject="page" />
          ) : (
            <p role="status">{t("choices.loading")}</p>
          )
        }
      />
      {state.kind === "ready" && state.isRefreshFailed ? (
        <Notice
          tone="attention"
          Icon={ExclamationCircleFilled}
          title={t("home.refreshFailed.title")}
          body={t("parcels.refreshFailed.body")}
        />
      ) : null}
      {online ? null : <OfflineNote>{t("choices.offline")}</OfflineNote>}
      {base ? (
        <Form workflow={workflow} online={online} />
      ) : (
        <div aria-hidden>
          <Skeleton active={false} paragraph={{ rows: 6 }} />
        </div>
      )}
    </div>
  );
}
