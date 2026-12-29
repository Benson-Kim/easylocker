"use client";

import {
  ClockCircleOutlined,
  CloseCircleFilled,
  InboxOutlined,
  LinkOutlined,
  ShareAltOutlined,
  WarningOutlined,
} from "@ant-design/icons";
import { Button } from "antd";

import { ButtonLink } from "../../components/ButtonLink";
import { CopyButton } from "../../components/CopyButton";
import { DetailList } from "../../components/DetailList";
import { FailureState } from "../../components/FailureState";
import { FocusOnShow } from "../../components/FocusOnShow";
import { Notice } from "../../components/Notice";
import { OfflineNote } from "../../components/OfflineNote";
import { BackLink, PageHeader } from "../../components/PageHeader";
import { Section } from "../../components/Section";
import { StateMessage } from "../../components/StateMessage";
import { WriteProblem } from "../../components/WriteProblem";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./BuyerLink.module.css";
import type { BuyerLinkWorkflow, LinkTrouble } from "./useBuyerLink";

function Trouble({ trouble }: { trouble: LinkTrouble }) {
  const { t } = useLanguage();
  const format = useTimeFormat();
  if (trouble.kind === "noPermission") return <WriteProblem problem={{ kind: "noPermission" }} />;
  if (trouble.kind === "failed") {
    return (
      <Notice
        tone="failed"
        Icon={CloseCircleFilled}
        title={t("buyerLink.failed.title")}
        body={t("buyerLink.failed.body")}
      />
    );
  }
  const until =
    trouble.until === null ? "" : t("signIn.waitUntil", { time: format.time(trouble.until) });
  return (
    <Notice
      tone="attention"
      Icon={ClockCircleOutlined}
      title={t("buyerLink.tooMany.title")}
      body={`${t("buyerLink.tooMany.body")} ${until}`.trim()}
    />
  );
}

function Made({ workflow }: { workflow: BuyerLinkWorkflow }) {
  const { link, message, share, make, isMaking, online } = workflow;
  const { t } = useLanguage();
  const format = useTimeFormat();
  if (!link || message === null) return null;
  return (
    <Section title={t("buyerLink.made")}>
      <p className={styles.message}>{message}</p>
      <div className={styles.actions}>
        {share ? (
          <Button type="primary" icon={<ShareAltOutlined aria-hidden />} onClick={share}>
            {t("buyerLink.share")}
          </Button>
        ) : null}
        <CopyButton text={message} />
      </div>
      <p>{t("buyerLink.once", { date: format.date(link.worksUntil) })}</p>
      <div>
        <Button loading={isMaking} disabled={!online} onClick={make}>
          {t("buyerLink.another")}
        </Button>
      </div>
    </Section>
  );
}

export function BuyerLinkView(workflow: BuyerLinkWorkflow) {
  const { state, reload, online, parcelId, link, make, isMaking, trouble } = workflow;
  const { t } = useLanguage();
  const parcelHref = `/parcels/${encodeURIComponent(parcelId)}`;
  const back = { href: parcelHref, label: t("buyerLink.back") };
  if (state.kind === "failed") {
    const isMissing = state.failure.kind === "notFound";
    return (
      <>
        <BackLink {...(isMissing ? { href: "/parcels", label: t("parcel.back") } : back)} />
        <FailureState
          failure={state.failure}
          title={t(isMissing ? "parcel.notFound.title" : "buyerLink.error.title")}
          body={t(isMissing ? "parcel.notFound.body" : "parcel.error.body")}
          onRetry={reload}
        />
      </>
    );
  }
  if (state.kind === "loading") {
    return (
      <PageHeader
        title={t("buyerLink.title")}
        detail={<p role="status">{t("buyerLink.loading")}</p>}
      />
    );
  }
  const { buyerName, contents, isOver } = state.value;
  if (isOver) {
    return (
      <StateMessage
        Icon={InboxOutlined}
        title={t("buyerLink.over.title")}
        actions={
          <ButtonLink type="primary" href={parcelHref}>
            {t("book.done.open")}
          </ButtonLink>
        }
      >
        <p>{t("buyerLink.over.body")}</p>
      </StateMessage>
    );
  }
  return (
    <>
      <PageHeader back={back} title={t("buyerLink.title")} />
      {online ? null : <OfflineNote>{t("buyerLink.offline")}</OfflineNote>}
      <div className={styles.page}>
        <DetailList
          items={[
            { label: t("parcel.recipient.name"), value: buyerName },
            { label: t("parcel.contents"), value: contents },
          ]}
        />
        <ul className={styles.points}>
          <li>{t("buyerLink.shows")}</li>
          <li>{t("buyerLink.first")}</li>
          <li>{t("buyerLink.digits")}</li>
        </ul>
        <Notice
          tone="attention"
          Icon={WarningOutlined}
          title={t("buyerLink.only.title")}
          body={t("buyerLink.only.body")}
        />
        {trouble ? <Trouble trouble={trouble} /> : null}
        {link ? (
          <FocusOnShow key={link.token}>
            <Made workflow={workflow} />
          </FocusOnShow>
        ) : (
          <div>
            <Button
              type="primary"
              icon={<LinkOutlined aria-hidden />}
              loading={isMaking}
              disabled={!online}
              onClick={make}
            >
              {t("buyerLink.make")}
            </Button>
          </div>
        )}
        <p className={styles.quiet}>{t("buyerLink.picture")}</p>
      </div>
    </>
  );
}
