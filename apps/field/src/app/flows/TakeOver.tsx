import { type ReactNode, useState } from "react";

import { useText } from "../../i18n/translate";
import type { KnownParcel } from "../../server/fetchCodes";
import {
  type Odd,
  OddOne,
  Offered,
  type Side,
  TakeOneOff,
  TookThem,
  WhoIsIt,
} from "../../screens/handOff";
import { Button, Words } from "../../ui/basics";
import { MOST_ON_A_TICKET, readTicket, type Ticket, writeTicket } from "../../work/ticket";
import type { Met } from "../desk";
import { useFeel, useView, useWork, useAnswer } from "../useWork";
import { useSaving } from "./CommonPages";
import { Scan } from "./Scan";

export interface TakeOverProps {
  readonly side: Side;
  /** Whose name stands on the square that this phone shows. */
  readonly myName: string;
  /** Scanned before this page opened. */
  readonly ticket?: string;
  /** Where the server says that a parcel goes, when that is somewhere else. */
  readonly goesElsewhere?: (parcelId: string) => string | null;
  /** Below the result: the shelf at a shop, the way on for a rider. */
  readonly then: (parcels: readonly KnownParcel[]) => {
    readonly footer: ReactNode;
    readonly body?: ReactNode;
  };
}

type Step = "SCAN" | "OFF" | "WHO" | "DONE";

/**
 * Takes parcels from the other side. Their square says who they are and what they offer; each
 * parcel is scanned as well, so that only what is in the hand is put on record.
 */
export function TakeOver(props: TakeOverProps) {
  const { side, goesElsewhere } = props;
  const { desk, go } = useWork();
  const { t, count } = useText();
  const feel = useFeel();
  const view = useView();
  const first = props.ticket === undefined ? null : offerIn(props.ticket, side, desk.me.id);
  const [ticket, setTicket] = useState<Ticket | null>(
    first !== null && !("kind" in first) ? first : null,
  );
  const [odd, setOdd] = useState<Odd | null>(first !== null && "kind" in first ? first : null);
  const [scanned, setScanned] = useState<readonly KnownParcel[]>([]);
  const answer = useAnswer(scanned.map(({ parcelId }) => parcelId));
  const [step, setStep] = useState<Step>("SCAN");
  const [met, setMet] = useState<readonly Met[]>([]);
  const [round, setRound] = useState(0);
  const [keys] = useState(() => new Map<string, string>());
  const saving = useSaving(() => undefined);
  if (saving.page) return saving.page;

  const again = (next: Odd | null) => {
    feel(next === null ? "RIGHT" : "WRONG");
    setOdd(next);
    setRound((now) => now + 1);
  };
  const isHeld = (parcelId: string) =>
    view.held.some(
      ({ custody }) => custody.parcelId === parcelId && custody.takeState !== "REFUSED",
    );
  const see = (number: string) => {
    const offered = ticket?.parcels.find(({ trackingNumber }) => trackingNumber === number);
    const known = desk.parcelIdOf(number);
    if (ticket !== null && offered === undefined && ticket.parcels.length > 0) {
      return again({ kind: "NOT_OFFERED", number });
    }
    const parcelId = offered?.parcelId ?? known;
    if (parcelId === null || parcelId === undefined) return again({ kind: "UNKNOWN", number });
    if (isHeld(parcelId) || scanned.some((one) => one.parcelId === parcelId)) {
      return again({ kind: "ALREADY", number });
    }
    const place = goesElsewhere?.(parcelId) ?? null;
    if (place !== null) return again({ kind: "ELSEWHERE", number, place });
    setScanned([...scanned, { parcelId, trackingNumber: number }]);
    again(null);
  };
  const seeSquare = (text: string) => {
    const found = offerIn(text, side, desk.me.id);
    if (found === null) return false;
    if ("kind" in found) {
      again(found);
      return true;
    }
    const isOffered = ({ parcelId }: KnownParcel) =>
      found.parcels.some((one) => one.parcelId === parcelId);
    setTicket(found);
    setScanned(scanned.filter(isOffered));
    again(null);
    return true;
  };
  const save = () =>
    saving.save(async () => {
      if (ticket === null) return;
      for (const parcel of scanned) {
        const { parcelId } = parcel;
        const key = keys.get(parcelId) ?? desk.newKey();
        keys.set(parcelId, key);
        if (!isHeld(parcelId)) await desk.takeIn(parcel, ticket, key);
      }
      setStep("DONE");
    });

  if (step === "DONE" && ticket !== null) {
    const { footer, body } = props.then(scanned);
    const from = { ...desk.me, name: props.myName };
    const { handoverId } = ticket;
    return (
      <TookThem
        side={side}
        from={ticket.from.name}
        parcels={scanned}
        square={writeTicket({ step: "TAKEN", handoverId, from, parcels: scanned })}
        answer={answer}
        footer={footer}
      >
        {body}
      </TookThem>
    );
  }
  if (step === "OFF" && ticket !== null) {
    return (
      <TakeOneOff
        from={ticket.from.name}
        parcels={scanned}
        onOff={({ parcelId }) => {
          setScanned(scanned.filter((one) => one.parcelId !== parcelId));
          setStep("SCAN");
        }}
        onBack={() => setStep("SCAN")}
      />
    );
  }
  if (step === "WHO") {
    return (
      <WhoIsIt
        title={t("take.title")}
        heading="take.who"
        line="take.who.line"
        met={met}
        onPick={(id) => {
          const from = met.find((one) => one.id === id);
          if (from) setTicket({ step: "GIVING", handoverId: desk.newKey(), from, parcels: [] });
          setStep("SCAN");
        }}
        onBack={() => setStep("SCAN")}
      />
    );
  }
  const isFull = scanned.length >= MOST_ON_A_TICKET;
  return (
    <Scan
      key={round}
      title={t("take.title")}
      prompt={t(ticket === null ? "take.scanSquare" : "take.scanParcel")}
      onNumber={see}
      onText={seeSquare}
      onBack={go.back}
      footer={
        ticket === null ? (
          <Button
            kind="second"
            label={t("take.phoneOff")}
            onPress={async () => {
              const wanted = side === "SHOP" ? "RIDER" : "LOCATION";
              setMet((await desk.met()).filter(({ kind }) => kind === wanted));
              setStep("WHO");
            }}
          />
        ) : (
          scanned.length > 0 && (
            <>
              <Button icon="tick" label={count("take.have", scanned.length)} onPress={save} />
              <Button kind="link" label={t("take.off")} onPress={() => setStep("OFF")} />
            </>
          )
        )
      }
    >
      {odd !== null && <OddOne odd={odd} />}
      {ticket === null ? (
        <Words>{t(`take.askSquare.${side}`)}</Words>
      ) : (
        <Offered
          from={ticket.from.name}
          parcels={ticket.parcels.length > 0 ? ticket.parcels : scanned}
          scanned={new Set(scanned.map(({ parcelId }) => parcelId))}
        />
      )}
      {isFull && <Words>{t("pass.which.line", { n: MOST_ON_A_TICKET })}</Words>}
    </Scan>
  );
}

/** A square that gives something to this phone, why it does not, or null for another code. */
export function offerIn(text: string, side: Side, myId: string): Ticket | Odd | null {
  if (!text.startsWith("EL")) return null;
  const ticket = readTicket(text);
  if (ticket === null) return { kind: "NOT_SQUARE" };
  if (ticket.from.id === myId) return { kind: "OWN_SQUARE" };
  if (ticket.step === "TAKEN") return { kind: "TAKEN_SQUARE" };
  if (ticket.from.kind === (side === "SHOP" ? "LOCATION" : "RIDER")) return { kind: "SAME_KIND" };
  return ticket;
}
