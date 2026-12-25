"use client";

import { StopOutlined } from "@ant-design/icons";

import { StateMessage } from "../../components/StateMessage";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { BookingView, type BookingViewProps } from "./BookingView";
import { type BookingOptions, useBooking } from "./useBooking";

export type BookingProps = BookingOptions &
  Pick<BookingViewProps, "access" | "labelHref" | "takesFocus" | "onAnother" | "onDiscarded">;

export function Booking(props: BookingProps) {
  const { access, labelHref, takesFocus = false, onAnother, onDiscarded, ...options } = props;
  const workflow = useBooking(options);
  return (
    <BookingView
      workflow={workflow}
      port={options.port}
      access={access}
      labelHref={labelHref}
      takesFocus={takesFocus}
      onAnother={onAnother}
      onDiscarded={onDiscarded}
    />
  );
}

const reasons = {
  pending: "book.notActive.pending",
  suspended: "book.notActive.suspended",
} as const;

/** Shown in place of the form, so nobody fills in a booking that will be refused. */
export function BookingNotAllowed({ status }: { status: string }) {
  const { t } = useLanguage();
  const reason =
    status === "pending" || status === "suspended" ? reasons[status] : "book.notActive.closed";
  return (
    <StateMessage Icon={StopOutlined} title={t("book.notActive.title")}>
      <p>{t(reason)}</p>
    </StateMessage>
  );
}
