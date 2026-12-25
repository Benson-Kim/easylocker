"use client";

import { InboxOutlined, PrinterOutlined, ShareAltOutlined } from "@ant-design/icons";
import { Button, Radio, Skeleton } from "antd";
import { useId } from "react";

import { AsOf } from "../../components/AsOf";
import { ButtonLink } from "../../components/ButtonLink";
import { FailureState } from "../../components/FailureState";
import { OfflineNote } from "../../components/OfflineNote";
import { BackLink, PageHeader } from "../../components/PageHeader";
import { StateMessage } from "../../components/StateMessage";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./Label.module.css";
import { PAPERS, type Paper } from "./model";
import { ParcelLabel } from "./ParcelLabel";
import type { LabelWorkflow } from "./useLabel";

function Choices({ workflow }: { workflow: LabelWorkflow }) {
  const { paper, setPaper, print, share, sharing } = workflow;
  const { t } = useLanguage();
  const id = useId();
  return (
    <div className={styles.choices}>
      <p id={id} className={styles.strong}>
        {t("label.paper")}
      </p>
      <Radio.Group
        className={styles.papers ?? ""}
        aria-labelledby={id}
        value={paper}
        onChange={(event) => setPaper(event.target.value as Paper)}
      >
        {PAPERS.map((one) => (
          <Radio
            key={one}
            value={one}
            className={`${styles.paper} ${one === paper ? styles.chosen : ""}`}
          >
            <span className={styles.paperWords}>
              <span className={styles.strong}>{t(`label.paper.${one}`)}</span>
              <span className={styles.quiet}>{t(`label.paper.${one}.hint`)}</span>
            </span>
          </Radio>
        ))}
      </Radio.Group>
      <Button type="primary" icon={<PrinterOutlined aria-hidden />} onClick={print}>
        {t("label.print")}
      </Button>
      <Button icon={<ShareAltOutlined aria-hidden />} loading={sharing === "busy"} onClick={share}>
        {t("label.share")}
      </Button>
      <p role="status">
        {sharing === "saved" || sharing === "failed" ? t(`label.share.${sharing}`) : null}
      </p>
      <p className={styles.quiet}>{t("label.noPrinter")}</p>
    </div>
  );
}

export function LabelView(workflow: LabelWorkflow) {
  const { state, words, reload, online, staleAfter, parcelId, isWithSeller, label, paper } =
    workflow;
  const { t } = useLanguage();
  const parcelHref = `/parcels/${encodeURIComponent(parcelId)}`;
  if (state.kind === "failed") {
    const isMissing = state.failure.kind === "notFound";
    return (
      <>
        <BackLink href="/parcels" label={t("parcel.back")} />
        <FailureState
          failure={state.failure}
          title={t(isMissing ? "parcel.notFound.title" : "label.error.title")}
          body={t(isMissing ? "parcel.notFound.body" : "parcel.error.body")}
          onRetry={reload}
        />
      </>
    );
  }
  if (state.kind === "loading" || !words) {
    return (
      <>
        <PageHeader title={t("label.title")} detail={<p role="status">{t("label.loading")}</p>} />
        <div className={styles.label} aria-hidden>
          <Skeleton active={false} paragraph={{ rows: 8 }} />
        </div>
      </>
    );
  }
  if (!isWithSeller) {
    return (
      <StateMessage
        Icon={InboxOutlined}
        title={t("label.gone.title")}
        actions={
          <ButtonLink type="primary" href={parcelHref}>
            {t("book.done.open")}
          </ButtonLink>
        }
      >
        <p>{t("label.gone.body")}</p>
      </StateMessage>
    );
  }
  return (
    <>
      <PageHeader
        back={{ href: parcelHref, label: words.code }}
        title={t("label.title")}
        detail={
          <AsOf at={state.value.asOf} staleAfter={staleAfter} onRefresh={reload} subject="page" />
        }
      />
      {online && !state.isRefreshFailed ? null : <OfflineNote>{t("label.offline")}</OfflineNote>}
      <div className={styles.columns}>
        <ParcelLabel ref={label} words={words} paper={paper} />
        <Choices workflow={workflow} />
      </div>
    </>
  );
}
