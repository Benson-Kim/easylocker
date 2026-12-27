"use client";

import {
  AlertOutlined,
  CheckCircleFilled,
  CloseCircleFilled,
  HourglassOutlined,
  StopOutlined,
  SwapOutlined,
  UserOutlined,
  WarningOutlined,
} from "@ant-design/icons";

import { ToneTag } from "../../components/staff/ToneTag";
import { useStaff } from "../../components/staff/StaffContext";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { Request } from "./port";

const looks = {
  forYou: { tone: "attention", Icon: UserOutlined },
  yours: { tone: "neutral", Icon: HourglassOutlined },
  changed: { tone: "neutral", Icon: SwapOutlined },
  approved: { tone: "done", Icon: CheckCircleFilled },
  used: { tone: "neutral", Icon: CheckCircleFilled },
  declined: { tone: "failed", Icon: CloseCircleFilled },
  lapsed: { tone: "neutral", Icon: StopOutlined },
  alone: { tone: "attention", Icon: WarningOutlined },
  emergency: { tone: "failed", Icon: AlertOutlined },
} as const;

/** Where a request stands for whoever is looking. */
export function RequestTag({ request }: { request: Request }) {
  const { t } = useLanguage();
  const { isMe } = useStaff();
  const { status, stillApplies, askedBy } = request;
  const look =
    status !== "open"
      ? status
      : !stillApplies
        ? "changed"
        : askedBy !== null && isMe(askedBy)
          ? "yours"
          : "forYou";
  return <ToneTag {...looks[look]}>{t(`approvals.tag.${look}`)}</ToneTag>;
}
