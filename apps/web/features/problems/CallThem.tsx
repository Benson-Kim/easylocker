"use client";

import { PhoneOutlined } from "@ant-design/icons";
import { Button } from "antd";
import { useCallback, useEffect, useRef } from "react";

import { RouteLink } from "../../components/RouteLink";
import { Section } from "../../components/Section";
import { Refused } from "../../components/staff/AskedPhone";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { type Asked, useAsked } from "../../components/staff/useAsked";
import { StatusTag } from "../../components/StatusTag";
import { formatPhone } from "../../lib/format/phone";
import { formatTrackingNumber } from "../../lib/format/values";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { MessageKey } from "../../lib/i18n/translate";
import type { ProblemDetails, ProblemsPort } from "./port";

export interface CallThemProps {
  port: ProblemsPort;
  problem: ProblemDetails;
}

function State({ state, words }: { state: Asked<unknown>; words: Record<StateWord, MessageKey> }) {
  const { t } = useLanguage();
  return (
    <p className={styles.quiet} role="status">
      {state.kind === "waiting" ? (
        <Refused wait={state.wait} />
      ) : (
        t(
          state.kind === "known"
            ? words.known
            : state.kind !== "failed"
              ? words.before
              : state.because === "notFound"
                ? words.gone
                : words.failed,
        )
      )}
    </p>
  );
}
type StateWord = "before" | "known" | "failed" | "gone";

/** The button that was pressed goes away, and the reading goes on at the title of what came. */
function useTitleOnce(isKnown: boolean) {
  const title = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    if (isKnown) title.current?.focus();
  }, [isKnown]);
  return title;
}

/** For a rider who fell silent. The numbers are private, so they come only on a press. */
export function WhomToCall({ port, problem: { id } }: CallThemProps) {
  const { t } = useLanguage();
  const { online } = useStaff();
  const { state, ask } = useAsked(
    useCallback((signal: AbortSignal) => port.whomToCall(id, signal), [port, id]),
  );
  const title = useTitleOnce(state.kind === "known");
  return (
    <Section title={t("calls.whom")} headingRef={title}>
      {state.kind === "known" ? (
        <>
          <ol className={styles.cards}>
            {state.value.map(({ who, name, phone }) => (
              <li key={who} className={styles.card}>
                <span className={styles.quiet}>{t(`calls.who.${who}`)}</span>
                {name ? <span className={styles.strong}>{name}</span> : null}
                {phone ? (
                  <Button href={`tel:${phone}`} icon={<PhoneOutlined aria-hidden />}>
                    {formatPhone(phone)}
                  </Button>
                ) : (
                  <span>{t("calls.noNumber")}</span>
                )}
              </li>
            ))}
          </ol>
          <p>{t("calls.why")}</p>
        </>
      ) : (
        <Button
          type="primary"
          loading={state.kind === "asking"}
          disabled={!online}
          onClick={() => void ask()}
        >
          {t("calls.show")}
        </Button>
      )}
      <State
        state={state}
        words={{
          before: "calls.willBeRecorded",
          known: "calls.recorded",
          failed: "calls.failed",
          gone: "calls.gone",
        }}
      />
    </Section>
  );
}

/** What somebody has by the record. Every parcel named here counts for whoever asks. */
export function TheirParcels({
  port,
  personId,
}: Pick<CallThemProps, "port"> & { personId: string }) {
  const { t } = useLanguage();
  const { online } = useStaff();
  const { state, ask } = useAsked(
    useCallback((signal: AbortSignal) => port.parcelsOf(personId, signal), [port, personId]),
  );
  const title = useTitleOnce(state.kind === "known");
  return (
    <Section title={t("calls.parcels")} headingRef={title}>
      {state.kind === "known" ? (
        <>
          {state.value.parcels.length === 0 ? <p>{t("calls.parcels.none")}</p> : null}
          <ul className={styles.cards}>
            {state.value.parcels.map(({ id, trackingNumber, status }) => (
              <li key={id} className={styles.line}>
                <RouteLink href={`/parcels/${encodeURIComponent(id)}`} className={styles.link}>
                  {formatTrackingNumber(trackingNumber)}
                </RouteLink>
                <StatusTag domain="parcel" code={status} />
              </li>
            ))}
          </ul>
          {state.value.hasMore ? <p>{t("calls.parcels.more")}</p> : null}
        </>
      ) : (
        <>
          <Button loading={state.kind === "asking"} disabled={!online} onClick={() => void ask()}>
            {t("calls.parcels.show")}
          </Button>
          <State
            state={state}
            words={{
              before: "calls.parcels.count",
              known: "calls.parcels.count",
              failed: "calls.parcels.failed",
              gone: "calls.parcels.failed",
            }}
          />
        </>
      )}
    </Section>
  );
}
