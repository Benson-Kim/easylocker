"use client";

import { CheckCircleFilled, CloudUploadOutlined, QuestionCircleOutlined } from "@ant-design/icons";
import { Button } from "antd";

import { ButtonLink } from "../../components/ButtonLink";
import { StateMessage } from "../../components/StateMessage";
import { formatMoney, formatTrackingNumber } from "../../lib/format/values";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import styles from "./Booking.module.css";
import { DiscardButton } from "./DiscardButton";
import type { BookingResult } from "./useBooking";

export interface BookingResultViewProps {
  result: BookingResult;
  /** The point the seller chose to take it to. */
  dropOff: string | null;
  onAnother: () => void;
  onDiscard: () => void;
}

export function BookingResultView({
  result,
  dropOff,
  onAnother,
  onDiscard,
}: BookingResultViewProps) {
  const { t } = useLanguage();
  const toList = <ButtonLink href={pages.parcels.path}>{t("parcel.back")}</ButtonLink>;
  if (result.kind === "booked") {
    const { parcelId, trackingNumber, total, needsContentsCheck } = result.receipt;
    return (
      <StateMessage
        Icon={CheckCircleFilled}
        title={t("book.done.title")}
        actions={
          <>
            <ButtonLink type="primary" href={`${pages.parcels.path}/${parcelId}`}>
              {t("book.done.open")}
            </ButtonLink>
            <Button onClick={onAnother}>{t("book.another")}</Button>
          </>
        }
      >
        <p>{t("parcels.column.code")}</p>
        <p className={styles.strong}>{formatTrackingNumber(trackingNumber)}</p>
        <p>{t("book.done.price", { total: formatMoney(total) })}</p>
        <p>{t(needsContentsCheck ? "book.done.leaveOpen" : "book.done.pack")}</p>
        <p>{dropOff ? t("book.done.takeTo", { place: dropOff }) : t("book.done.rider")}</p>
      </StateMessage>
    );
  }
  if (result.kind === "saved") {
    return (
      <StateMessage
        Icon={CloudUploadOutlined}
        title={t("book.saved.title")}
        actions={
          <>
            {toList}
            <Button onClick={onAnother}>{t("book.another")}</Button>
          </>
        }
      >
        <p>{t("book.saved.body")}</p>
        <p>{t(result.isKept ? "book.saved.next" : "book.saved.notKept")}</p>
      </StateMessage>
    );
  }
  return (
    <StateMessage
      Icon={QuestionCircleOutlined}
      title={t("book.noReply.title")}
      actions={
        <>
          {toList}
          {result.isTooOldToAsk ? <DiscardButton onDiscard={onDiscard} /> : null}
        </>
      }
    >
      <p>{t(result.isTooOldToAsk ? "book.noReply.tooOld" : "book.noReply.body")}</p>
    </StateMessage>
  );
}
