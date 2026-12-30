import { useEffect, useMemo, useRef, useState } from "react";

import { useText } from "../../i18n/translate";
import { OfflineError } from "../../offline/errors";
import type { StopReason } from "../../offline/wire/payloads";
import type { AttemptReason } from "../../screens/waiting";
import type { Refusal } from "../riderDesk";
import {
  CheckAttempt,
  LeaveEarly,
  LeaveNow,
  NobodyAnswers,
  StillHaveIt,
  TheyRefuse,
  WhyNot,
} from "../../screens/waiting";
import { useTick } from "../../ui/field";
import { type EarlyReason, WaitMeter } from "../../work/visits";
import { callOnRecord } from "../actions";
import { useAlarm } from "../../app/useAlarm";
import {
  useApp,
  useDesk,
  useFeel,
  useKey,
  useNumberToCall,
  useStatus,
  useStop,
  useAnswer,
} from "../useApp";
import { Loading } from "../../app/flows/Small";

type Step =
  | { readonly at: "WHY" | "NOBODY" | "EARLY" | "REFUSED" | "SAVED" | "UNSAFE" }
  | { readonly at: "LEFT_EARLY"; readonly why: EarlyReason; readonly isTold: boolean }
  | {
      readonly at: "CHECK";
      readonly reason: AttemptReason;
      readonly refused?: Refusal;
      readonly from: "WHY" | "NOBODY" | "REFUSED";
    };

const FIRST: Readonly<Record<CouldNotProps["start"], Step>> = {
  ASK: { at: "WHY" },
  NOBODY: { at: "NOBODY" },
  UNSAFE: { at: "UNSAFE" },
  NOT_ORDERED: {
    at: "CHECK",
    reason: "REFUSED",
    refused: { said: "ordered", how: "MET" },
    from: "REFUSED",
  },
};

export interface CouldNotProps {
  readonly parcelId: string;
  readonly start: "ASK" | "NOBODY" | "UNSAFE" | "NOT_ORDERED";
}

/** Why a parcel stays with the rider. Fear is one press, is written at once, and asks nothing. */
export function CouldNot(props: CouldNotProps) {
  const { parcelId } = props;
  const app = useApp();
  const { desk, phone, clock, go } = app;
  const { t } = useText();
  const feel = useFeel();
  const view = useDesk();
  const { pendingCount } = useStatus();
  const answer = useAnswer([parcelId]);
  const { key } = useKey();
  const number = useNumberToCall(parcelId);
  const [step, setStep] = useState<Step>(FIRST[props.start]);
  const [problem, setProblem] = useState<"NOT_SAVED" | "FULL" | "STOPPED" | null>(null);
  const [savedAtMs, setSavedAt] = useState<number | null>(null);
  const current = view.visits.find((one) => one.parcelId === parcelId) ?? null;
  const [visit, setVisit] = useState(current);
  useEffect(() => {
    if (current !== null) setVisit(current);
  }, [current]);
  const held = view.held.find(({ custody }) => custody.parcelId === parcelId);
  const [delivery] = useState(
    held?.delivery ?? {
      person: null,
      place: null,
      directions: null,
      number: desk.numberOf(parcelId),
    },
  );

  useStop(current !== null);

  const since = visit?.arrivedAtMs ?? clock.nowMs();
  const read = useMemo(() => {
    const meter = new WaitMeter(since, clock.nowMs(), phone.elapsedMs);
    return () => meter.read();
  }, [since, clock, phone]);
  const waitedMs = useTick(read, 1_000);

  const save = async (reason: AttemptReason, refused?: Refusal): Promise<boolean> => {
    try {
      const event = await tell(reason, { refused });
      setSavedAt(event?.occurred_at_ms ?? null);
      setProblem(null);
      const why = refused === undefined ? {} : { refusedBecause: refused.said };
      await desk.visits.leave(parcelId, clock.nowMs(), why).catch(() => undefined);
      await desk.refresh();
      return true;
    } catch (error) {
      const code = error instanceof OfflineError ? error.code : null;
      const isStopped = code === "DEVICE_STOPPED" || code === "LOG_DAMAGED";
      setProblem(code === "STORAGE_FULL" ? "FULL" : isStopped ? "STOPPED" : "NOT_SAVED");
      feel("WRONG");
      return false;
    }
  };
  const tell = (
    reason: StopReason,
    more: { readonly because?: EarlyReason; readonly refused?: Refusal | undefined } = {},
  ) =>
    desk.couldNot({
      parcelId,
      reason,
      visit,
      waitedMs: visit === null ? 0 : read(),
      hasNumber: number !== null,
      ...more,
      idempotencyKey: key(),
    });
  const unsafe = async () => {
    setStep({ at: "UNSAFE" });
    await save("UNSAFE");
  };

  const told = useAlarm(step.at === "UNSAFE" ? "UNSAFE" : null);
  const hasWritten = useRef(false);
  useEffect(() => {
    if (props.start !== "UNSAFE" || hasWritten.current) return;
    hasWritten.current = true;
    void save("UNSAFE");
  });

  if (step.at === "UNSAFE") {
    return (
      <LeaveNow
        atMs={savedAtMs ?? clock.nowMs()}
        isSaved={savedAtMs !== null}
        told={told}
        isRecordSent={savedAtMs !== null && pendingCount === 0}
        onSafe={go.home}
        onSaveAgain={() => save("UNSAFE")}
        onEmergency={() => void phone.open.dialler("999")}
      />
    );
  }
  if (step.at === "SAVED") {
    return <StillHaveIt delivery={delivery} answer={answer} takeTo={null} onNext={go.home} />;
  }
  if (step.at === "LEFT_EARLY") {
    return (
      <StillHaveIt
        delivery={delivery}
        leftEarly={step.why}
        isTold={step.isTold}
        answer={answer}
        takeTo={null}
        onNext={go.home}
      />
    );
  }
  if (step.at === "CHECK") {
    return (
      <CheckAttempt
        reason={step.reason}
        refused={step.refused}
        isTold={step.reason === "REFUSED" ? view.tellsRefusals : view.tellsStops}
        visit={visit}
        waitedMs={waitedMs}
        problem={problem}
        onSave={async () => {
          if (await save(step.reason, step.refused)) setStep({ at: "SAVED" });
        }}
        onBack={() => setStep({ at: step.from })}
      />
    );
  }
  if (step.at === "REFUSED") {
    return (
      <TheyRefuse
        onNext={(refused) => setStep({ at: "CHECK", reason: "REFUSED", refused, from: "REFUSED" })}
        onBack={() => setStep({ at: "WHY" })}
      />
    );
  }
  if (step.at === "WHY" || visit === null) {
    if (step.at !== "WHY") return <Loading title={t("not.title")} />;
    return (
      <WhyNot
        visit={visit}
        onNobody={() => setStep({ at: "NOBODY" })}
        onReason={(reason) => {
          if (reason === "UNSAFE") return unsafe();
          if (reason === "REFUSED") return setStep({ at: "REFUSED" });
          return setStep({ at: "CHECK", reason, from: "WHY" });
        }}
        onBack={() => go.swap({ name: "deliver", parcelId })}
      />
    );
  }
  if (step.at === "EARLY") {
    return (
      <LeaveEarly
        visit={visit}
        waitedMs={waitedMs}
        onStay={() => setStep({ at: "NOBODY" })}
        problem={problem !== null}
        isTold={view.tellsStops}
        onLeave={async (reason) => {
          if (reason === "NOT_SAFE") return unsafe();
          try {
            const isTold = (await tell("LEFT_EARLY", { because: reason })) !== null;
            const left = desk.visits.leave(parcelId, clock.nowMs(), { leftEarly: reason });
            await (isTold ? left.catch(() => undefined) : left);
            setProblem(null);
            setStep({ at: "LEFT_EARLY", why: reason, isTold });
            await desk.refresh();
          } catch {
            setProblem("NOT_SAVED");
          }
        }}
      />
    );
  }
  return (
    <NobodyAnswers
      delivery={delivery}
      visit={visit}
      waitedMs={waitedMs}
      terms={view.visitTerms}
      canCall={number !== null}
      onCall={() => number !== null && callOnRecord(app, parcelId, number)}
      onRecord={() => setStep(checkNobody)}
      onLeave={() => setStep({ at: "EARLY" })}
      onCame={() => go.swap({ name: "deliver", parcelId })}
      onRefused={() => setStep({ at: "REFUSED" })}
      onNotSafe={unsafe}
    />
  );
}

const checkNobody: Step = { at: "CHECK", reason: "NOT_ANSWERING", from: "NOBODY" };
