"use client";

import {
  CheckCircleFilled,
  CloudUploadOutlined,
  PlusOutlined,
  PrinterOutlined,
  QuestionCircleOutlined,
  ReloadOutlined,
} from "@ant-design/icons";
import { Button } from "antd";
import type { ReactNode } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { CopyButton } from "../../components/CopyButton";
import { DetailList } from "../../components/DetailList";
import { FreshActions } from "../../components/FreshActions";
import { PageHeader } from "../../components/PageHeader";
import { Section } from "../../components/Section";
import { StatusTag } from "../../components/StatusTag";
import { useArrival } from "../../components/useArrival";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { formatMoney, formatTrackingNumber } from "../../lib/format/values";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import styles from "./Booking.module.css";
import { DiscardButton } from "./DiscardButton";
import type { BookingForm } from "./model";
import { destinationWords } from "./review";
import type { BookingResult } from "./useBooking";

export interface BookingResultViewProps {
  result: BookingResult;
  form: BookingForm;
  /** The point the seller chose to take it to. */
  dropOff: string | null;
  labelHref: ((parcelId: string) => string) | undefined;
  isAsking: boolean;
  onAskAgain: () => void;
  onAnother: () => void;
  onDiscard: () => void;
}

/** Three outcomes that must never be taken for one another: each has a sign of its own. */
const signs = {
  booked: { Icon: CheckCircleFilled, className: styles.signBooked },
  saved: { Icon: CloudUploadOutlined, className: styles.signSaved },
  noReply: { Icon: QuestionCircleOutlined, className: styles.signUnknown },
} as const;

interface LayoutProps {
  kind: BookingResult["kind"];
  title: string;
  children: ReactNode;
  actions: ReactNode;
}

function Layout(props: LayoutProps) {
  const heading = useArrival();
  const { Icon, className } = signs[props.kind];
  return (
    <div className={styles.page}>
      <Icon aria-hidden className={`${styles.sign} ${className}`} />
      <PageHeader title={props.title} headingRef={heading} />
      <div className={styles.layout}>
        <div className={styles.main}>{props.children}</div>
        <div className={styles.aside}>
          <FreshActions className={styles.actions}>{props.actions}</FreshActions>
        </div>
      </div>
    </div>
  );
}

type Of<Kind extends BookingResult["kind"]> = Omit<BookingResultViewProps, "result"> & {
  result: Extract<BookingResult, { kind: Kind }>;
};

function Booked({ result, form, dropOff, labelHref, onAnother }: Of<"booked">) {
  const { t } = useLanguage();
  const { parcelId, trackingNumber, total, needsContentsCheck, status } = result.receipt;
  const code = formatTrackingNumber(trackingNumber);
  const next = [
    t("book.done.fee", { total: formatMoney(total) }),
    t(needsContentsCheck ? "book.done.leaveOpen" : "book.done.pack"),
    dropOff ? t("book.done.takeTo", { place: dropOff }) : t("book.done.rider"),
    t("book.done.code"),
  ];
  return (
    <Layout
      kind="booked"
      title={t("book.done.title")}
      actions={
        <>
          <ButtonLink type="primary" href={`${pages.parcels.path}/${parcelId}`}>
            {t("book.done.open")}
          </ButtonLink>
          {labelHref ? (
            <ButtonLink icon={<PrinterOutlined aria-hidden />} href={labelHref(parcelId)}>
              {t("parcel.actions.label")}
            </ButtonLink>
          ) : null}
          <Button icon={<PlusOutlined aria-hidden />} onClick={onAnother}>
            {t("book.another")}
          </Button>
        </>
      }
    >
      <Section title={t("parcels.column.code")}>
        <div className={styles.code}>
          <span className={styles.codeText}>{code}</span>
          <CopyButton text={trackingNumber} />
        </div>
        <div>
          <StatusTag domain="parcel" code={status} />
        </div>
        <DetailList
          items={[
            { label: t("book.to"), value: form.name.trim() },
            { label: t("parcels.column.destination"), value: destinationWords(form, { t }) },
          ]}
        />
      </Section>
      <Section title={t("book.done.next")}>
        <ol className={styles.steps}>
          {next.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ol>
      </Section>
    </Layout>
  );
}

function Saved({ result, form, onAnother }: Of<"saved">) {
  const { t } = useLanguage();
  const format = useTimeFormat();
  return (
    <Layout
      kind="saved"
      title={t("book.saved.title")}
      actions={
        <>
          <ButtonLink type="primary" href={pages.drafts.path}>
            {t("home.drafts.open")}
          </ButtonLink>
          <Button icon={<PlusOutlined aria-hidden />} onClick={onAnother}>
            {t("book.another")}
          </Button>
        </>
      }
    >
      <div className={`${styles.card} ${styles.notBooked}`}>
        <div>
          <StatusTag domain="sync" code="NOT_SENT" />
        </div>
        <p className={styles.strong}>{t("book.saved.body")}</p>
        <DetailList
          items={[
            { label: t("book.to"), value: form.name.trim() },
            { label: t("parcels.column.destination"), value: destinationWords(form, { t }) },
            { label: t("book.savedAt"), value: format.time(result.savedAt) },
          ]}
        />
        <p>{t(result.isKept ? "book.saved.next" : "book.saved.notKept")}</p>
      </div>
    </Layout>
  );
}

function NoReply({ result, form, isAsking, onAskAgain, onAnother, onDiscard }: Of<"noReply">) {
  const { t } = useLanguage();
  const format = useTimeFormat();
  const { isTooOldToAsk, sentAt } = result;
  return (
    <Layout
      kind="noReply"
      title={t("book.noReply.title")}
      actions={
        <>
          {isTooOldToAsk ? null : (
            <Button
              type="primary"
              icon={<ReloadOutlined aria-hidden />}
              loading={isAsking}
              onClick={onAskAgain}
            >
              {t("book.noReply.check")}
            </Button>
          )}
          <ButtonLink href={pages.parcels.path}>{t("parcel.goToList")}</ButtonLink>
          <Button icon={<PlusOutlined aria-hidden />} onClick={onAnother}>
            {t("book.another")}
          </Button>
          {isTooOldToAsk ? <DiscardButton onDiscard={onDiscard} /> : null}
        </>
      }
    >
      <div className={`${styles.card} ${styles.unknown}`}>
        <div>
          <StatusTag domain="sync" code="NO_REPLY" />
        </div>
        <p>{t(isTooOldToAsk ? "book.noReply.tooOld" : "book.noReply.body")}</p>
        {isTooOldToAsk ? null : <p>{t("book.noReply.safe")}</p>}
        <DetailList
          items={[
            { label: t("book.to"), value: form.name.trim() },
            {
              label: t("book.noReply.sentAt"),
              value: t("reference.at", { date: format.date(sentAt), time: format.time(sentAt) }),
            },
          ]}
        />
      </div>
    </Layout>
  );
}

export function BookingResultView({ result, ...rest }: BookingResultViewProps) {
  switch (result.kind) {
    case "booked":
      return <Booked result={result} {...rest} />;
    case "saved":
      return <Saved result={result} {...rest} />;
    case "noReply":
      return <NoReply result={result} {...rest} />;
  }
}
