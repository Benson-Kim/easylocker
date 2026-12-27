import { useText } from "../i18n/translate";
import { CAME_BACK, type StopNow, type TripNews, type TripNow } from "../rider/trips";
import type { KnownParcel } from "../server/fetchCodes";
import type { Tone } from "../theme/tokens";
import { Button, Card, Facts, Notice, Points, Row, Tag, Words } from "../ui/basics";
import { Screen } from "../ui/field";
import type { IconName } from "../ui/icons";
import { CallSupport, inGroups, useWhen } from "../ui/parts";
import { ending } from "./handover";

const OPEN: ReadonlySet<StopNow["state"]> = new Set(["OPEN"]);
const stopsLeft = ({ stops }: TripNow) => stops.filter(({ state }) => OPEN.has(state)).length;

function useTripWords() {
  const { t, count } = useText();
  const when = useWhen();
  return {
    size: (trip: TripNow) =>
      `${count("trip.parcels", trip.parcels)}, ${count("trip.stops", trip.stops.length)}`,
    from: ({ from, leaveByMs }: TripNow) =>
      leaveByMs === null
        ? t("trip.from", { place: from })
        : t("trip.fromBy", { place: from, time: when(leaveByMs) }),
  };
}

const fits = {
  FITS: { tone: "done", icon: "right" },
  TIGHT: { tone: "attention", icon: "box" },
  TOO_MUCH: { tone: "attention", icon: "attention" },
} as const satisfies Record<string, { tone: Tone; icon: IconName }>;

/** What the plan says about the box. Without a plan the rider is asked to look, and told so. */
function Fit(props: { readonly fit: TripNow["fit"] }) {
  const { t } = useText();
  const { fit } = props;
  if (fit === null) {
    return (
      <Notice tone="neutral" icon="box" title={t("trip.fit.unknown")}>
        {t("trip.fit.unknown.line")}
      </Notice>
    );
  }
  return (
    <Notice {...fits[fit]} title={t(`trip.fit.${fit}`)}>
      {fit === "TOO_MUCH" ? t("trip.fit.TOO_MUCH.line") : undefined}
    </Notice>
  );
}

/** On Today: the trip that is being ridden, and the one after it, from the first minute on. */
export function TripsToday(props: {
  readonly trips: readonly TripNow[];
  readonly current: TripNow | null;
  readonly next: TripNow | null;
  readonly leftOver: number;
  readonly onTrip: (trip: TripNow) => void;
  readonly onHub: () => void;
}) {
  const { t, count } = useText();
  const words = useTripWords();
  const { trips, current, next, leftOver } = props;
  const isAtHub = current === null && (next !== null || leftOver > 0);
  return (
    <>
      {current && (
        <Row
          isStrong
          icon="vehicle"
          title={t("trip.now", { n: current.number, of: trips.length })}
          line={count("trip.stopsLeft", stopsLeft(current))}
          onPress={() => props.onTrip(current)}
        />
      )}
      {isAtHub && (
        <Row
          isStrong
          icon="home"
          title={t(next === null ? "hub.title" : "hub.here")}
          line={
            next === null
              ? count("hub.first", leftOver)
              : count("hub.here.line", next.toLoad.length, { trip: next.number })
          }
          onPress={props.onHub}
        />
      )}
      {next && current && (
        <Row
          icon="hourglass"
          title={t("trip.next", { n: next.number })}
          line={`${words.size(next)}. ${words.from(next)}`}
          onPress={() => props.onTrip(next)}
        />
      )}
    </>
  );
}

export function TripNewsList(props: {
  readonly news: readonly TripNews[];
  readonly onSeen: () => unknown;
}) {
  const { t, count } = useText();
  const { news } = props;
  if (news.length === 0) return null;
  const lineOf = (one: TripNews): string => {
    if (one.kind === "ADDED") return "";
    if (one.kind === "CANCELLED") {
      return one.inBag === 0 ? t("news.CANCELLED.line") : count("news.CANCELLED.bag", one.inBag);
    }
    const parts = [
      one.more > 0 ? t("news.more", { n: one.more }) : null,
      one.fewer > 0 ? t("news.fewer", { n: one.fewer }) : null,
    ].filter((part) => part !== null);
    return parts.length === 0 ? t("news.sameParcels") : parts.join(", ");
  };
  return (
    <>
      {news.map((one) => {
        const { number, parcelIds, id } = one.trip;
        const title =
          one.kind === "ADDED"
            ? t("news.ADDED", { trip: number, n: parcelIds.length })
            : t(`news.${one.kind}`, { trip: number });
        return (
          <Notice
            key={id}
            tone={one.kind === "CANCELLED" ? "failed" : "attention"}
            icon={one.kind === "CANCELLED" ? "stop" : "bell"}
            title={title}
            isAnnounced
          >
            {lineOf(one) || undefined}
          </Notice>
        );
      })}
      <Button kind="second" icon="tick" label={t("news.seen")} onPress={props.onSeen} />
    </>
  );
}

const tripTones: Readonly<Record<TripNow["state"], { tone: Tone; icon: IconName }>> = {
  TO_LOAD: { tone: "neutral", icon: "hourglass" },
  UNDER_WAY: { tone: "attention", icon: "vehicle" },
  BRING_BACK: { tone: "attention", icon: "turnBack" },
  DONE: { tone: "done", icon: "right" },
  CANCELLED: { tone: "failed", icon: "stop" },
};

export function TripList(props: {
  readonly trips: readonly TripNow[];
  readonly onTrip: (trip: TripNow) => void;
}) {
  const { t } = useText();
  const words = useTripWords();
  return (
    <Card title={t("trip.list")}>
      {props.trips.map((trip) => (
        <Row
          key={trip.id}
          title={t("trip.name", { n: trip.number })}
          line={`${words.size(trip)}. ${words.from(trip)}`}
          onPress={() => props.onTrip(trip)}
        >
          <Tag {...tripTones[trip.state]} label={t(`trip.state.${trip.state}`)} />
        </Row>
      ))}
    </Card>
  );
}

export function OneTrip(props: {
  readonly trip: TripNow;
  readonly of: number;
  /** The trip that is still being ridden, when this is a later one. */
  readonly current: TripNow | null;
  readonly onStop: (stop: StopNow) => void;
  readonly onLoad: () => void;
  readonly onBack: () => void;
}) {
  const { t, count } = useText();
  const when = useWhen();
  const words = useTripWords();
  const { trip, current } = props;
  const isWaiting = trip.state === "TO_LOAD";
  const isEarly = isWaiting && current !== null && current.id !== trip.id;
  const stateOf = ({ state, tried }: StopNow) => {
    if (state !== "TRIED") return t(`trip.stop.${state}`);
    const time = when(tried?.atMs ?? 0);
    if (tried?.reason === CAME_BACK) return t("trip.stop.BACK", { time });
    return t(tried?.reason === "CLOSED" ? "trip.stop.CLOSED" : "trip.stop.TRIED", { time });
  };
  return (
    <Screen
      title={t("trip.of", { n: trip.number, of: props.of })}
      onBack={props.onBack}
      footer={
        isWaiting ? (
          <Button
            kind={isEarly ? "second" : "main"}
            icon="box"
            label={t(isEarly ? "trip.loadEarly" : "hub.here")}
            onPress={props.onLoad}
          />
        ) : (
          <Button label={t("ok")} onPress={props.onBack} />
        )
      }
    >
      <Tag {...tripTones[trip.state]} label={t(`trip.state.${trip.state}`)} />
      <Words kind="heading" isHeading>
        {words.size(trip)}
      </Words>
      <Words>{words.from(trip)}</Words>
      {isWaiting && <Fit fit={trip.fit} />}
      {isEarly && (
        <Words>{count("trip.loadEarly.line", stopsLeft(current), { trip: current.number })}</Words>
      )}
      {trip.stops.map((stop, index) => (
        <Row
          key={stop.jobId}
          title={`${index + 1}. ${stop.person}, ${stop.area}`}
          line={[
            stop.byMs === null ? null : t("job.by", { time: when(stop.byMs) }),
            count("trip.parcels", stop.parcels.length),
            stop.parcels.map(({ trackingNumber }) => ending(trackingNumber)).join(", "),
            stateOf(stop),
          ]
            .filter((part) => part !== null)
            .join(". ")}
          onPress={() => props.onStop(stop)}
        />
      ))}
    </Screen>
  );
}

/** One page for the whole turn at the hub: what comes out of the bag, then what goes in. */
export function BackAtHub(props: {
  readonly leftOver: readonly { readonly parcelId: string; readonly number: string | null }[];
  readonly next: TripNow | null;
  readonly onHandIn: () => void;
  readonly onAlong: () => void;
  readonly onLoad: () => void;
  readonly onEnd: () => void;
  readonly onBack: () => void;
}) {
  const { t, count } = useText();
  const words = useTripWords();
  const { leftOver, next } = props;
  if (leftOver.length > 0) {
    return (
      <Screen
        title={t("hub.title")}
        onBack={props.onBack}
        footer={
          <>
            <Button icon="shop" label={t("hub.handIn")} onPress={props.onHandIn} />
            <Button kind="second" label={t("hub.along")} onPress={props.onAlong} />
          </>
        }
      >
        <Words kind="heading" isHeading>
          {count("hub.first", leftOver.length)}
        </Words>
        <Words>{t("hub.first.line")}</Words>
        <Card>
          <Points
            icon="box"
            items={leftOver.map(({ number }) =>
              number === null ? t("parcel.unknownNumber") : inGroups(number),
            )}
          />
        </Card>
        {next && (
          <Words>
            {t("trip.next", { n: next.number })}. {words.size(next)}
          </Words>
        )}
      </Screen>
    );
  }
  if (next === null) {
    return (
      <Screen
        title={t("hub.title")}
        onBack={props.onBack}
        footer={
          <>
            <Button label={t("ok")} onPress={props.onBack} />
            <Button kind="second" icon="shift" label={t("shift.end")} onPress={props.onEnd} />
          </>
        }
      >
        <Notice tone="neutral" icon="info" title={t("hub.noNext")}>
          {t("hub.noNext.line")}
        </Notice>
      </Screen>
    );
  }
  return (
    <Screen
      title={t("hub.title")}
      onBack={props.onBack}
      footer={
        <Button
          icon="scan"
          label={count("hub.load", next.toLoad.length, { trip: next.number })}
          onPress={props.onLoad}
        />
      }
    >
      <Words kind="heading" isHeading>
        {t("trip.next", { n: next.number })}
      </Words>
      <Card>
        <Facts
          rows={[
            [t("trip.name", { n: next.number }), words.size(next)],
            [t("job.place"), words.from(next)],
          ]}
        />
      </Card>
      <Fit fit={next.fit} />
      <Words>{t("hub.load.line")}</Words>
    </Screen>
  );
}

/** After loading: whether the bag holds the trip, all of it, and nothing else. */
export function LoadedTrip(props: {
  readonly trip: number;
  readonly missing: readonly KnownParcel[];
  readonly others: readonly KnownParcel[];
}) {
  const { t, count } = useText();
  const { trip, missing, others } = props;
  const endings = (parcels: readonly KnownParcel[]) =>
    parcels.map(({ trackingNumber }) => ending(trackingNumber)).join(", ");
  return (
    <>
      {missing.length === 0 ? (
        <Notice tone="done" icon="right" title={t("hub.loaded.all", { trip })} />
      ) : (
        <Notice
          tone="attention"
          icon="box"
          title={count("hub.loaded.part", missing.length, { trip })}
        >
          {t("hub.loaded.notScanned", { endings: endings(missing) })}
        </Notice>
      )}
      {others.length > 0 && (
        <Notice
          tone="attention"
          icon="question"
          title={count("hub.loaded.extra", others.length, { trip })}
        >
          {t("hub.loaded.ask", { endings: endings(others) })}
        </Notice>
      )}
    </>
  );
}

export type GivenBack = "ASK" | "GIVEN" | "NOBODY" | "UNKNOWN";

/** Whoever stops early leaves trips behind that somebody has to hear of. */
export function TripsNotStarted(props: {
  readonly trips: number;
  readonly state: GivenBack;
  readonly onGive: () => unknown;
}) {
  const { t, count } = useText();
  const { state } = props;
  if (state === "GIVEN") {
    return <Notice tone="done" icon="right" title={t("early.trip.given")} isAnnounced />;
  }
  if (state === "ASK") {
    return (
      <Notice tone="attention" icon="vehicle" title={count("early.trip", props.trips)}>
        <>
          <Words>{t("early.trip.line")}</Words>
          <Button kind="second" label={t("early.trip.give")} onPress={props.onGive} />
        </>
      </Notice>
    );
  }
  const isUnknown = state === "UNKNOWN";
  return (
    <Notice
      tone={isUnknown ? "unknown" : "attention"}
      icon={isUnknown ? "question" : "phone"}
      title={t(isUnknown ? "early.trip.unknown" : "early.trip.nobody")}
      isAnnounced
    >
      <>
        <Words>{t("early.trip.nobody.line")}</Words>
        <CallSupport />
      </>
    </Notice>
  );
}
