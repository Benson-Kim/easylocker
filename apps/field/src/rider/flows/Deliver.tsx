import { useCallback, useEffect, useRef, useState } from "react";

import { useText } from "../../i18n/translate";
import {
  AtDoor,
  type Delivery,
  GiveIt,
  Given,
  Keep,
  NoCode,
  PersonDied,
  type ResendState,
  SomeoneElse,
  StillWithMe,
  WasItGiven,
} from "../../screens/handover";
import { Here, useWhere } from "../../screens/jobs";
import {
  DoNotPayYet,
  LeftUnpaid,
  SellerAnswered,
  ShowTill,
  TillNotSame,
  WaitForSeller,
  WillNotPay,
} from "../../screens/payment";
import { RightParcel, WrongParcel } from "../../screens/scan";
import { Shell } from "../../ui/shell";
import { isBack } from "../../work/parcelBook";
import { isFarFrom, metresBetween } from "../../work/visits";
import { AfterGiven } from "./AfterGiven";
import { arrive, callOnRecord } from "../actions";
import {
  positionNow,
  useApp,
  useDesk,
  useFeel,
  useKey,
  useNumberToCall,
  useOnline,
  useStatus,
  useStop,
} from "../useApp";
import { Loading, NotSaved } from "../../app/flows/Small";
import { Proof } from "../../app/flows/Proof";
import { Scan } from "../../app/flows/Scan";
import { SellerClock } from "../../app/flows/SellerClock";

type Step =
  | {
      readonly at:
        "HERE" | "DOOR" | "SCAN" | "RIGHT" | "PROOF" | "GIVE" | "ELSE" | "DIED" | "WRONG_AFTER";
    }
  | { readonly at: "WRONG"; readonly scanned: string }
  | { readonly at: "NO_CODE"; readonly state: ResendState }
  | { readonly at: "TILL" | "NOT_SAME" | "WILL_NOT" | "WAIT_SELLER" | "ANSWERED" | "LEFT" };

const ANSWER_POLL_MS = 30_000;
/** After this long the parcel in the hand may be another one, and it is scanned again. */
const SCAN_COUNTS_MS = 3 * 60_000;
const NOBODY: Delivery = { person: null, place: null, directions: null, number: null };

/** One parcel at one door, from arrival to the hand. Every step it can resume at is on the disk. */
export function Deliver(props: { readonly parcelId: string; readonly scannedAt?: number }) {
  const { parcelId } = props;
  const app = useApp();
  const shell = Shell.use();
  const { desk, clock, go } = app;
  const { t } = useText();
  const feel = useFeel();
  const whereIs = useWhere();
  const view = useDesk();
  const isOnline = useOnline();
  const number = useNumberToCall(parcelId);
  const scannedAt = useRef(props.scannedAt ?? null);
  const isInHand = () =>
    scannedAt.current !== null && app.phone.elapsedMs() - scannedAt.current < SCAN_COUNTS_MS;
  const { pendingCount } = useStatus();
  const arrival = useKey();
  const claim = useKey();
  const unanswered = useKey();
  const [step, setStep] = useState<Step>({ at: "HERE" });
  const [wasHere] = useState(() =>
    view.toGive.some(({ custody }) => custody.parcelId === parcelId),
  );
  const [error, setError] = useState<{
    readonly error: unknown;
    readonly again: () => void;
  } | null>(null);
  const [givenAtMs, setGivenAt] = useState<number | null>(null);
  const [answeredAtMs, setAnsweredAt] = useState<number | null>(null);

  const visit = view.visits.find((one) => one.parcelId === parcelId) ?? null;
  const known = [view.held, view.toGive, view.given, view.unconfirmed]
    .flat()
    .find(({ custody }) => custody.parcelId === parcelId);
  const [last, setLast] = useState(known ?? null);
  useEffect(() => {
    if (known !== undefined) setLast(known);
  }, [known]);
  const delivery = (known ?? last)?.delivery ?? { ...NOBODY, number: desk.numberOf(parcelId) };
  const found = desk.jobOf(parcelId);
  const job = found?.kind === "DELIVER" ? found : null;
  const pay = job?.payToSeller ?? null;
  const grant = useCallback(() => desk.grantFor(parcelId, "HANDOVER"), [desk, parcelId]);
  const isPaid =
    pay === null ||
    view.grants.some((one) => one.parcel_id === parcelId && one.purpose === "HANDOVER");

  const begin = useCallback(async () => {
    try {
      await arrive(app, parcelId, arrival.key());
      setError(null);
    } catch (failure) {
      setError({ error: failure, again: () => void begin() });
    }
  }, [app, arrival, parcelId]);

  const hasLeftHand = typeof known?.custody.release?.gaveAtMs === "number";
  useStop(!hasLeftHand && (visit !== null || known?.custody.release === null));

  const hasComeBack = isBack(known?.custody ?? null);
  useEffect(() => {
    if (hasComeBack && step.at !== "WRONG_AFTER") go.swap({ name: "parcel", parcelId });
  }, [hasComeBack, step.at, go, parcelId]);

  const needsArrival =
    view.isRead && visit === null && known?.custody.release === null && !hasComeBack;
  const hasBegun = useRef(false);
  useEffect(() => {
    if (!needsArrival || hasBegun.current) return;
    hasBegun.current = true;
    void begin();
  }, [needsArrival, begin]);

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

  const keep = async <Value,>(action: () => Promise<Value>, then: () => void) => {
    try {
      await action();
      setError(null);
      then();
    } catch (failure) {
      setError({ error: failure, again: () => void keep(action, then) });
    }
  };
  const leave = () => keep(() => desk.visits.leave(parcelId, clock.nowMs()), go.home);
  const leaveUnanswered = async (sinceClaimMs: number) => {
    if (visit === null) return;
    const beforeClaimMs = (visit.claimedPaidAtMs ?? visit.arrivedAtMs) - visit.arrivedAtMs;
    await desk.couldNot({
      parcelId,
      reason: "PAYMENT_NOT_ANSWERED",
      visit,
      waitedMs: Math.max(0, beforeClaimMs) + sinceClaimMs,
      hasNumber: number !== null,
      idempotencyKey: unanswered.key(),
    });
    await desk.visits.leave(parcelId, clock.nowMs());
  };
  const couldNot = (start: "ASK" | "NOBODY" | "UNSAFE" | "NOT_ORDERED" = "ASK") =>
    go.swap({ name: "couldNot", parcelId, start });

  if (error !== null)
    return <NotSaved error={error.error} onAgain={error.again} onBack={go.home} />;

  const release = (known ?? last)?.custody.release ?? null;
  const waiting = release === null || release.recordState === "WAITING";
  if (step.at === "WRONG_AFTER" && givenAtMs !== null) {
    return (
      <AfterGiven
        parcelId={parcelId}
        givenAtMs={givenAtMs}
        onBack={() => setStep({ at: "GIVE" })}
      />
    );
  }
  if (release?.isProven) {
    const gave = () =>
      keep(
        () => desk.visits.leave(parcelId, clock.nowMs()).then(() => desk.gave(parcelId)),
        () => setStep({ at: "GIVE" }),
      );
    const still = () =>
      keep(
        () => desk.stillHave(parcelId),
        () => setStep({ at: "GIVE" }),
      );
    if (release.gaveAtMs !== null) {
      return (
        <Given
          delivery={delivery}
          takenAtMs={(known ?? last)?.custody.takenAtMs ?? release.atMs}
          gaveAtMs={release.gaveAtMs}
          isSent={!waiting}
          onNext={go.home}
          onProblem={() => {
            setGivenAt(release.atMs);
            setStep({ at: "WRONG_AFTER" });
          }}
        />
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
        isSent={!waiting}
        onGave={gave}
        onStillHere={still}
      />
    );
  }
  if (step.at === "LEFT") {
    return <LeftUnpaid delivery={delivery} isSent={pendingCount === 0} onNext={go.home} />;
  }
  /** A change never takes the page away while the buyer types. It is said before or after. */
  const isTyping = step.at === "PROOF";
  if (job?.change?.kind === "CANCELLED" && !isTyping) {
    const { takeTo, atMs } = job.change;
    return (
      <Keep
        obstacle={{ kind: "ENDED", takeTo, atMs }}
        purpose="DELIVER"
        onAgain={go.home}
        onGoOn={visit === null ? go.home : leave}
      />
    );
  }
  if (visit === null || step.at === "GIVE") return <Loading title={t("door.title")} />;
  const stepWords = t("door.step", { n: 2, of: 5 });

  const opensAtMs = job?.place.opensAtMs ?? null;
  const isFar = isFarFrom(visit, view.visitTerms);
  const isOddPlace = isFar || (opensAtMs !== null && opensAtMs > clock.nowMs());
  const isPayingStill = pay !== null && !isPaid;
  const afterLook = (): Step =>
    !isPayingStill
      ? { at: "PROOF" }
      : { at: visit.claimedPaidAtMs === null ? "TILL" : "WAIT_SELLER" };
  const afterMoney = (): Step => (isInHand() ? { at: "PROOF" } : { at: "SCAN" });
  const notThere = () => keep(() => desk.visits.leave(parcelId, clock.nowMs()), go.back);

  switch (step.at) {
    case "HERE":
      return !isOddPlace ? (
        door()
      ) : (
        <Here
          job={job}
          visit={visit}
          isFar={isFar}
          opensAtMs={opensAtMs}
          onStart={() => setStep({ at: "DOOR" })}
          onUndo={notThere}
        />
      );
    case "DOOR":
      return door();
    case "SCAN":
      return (
        <Scan
          title={t("door.title")}
          step={stepWords}
          onNumber={(number) => {
            const isRight = number === delivery.number;
            feel(isRight ? "RIGHT" : "WRONG");
            if (isRight) scannedAt.current = app.phone.elapsedMs();
            setStep(isRight ? { at: "RIGHT" } : { at: "WRONG", scanned: number });
          }}
          onBack={() => setStep({ at: "DOOR" })}
        />
      );
    case "WRONG":
      return (
        <WrongParcel
          scanned={step.scanned}
          wanted={delivery.number}
          onAgain={() => setStep({ at: "SCAN" })}
          onNotInBag={() => go.open({ name: "missing" })}
        />
      );
    case "RIGHT":
      return (
        <RightParcel
          delivery={delivery}
          isSealed={job?.parcels.find((one) => one.parcelId === parcelId)?.isSealed ?? null}
          mustPay={isPayingStill}
          onNext={() => setStep(afterLook())}
          onNotOrdered={() => couldNot("NOT_ORDERED")}
          onDamaged={() => couldNot()}
          onBack={() => setStep({ at: "DOOR" })}
        />
      );
    case "PROOF":
      return (
        <Proof
          purpose="DELIVER"
          parcelId={parcelId}
          grant={grant}
          circumstances={async () => {
            const position = await positionNow(app.phone);
            const pin = job?.place.pin?.position ?? null;
            const metres = position && pin ? metresBetween(position, pin) : null;
            return { position, distance_to_place_m: metres, evidence_refs: [] };
          }}
          onAccepted={() => setStep({ at: "GIVE" })}
          onNoCode={() => setStep({ at: "NO_CODE", state: "READY" })}
          onGoOn={leave}
          onBack={() => setStep({ at: "RIGHT" })}
        />
      );
    case "NO_CODE":
      return (
        <NoCode
          state={step.state}
          onHasIt={() => setStep({ at: "SCAN" })}
          onBack={() => setStep({ at: "DOOR" })}
          onResend={async () => {
            const { state } = await desk.server.codes.resend(parcelId, desk.newKey());
            const next: ResendState =
              state === "OK"
                ? "SENT"
                : state === "NOT_AVAILABLE" || state === "NO_NETWORK"
                  ? state
                  : "UNKNOWN";
            setStep({ at: "NO_CODE", state: next });
          }}
        />
      );
    case "ELSE":
      return (
        <SomeoneElse
          delivery={delivery}
          onHasCode={() => setStep({ at: "SCAN" })}
          onCall={number === null ? null : () => callOnRecord(app, parcelId, number)}
          onCallSupport={shell.callSupport}
          onNotHere={() => couldNot()}
          onDied={() => setStep({ at: "DIED" })}
          onKeep={leave}
          onBack={() => setStep({ at: "DOOR" })}
        />
      );
    case "DIED":
      return <PersonDied onKeep={leave} onBack={() => setStep({ at: "ELSE" })} />;
    case "TILL":
      return pay === null || isPaid ? (
        <SellerAnswered
          how="ANSWERED"
          isInHand={isInHand()}
          atMs={clock.nowMs()}
          onNext={() => setStep(afterMoney())}
        />
      ) : isOnline ? (
        <ShowTill
          person={delivery.person}
          pay={pay}
          onSaysPaid={saysPaid}
          onNotSame={() => setStep({ at: "NOT_SAME" })}
          onWillNot={() => setStep({ at: "WILL_NOT" })}
          onBack={() => setStep({ at: "RIGHT" })}
        />
      ) : (
        <DoNotPayYet
          person={delivery.person}
          onLook={() => desk.wake()}
          onKeep={leave}
          onPaidAlready={saysPaid}
          onBack={() => setStep({ at: "RIGHT" })}
        />
      );
    case "NOT_SAME":
      return <TillNotSame onKeep={leave} onBack={() => setStep({ at: "TILL" })} />;
    case "WILL_NOT":
      return (
        <WillNotPay
          onNoMoney={leave}
          onRefuses={() => couldNot()}
          onThoughtPaid={saysPaid}
          onBack={() => setStep({ at: "TILL" })}
        />
      );
    case "WAIT_SELLER":
      return (
        <SellerClock sinceMs={visit.claimedPaidAtMs ?? visit.arrivedAtMs}>
          {(waitedMs) => (
            <WaitForSeller
              saidAtMs={visit.claimedPaidAtMs ?? visit.arrivedAtMs}
              waitedMs={waitedMs}
              answerMs={view.visitTerms.sellerAnswerMs}
              isOnline={isOnline}
              answer="NONE"
              onCheck={() => desk.wake()}
              onLeave={() =>
                keep(
                  () => leaveUnanswered(waitedMs),
                  () => setStep({ at: "LEFT" }),
                )
              }
            />
          )}
        </SellerClock>
      );
    case "ANSWERED":
      return (
        <SellerAnswered
          how="ANSWERED"
          isInHand={isInHand()}
          atMs={answeredAtMs ?? clock.nowMs()}
          onNext={() => setStep(afterMoney())}
        />
      );
  }

  function door() {
    return (
      <AtDoor
        delivery={delivery}
        arrivedAtMs={visit?.arrivedAtMs ?? clock.nowMs()}
        where={whereIs(visit)}
        pay={pay}
        isPaid={isPaid}
        isScanned={isInHand()}
        onScan={() => setStep({ at: isInHand() ? "RIGHT" : "SCAN" })}
        onNotThere={notThere}
        onSomeoneElse={() => setStep({ at: "ELSE" })}
        onNobody={() => couldNot("NOBODY")}
        onNotSafe={() => couldNot("UNSAFE")}
        onBack={go.back}
      />
    );
  }

  function saysPaid() {
    return keep(
      async () => {
        await desk.record({
          kind: "PAYMENT_CLAIMED",
          payload: { parcel_id: parcelId },
          idempotencyKey: claim.key(),
        });
        await desk.visits.claimedPaid(parcelId, clock.nowMs());
        await desk.refresh();
      },
      () => setStep({ at: "WAIT_SELLER" }),
    );
  }
}
