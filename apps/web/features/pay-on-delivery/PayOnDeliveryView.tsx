"use client";

import {
  CheckCircleFilled,
  EditOutlined,
  FlagOutlined,
  GiftOutlined,
  MobileOutlined,
  PauseCircleOutlined,
} from "@ant-design/icons";
import { Button, type TableProps } from "antd";
import { useRef } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { moveTo } from "../../components/moveTo";
import { Notice } from "../../components/Notice";
import { type NothingToList, PagedView } from "../../components/PagedView";
import { RouteLink } from "../../components/RouteLink";
import { RowsTable } from "../../components/RowsTable";
import { StatusTag } from "../../components/StatusTag";
import { formatMoney } from "../../lib/format/values";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import { useIsWide } from "../../theme/useIsWide";
import { AnswerDialog } from "./AnswerDialog";
import type { PaymentRow, PaymentSection } from "./model";
import styles from "./PayOnDelivery.module.css";
import type { AnswerKind, DuePayment } from "./port";
import type { Asking, PayOnDeliveryWorkflow } from "./usePayOnDelivery";

type Ask = (kind: AnswerKind, payment: DuePayment) => void;

interface RowProps {
  row: PaymentRow;
  online: boolean;
  onAsk: Ask;
}

function Answers({ row, online, onAsk }: RowProps) {
  const { t } = useLanguage();
  const { answers, recipient: name, amount, payment } = row;
  if (answers.length === 0) return null;
  return (
    <div className={styles.answers}>
      {answers.map((kind) => {
        const action = t(`payOnDelivery.${kind}.open`);
        return (
          <Button
            key={kind}
            {...(kind === "waive" ? { type: "text", className: styles.letGo ?? "" } : {})}
            disabled={!online}
            aria-label={t("payOnDelivery.answerFor", { action, name, amount })}
            onClick={() => onAsk(kind, payment)}
          >
            {action}
          </Button>
        );
      })}
    </div>
  );
}

function When({ row }: { row: PaymentRow }) {
  return (
    <>
      <span>{row.when}</span>
      {row.why ? <span className={styles.quiet}>{row.why}</span> : null}
      {row.paused ? (
        <span className={styles.paused}>
          <PauseCircleOutlined aria-hidden />
          <span>{row.paused}</span>
        </span>
      ) : null}
    </>
  );
}

function Card(props: RowProps) {
  const { row } = props;
  return (
    <div className={styles.card}>
      <div className={styles.line}>
        <span className={styles.strong}>{row.recipient}</span>
        <span className={styles.amount}>{row.amount}</span>
      </div>
      <div className={styles.line}>
        <StatusTag domain="payOnDelivery" code={row.status} />
        <RouteLink className={styles.link} href={row.href}>
          {row.code}
        </RouteLink>
      </div>
      <When row={row} />
      <Answers {...props} />
    </div>
  );
}

interface SectionProps {
  section: PaymentSection;
  online: boolean;
  onAsk: Ask;
}

function Table({ section, online, onAsk }: SectionProps) {
  const { t } = useLanguage();
  const { rows, title } = section;
  const columns: NonNullable<TableProps<PaymentRow>["columns"]> = [
    {
      key: "recipient",
      title: t("payOnDelivery.column.buyer"),
      width: "22%",
      render: (_, row) => (
        <span className={styles.cell}>
          <span>{row.recipient}</span>
          <RouteLink className={styles.link} href={row.href}>
            {row.code}
          </RouteLink>
        </span>
      ),
    },
    {
      key: "amount",
      dataIndex: "amount",
      title: t("payOnDelivery.column.amount"),
      width: "12%",
      className: styles.amount ?? "",
    },
    {
      key: "status",
      title: t("parcels.column.status"),
      width: "19%",
      render: (_, row) => <StatusTag domain="payOnDelivery" code={row.status} />,
    },
    {
      key: "when",
      title: t("payOnDelivery.column.when"),
      width: "24%",
      render: (_, row) => (
        <span className={styles.cell}>
          <When row={row} />
        </span>
      ),
    },
    ...(rows.some(({ answers }) => answers.length > 0)
      ? [
          {
            key: "answers",
            title: t("payOnDelivery.column.answer"),
            width: "23%",
            render: (_: unknown, row: PaymentRow) => (
              <Answers row={row} online={online} onAsk={onAsk} />
            ),
          },
        ]
      : []),
  ];
  return (
    <RowsTable<PaymentRow> label={title} className={styles.table} columns={columns} rows={rows} />
  );
}

function Sections({ sections, online, onAsk }: Omit<SectionProps, "section"> & SectionsProps) {
  const isWide = useIsWide();
  return sections.map((section) => (
    <section key={section.group} className={styles.group} aria-labelledby={section.group}>
      <h2 id={section.group} className={styles.title}>
        {section.title}
      </h2>
      {isWide ? (
        <Table section={section} online={online} onAsk={onAsk} />
      ) : (
        <ul className={styles.cards}>
          {section.rows.map((row) => (
            <li key={row.key}>
              <Card row={row} online={online} onAsk={onAsk} />
            </li>
          ))}
        </ul>
      )}
    </section>
  ));
}

interface SectionsProps {
  sections: readonly PaymentSection[];
}

const doneLooks = {
  confirm: { tone: "done", Icon: CheckCircleFilled },
  dispute: { tone: "attention", Icon: FlagOutlined },
  waive: { tone: "neutral", Icon: GiftOutlined },
} as const;

function DoneNotice({ kind, payment }: Asking) {
  const { t } = useLanguage();
  const words = { name: payment.recipientName, amount: formatMoney(payment.amount) };
  return (
    <Notice
      {...doneLooks[kind]}
      title={t(`payOnDelivery.${kind}.done.title`, words)}
      body={t(`payOnDelivery.${kind}.done.body`)}
    />
  );
}

/** Nothing to answer: either nobody was asked to pay yet, or nobody can be. */
function useNothing({ hasTill, tillHref }: Pick<PayOnDeliveryWorkflow, "hasTill" | "tillHref">) {
  const { t } = useLanguage();
  const needsTill = hasTill === false;
  const nothing: NothingToList = needsTill
    ? {
        Icon: MobileOutlined,
        title: t("till.first.title"),
        body: `${t("till.first.body")} ${tillHref ? "" : t("till.first.administrator")}`.trim(),
        ...(tillHref
          ? {
              action: (
                <ButtonLink type="primary" href={tillHref}>
                  {t("home.task.till.open")}
                </ButtonLink>
              ),
            }
          : {}),
      }
    : {
        Icon: MobileOutlined,
        title: t("payOnDelivery.empty.title"),
        body: t("payOnDelivery.empty.body"),
        action: (
          <ButtonLink type="primary" href={pages.book.path}>
            {t("parcels.book")}
          </ButtonLink>
        ),
      };
  return nothing;
}

export function PayOnDeliveryView(workflow: PayOnDeliveryWorkflow) {
  const { list, rows, sections, online, done, changed, dialog, ask } = workflow;
  const { t } = useLanguage();
  const isWide = useIsWide();
  const nothing = useNothing(workflow);
  const opener = useRef<HTMLElement | null>(null);
  const news = useRef<HTMLDivElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);

  const start: Ask = (kind, payment) => {
    opener.current = document.activeElement as HTMLElement | null;
    ask(kind, payment);
  };
  const returnFocus = () => {
    if (news.current) return moveTo(news.current);
    (opener.current?.isConnected ? opener.current : heading.current)?.focus();
  };

  const notice = done ? (
    <DoneNotice {...done} />
  ) : changed ? (
    <Notice tone="attention" Icon={EditOutlined} title={changed.title} body={changed.body} />
  ) : null;
  const newsBox = notice ? (
    <div ref={news} tabIndex={-1} className={styles.news}>
      {notice}
    </div>
  ) : null;
  const hasFailed = list.state.kind === "failed";
  return (
    <>
      {hasFailed ? newsBox : null}
      <PagedView
        title={t("nav.payOnDelivery")}
        list={list}
        count={rows.length}
        isCards={!isWide}
        headingRef={heading}
        offline={t("payOnDelivery.offline")}
        words={{
          loading: t("payOnDelivery.loading"),
          errorTitle: t("payOnDelivery.error.title"),
          errorBody: t("payOnDelivery.error.body"),
          pages: t("payOnDelivery.pages"),
        }}
        controls={
          <>
            {hasFailed ? null : newsBox}
            <Notice
              tone="neutral"
              Icon={MobileOutlined}
              title={t("payOnDelivery.checkFirst.title")}
              body={t("payOnDelivery.checkFirst.body")}
            />
          </>
        }
        nothing={rows.length > 0 ? null : { ...nothing, isPart: notice !== null }}
      >
        <Sections sections={sections} online={online} onAsk={start} />
      </PagedView>
      <AnswerDialog dialog={dialog} onClosed={returnFocus} />
    </>
  );
}
