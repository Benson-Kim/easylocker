"use client";

import {
  CheckCircleFilled,
  HourglassOutlined,
  PauseCircleOutlined,
  QuestionCircleOutlined,
  StopFilled,
} from "@ant-design/icons";

import { ToneTag } from "../../components/staff/ToneTag";
import { useLanguage } from "../../lib/i18n/LanguageProvider";

const looks = {
  registered: { tone: "attention", Icon: HourglassOutlined },
  active: { tone: "done", Icon: CheckCircleFilled },
  suspended: { tone: "attention", Icon: PauseCircleOutlined },
  revoked: { tone: "neutral", Icon: StopFilled },
} as const;

export function DeviceTag({ status }: { status: string }) {
  const { t } = useLanguage();
  if (!Object.hasOwn(looks, status)) {
    return (
      <ToneTag tone="unknown" Icon={QuestionCircleOutlined}>
        {t("staff.notKnown")}
      </ToneTag>
    );
  }
  const known = status as keyof typeof looks;
  return <ToneTag {...looks[known]}>{t(`device.status.${known}`)}</ToneTag>;
}
