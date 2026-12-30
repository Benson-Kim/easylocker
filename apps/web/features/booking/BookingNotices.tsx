"use client";

import {
  CloseCircleFilled,
  DisconnectOutlined,
  EditOutlined,
  SwapOutlined,
} from "@ant-design/icons";

import { Notice } from "../../components/Notice";
import { formatReference } from "../../lib/format/reference";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { formatMoney } from "../../lib/format/values";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { SENT_BEFORE } from "./drafts";
import { explanationOf } from "./refusals";
import type { BookingWorkflow } from "./useBooking";

/** Why nothing was booked, and what changed. It stays until the next try. */
export function BookingNotices({ workflow }: { workflow: BookingWorkflow }) {
  const { online, refusal, priceChange, problems, guide } = workflow;
  const { t, plural } = useLanguage();
  const format = useTimeFormat();
  const offline = online ? null : (
    <Notice
      tone="attention"
      Icon={DisconnectOutlined}
      title={t("book.offline.title")}
      body={t("book.offline.body")}
    />
  );
  if (priceChange) {
    return (
      <>
        {offline}
        <Notice
          tone="attention"
          Icon={SwapOutlined}
          title={t("book.priceChange.title")}
          body={t("book.priceChange.body", {
            before: formatMoney(priceChange.before),
            after: formatMoney(priceChange.after),
          })}
        />
      </>
    );
  }
  if (!refusal) {
    if (guide) {
      const part = t(`book.section.${guide.section}`);
      return (
        <>
          {offline}
          <Notice
            tone="attention"
            Icon={EditOutlined}
            title={t(`book.guide.${guide.why}.title`, { part })}
            body={t(`book.guide.${guide.why}.body`)}
          />
        </>
      );
    }
    const count = Object.keys(problems).length;
    if (count === 0) return offline;
    return (
      <>
        {offline}
        <Notice
          tone="failed"
          Icon={CloseCircleFilled}
          title={plural("book.fixes", count)}
          body={t("book.fixes.body")}
        />
      </>
    );
  }
  const isUnsent = refusal.code === "not_sent";
  const isSentBefore = [SENT_BEFORE, "quote_already_booked"].includes(refusal.code);
  const why = isUnsent
    ? t("book.notSent.body")
    : (explanationOf(refusal, { t, format }) ?? (refusal.message || t("book.refused.unknown")));
  const reference = refusal.reference
    ? t("sync.refused.reference", { reference: formatReference(refusal.reference) })
    : "";
  return (
    <>
      {offline}
      <Notice
        tone="failed"
        Icon={CloseCircleFilled}
        title={t(isSentBefore ? "book.sentBefore.title" : "book.refused.title")}
        body={`${why} ${reference}`.trim()}
      />
    </>
  );
}
