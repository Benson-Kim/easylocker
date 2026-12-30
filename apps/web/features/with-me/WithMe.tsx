"use client";

import { InboxOutlined } from "@ant-design/icons";
import { Button } from "antd";
import { type ReactNode, useState } from "react";

import { PagedView } from "../../components/PagedView";
import { Section } from "../../components/Section";
import { DecisionDialog } from "../../components/staff/DecisionDialog";
import { DecisionNews } from "../../components/staff/DecisionNews";
import { OffWhy } from "../../components/staff/OffWhy";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { useDecision } from "../../components/staff/useDecision";
import { momentWords } from "../../components/staff/words";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { usePaged } from "../../lib/usePaged";
import type { PutDown, WithMePort } from "./port";

export interface WithMeProps {
  port: WithMePort;
  /** The way on to what else this person has here. */
  action?: ReactNode;
}

function Card({ parcel, onNever }: { parcel: PutDown; onNever: () => void }) {
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  const { online } = useStaff();
  const { parcelEndsIn: digits, as, happenedAt, writtenAt, objection, answer } = parcel;
  return (
    <Section title={t("withMe.parcel", { digits })}>
      <p className={styles.strong}>{t(`withMe.${as}`)}</p>
      <p>
        {t("withMe.since", { when: momentWords(happenedAt, format, messages) })}
        <br />
        <span className={styles.quiet}>
          {t("withMe.written", { when: momentWords(writtenAt, format, messages) })}
        </span>
      </p>
      {objection === null ? (
        <div>
          <Button disabled={!online} onClick={onNever}>
            {t("withMe.never")}
          </Button>
        </div>
      ) : (
        <OffWhy>
          {objection === "waiting"
            ? t("withMe.said")
            : answer
              ? `${t("withMe.found")} ${t(`withMe.answer.${answer}`)}`
              : t("withMe.looked")}
        </OffWhy>
      )}
    </Section>
  );
}

/** What our staff wrote down as somebody's, with a way to say that it was never with them. */
export function WithMe({ port, action }: WithMeProps) {
  const { t } = useLanguage();
  const { online, onLoaded } = useStaff();
  const list = usePaged({ load: port.list, online, onLoaded });
  const [latest, setLatest] = useState<string | null>(null);
  const [asked, setAsked] = useState<PutDown | null>(null);
  const parcels = list.state.kind === "ready" ? list.state.value.parcels : [];
  const isSaid = parcels.find(({ id }) => id === asked?.id)?.objection !== null;
  const objecting = useDecision<{ id: string }, unknown>({
    step: "withMe:never",
    write: port.object,
    record: { ...list, latest, setLatest },
    version: list.state.kind === "ready" ? Number(isSaid) : null,
  });
  return (
    <>
      <PagedView
        title={t("withMe.title")}
        action={action}
        list={list}
        count={parcels.length}
        offline={t("staff.offline")}
        words={{
          loading: t("staff.loading"),
          errorTitle: t("staff.error.title"),
          errorBody: t("staff.error.body"),
          pages: t("staff.list.pages"),
        }}
        controls={
          <>
            <p className={styles.quiet}>{t("withMe.intro")}</p>
            <DecisionNews
              decision={objecting}
              done={{ title: t("withMe.never.done.title"), body: t("withMe.never.done.body") }}
            />
          </>
        }
        nothing={
          parcels.length > 0
            ? null
            : {
                Icon: InboxOutlined,
                title: t("withMe.none.title"),
                body: t("withMe.none.body"),
                isPart: true,
              }
        }
      >
        <div className={styles.page}>
          {parcels.map((parcel) => (
            <Card
              key={parcel.id}
              parcel={parcel}
              onNever={() => {
                setAsked(parcel);
                objecting.openAbout(parcel.id);
              }}
            />
          ))}
        </div>
      </PagedView>
      <DecisionDialog
        decision={objecting}
        title={t("withMe.never.title", { digits: asked?.parcelEndsIn ?? "" })}
        consequence={{
          changes: [t("withMe.never.change")],
          stays: [t("withMe.never.stay")],
          told: [t("withMe.never.told")],
        }}
        safe={t("withMe.never.safe")}
        confirm={t("withMe.never.confirm")}
        onConfirm={() => {
          if (asked) objecting.send({ id: asked.id });
        }}
      >
        <p>{t("withMe.never.look")}</p>
      </DecisionDialog>
    </>
  );
}
