import { useState } from "react";

import { useText } from "../../i18n/translate";
import type { KnownParcel } from "../../server/fetchCodes";
import {
  ChooseToPass,
  type Odd,
  OddOne,
  PassedOn,
  ShowSquare,
  type Side,
  SomeoneWaits,
  type ToPass,
  WhoIsIt,
} from "../../screens/handOff";
import { NotOnThisList } from "../../screens/stays";
import { MOST_ON_A_TICKET, readTicket, writeTicket } from "../../work/ticket";
import type { Met } from "../desk";
import { useAnswer, useFeel, useView, useWork } from "../useWork";
import { useSaving } from "./CommonPages";
import { Scan } from "./Scan";

export interface PassOnProps {
  readonly side: Side;
  readonly myName: string;
  readonly parcels: readonly ToPass[];
  /** Chosen before this page opened. */
  readonly start?: readonly string[];
  /** A customer waits for it here, so it is asked about before it can leave. */
  readonly isAwaited?: (parcelId: string) => boolean;
}

type Step =
  | { readonly at: "CHOOSE" | "SCAN" | "SHOW" | "SCAN_THEIRS" }
  | { readonly at: "WAITS"; readonly parcel: KnownParcel }
  | { readonly at: "WHO"; readonly met: readonly Met[] }
  | {
      readonly at: "DONE";
      readonly to: string;
      readonly given: number;
      readonly left: number;
      readonly atMs: number;
      readonly isSaidByBoth: boolean;
    };

/**
 * Gives parcels to the other side. Nothing is on record while the square is on the screen: it is
 * what the other phone shows afterwards that says which of them were taken.
 */
export function PassOn(props: PassOnProps) {
  const { side, isAwaited } = props;
  const { desk, clock, go } = useWork();
  const { t } = useText();
  const feel = useFeel();
  const { mustStay } = useView();
  const [offered] = useState(props.parcels);
  const parcels = offered.filter(({ parcelId }) => !mustStay.has(parcelId));
  const staying = offered.filter(({ parcelId }) => mustStay.has(parcelId));
  const [chosen, setChosen] = useState<ReadonlySet<string>>(
    () => new Set(props.start?.slice(0, MOST_ON_A_TICKET)),
  );
  const [step, setStep] = useState<Step>({ at: "CHOOSE" });
  const [odd, setOdd] = useState<Odd | null>(null);
  const answer = useAnswer(
    props.parcels.filter(({ parcelId }) => chosen.has(parcelId)).map(({ parcelId }) => parcelId),
  );
  const [handoverId] = useState(() => desk.newKey());
  const [round, setRound] = useState(0);
  const [done] = useState(() => new Map<string, string>());
  const [saved] = useState(() => new Set<string>());
  const saving = useSaving(() => setStep({ at: "SHOW" }));
  if (saving.page) return saving.page;

  const list = parcels.filter(({ parcelId }) => chosen.has(parcelId));
  const change = (parcel: KnownParcel, isOn: boolean, isAgreed = false) => {
    setOdd(null);
    if (isOn && !isAgreed && isAwaited?.(parcel.parcelId)) {
      return setStep({ at: "WAITS", parcel });
    }
    const next = new Set(chosen);
    if (isOn && next.size < MOST_ON_A_TICKET) next.add(parcel.parcelId);
    if (!isOn) next.delete(parcel.parcelId);
    setChosen(next);
    setStep({ at: "CHOOSE" });
  };
  const save = (to: Met, taken: readonly KnownParcel[], isSaidByBoth: boolean) =>
    saving.save(async () => {
      for (const parcel of taken) {
        const { parcelId } = parcel;
        if (saved.has(parcelId)) continue;
        const key = done.get(parcelId) ?? desk.newKey();
        done.set(parcelId, key);
        await desk.giveTo(parcel, { from: to, handoverId }, key);
        saved.add(parcelId);
      }
      setStep({
        at: "DONE",
        to: to.name,
        given: taken.length,
        left: list.length - taken.length,
        atMs: clock.nowMs(),
        isSaidByBoth,
      });
    });
  const wanted = side === "SHOP" ? "RIDER" : "LOCATION";

  switch (step.at) {
    case "CHOOSE":
      return (
        <ChooseToPass
          side={side}
          parcels={parcels}
          chosen={chosen}
          odd={
            <>
              {odd && <OddOne odd={odd} />}
              <NotOnThisList numbers={staying.map(({ trackingNumber }) => trackingNumber)} />
            </>
          }
          onChange={(parcelId, isOn) => {
            const parcel = parcels.find((one) => one.parcelId === parcelId);
            if (parcel) change(parcel, isOn);
          }}
          onScan={() => setStep({ at: "SCAN" })}
          onNext={() => setStep({ at: "SHOW" })}
          onBack={go.back}
        />
      );
    case "SCAN":
      return (
        <Scan
          title={t(`pass.title.${side}`)}
          onNumber={(number) => {
            const parcel = parcels.find(({ trackingNumber }) => trackingNumber === number);
            feel(parcel === undefined ? "WRONG" : "RIGHT");
            if (parcel) return change(parcel, true);
            setOdd({ kind: "UNKNOWN", number });
            setStep({ at: "CHOOSE" });
          }}
          onBack={() => setStep({ at: "CHOOSE" })}
        />
      );
    case "WAITS":
      return (
        <SomeoneWaits
          number={step.parcel.trackingNumber}
          onGive={() => change(step.parcel, true, true)}
          onLeave={() => setStep({ at: "CHOOSE" })}
        />
      );
    case "SHOW":
      return (
        <ShowSquare
          side={side}
          square={writeTicket({
            step: "GIVING",
            handoverId,
            from: { ...desk.me, name: props.myName },
            parcels: list,
          })}
          parcels={list}
          onScanTheirs={() => {
            setOdd(null);
            setStep({ at: "SCAN_THEIRS" });
          }}
          onPhoneOff={async () => {
            const met = (await desk.met()).filter(({ kind }) => kind === wanted);
            setStep({ at: "WHO", met });
          }}
          onBack={() => setStep({ at: "CHOOSE" })}
        />
      );
    case "SCAN_THEIRS": {
      const refuse = (kind: "WRONG_SQUARE") => {
        feel("WRONG");
        setOdd({ kind });
        setRound(round + 1);
      };
      return (
        <Scan
          key={round}
          title={t(`pass.title.${side}`)}
          prompt={t("take.scanSquare")}
          onNumber={() => refuse("WRONG_SQUARE")}
          onText={(text) => {
            const theirs = readTicket(text);
            if (theirs === null) return false;
            const isAnswer =
              theirs.step === "TAKEN" &&
              theirs.handoverId === handoverId &&
              theirs.from.kind === wanted;
            const taken = list.filter(({ parcelId }) =>
              theirs.parcels.some((one) => one.parcelId === parcelId),
            );
            if (!isAnswer || taken.length === 0) refuse("WRONG_SQUARE");
            else {
              feel("RIGHT");
              void save(theirs.from, taken, true);
            }
            return true;
          }}
          onBack={() => setStep({ at: "SHOW" })}
        >
          {odd && <OddOne odd={odd} />}
        </Scan>
      );
    }
    case "WHO":
      return (
        <WhoIsIt
          title={t(`pass.title.${side}`)}
          heading="pass.who"
          line="pass.phoneOff.line"
          met={step.met}
          onPick={(id) => {
            const to = step.met.find((one) => one.id === id);
            return to && save(to, list, false);
          }}
          onBack={() => setStep({ at: "SHOW" })}
        />
      );
    case "DONE":
      return <PassedOn {...step} side={side} answer={answer} onDone={go.home} />;
  }
}
