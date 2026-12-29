import { useCallback, useEffect, useRef, useState } from "react";

import { useSaving } from "../../app/flows/CommonPages";
import { Proof } from "../../app/flows/Proof";
import { Scan } from "../../app/flows/Scan";
import { SellerClock } from "../../app/flows/SellerClock";
import { Loading } from "../../app/flows/Small";
import { useFeel, useKey, useOnline, useAnswer } from "../../app/useWork";
import { useText } from "../../i18n/translate";
import {
  type Delivery,
  GiveIt,
  Given,
  NoCode,
  type ResendState,
  StillWithMe,
  WasItGiven,
} from "../../screens/handover";
import {
  DoNotPayYet,
  SellerAnswered,
  ShowTill,
  TillNotSame,
  WaitForSeller,
  WillNotPay,
} from "../../screens/payment";
import { RightParcel, WrongParcel } from "../../screens/scan";
import {
  AfterProblem,
  FetchIt,
  GoesBack,
  SomeoneCollects,
  WhoElse,
  WhatIsWrong,
} from "../../screens/shop/handOut";
import { shelfWords } from "../../screens/shop/counter";
import { TheyRefuse } from "../../screens/waiting";
import { Words } from "../../ui/basics";
import type { TakenBy } from "../../offline/wire/payloads";
import type { Answer } from "../../work/answer";
import type { ShopProblem, WhomToPay } from "../../work/shopPorts";
import type { HoldReason } from "../holds";
import { OUT } from "../shelves";
import { mayTakeBack } from "../../work/takeBack";
import { useCounter, useShop } from "../useShop";

type Step =
  | {
      readonly at:
        | "FETCH"
        | "SCAN"
        | "RIGHT"
        | "TILL"
        | "NOT_SAME"
        | "WILL_NOT"
        | "WAIT_SELLER"
        | "ANSWERED"
        | "PROOF"
        | "GIVE"
        | "REFUSE"
        | "GOES_BACK"
        | "WRONG";
    }
  | { readonly at: "ELSE"; readonly from: "FETCH" | "RIGHT" }
  | { readonly at: "OTHER_PARCEL"; readonly scanned: string }
  | { readonly at: "NO_CODE"; readonly state: ResendState }
  | { readonly at: "SCAN_BACK"; readonly what: ShopProblem }
  | { readonly at: "PROBLEM"; readonly isBack: boolean; readonly reference: string | null };

/** Said only where somebody else could have been chosen by name on the same page. */
const THE_BUYER: TakenBy = { who: "RECIPIENT", named_since_ms: null, id_seen: null };
const UNKNOWN = { state: "UNKNOWN" } as const;
const ANSWER_POLL_MS = 30_000;
/** After this long another parcel can lie on the counter, and it is scanned again. */
const SCAN_COUNTS_MS = 3 * 60_000;

/** One parcel over the counter, from its shelf to the buyer's hand. */
export function HandOut(props: { readonly parcelId: string; readonly scannedAt?: number }) {
  const { parcelId } = props;
  const { desk, phone, clock, go } = useShop();
  const { t, count } = useText();
  const feel = useFeel();
  const view = useCounter();
  const isOnline = useOnline();
  const answer = useAnswer([parcelId]);
  const claim = useKey();
  const refusal = useKey();
  const putBack = useKey();
  const [before] = useState(() => desk.detailOf(parcelId));
  const [shelf] = useState(() => desk.shelfOf(parcelId));
  const [wasHere] = useState(() =>
    view.toGive.some(({ custody }) => custody.parcelId === parcelId),
  );
  /** The server drops it from its list when it hears of the code. The name is needed for longer. */
  const detail = desk.detailOf(parcelId) ?? before;
  const hold = view.holds.find((one) => one.parcelId === parcelId) ?? null;
  const owes = detail?.owes ?? null;
  const [payTo, setPayTo] = useState<Answer<WhomToPay> | null>(null);
  const isPaid = owes === null || desk.grantFor(parcelId, "HANDOVER") !== null;
  const [step, setStep] = useState<Step>(() => {
    if (hold?.why === "SELLER") return { at: "WAIT_SELLER" };
    return { at: props.scannedAt === undefined ? "FETCH" : "RIGHT" };
  });
  const [claimedHereMs, setClaimedAt] = useState(hold?.why === "SELLER" ? hold.sinceMs : null);
  const listedAtMs = detail?.saidPaidAtMs ?? null;
  const saidPaidAtMs = listedAtMs ?? (payTo?.state === "OK" ? payTo.value.saidPaidAtMs : null);
  const claimedAtMs = claimedHereMs ?? saidPaidAtMs;
  const [wasSaid, setWasSaid] = useState(false);
  const isDenied = wasSaid && listedAtMs === null && !isPaid;
  const [answeredAtMs, setAnsweredAt] = useState<number | null>(null);
  const saving = useSaving(go.home);
  const scannedAt = useRef(props.scannedAt ?? null);
  const [takenBy, setTakenBy] = useState<TakenBy | null>(null);
  const isInHand = () =>
    scannedAt.current !== null && phone.elapsedMs() - scannedAt.current < SCAN_COUNTS_MS;
  const grant = useCallback(() => desk.grantFor(parcelId, "HANDOVER"), [desk, parcelId]);

  const isWaiting = step.at === "WAIT_SELLER";
  useEffect(() => {
    if (!isWaiting) return;
    if (isPaid) {
      feel("RIGHT");
      setAnsweredAt(clock.nowMs());
      return setStep({ at: "ANSWERED" });
    }
    const handle = setInterval(() => void desk.wake(), ANSWER_POLL_MS);
    return () => clearInterval(handle);
  }, [isWaiting, isPaid, desk, clock, feel]);

  useEffect(() => {
    if (listedAtMs !== null) setWasSaid(true);
  }, [listedAtMs]);

  /** The other phone, or the buyer on their own page, was quicker. */
  const isSaidElsewhere = step.at === "TILL" && !isPaid && saidPaidAtMs !== null;
  useEffect(() => {
    if (isSaidElsewhere) setStep({ at: "WAIT_SELLER" });
  }, [isSaidElsewhere]);

  const asksWhomToPay = step.at === "TILL" && !isPaid && isOnline && payTo === null;
  useEffect(() => {
    if (!asksWhomToPay) return;
    void desk.counter
      .payTo(parcelId)
      .catch(() => UNKNOWN)
      .then((answer) => setPayTo(answer));
  }, [asksWhomToPay, desk, parcelId]);

  if (saving.page) return saving.page;
  const { save } = saving;
  const delivery: Delivery = {
    person: detail?.person ?? null,
    place: null,
    directions: null,
    number: desk.numberOf(parcelId),
  };
  const toHold = (why: HoldReason) => () =>
    save(async () => {
      await desk.hold(parcelId, why);
      go.home();
    });
  const custody = [
    ...view.held.map((one) => one.custody),
    ...view.toGive.map((one) => one.custody),
    ...view.givenToday,
  ].find((one) => one.parcelId === parcelId);
  const release = custody?.release ?? null;
  const isBack = step.at === "PROBLEM" && step.isBack;

  if (step.at === "WRONG" || step.at === "SCAN_BACK" || step.at === "PROBLEM") return problem();
  if (custody && release?.isProven && !isBack) {
    const gave = () =>
      save(async () => {
        await desk.gave(parcelId);
        setStep({ at: "GIVE" });
      });
    const still = () =>
      save(async () => {
        await desk.stillHave(parcelId);
        setStep({ at: "GIVE" });
      });
    if (release.gaveAtMs !== null) {
      const left = view.here.filter((one) => one.shelf !== null && one.shelf === shelf).length;
      return (
        <Given
          delivery={delivery}
          takenAtMs={custody.takenAtMs}
          gaveAtMs={release.gaveAtMs}
          answer={release.recordState}
          onNext={go.home}
          onProblem={() => setStep({ at: "WRONG" })}
        >
          {shelf !== null && (
            <Words>{count("out.shelfLeft", left, { shelf: shelfWords(shelf, t) })}</Words>
          )}
        </Given>
      );
    }
    if (release.stillHereAtMs !== null) {
      return (
        <StillWithMe
          delivery={delivery}
          codeAtMs={release.atMs}
          saidAtMs={release.stillHereAtMs}
          onGave={gave}
          onBack={go.home}
        />
      );
    }
    return wasHere ? (
      <WasItGiven delivery={delivery} atMs={release.atMs} onGave={gave} onStillHere={still} />
    ) : (
      <GiveIt
        delivery={delivery}
        atMs={release.atMs}
        answer={release.recordState}
        onGave={gave}
        onStillHere={still}
      />
    );
  }
  if (step.at === "GOES_BACK") {
    return <GoesBack number={delivery.number} answer={answer} onNext={go.home} />;
  }
  if (step.at === "GIVE" || !view.isRead) return <Loading title={t("door.title")} />;

  const isPayingStill = !isPaid;
  const toCode = (): Step => (isInHand() ? { at: "PROOF" } : { at: "SCAN" });
  const afterLook = (): Step => {
    if (!isPayingStill) return { at: "PROOF" };
    return { at: claimedAtMs === null ? "TILL" : "WAIT_SELLER" };
  };
  const comes = (who: TakenBy, from: "FETCH" | "RIGHT") => {
    setTakenBy(who);
    if (!isInHand()) return setStep({ at: "SCAN" });
    setStep(from === "RIGHT" ? afterLook() : { at: "RIGHT" });
  };
  const toElse = (from: "FETCH" | "RIGHT") => () => {
    setTakenBy(null);
    setStep({ at: "ELSE", from });
  };
  const saysPaid = () =>
    save(async () => {
      await desk.record({
        kind: "PAYMENT_CLAIMED",
        payload: { parcel_id: parcelId },
        idempotencyKey: claim.key(),
      });
      setClaimedAt(clock.nowMs());
      setStep({ at: "WAIT_SELLER" });
    });

  switch (step.at) {
    case "FETCH":
      return (
        <FetchIt
          delivery={delivery}
          shelf={shelf}
          pays={isPayingStill}
          named={detail?.named}
          isScanned={isInHand()}
          onScan={() => setStep({ at: isInHand() ? "RIGHT" : "SCAN" })}
          onNotFound={() => go.swap({ name: "lost", parcelId })}
          onHold={toHold("OTHER")}
          onSomeoneElse={toElse("FETCH")}
          onBack={go.back}
        />
      );
    case "SCAN":
      return (
        <Scan
          title={t("door.title")}
          step={t("door.step", { n: 2, of: 5 })}
          onNumber={(number) => {
            const isRight = number === delivery.number;
            feel(isRight ? "RIGHT" : "WRONG");
            if (isRight) scannedAt.current = phone.elapsedMs();
            setStep(isRight ? { at: "RIGHT" } : { at: "OTHER_PARCEL", scanned: number });
          }}
          onBack={() => setStep({ at: "FETCH" })}
        />
      );
    case "OTHER_PARCEL":
      return (
        <WrongParcel
          scanned={step.scanned}
          wanted={delivery.number}
          onAgain={() => setStep({ at: "SCAN" })}
          onNotInBag={() => go.swap({ name: "lost", parcelId })}
        />
      );
    case "RIGHT":
      return (
        <RightParcel
          delivery={delivery}
          isSealed={detail?.isSealed ?? null}
          mustPay={isPayingStill}
          onNext={() => {
            if (takenBy === null && detail?.named) setTakenBy(THE_BUYER);
            setStep(afterLook());
          }}
          onNotOrdered={() => setStep({ at: "REFUSE" })}
          onDamaged={() => setStep({ at: "REFUSE" })}
          onBack={() => setStep({ at: "FETCH" })}
        >
          <WhoElse named={detail?.named} onSomeoneElse={toElse("RIGHT")} />
        </RightParcel>
      );
    case "PROOF":
      return (
        <Proof
          purpose="DELIVER"
          parcelId={parcelId}
          grant={grant}
          takenBy={takenBy}
          onAccepted={() => setStep({ at: "GIVE" })}
          onNoCode={() => setStep({ at: "NO_CODE", state: "READY" })}
          onGoOn={toHold("SUPPORT")}
          onBack={() => setStep({ at: "RIGHT" })}
        />
      );
    case "NO_CODE":
      return (
        <NoCode
          state={step.state}
          onHasIt={() => setStep(toCode())}
          onHold={toHold("NO_CODE")}
          onBack={() => setStep({ at: "FETCH" })}
          onResend={async () => {
            const { state } = await desk.server.codes.resend(parcelId, desk.newKey());
            const isPlain = state === "NOT_AVAILABLE" || state === "NO_NETWORK";
            setStep({
              at: "NO_CODE",
              state: state === "OK" ? "SENT" : isPlain ? state : "UNKNOWN",
            });
          }}
        />
      );
    case "ELSE":
      return (
        <SomeoneCollects
          named={detail?.named}
          saidAtMs={!isOnline && view.details?.state === "OK" ? view.details.asOfMs : null}
          onNamed={({ sinceMs }, seen) =>
            comes({ who: "NAMED", named_since_ms: sinceMs, id_seen: seen }, step.from)
          }
          onOther={(seen) =>
            comes({ who: "OTHER", named_since_ms: null, id_seen: seen }, step.from)
          }
          onNoCode={() => setStep({ at: "NO_CODE", state: "READY" })}
          onBack={() => setStep({ at: step.from })}
        />
      );
    case "REFUSE":
      return (
        <TheyRefuse
          isAtCounter
          onNext={({ said }, words) =>
            save(async () => {
              await desk.refused(parcelId, said, refusal.key());
              await desk.shelve([parcelId], OUT);
              await desk.endHold(parcelId);
              setStep({ at: "GOES_BACK" });
              void desk.counter
                .notWanted(parcelId, said, words, refusal.key())
                .catch(() => undefined);
            })
          }
          onBack={() => setStep({ at: "RIGHT" })}
        />
      );
    case "TILL":
      if (isPaid) return answered();
      if (isOnline && payTo === null) return <Loading title={t("pay.title")} />;
      return isOnline && payTo?.state === "OK" && payTo.value.pay !== null ? (
        <ShowTill
          person={delivery.person}
          pay={payTo.value.pay}
          onSaysPaid={saysPaid}
          onNotSame={() => setStep({ at: "NOT_SAME" })}
          onWillNot={() => setStep({ at: "WILL_NOT" })}
          onBack={() => setStep({ at: "RIGHT" })}
        />
      ) : (
        <DoNotPayYet
          isUntold={isOnline && payTo?.state !== "NO_NETWORK"}
          person={delivery.person}
          onLook={() => {
            setPayTo(null);
            return desk.wake();
          }}
          onKeep={go.home}
          onPaidAlready={saysPaid}
          onBack={() => setStep({ at: "RIGHT" })}
        />
      );
    case "NOT_SAME":
      return <TillNotSame onKeep={go.home} onBack={() => setStep({ at: "TILL" })} />;
    case "WILL_NOT":
      return (
        <WillNotPay
          onNoMoney={go.home}
          onRefuses={() => setStep({ at: "REFUSE" })}
          onThoughtPaid={saysPaid}
          onBack={() => setStep({ at: "TILL" })}
        />
      );
    case "WAIT_SELLER":
      return (
        <SellerClock sinceMs={claimedAtMs ?? clock.nowMs()}>
          {(waitedMs) => (
            <WaitForSeller
              saidAtMs={claimedAtMs ?? clock.nowMs()}
              waitedMs={waitedMs}
              isOnline={isOnline}
              answer={isDenied ? "NOT_SEEN" : "NONE"}
              onCheck={() => desk.wake()}
              onLeave={toHold("SELLER")}
            />
          )}
        </SellerClock>
      );
    case "ANSWERED":
      return answered();
  }

  function answered() {
    return (
      <SellerAnswered
        how="ANSWERED"
        isInHand={isInHand()}
        atMs={answeredAtMs ?? clock.nowMs()}
        onNext={() => setStep(toCode())}
      />
    );
  }

  function problem() {
    const open = async (what: ShopProblem, isBackHere: boolean) => {
      const answer = await desk.counter
        .problem(parcelId, what, "", putBack.key())
        .catch(() => null);
      const reference = answer?.state === "OK" ? answer.value : null;
      setStep({ at: "PROBLEM", isBack: isBackHere, reference });
    };
    if (step.at === "SCAN_BACK") {
      const { what } = step;
      return (
        <Scan
          title={t("after.wrong")}
          prompt={t("after.scan")}
          onNumber={(number) => {
            const isRight = number === delivery.number;
            feel(isRight ? "RIGHT" : "WRONG");
            if (!isRight) return setStep({ at: "WRONG" });
            return save(async () => {
              await desk.putBack(parcelId, putBack.key());
              await open(what, true);
            });
          }}
          onBack={() => setStep({ at: "WRONG" })}
        >
          <Words>{t("after.asItIs")}</Words>
        </Scan>
      );
    }
    if (step.at === "PROBLEM") {
      return (
        <AfterProblem
          number={delivery.number}
          isBack={step.isBack}
          reference={step.reference}
          answer={answer}
          onNext={go.home}
        />
      );
    }
    return (
      <WhatIsWrong
        number={delivery.number}
        isTooLate={!mayTakeBack(release?.atMs ?? 0, clock.nowMs())}
        onTakeBack={(what) => setStep({ at: "SCAN_BACK", what })}
        onTheyKeep={(what) => open(what, false)}
        onBack={() => setStep({ at: "GIVE" })}
      />
    );
  }
}
