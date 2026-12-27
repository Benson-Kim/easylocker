import { useEffect, useState } from "react";

import { useSaving } from "../../app/flows/CommonPages";
import { Scan } from "../../app/flows/Scan";
import { Loading } from "../../app/flows/Small";
import { useFeel } from "../../app/useWork";
import { useText } from "../../i18n/translate";
import {
  CloseStart,
  CountShelf,
  DayClosed,
  type Extra,
  ExtraFound,
  LookForOne,
  WhichAreThere,
} from "../../screens/shop/closing";
import { shelfWords } from "../../screens/shop/counter";
import { Button, Words } from "../../ui/basics";
import { compare, parcelToLookFor, shelvesToCount } from "../closing";
import type { TonightPlan } from "../shopDesk";
import { useCounter, useShop } from "../useShop";

type Step =
  | { readonly at: "START" | "LOOK" }
  | { readonly at: "COUNT"; readonly index: number; readonly isAgain: boolean }
  | { readonly at: "FEWER" | "MORE"; readonly index: number }
  | { readonly at: "CLOSED"; readonly atMs: number };

/**
 * The plan is made once, when the page opens: a parcel that moves while someone counts would
 * otherwise change what they are asked for.
 */
export function EndDay() {
  const { desk, clock, go } = useShop();
  const { t } = useText();
  const feel = useFeel();
  const view = useCounter();
  const [plan, setPlan] = useState<TonightPlan | null>(null);
  const [isFull, setFull] = useState(false);
  const [step, setStep] = useState<Step>({ at: "START" });
  const [extra, setExtra] = useState<Extra | null>(null);
  const [round, setRound] = useState(0);
  const saving = useSaving(() => setStep({ at: "START" }));
  const { isRead } = view;
  useEffect(() => {
    if (!isRead) return;
    void desk.tonight().then((made) => {
      setPlan(made);
      setFull(made.isFull);
    });
  }, [desk, isRead]);
  if (saving.page) return saving.page;
  if (plan === null) return <Loading title={t("close.title")} />;

  const { save } = saving;
  const shelves = shelvesToCount(plan.shelves, isFull);
  const lookFor = parcelToLookFor(shelves, clock.nowMs());
  const close = () =>
    save(async () => {
      await desk.closeDay(isFull);
      setStep({ at: "CLOSED", atMs: clock.nowMs() });
    });
  const after = (index: number) => {
    setExtra(null);
    if (index + 1 < shelves.length) {
      return setStep({ at: "COUNT", index: index + 1, isAgain: false });
    }
    if (lookFor !== null) return setStep({ at: "LOOK" });
    return close();
  };
  const numbered = (parcelIds: readonly string[]) =>
    parcelIds.map((parcelId) => ({ parcelId, number: desk.numberOf(parcelId) }));

  if (step.at === "CLOSED") {
    return (
      <DayClosed
        atMs={step.atMs}
        by={view.duty?.kind === "SERVING" ? view.duty.person.name : ""}
        here={view.here.length}
        unconfirmed={view.unconfirmed.length}
        lost={view.notFound.length}
        notSent={view.notSent}
        onDone={async () => {
          await desk.nobody();
          go.home();
        }}
      />
    );
  }
  if (step.at === "LOOK" && lookFor !== null) {
    return (
      <LookForOne
        shelf={lookFor.shelf}
        number={desk.numberOf(lookFor.parcelId)}
        onAnswer={async (isThere) => {
          if (!isThere) await save(async () => void (await desk.sayNotFound(lookFor.parcelId)));
          await close();
        }}
      />
    );
  }
  const shelf = "index" in step ? shelves[step.index] : undefined;
  if (shelf === undefined || !("index" in step)) {
    return (
      <CloseStart
        shelves={shelves.length}
        isFull={isFull}
        holds={view.holds.length}
        unconfirmed={view.unconfirmed.length}
        notSent={view.notSent}
        onStart={() => setStep({ at: "COUNT", index: 0, isAgain: false })}
        onOnlyChanged={() => setFull(false)}
        onHolds={() => go.open({ name: "holds" })}
        onSend={() => desk.wake()}
        onClose={close}
        onBack={go.back}
      />
    );
  }
  const { index } = step;
  if (step.at === "FEWER") {
    return (
      <WhichAreThere
        shelf={shelf.shelf}
        parcels={numbered(shelf.parcelIds)}
        onDone={(missing) =>
          save(async () => {
            for (const parcelId of missing) await desk.sayNotFound(parcelId);
            await after(index);
          })
        }
        onBack={() => setStep({ at: "COUNT", index, isAgain: true })}
      />
    );
  }
  if (step.at === "MORE") {
    return (
      <Scan
        key={round}
        title={t("close.title")}
        step={shelfWords(shelf.shelf, t)}
        prompt={t("close.more")}
        onNumber={(number) => {
          const found = view.here.find((one) => one.number === number);
          const isRight = found?.shelf === shelf.shelf;
          feel(found === undefined ? "WRONG" : isRight ? "AGAIN" : "RIGHT");
          setExtra({ kind: found === undefined ? "UNKNOWN" : isRight ? "RIGHT" : "MOVED", number });
          setRound(round + 1);
          if (found && !isRight) {
            void save(async () => {
              await desk.shelve([found.parcelId], shelf.shelf);
              await desk.sayFound(found.parcelId);
            });
          }
        }}
        onBack={() => setStep({ at: "COUNT", index, isAgain: true })}
        footer={<Button label={t("next")} onPress={() => after(index)} />}
      >
        {extra ? <ExtraFound extra={extra} /> : <Words>{t("close.more.line")}</Words>}
      </Scan>
    );
  }
  const isAgain = step.at === "COUNT" && step.isAgain;
  return (
    <CountShelf
      key={`${index} ${isAgain}`}
      shelf={shelf.shelf}
      at={index + 1}
      of={shelves.length}
      isAgain={isAgain}
      onCounted={(n) => {
        const result = compare(shelf, n);
        if (result === "SAME") return after(index);
        if (!isAgain) return setStep({ at: "COUNT", index, isAgain: true });
        return setStep({ at: result, index });
      }}
      onBack={() => {
        if (index === 0) return setStep({ at: "START" });
        return setStep({ at: "COUNT", index: index - 1, isAgain: false });
      }}
    />
  );
}
