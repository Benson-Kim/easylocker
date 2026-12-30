import type { AnyPage } from "../page";
import type { PageId } from "../view";
import { codePage } from "./code";
import { collectPage } from "./collect";
import { doorPage } from "./door";
import { findPage } from "./find";
import { linkPage } from "./link";
import { messagesPage } from "./messages";
import { missedPage } from "./missed";
import { myReportPage } from "./myReport";
import { parcelPage } from "./parcel";
import { paymentPage } from "./payment";
import { placePage } from "./place";
import { realSmsPage } from "./realSms";
import { refusePage } from "./refuse";
import { reportPage } from "./report";
import { riderPage } from "./rider";
import { someonePage } from "./someone";
import { timePage } from "./time";

export const pages: Readonly<Record<PageId, AnyPage>> = {
  find: findPage,
  link: linkPage,
  parcel: parcelPage,
  collect: collectPage,
  code: codePage,
  refuse: refusePage,
  messages: messagesPage,
  realSms: realSmsPage,
  door: doorPage,
  rider: riderPage,
  missed: missedPage,
  place: placePage,
  time: timePage,
  someone: someonePage,
  payment: paymentPage,
  report: reportPage,
  myReport: myReportPage,
};
