"use client";

import {
  CheckCircleFilled,
  HourglassOutlined,
  MinusCircleOutlined,
  StopFilled,
} from "@ant-design/icons";

import { ToneTag } from "../../components/staff/ToneTag";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { SellerStatus } from "./port";

const looks = {
  pending: { tone: "attention", Icon: HourglassOutlined },
  active: { tone: "done", Icon: CheckCircleFilled },
  suspended: { tone: "attention", Icon: StopFilled },
  closed: { tone: "neutral", Icon: MinusCircleOutlined },
} as const;

export function SellerTag({ status }: { status: SellerStatus }) {
  const { t } = useLanguage();
  return <ToneTag {...looks[status]}>{t(`sellers.status.${status}`)}</ToneTag>;
}
