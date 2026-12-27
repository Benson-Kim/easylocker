import { useState } from "react";

import { useSaving } from "../../app/flows/CommonPages";
import { TakeOver } from "../../app/flows/TakeOver";
import { useText } from "../../i18n/translate";
import { NotAvailable } from "../../screens/jobs";
import {
  BackAtHub,
  type GivenBack,
  LoadedTrip,
  OneTrip,
  TripList,
  TripNewsList,
  TripsNotStarted,
  TripsToday,
} from "../../screens/trips";
import { Button } from "../../ui/basics";
import type { TripNow } from "../trips";
import { useApp, useDesk } from "../useApp";

/** What Today says about the trips of the day. Nothing at all when none are planned. */
export function TodaysTrips() {
  const { desk, go } = useApp();
  const { day, tripNews } = useDesk();
  const saving = useSaving(() => undefined);
  return (
    <>
      <TripNewsList news={tripNews} onSeen={() => saving.save(() => desk.readTripNews())} />
      {day && (
        <TripsToday
          {...day}
          leftOver={day.leftOver.length}
          onTrip={({ id }) => go.open({ name: "trip", tripId: id })}
          onHub={() => go.open({ name: "hub" })}
        />
      )}
    </>
  );
}

export function AllTrips() {
  const { go } = useApp();
  const { day } = useDesk();
  return (
    day && <TripList trips={day.trips} onTrip={({ id }) => go.open({ name: "trip", tripId: id })} />
  );
}

export function TripPage(props: { readonly tripId: string }) {
  const { desk, go } = useApp();
  const { t } = useText();
  const { day, held } = useDesk();
  const trip = day?.trips.find(({ id }) => id === props.tripId);
  if (!day || !trip) {
    return <NotAvailable title={t("trip.list")} line={t("trip.gone")} onBack={go.back} />;
  }
  return (
    <OneTrip
      trip={trip}
      of={day.trips.length}
      current={day.current}
      onLoad={() => go.open({ name: "hub" })}
      onStop={({ jobId, parcels, state }) => {
        const mine = parcels.find(({ parcelId }) =>
          held.some(({ custody }) => custody.parcelId === parcelId),
        );
        const isMine = state === "OPEN" || state === "TRIED";
        if (isMine && mine) return go.open({ name: "parcel", parcelId: mine.parcelId });
        const isListed = desk.hasJob(jobId);
        return isListed ? go.open({ name: "job", jobId }) : undefined;
      }}
      onBack={go.back}
    />
  );
}

export function HubPage() {
  const { desk, go } = useApp();
  const { day } = useDesk();
  const [ridesAlong, setAlong] = useState(false);
  const leftOver = ridesAlong ? [] : (day?.leftOver ?? []);
  const next = day?.next ?? null;
  return (
    <BackAtHub
      leftOver={leftOver.map((parcelId) => ({ parcelId, number: desk.numberOf(parcelId) }))}
      next={next}
      onHandIn={() => go.open({ name: "handIn", parcelIds: leftOver })}
      onAlong={() => setAlong(true)}
      onLoad={() => next && go.swap({ name: "loadTrip", tripId: next.id })}
      onEnd={() => go.swap({ name: "endDay" })}
      onBack={go.back}
    />
  );
}

/** Takes the parcels of one trip over from the hub, and says what of it is not in the bag. */
export function LoadTripPage(props: { readonly tripId: string; readonly round?: number }) {
  const { desk, go } = useApp();
  const { t } = useText();
  const { day } = useDesk();
  const [trip] = useState<TripNow | null>(
    () => day?.trips.find(({ id }) => id === props.tripId) ?? null,
  );
  if (trip === null) {
    return <NotAvailable title={t("trip.list")} line={t("trip.gone")} onBack={go.back} />;
  }
  const wanted = trip.stops
    .flatMap(({ parcels }) => parcels)
    .filter(({ parcelId }) => trip.toLoad.includes(parcelId));
  return (
    <TakeOver
      side="RIDER"
      myName={desk.rider.name}
      then={(taken) => {
        const isIn = (list: readonly { readonly parcelId: string }[], parcelId: string) =>
          list.some((one) => one.parcelId === parcelId);
        const missing = wanted.filter(({ parcelId }) => !isIn(taken, parcelId));
        return {
          body: (
            <LoadedTrip
              trip={trip.number}
              missing={missing}
              others={taken.filter(({ parcelId }) => !isIn(wanted, parcelId))}
            />
          ),
          footer: (
            <>
              <Button label={t("hub.go", { trip: trip.number })} onPress={go.home} />
              {missing.length > 0 && (
                <Button
                  kind="second"
                  icon="scan"
                  label={t("hub.nextSquare")}
                  onPress={() =>
                    go.swap({ name: "loadTrip", tripId: trip.id, round: (props.round ?? 0) + 1 })
                  }
                />
              )}
            </>
          ),
        };
      }}
    />
  );
}

export function NotStarted() {
  const { desk } = useApp();
  const { day } = useDesk();
  const [state, setState] = useState<GivenBack>("ASK");
  const [keys] = useState(() => new Map<string, string>());
  const trips = day?.trips.filter((trip) => trip.state === "TO_LOAD") ?? [];
  if (trips.length === 0 && state === "ASK") return null;
  return (
    <TripsNotStarted
      trips={trips.length}
      state={state}
      onGive={async () => {
        const answers = await Promise.all(
          trips.map(({ id }) => {
            const key = keys.get(id) ?? desk.newKey();
            keys.set(id, key);
            return desk.server.jobs
              .giveTripBack(id, key)
              .then(({ state: said }) => said)
              .catch(() => "UNKNOWN" as const);
          }),
        );
        if (answers.every((said) => said === "OK")) return setState("GIVEN");
        const isNobody = answers.every((said) =>
          ["NOT_AVAILABLE", "NO_NETWORK", "REFUSED"].includes(said),
        );
        setState(isNobody ? "NOBODY" : "UNKNOWN");
      }}
    />
  );
}
