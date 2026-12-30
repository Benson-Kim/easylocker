"use client";

import { LoginOutlined, SyncOutlined } from "@ant-design/icons";
import { useEffect, useState } from "react";

import { useClock } from "../../lib/clock/ClockProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { heldFor, noteSeen } from "../../lib/kept/typed";
import { Notice } from "../Notice";
import styles from "./Staff.module.css";
import { useStaff } from "./StaffContext";
import { WRITTEN } from "./useNote";

/** Whether the step is still there, for whoever had to sign in in the middle of it. */
export function SignedInAgain({ version }: { version: number | null }) {
  const { t } = useLanguage();
  const { personId } = useStaff();
  const clock = useClock();
  const [back] = useState(() => heldFor(personId, clock()));
  const [unplaced, setUnplaced] = useState<string[]>([]);
  useEffect(() => noteSeen(personId, version), [personId, version]);
  const isMoved = back !== null && back.seen !== null && version !== null && back.seen !== version;
  useEffect(() => {
    if (!isMoved) return;
    const left = Object.entries(heldFor(personId, clock())?.steps ?? {});
    setUnplaced(left.flatMap(([step, text]) => (step.endsWith(WRITTEN) ? [String(text)] : [])));
  }, [isMoved, personId, clock]);
  if (!back) return null;
  const isGone = back.isPart && Object.keys(back.steps).length === 0;
  const said = isMoved ? t("staff.back.moved.body") : isGone ? "" : t("staff.back.body");
  const part = back.isPart ? t("staff.back.part") : "";
  return (
    <>
      <Notice
        tone={isMoved ? "attention" : "neutral"}
        Icon={isMoved ? SyncOutlined : LoginOutlined}
        title={t(isMoved ? "staff.back.moved.title" : "staff.back.title")}
        body={`${said} ${part}`.trim()}
      />
      {unplaced.map((text) => (
        <div key={text} className={styles.stack}>
          <span className={styles.quiet}>{t("staff.back.wrote")}</span>
          <p className={styles.card}>{text}</p>
        </div>
      ))}
    </>
  );
}
