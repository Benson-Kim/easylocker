"use client";

import { QuestionCircleOutlined, WarningOutlined } from "@ant-design/icons";
import { Button, Checkbox } from "antd";
import { useCallback, useState } from "react";

import { DetailList } from "../../components/DetailList";
import { Notice } from "../../components/Notice";
import { ProblemText } from "../../components/ProblemText";
import { RouteLink } from "../../components/RouteLink";
import { Section } from "../../components/Section";
import { DecisionDialog } from "../../components/staff/DecisionDialog";
import { DecisionNews } from "../../components/staff/DecisionNews";
import { OffWhy } from "../../components/staff/OffWhy";
import { RecordPage } from "../../components/staff/RecordPage";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { isRefusedAs } from "../../components/staff/trouble";
import { useDecision } from "../../components/staff/useDecision";
import { useRecord } from "../../components/staff/useRecord";
import type { Consequence } from "../../components/staff/WillHappen";
import { agoWords, momentWords, shortId } from "../../components/staff/words";
import { useNow } from "../../lib/clock/ClockProvider";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import "../../lib/i18n/deviceWords";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { hasMessage } from "../../lib/i18n/translate";
import { deviceHref, placeHref } from "../../lib/navigation/staffPaths";
import { problemHref, problemTitle } from "../problems/model";
import type { Problem } from "../problems/port";
import { BlockDevice } from "./BlockDevice";
import { DeviceTag } from "./DeviceTag";
import { HoldDevice } from "./HoldDevice";
import {
  blockedWords,
  type DeviceAct,
  deviceName,
  flagWords,
  hasMissing,
  losesItsCodes,
  needsAnother,
  possibleActs,
  silentFor,
  whoseWords,
} from "./model";
import type { Device, DeviceDetails, DevicesPort, DeviceStep } from "./port";

export interface DevicePageProps {
  port: DevicesPort;
  deviceId: string;
}

const ACTS = ["approve", "reject", "hold", "release", "block"] as const satisfies DeviceAct[];
type PlainAct = Exclude<DeviceAct, "block" | "hold">;
const PLAIN_ACTS = ["approve", "reject", "release"] as const satisfies PlainAct[];

function useFacts(device: Device) {
  const messages = useLanguage();
  const { t } = messages;
  const now = useNow();
  const { lastHeardAt, batteryPercent, lastNumber, completeThrough } = device;
  return [
    {
      label: t("problem.device.heard"),
      value: lastHeardAt === null ? t("staff.never") : agoWords(lastHeardAt, now, messages),
    },
    {
      label: t("device.fact.battery"),
      value: batteryPercent === null ? t("staff.notKnown") : `${batteryPercent}%`,
    },
    {
      label: t("device.fact.last"),
      value: lastNumber === 0 ? t("device.fact.last.none") : String(lastNumber),
    },
    {
      label: t("device.fact.missing"),
      value: hasMissing(device)
        ? t("device.fact.missing.some", { first: completeThrough + 1, last: lastNumber })
        : t("device.fact.missing.none"),
    },
  ];
}

function Facts({ device }: { device: DeviceDetails }) {
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  const { isMe, may } = useStaff();
  const { placeId, placeName, keyKept } = device;
  const whose = placeName ?? whoseWords(device, isMe, messages);
  const key = `device.key.${keyKept}`;
  const facts = useFacts(device);
  return (
    <Section title={t("device.facts")}>
      <DetailList
        items={[
          {
            label: t("device.fact.belongs"),
            value:
              placeId !== null && may("locations.read") ? (
                <RouteLink href={placeHref(placeId)} className={styles.link}>
                  {whose}
                </RouteLink>
              ) : (
                whose
              ),
          },
          { label: t("device.fact.paired"), value: momentWords(device.pairedAt, format, messages) },
          ...facts,
          { label: t("devices.version"), value: device.appVersion ?? t("staff.notKnown") },
          { label: t("device.fact.model"), value: device.model ?? t("staff.notKnown") },
          {
            label: t("device.fact.key"),
            value: t(hasMessage(key) ? key : "staff.notKnown"),
          },
        ]}
      />
    </Section>
  );
}

function Problems({ problems }: Pick<DeviceDetails, "problems">) {
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  const { may } = useStaff();
  if (!may("custody_exceptions.read")) return null;
  return (
    <Section title={t("device.problems")}>
      {problems === null ? <p>{t("device.problems.unread")}</p> : null}
      {problems?.items.length === 0 ? <p>{t("device.problems.none")}</p> : null}
      {problems && problems.items.length > 0 ? (
        <ul className={styles.cards}>
          {problems.items.map(({ id, title, raisedAt }) => (
            <li key={id} className={styles.card}>
              <RouteLink href={problemHref(id)} className={styles.link}>
                {problemTitle(title as Pick<Problem, "kind" | "missing">, messages)}
              </RouteLink>
              <span>{momentWords(raisedAt, format, messages)}</span>
            </li>
          ))}
        </ul>
      ) : null}
      {problems?.hasMore ? <OffWhy>{t("device.problems.more")}</OffWhy> : null}
    </Section>
  );
}

function OldDevice({ old }: { old: Device }) {
  const { t } = useLanguage();
  const facts = useFacts(old);
  return (
    <Section title={t("device.old")}>
      <DetailList items={facts} />
      <OffWhy>{t("device.old.wait")}</OffWhy>
      <RouteLink href={deviceHref(old.id)} className={styles.link}>
        {t("device.old.open")}
      </RouteLink>
    </Section>
  );
}

function Blocked({ device }: { device: Device }) {
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  const { blocked } = device;
  if (!blocked) return null;
  return (
    <Section title={t("device.blocked")}>
      <DetailList
        items={[
          { label: t("device.blocked.when"), value: momentWords(blocked.at, format, messages) },
          { label: t("device.blocked.why"), value: blockedWords(device, messages) },
          {
            label: t("device.blocked.trusted"),
            value: blocked.trusted === 0 ? t("staff.none") : String(blocked.trusted),
          },
        ]}
      />
      <p>{t("device.blocked.help")}</p>
    </Section>
  );
}

/** What each step does, as the server does it today. */
function useConsequences(device: Device): Record<PlainAct, Consequence> {
  const { t } = useLanguage();
  const isNewKey = device.replacesId !== null;
  const told = [t("staff.happen.nobody")];
  return {
    approve: {
      changes: [t("device.approve.change"), ...(isNewKey ? [t("device.approve.change.old")] : [])],
      stays: [t("device.approve.stay"), ...(isNewKey ? [t("device.approve.stay.old")] : [])],
      told,
    },
    reject: { changes: [t("device.reject.change")], stays: [t("device.reject.stay")], told },
    release: { changes: [t("device.release.change")], stays: [t("device.release.stay")], told },
  };
}

function useDecisions(
  port: DevicesPort,
  record: ReturnType<typeof useRecord<DeviceDetails>>,
  here: string,
) {
  return {
    approve: useDecision<DeviceStep, unknown>({
      step: `${here}:approve`,
      write: port.approve,
      record,
    }),
    // A device that waits is turned down by blocking it. The server then keeps its own reason.
    reject: useDecision<DeviceStep, unknown>({
      step: `${here}:reject`,
      write: (step, key) => port.block({ ...step, reason: "RETIRED", trusted: null }, key),
      record,
    }),
    hold: useDecision({ step: `${here}:hold`, write: port.hold, record }),
    release: useDecision<DeviceStep, unknown>({
      step: `${here}:release`,
      write: port.release,
      record,
    }),
    block: useDecision({ step: `${here}:block`, write: port.block, record }),
  };
}

interface StepsProps {
  device: DeviceDetails;
  /** The server knows who paired a device. Here that only shows once it refuses. */
  isRefusedAsOwn: boolean;
  onAsk: (act: DeviceAct) => void;
}

function Steps({ device, isRefusedAsOwn, onAsk }: StepsProps) {
  const { t } = useLanguage();
  const { online, may, isMe } = useStaff();
  const { status, userId } = device;
  const isOwn = isMe(userId) || isRefusedAsOwn;
  if (status === "revoked") return null;
  if (!may("devices.manage")) return <OffWhy>{t("device.noRight")}</OffWhy>;
  const needsOther = needsAnother(device, isMe);
  const possible = possibleActs(device, isOwn || needsOther);
  const button = (act: DeviceAct) =>
    possible.includes(act) ? (
      <Button
        key={act}
        type={act === "approve" || act === "release" ? "primary" : "default"}
        disabled={!online}
        onClick={() => onAsk(act)}
      >
        {t(`device.${act}`)}
      </Button>
    ) : null;
  const offline = online ? null : (
    <OffWhy>{t("device.offline", { id: shortId(device.id) })}</OffWhy>
  );
  if (status === "registered") {
    return (
      <Section title={t("device.wait.title")}>
        <p>{t(device.replacesId ? "device.wait.replaces" : "device.wait.more")}</p>
        {device.old === "unread" ? <OffWhy>{t("device.old.unread")}</OffWhy> : null}
        <OffWhy>{t(isOwn ? "device.wait.own" : "device.wait.who")}</OffWhy>
        <div className={styles.actions}>
          {button("approve")}
          {button("reject")}
        </div>
        {offline}
      </Section>
    );
  }
  return (
    <>
      {status === "suspended" ? (
        <Section title={t("device.back")}>
          <p>{t("device.back.help")}</p>
          {isOwn ? <OffWhy>{t("device.wait.own")}</OffWhy> : null}
          {needsOther ? <OffWhy>{t("device.back.elsewho")}</OffWhy> : null}
          <div className={styles.actions}>{button("release")}</div>
        </Section>
      ) : null}
      <Section title={t("device.stop")}>
        {status === "active" ? <p>{t("device.stop.help")}</p> : null}
        <div className={styles.actions}>
          {button("hold")}
          {button("block")}
        </div>
        {offline}
      </Section>
    </>
  );
}

function OnHold({ device }: { device: Device }) {
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  const { isMe } = useStaff();
  const { held, userId } = device;
  const codes =
    held && losesItsCodes(held.reason) ? "device.hold.codes.end" : "device.hold.codes.stay";
  return (
    <Section title={t("device.held.title")}>
      {held ? (
        <DetailList
          items={[
            { label: t("device.held.since"), value: momentWords(held.at, format, messages) },
            { label: t("device.blocked.why"), value: t(`device.hold.reason.${held.reason}`) },
            { label: t("device.hold.note"), value: held.note || t("staff.notKnown") },
            {
              label: t("device.held.by"),
              value: t(
                held.by === null
                  ? "device.held.byServer"
                  : isMe(held.by)
                    ? "staff.you"
                    : "staff.colleague",
              ),
            },
          ]}
        />
      ) : null}
      <OffWhy>{t("device.hold.change")}</OffWhy>
      <OffWhy>{t(codes)}</OffWhy>
      <OffWhy>{t("device.hold.stay2")}</OffWhy>
      {userId === null ? null : <OffWhy>{t("device.held.hear")}</OffWhy>}
    </Section>
  );
}

export function DevicePage({ port, deviceId }: DevicePageProps) {
  const { online, onLoaded } = useStaff();
  const load = useCallback((signal: AbortSignal) => port.load(deviceId, signal), [port, deviceId]);
  const record = useRecord<DeviceDetails>({ load, online, onLoaded });
  const messages = useLanguage();
  const { t } = messages;
  return (
    <RecordPage
      record={record}
      name={t("devices.device")}
      back={{ href: "/devices", label: t("nav.devices") }}
      head={(device) => ({
        title: deviceName(device, messages),
        tag: <DeviceTag status={device.status} />,
        detail: null,
      })}
    >
      {(device) => <Shown device={device} port={port} record={record} />}
    </RecordPage>
  );
}

interface ShownProps {
  device: DeviceDetails;
  port: DevicesPort;
  record: ReturnType<typeof useRecord<DeviceDetails>>;
}

function Shown({ device, port, record }: ShownProps) {
  const messages = useLanguage();
  const { t } = messages;
  const now = useNow();
  const decisions = useDecisions(port, record, `device:${device.id}`);
  const consequences = useConsequences(device);
  const [hasSpoken, setHasSpoken] = useState(false);
  const [isMissing, setIsMissing] = useState(false);
  const { status, version, flag, old } = device;
  const silence = silentFor(device, now, messages);
  const ask = (act: DeviceAct) => {
    setHasSpoken(false);
    setIsMissing(false);
    decisions[act].open();
  };
  const send = (act: PlainAct) => {
    const isAsked = act === "approve" || act === "release";
    setIsMissing(isAsked && !hasSpoken);
    if (!isAsked || hasSpoken) decisions[act].send({ deviceId: device.id, version });
  };
  return (
    <>
      {ACTS.map((act) => (
        <DecisionNews
          key={act}
          decision={decisions[act]}
          done={{ title: t(`device.${act}.done.title`), body: t(`device.${act}.done.body`) }}
        />
      ))}
      {flag !== null && status !== "revoked" ? (
        <Notice
          tone="attention"
          Icon={WarningOutlined}
          title={flagWords(flag, messages)}
          body={t("device.flag.help")}
        />
      ) : null}
      {silence !== null ? (
        <Notice
          tone="unknown"
          Icon={QuestionCircleOutlined}
          title={t("device.silent.title", { age: silence })}
          body={t("device.silent.body")}
        />
      ) : null}
      <div className={styles.columns}>
        <div className={styles.main}>
          <Blocked device={device} />
          {status === "suspended" ? <OnHold device={device} /> : null}
          {old !== null && old !== "unread" ? <OldDevice old={old} /> : null}
          <Problems problems={device.problems} />
          <Facts device={device} />
        </div>
        <div className={styles.aside}>
          <Steps
            device={device}
            isRefusedAsOwn={ACTS.some((act) => isRefusedAs(decisions[act].problem, "own_device"))}
            onAsk={ask}
          />
        </div>
      </div>
      {PLAIN_ACTS.map((act) => (
        <DecisionDialog
          key={act}
          decision={decisions[act]}
          title={t(`device.${act}.title`)}
          consequence={consequences[act]}
          safe={t(`device.${act}.safe`)}
          confirm={t(`device.${act}`)}
          isDangerous={act === "reject"}
          onConfirm={() => send(act)}
        >
          {act === "approve" || act === "release" ? (
            <div>
              <Checkbox
                className={styles.option ?? ""}
                checked={hasSpoken}
                onChange={(event) => {
                  setHasSpoken(event.target.checked);
                  setIsMissing(false);
                }}
              >
                <span className={styles.strong}>{t("device.checked")}</span>
              </Checkbox>
              {isMissing ? <ProblemText>{t("device.checked.needed")}</ProblemText> : null}
            </div>
          ) : null}
        </DecisionDialog>
      ))}
      <HoldDevice device={device} decision={decisions.hold} />
      <BlockDevice device={device} decision={decisions.block} />
    </>
  );
}
