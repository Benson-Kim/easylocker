"use client";

import {
  AlertOutlined,
  CheckCircleOutlined,
  EyeOutlined,
  SafetyOutlined,
  UserAddOutlined,
} from "@ant-design/icons";
import { Button } from "antd";
import { useCallback, useState } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { PagedView } from "../../components/PagedView";
import { Section } from "../../components/Section";
import { Chips } from "../../components/staff/Chips";
import { DecisionDialog } from "../../components/staff/DecisionDialog";
import { DecisionNews } from "../../components/staff/DecisionNews";
import { OffWhy } from "../../components/staff/OffWhy";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { ToneTag } from "../../components/staff/ToneTag";
import { useDecision } from "../../components/staff/useDecision";
import { momentWords } from "../../components/staff/words";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { personHref, staffRequestHref } from "../../lib/navigation/staffPaths";
import { usePaged } from "../../lib/usePaged";
import type { NoticeKind, NoticesPort, Seen, StaffNotice } from "./port";

const looks = {
  emergency_admin: { tone: "failed", Icon: AlertOutlined },
  first_colleague: { tone: "attention", Icon: UserAddOutlined },
  many_parcels: { tone: "attention", Icon: EyeOutlined },
  many_parcels_in_a_day: { tone: "attention", Icon: EyeOutlined },
  new_approver: { tone: "attention", Icon: SafetyOutlined },
} as const satisfies Record<NoticeKind, unknown>;
const known = (kind: string): kind is NoticeKind => Object.hasOwn(looks, kind);
const views = ["waiting", "seen"] as const;

export interface NoticeListProps {
  port: NoticesPort;
  isSeen: boolean;
  onSeen: (isSeen: boolean) => void;
}

interface CardProps {
  notice: StaffNotice;
  onSee: () => void;
}

function NoticeCard({ notice, onSee }: CardProps) {
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  const { online, isMe } = useStaff();
  const { personId, personName: name, requestId, seen, canPutAway } = notice;
  const kind = known(notice.kind) ? notice.kind : "unknown";
  const look = known(notice.kind) ? looks[notice.kind] : looks.many_parcels;
  return (
    <Section title={t(`notice.${kind}.title`, { name })}>
      <div>
        <ToneTag {...look}>{momentWords(notice.at, format, messages)}</ToneTag>
      </div>
      <p>{t(`notice.${kind}.what`, { name })}</p>
      <div className={styles.stack}>
        <p className={styles.strong}>{t("notice.do")}</p>
        <p>{t(`notice.${kind}.do`, { name })}</p>
      </div>
      <div className={styles.line}>
        <ButtonLink href={personHref(personId)}>{t("notice.person", { name })}</ButtonLink>
        {requestId ? (
          <ButtonLink href={staffRequestHref(requestId)}>{t("person.unagreed.look")}</ButtonLink>
        ) : null}
        {seen || !canPutAway ? null : (
          <Button type="primary" disabled={!online} onClick={onSee}>
            {t("notice.see")}
          </Button>
        )}
      </div>
      {!seen && !canPutAway ? <OffWhy>{t("notice.tookPart")}</OffWhy> : null}
      {seen ? (
        <OffWhy>
          {t("notice.seenBy", {
            when: momentWords(seen.at, format, messages),
            who:
              seen.by !== null && isMe(seen.by)
                ? t("staff.you")
                : (seen.byName ?? t("staff.colleague")),
          })}
        </OffWhy>
      ) : null}
    </Section>
  );
}

/** What somebody else has to know about a colleague, with what to do about it. */
export function NoticeList({ port, isSeen, onSeen }: NoticeListProps) {
  const { t } = useLanguage();
  const { online, onLoaded } = useStaff();
  const load = useCallback(
    (cursor: string | null, signal: AbortSignal) => port.list(isSeen, cursor, signal),
    [port, isSeen],
  );
  const list = usePaged({ load, online, onLoaded });
  const [latest, setLatest] = useState<string | null>(null);
  const [asked, setAsked] = useState<StaffNotice | null>(null);
  const notices = list.state.kind === "ready" ? list.state.value.notices : [];
  /** Gone from this list once somebody has seen it. */
  const version =
    list.state.kind === "ready" ? (notices.find(({ id }) => id === asked?.id)?.version ?? 0) : null;
  const seeing = useDecision<Seen, unknown>({
    step: "notice:see",
    write: port.see,
    record: { ...list, state: withVersion(list.state), latest, setLatest },
    version,
  });
  return (
    <>
      <PagedView
        title={t("notices.title")}
        list={list}
        count={notices.length}
        offline={t("staff.offline")}
        words={{
          loading: t("staff.loading"),
          errorTitle: t("staff.error.title"),
          errorBody: t("staff.error.body"),
          pages: t("staff.list.pages"),
        }}
        controls={
          <>
            <p className={styles.quiet}>{t("notices.intro")}</p>
            <Chips
              label={t("notices.view")}
              value={isSeen ? "seen" : "waiting"}
              options={views.map((value) => ({ value, label: t(`notices.view.${value}`) }))}
              isDisabled={!online}
              onChange={(next) => onSeen(next === "seen")}
            />
            <DecisionNews
              decision={seeing}
              done={{ title: t("notice.see.done.title"), body: t("notice.see.done.body") }}
            />
          </>
        }
        nothing={
          notices.length > 0
            ? null
            : {
                Icon: CheckCircleOutlined,
                title: t("notices.none.title"),
                body: t(isSeen ? "notices.none.seen" : "notices.none.waiting"),
                isPart: true,
              }
        }
      >
        <div className={styles.page}>
          {notices.map((notice) => (
            <NoticeCard
              key={notice.id}
              notice={notice}
              onSee={() => {
                setAsked(notice);
                seeing.openAbout(notice.id);
              }}
            />
          ))}
        </div>
      </PagedView>
      <DecisionDialog
        decision={seeing}
        title={t("notice.see.title")}
        consequence={{
          changes: [t("notice.see.change")],
          stays: [t("notice.see.stay")],
          told: [t("staff.happen.nobody")],
        }}
        safe={t("notice.see.back")}
        confirm={t("notice.see")}
        onConfirm={() => {
          if (asked) seeing.send({ id: asked.id, version: asked.version });
        }}
      >
        {asked ? (
          <p className={styles.strong}>
            {t(`notice.${known(asked.kind) ? asked.kind : "unknown"}.title`, {
              name: asked.personName,
            })}
          </p>
        ) : null}
      </DecisionDialog>
    </>
  );
}

type ListState = ReturnType<typeof usePaged<Awaited<ReturnType<NoticesPort["list"]>>>>["state"];

/** A page has no version of its own. What a decision is about is told by the notice. */
function withVersion(state: ListState) {
  return state.kind === "ready" ? { ...state, value: { ...state.value, version: 0 } } : state;
}
