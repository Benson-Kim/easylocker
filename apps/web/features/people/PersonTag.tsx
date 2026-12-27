"use client";

import { CheckCircleFilled, HourglassOutlined, WarningOutlined } from "@ant-design/icons";

import { ToneTag } from "../../components/staff/ToneTag";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { isInvited } from "./model";
import type { Person } from "./port";

const looks = {
  both: { tone: "attention", Icon: WarningOutlined },
  invited: { tone: "neutral", Icon: HourglassOutlined },
  active: { tone: "done", Icon: CheckCircleFilled },
} as const;

export function PersonTag({ person }: { person: Person }) {
  const { t } = useLanguage();
  const look = person.businesses.length > 0 ? "both" : isInvited(person) ? "invited" : "active";
  return <ToneTag {...looks[look]}>{t(`people.tag.${look}`)}</ToneTag>;
}
