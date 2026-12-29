import { useText } from "../i18n/translate";
import { Button, Card, Facts, Notice, Points, Row, Words } from "../ui/basics";
import { Result, Screen } from "../ui/field";
import type { IconName } from "../ui/icons";
import { AsOfTime, CallSupport, Fetched, inGroups, useWhen } from "../ui/parts";
import type { Tone } from "../theme/tokens";
import type { Answer } from "../work/answer";
import type { KeptVisit, VisitTerms } from "../work/ports";
import { reasonWords } from "./waiting";

const LOOKS: Readonly<Record<KeptVisit["pay"], { readonly tone: Tone; readonly icon: IconName }>> =
  {
    DUE: { tone: "done", icon: "tick" },
    LOOK: { tone: "unknown", icon: "question" },
    NOT_DUE: { tone: "attention", icon: "dash" },
    WITH_STOP: { tone: "neutral", icon: "box" },
    WITH_ANOTHER: { tone: "neutral", icon: "again" },
  };

const whatHappened = {
  ...reasonWords,
  PAYMENT_NOT_ANSWERED: "reason.payment",
  LEFT_EARLY: "reason.leftEarly",
  OTHER: "reason.other",
} as const satisfies Record<KeptVisit["reason"], string>;

function useNumber() {
  const { t } = useText();
  return (number: string | null) =>
    number === null ? t("parcel.unknownNumber") : inGroups(number);
}

/** What a rider argues about. The record and what it means for the pay stand on one page. */
export function MyVisits(props: {
  readonly visits: Answer<readonly KeptVisit[]> | null;
  readonly most: number;
  readonly waiting: number;
  readonly numberOf: (parcelId: string) => string | null;
  readonly onOpen: (visit: KeptVisit) => void;
  readonly onRetry: () => unknown;
  readonly onBack: () => void;
}) {
  const { t, count } = useText();
  const when = useWhen();
  const said = useNumber();
  const { visits, waiting } = props;
  return (
    <Screen title={t("visits.title")} onBack={props.onBack}>
      <Words>{t("visits.what")}</Words>
      {waiting > 0 && (
        <Notice tone="attention" icon="upload" title={count("end.waiting", waiting)}>
          {t("visits.notSent.line")}
        </Notice>
      )}
      <Fetched answer={visits} missing={t("visits.missing")} onRetry={props.onRetry}>
        {(list) => (
          <>
            {visits?.state === "OK" && <AsOfTime atMs={visits.asOfMs} />}
            {list.length === 0 && (
              <Notice tone="neutral" icon="info" title={t("visits.none")}>
                {t("visits.none.line")}
              </Notice>
            )}
            {list.map((visit) => (
              <Row
                key={visit.id}
                icon={LOOKS[visit.pay].icon}
                title={t(`visit.${visit.pay}`)}
                line={`${when(visit.endedAtMs)}. ${t(whatHappened[visit.reason])}`}
                onPress={() => props.onOpen(visit)}
              >
                <Words>{said(props.numberOf(visit.parcelId))}</Words>
              </Row>
            ))}
            {list.length >= props.most && <Words>{t("visits.latest", { n: list.length })}</Words>}
          </>
        )}
      </Fetched>
      <CallSupport kind="link" />
    </Screen>
  );
}

export function OneVisit(props: {
  readonly visit: KeptVisit;
  readonly number: string | null;
  readonly terms: VisitTerms;
  /** Null when it is older than what this phone has. */
  readonly onCounted: (() => void) | null;
  readonly onBack: () => void;
}) {
  const { t, times } = useText();
  const when = useWhen();
  const said = useNumber();
  const { visit, terms } = props;
  const known = (value: string | null) => value ?? t("visit.unknown");
  const { waitedMs, calls, distanceM, arrivedAtMs, decidedAtMs, decidedBecause } = visit;
  const asked = askedFor(visit, terms);
  return (
    <Screen
      title={t("visit.title")}
      step={said(props.number)}
      onBack={props.onBack}
      footer={<CallSupport />}
    >
      <Result
        {...LOOKS[visit.pay]}
        title={t(`visit.${visit.pay}`)}
        line={t(`visit.${visit.pay}.line`)}
      />
      {props.onCounted !== null && (
        <Button kind="second" label={t("visit.open")} onPress={props.onCounted} />
      )}
      {decidedAtMs !== null && (
        <Notice
          tone="neutral"
          icon="person"
          title={t("visit.decided", { time: when(decidedAtMs) })}
        >
          {decidedBecause}
        </Notice>
      )}
      {visit.missing.length > 0 && (
        <Card title={t("visit.why")}>
          <Points
            icon="dash"
            items={visit.missing.map((missing) => t(`visit.missing.${missing}`))}
          />
        </Card>
      )}
      <Card title={t("visit.record")}>
        <Facts
          rows={[
            [t("visit.reason"), t(whatHappened[visit.reason])],
            [t("check.arrived"), known(arrivedAtMs === null ? null : when(arrivedAtMs))],
            [t("visit.ended"), when(visit.endedAtMs)],
            [t("check.waited"), known(waitedMs === null ? null : times.length(waitedMs))],
            [t("check.calls"), known(calls === null ? null : String(calls))],
            [
              t("check.position"),
              known(distanceM === null ? null : t("here.metres", { n: distanceM })),
            ],
          ]}
        />
      </Card>
      {asked !== null && (
        <Card title={t("visit.asked")}>
          <Facts
            rows={[
              asked.waitMs === null ? null : [t("visit.asked.wait"), times.length(asked.waitMs)],
              asked.calls === null ? null : [t("check.calls"), String(asked.calls)],
              asked.nearM === null
                ? null
                : [t("visit.asked.near"), t("visit.asked.within", { n: asked.nearM })],
            ]}
          />
        </Card>
      )}
      <Words>{t("visit.wrong")}</Words>
    </Screen>
  );
}

/** Only what this visit lacked. The numbers may have changed since, so they are called today's. */
function askedFor({ missing, reason }: KeptVisit, terms: VisitTerms) {
  const lacks = (...what: readonly KeptVisit["missing"][number][]) =>
    what.some((one) => missing.includes(one));
  if (!lacks("WAIT", "LEFT_EARLY", "CALLS", "FAR")) return null;
  const isMoney = reason === "PAYMENT_NOT_ANSWERED";
  const needsAll = reason === "NOT_ANSWERING" || reason === "NOT_FOUND";
  return {
    waitMs: lacks("WAIT", "LEFT_EARLY") ? (isMoney ? terms.sellerAnswerMs : terms.waitMs) : null,
    calls: lacks("CALLS") ? (needsAll ? terms.calls : Math.min(1, terms.calls)) : null,
    nearM: lacks("FAR") ? terms.nearM : null,
  };
}
