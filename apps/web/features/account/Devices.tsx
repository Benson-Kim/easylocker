"use client";

import { Button } from "antd";
import { useEffect, useRef, useState } from "react";

import { moveTo } from "../../components/moveTo";
import { PartFailed } from "../../components/PartFailed";
import { WriteProblem } from "../../components/WriteProblem";
import { useMutation } from "../../lib/api/useMutation";
import { useNow } from "../../lib/clock/ClockProvider";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { useLoad } from "../../lib/useLoad";
import styles from "./Account.module.css";
import type { AccountPort, SignedInDevice } from "./port";

export interface DevicesProps {
  port: NonNullable<AccountPort["devices"]>;
  online: boolean;
}

export default function Devices({ port, online }: DevicesProps) {
  const { t } = useLanguage();
  const format = useTimeFormat();
  const now = useNow();
  const { state, reload } = useLoad(port.list);
  const [asked, setAsked] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const said = useRef<HTMLParagraphElement>(null);
  const ending = useMutation(port.signOut, (_, id) => {
    const device = state.kind === "ready" ? state.value.find((one) => one.id === id) : null;
    setDone(device?.name ?? "");
    reload();
  });
  useEffect(() => {
    if (done !== null) moveTo(said.current);
  }, [done]);
  if (state.kind === "loading") return <p role="status">{t("account.devices.loading")}</p>;
  if (state.kind === "failed") {
    return (
      <PartFailed text={t("account.devices.failed")} failure={state.failure} onRetry={reload} />
    );
  }
  const when = ({ isThisOne, lastUsedAt }: SignedInDevice) => {
    if (isThisOne) return t("account.devices.now");
    const date = format.isSameDay(lastUsedAt, now)
      ? t("payOnDelivery.today", { time: format.time(lastUsedAt) })
      : format.date(lastUsedAt);
    return t("account.devices.last", { date });
  };
  const isEnding = ending.state.kind === "running";
  const failure = ending.state.kind === "failed" ? ending.state.failure : null;
  return (
    <>
      <p ref={said} role="status" tabIndex={-1} className={done === null ? styles.unsaid : ""}>
        {done === null ? null : t("account.devices.done", { name: done })}
      </p>
      <ul className={styles.devices}>
        {state.value.map((device) => (
          <li key={device.id} className={styles.device}>
            <div className={styles.words}>
              <span className={styles.strong}>
                {device.isThisOne ? t("account.devices.this", { name: device.name }) : device.name}
              </span>
              {device.place ? <span>{device.place}</span> : null}
              <span className={styles.quiet}>{when(device)}</span>
            </div>
            {device.isThisOne ? null : (
              <Button
                disabled={!online || (isEnding && asked !== device.id)}
                loading={isEnding && asked === device.id}
                aria-label={t("account.devices.signOut", { name: device.name })}
                onClick={() => {
                  setAsked(device.id);
                  void ending.run(device.id);
                }}
              >
                {t("action.signOut")}
              </Button>
            )}
          </li>
        ))}
      </ul>
      {failure ? (
        <WriteProblem
          problem={
            failure.isRefusal
              ? { kind: "broken", reference: failure.problem.reference }
              : { kind: "unknown" }
          }
        />
      ) : null}
      <p className={styles.quiet}>{t("account.devices.unknownOne")}</p>
    </>
  );
}
