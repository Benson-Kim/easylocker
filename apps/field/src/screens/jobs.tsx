import { type ReactNode, useState } from "react";

import { useText } from "../i18n/translate";
import {
  Button,
  Card,
  Choice,
  Facts,
  Notice,
  Pair,
  Points,
  Row,
  Segments,
  Words,
} from "../ui/basics";
import { Result, Screen } from "../ui/field";
import { AsOfTime, CallSupport, Fetched, inGroups, Quote, useWhen } from "../ui/parts";
import { Shell } from "../ui/shell";
import type { Answer } from "../work/answer";
import type { DeclineReason, Job, Offer, Work } from "../work/ports";
import type { Visit } from "../work/visits";
import { firstName } from "./handover";

export function JobList(props: {
  readonly work: Answer<Work> | null;
  readonly trips?: ReactNode;
  readonly start?: "MINE" | "OFFERS";
  readonly onOpen: (job: Job) => void;
  readonly onOffer: (offer: Offer) => void;
  readonly onRetry: () => unknown;
}) {
  const { t } = useText();
  const when = useWhen();
  const [side, setSide] = useState(props.start ?? "MINE");
  return (
    <Screen title={t("tab.jobs")} tab="jobs">
      <Words kind="heading" isHeading>
        {t("tab.jobs")}
      </Words>
      <Fetched answer={props.work} missing={t("jobs.missing")} onRetry={props.onRetry}>
        {({ jobs, offers, blocked }) => (
          <>
            {props.work?.state === "OK" && <AsOfTime atMs={props.work.asOfMs} />}
            {blocked !== null && <Blocked paper={blocked.paper} since={when(blocked.sinceMs)} />}
            <Segments
              value={side}
              onChange={setSide}
              options={[
                { value: "MINE", label: t("jobs.mine", { n: jobs.length }) },
                { value: "OFFERS", label: t("jobs.offers", { n: offers.length }) },
              ]}
            />
            {side === "MINE" && props.trips}
            {side === "MINE" &&
              jobs.map((job) => (
                <Row
                  key={job.id}
                  icon={job.kind === "COLLECT" ? "box" : "send"}
                  title={t(job.kind === "COLLECT" ? "job.collectFrom" : "job.deliverTo", {
                    name: job.person,
                  })}
                  line={[
                    job.place.name,
                    job.byMs === null ? null : t("job.by", { time: when(job.byMs) }),
                  ]
                    .filter((part) => part !== null)
                    .join(". ")}
                  onPress={() => props.onOpen(job)}
                />
              ))}
            {side === "MINE" && jobs.length === 0 && (
              <Notice tone="neutral" icon="info" title={t("jobs.none")}>
                {t("jobs.none.line")}
              </Notice>
            )}
            {side === "OFFERS" &&
              offers.map((offer) => (
                <Row
                  key={offer.id}
                  icon="send"
                  title={offer.job.place.name}
                  line={[offer.pay, t("offer.answerBy", { time: when(offer.answerByMs) })]
                    .filter((part) => part !== null)
                    .join(". ")}
                  onPress={() => props.onOffer(offer)}
                />
              ))}
            {side === "OFFERS" && offers.length === 0 && (
              <Notice tone="neutral" icon="info" title={t("offers.none")} />
            )}
            {side === "OFFERS" && <Words>{t("offers.noHarm")}</Words>}
          </>
        )}
      </Fetched>
    </Screen>
  );
}

export function Blocked(props: { readonly paper: string; readonly since: string }) {
  const { t } = useText();
  return (
    <Notice tone="attention" icon="attention" title={t("blocked.title")}>
      {t("blocked.line", { paper: props.paper, since: props.since })}
    </Notice>
  );
}

export type OfferState =
  "OPEN" | "ASKING" | "YOURS" | "TAKEN" | "TOO_LATE" | "UNKNOWN" | "NO_NETWORK";

export function OneOffer(props: {
  readonly offer: Offer;
  readonly state: OfferState;
  readonly seenAtMs: number;
  readonly onTake: () => unknown;
  readonly onDecline: () => unknown;
  readonly onJob: () => void;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const when = useWhen();
  const { offer, state } = props;
  const { job } = offer;
  if (state === "YOURS") {
    return (
      <Screen
        title={t("offer.title")}
        footer={
          <>
            <Button label={t("offer.show")} onPress={props.onJob} />
            <Button kind="second" label={t("offer.back")} onPress={props.onBack} />
          </>
        }
      >
        <Result
          tone="done"
          icon="right"
          title={t("offer.yours")}
          line={t("offer.collectAt", { place: offer.from })}
        />
        {offer.pay !== null && (
          <Card>
            <Facts rows={[[t("offer.get"), offer.pay]]} />
          </Card>
        )}
      </Screen>
    );
  }
  if (state === "TAKEN" || state === "TOO_LATE") {
    return (
      <Screen
        title={t("offer.title")}
        footer={<Button label={t("offer.others")} onPress={props.onBack} />}
      >
        <Result
          tone="neutral"
          icon={state === "TAKEN" ? "forbidden" : "hourglass"}
          title={t(state === "TAKEN" ? "offer.gone" : "offer.late")}
          line={
            state === "TAKEN"
              ? t("offer.gone.line")
              : t("offer.late.line", { time: when(offer.answerByMs) })
          }
        />
        <Words>{t("offer.noHarm")}</Words>
      </Screen>
    );
  }
  if (state === "UNKNOWN") {
    return (
      <Screen
        title={t("offer.title")}
        onBack={props.onBack}
        footer={<Button icon="again" label={t("offer.askAgain")} onPress={props.onTake} />}
      >
        <Result
          tone="unknown"
          icon="question"
          title={t("offer.unknown")}
          line={t("offer.unknown.line")}
        />
      </Screen>
    );
  }
  const isOffline = state === "NO_NETWORK";
  return (
    <Screen
      title={t(offer.isGiven ? "offer.given.title" : "offer.title")}
      step={t("offer.answerBy", { time: when(offer.answerByMs) })}
      onBack={props.onBack}
      footer={
        <>
          <Button
            icon={isOffline ? "again" : "tick"}
            label={t(isOffline ? "again" : offer.isGiven ? "ok" : "offer.take")}
            onPress={props.onTake}
          />
          <Button
            kind="second"
            label={t(offer.isGiven ? "offer.cannot" : "offer.no")}
            onPress={props.onDecline}
          />
        </>
      }
    >
      {isOffline && (
        <Notice tone="unknown" icon="question" title={t("offer.offline")} isAnnounced>
          {t("offer.offline.line", { time: when(props.seenAtMs) })}
        </Notice>
      )}
      <Card
        title={t(job.kind === "COLLECT" ? "offer.collect" : "offer.deliver", {
          n: job.parcels.length,
        })}
      >
        <Facts
          rows={[
            [t("offer.from"), offer.from],
            [t("offer.to"), job.place.name],
            job.parcels[0]?.booked ? [t("offer.size"), job.parcels[0].booked.name] : null,
            offer.distanceKm === null
              ? null
              : [t("offer.distance"), t("offer.km", { n: offer.distanceKm })],
            job.byMs === null ? null : [t("bringBy"), when(job.byMs)],
          ]}
        />
      </Card>
      <Card title={t("offer.get")}>
        {offer.pay === null ? (
          <Words>{t("offer.shift")}</Words>
        ) : (
          <Facts
            rows={[
              [t("offer.ifDelivered"), offer.pay],
              [t("offer.ifNobody"), offer.payWhenNobodyAnswers ?? t("offer.askSupport")],
            ]}
          />
        )}
      </Card>
      {job.payToSeller !== null && (
        <Notice tone="neutral" icon="info" title={t("offer.buyerPays")}>
          {t("offer.buyerPays.line", { amount: job.payToSeller.amount })}
        </Notice>
      )}
      {offer.isGiven && (
        <Notice tone="neutral" icon="info" title={t("offer.given")}>
          {t("offer.given.line")}
        </Notice>
      )}
    </Screen>
  );
}

const reasons = [
  "VEHICLE",
  "ILL",
  "TOO_FAR",
  "DOES_NOT_FIT",
  "OTHER",
] as const satisfies readonly DeclineReason[];

export function GiveJobBack(props: {
  readonly holdsParcel: boolean;
  readonly onGiveBack: (reason: DeclineReason) => unknown;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const [reason, setReason] = useState<DeclineReason | null>(null);
  return (
    <Screen
      title={t("giveBack.title")}
      onBack={props.onBack}
      footer={
        <Button
          label={t("giveBack.do")}
          isDisabled={reason === null}
          onPress={() => reason && props.onGiveBack(reason)}
        />
      }
    >
      <Words kind="heading" isHeading>
        {t("giveBack.why")}
      </Words>
      <Choice
        value={reason}
        onChange={setReason}
        options={reasons.map((value) => ({ value, label: t(`giveBack.${value}`) }))}
      />
      {props.holdsParcel && (
        <Notice tone="attention" icon="box" title={t("giveBack.holding")}>
          {t("giveBack.holding.line")}
        </Notice>
      )}
    </Screen>
  );
}

export function JobDetail(props: {
  readonly job: Job;
  readonly asOfMs: number;
  readonly isOnline: boolean;
  readonly isStillHere: boolean;
  readonly onMap: () => unknown;
  readonly onCall: () => unknown;
  readonly onArrived: () => unknown;
  readonly onTheyAreHere: () => unknown;
  readonly onGiveBack: () => void;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const when = useWhen();
  const { job } = props;
  const { place, change } = job;
  const name = firstName(job.person) ?? "";
  const title = t(job.kind === "COLLECT" ? "job.collect" : "job.deliver");
  if (change?.kind === "CANCELLED") {
    return (
      <Screen
        title={title}
        onBack={props.onBack}
        footer={<Button label={t("ok")} onPress={props.onBack} />}
      >
        <Result
          tone="failed"
          icon="turnBack"
          title={t("job.cancelled")}
          line={t("keep.ended.line", { time: when(change.atMs) })}
        />
        <Card>
          <Facts
            rows={[
              [t("job.youHold"), t(props.isStillHere ? "yes" : "no")],
              props.isStillHere ? [t("takeItTo"), change.takeTo] : null,
            ]}
          />
        </Card>
      </Screen>
    );
  }
  if (change?.kind === "MOVED") {
    return (
      <Screen
        title={title}
        onBack={props.onBack}
        footer={
          <>
            <Button
              icon="pin"
              label={t("job.takeThere", { place: change.to.name })}
              onPress={props.onMap}
            />
            <Button
              kind="second"
              label={t("job.hereNow", { name })}
              onPress={props.onTheyAreHere}
            />
          </>
        }
      >
        <Notice tone="attention" icon="pin" title={t("job.moved")}>
          {t("job.moved.line", { name, time: when(change.atMs) })}
        </Notice>
        <Card>
          <Facts
            rows={[
              [t("job.was"), place.name],
              [t("job.now"), change.to.name],
            ]}
          />
        </Card>
        <Notice tone="neutral" icon="info" title={t("job.inFront", { name })}>
          {t("job.inFront.line")}
        </Notice>
      </Screen>
    );
  }
  return (
    <Screen
      title={title}
      step={job.byMs === null ? null : t("job.by", { time: when(job.byMs) })}
      onBack={props.onBack}
      footer={
        <>
          <Button icon="pin" label={t("job.arrived")} onPress={props.onArrived} />
          <Button
            kind="second"
            icon="phone"
            label={t("call.name", { name })}
            onPress={props.onCall}
          />
        </>
      }
    >
      <Words kind="heading" isHeading>
        {job.person}
      </Words>
      {!props.isOnline && <AsOfTime atMs={props.asOfMs} />}
      <Card title={t("job.place")}>
        <Words kind="strong">{place.name}</Words>
        {place.directions !== null && <Words>{place.directions}</Words>}
        <Words>
          {place.pin === null
            ? t("job.noPin")
            : place.pin.checkedBy === null
              ? t("job.pinUnchecked")
              : t("job.pinChecked", { name: place.pin.checkedBy })}
        </Words>
        {place.pin !== null && (
          <Button kind="second" icon="pin" label={t("job.map")} onPress={props.onMap} />
        )}
        {!props.isOnline && <Words>{t("job.mapOffline")}</Words>}
      </Card>
      {job.kind === "COLLECT" ? (
        <Card title={t("collect.here", { n: job.parcels.length })}>
          <Points
            icon="box"
            items={job.parcels.map(({ trackingNumber, booked }) =>
              [inGroups(trackingNumber), booked?.name].filter(Boolean).join(". "),
            )}
          />
        </Card>
      ) : (
        <Card title={t("job.parcel")}>
          <Facts
            rows={[
              ...job.parcels.map(({ trackingNumber }): [string, string] => [
                t("parcel.number"),
                inGroups(trackingNumber),
              ]),
              job.parcels[0]?.booked ? [t("offer.size"), job.parcels[0].booked.name] : null,
              job.parcels[0]?.contents ? [t("job.inside"), job.parcels[0].contents] : null,
              job.payToSeller === null ? null : [t("job.paysSeller"), job.payToSeller.amount],
            ]}
          />
        </Card>
      )}
      <Button kind="link" label={t("giveBack.title")} onPress={props.onGiveBack} />
    </Screen>
  );
}

export function CallHidden(props: {
  readonly name: string;
  readonly number: "HIDDEN" | "SUPPORT" | "NO_NETWORK";
  readonly onCall: () => unknown;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const { name, number } = props;
  return (
    <Screen
      title={t("call.name", { name })}
      onBack={props.onBack}
      footer={
        <Button
          icon="phone"
          label={number === "HIDDEN" ? t("call.name", { name }) : t("call.throughSupport")}
          onPress={props.onCall}
        />
      }
    >
      <Notice
        tone="neutral"
        icon="lock"
        title={t(number === "HIDDEN" ? "call.hidden" : "call.support")}
      >
        {number === "HIDDEN" ? t("call.hidden.line") : t("call.support.line")}
      </Notice>
      <Notice tone="neutral" icon="info" title={t("call.recorded")}>
        {t("call.recorded.line")}
      </Notice>
    </Screen>
  );
}

export const FAR_M = 500;

/** Where the phone thinks it is, in words that the record can keep. */
export function useWhere() {
  const { t } = useText();
  return (visit: Pick<Visit, "position" | "distanceM"> | null) =>
    visit === null || visit.position === null
      ? t("here.noPosition.line")
      : visit.distanceM === null
        ? t("here.noPin")
        : t("here.metres", { n: visit.distanceM });
}

export function Here(props: {
  readonly job: Pick<Job, "kind" | "person"> | null;
  readonly visit: Visit;
  readonly opensAtMs: number | null;
  readonly onStart: () => void;
  readonly onUndo: () => unknown;
}) {
  const { t, times } = useText();
  const { now } = Shell.use();
  const { visit, job, opensAtMs } = props;
  const { distanceM } = visit;
  const isFar = distanceM !== null && distanceM > FAR_M;
  const isEarly = opensAtMs !== null && opensAtMs > now();
  const where =
    visit.position === null
      ? t("here.noPosition")
      : distanceM === null
        ? t("here.noPin")
        : t("here.metres", { n: distanceM });
  return (
    <Screen
      title={t("here.title")}
      footer={
        <>
          <Button
            label={t(
              job?.kind === "COLLECT" ? "here.startCollect" : isFar ? "here.sure" : "here.start",
            )}
            onPress={props.onStart}
          />
          <Button kind="second" label={t("here.undo")} onPress={props.onUndo} />
        </>
      }
    >
      <Result
        tone={isFar ? "attention" : "sent"}
        icon="pin"
        title={isEarly ? t("here.opens", { time: times.clock(opensAtMs) }) : t("here.you")}
        line={`${times.clock(visit.arrivedAtMs)}. ${where}`}
      />
      <Words kind="strong">{t("here.onPhone")}</Words>
      {visit.position === null && <Words>{t("here.noPosition.line")}</Words>}
      {isFar && (
        <Notice tone="attention" icon="attention" title={t("here.far")}>
          {t("here.far.line")}
        </Notice>
      )}
      {job !== null && <Words>{job.person}</Words>}
      <Words>{t("here.clock")}</Words>
    </Screen>
  );
}

export function NextStop(props: {
  readonly job: Job;
  readonly waitingOffers: number;
  readonly onArrived: () => unknown;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  const { job } = props;
  return (
    <Screen
      title={t("riding.title")}
      onBack={props.onBack}
      footer={
        <Pair>
          <Button icon="pin" label={t("job.arrived")} onPress={props.onArrived} />
        </Pair>
      }
    >
      <Words kind="number">{job.place.name}</Words>
      {job.place.directions !== null && <Words kind="say">{job.place.directions}</Words>}
      {props.waitingOffers > 0 && (
        <Notice tone="neutral" icon="bell" title={t("riding.offers", { n: props.waitingOffers })}>
          {t("riding.offers.line")}
        </Notice>
      )}
      <Words kind="strong">{t("riding.stop")}</Words>
    </Screen>
  );
}

export function NotAvailable(props: {
  readonly title: string;
  readonly line: string;
  readonly reference?: string | null;
  readonly onBack: () => void;
}) {
  const { t } = useText();
  return (
    <Screen title={props.title} onBack={props.onBack} footer={<CallSupport />}>
      <Notice tone="neutral" icon="info" title={t("fetch.notAvailable")}>
        {props.line}
      </Notice>
      {props.reference !== undefined && <Quote reference={props.reference} />}
    </Screen>
  );
}
