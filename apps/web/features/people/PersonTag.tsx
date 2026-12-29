"use client";

import {
  AlertOutlined,
  CheckCircleFilled,
  HourglassOutlined,
  StopOutlined,
  WarningOutlined,
} from "@ant-design/icons";

import styles from "../../components/staff/Staff.module.css";
import { ToneTag } from "../../components/staff/ToneTag";
import { useNow } from "../../lib/clock/ClockProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { marksOf } from "./model";
import type { Around, Person } from "./port";

const looks = {
  emergency: { tone: "failed", Icon: AlertOutlined },
  bothRoles: { tone: "attention", Icon: WarningOutlined },
  business: { tone: "attention", Icon: WarningOutlined },
  ended: { tone: "attention", Icon: HourglassOutlined },
  invited: { tone: "neutral", Icon: HourglassOutlined },
  left: { tone: "neutral", Icon: StopOutlined },
  active: { tone: "done", Icon: CheckCircleFilled },
} as const;

export function PersonTags({ person, around }: { person: Person; around: Around | null }) {
  const { t } = useLanguage();
  const now = useNow();
  return (
    <span className={styles.line}>
      {marksOf(person, around, now).map((mark) => (
        <ToneTag key={mark} {...looks[mark]}>
          {t(`people.tag.${mark}`)}
        </ToneTag>
      ))}
    </span>
  );
}
