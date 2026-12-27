import { useEffect, useMemo, useRef, useState } from "react";

import { useText } from "../../i18n/translate";
import { OfflineError } from "../../offline/errors";
import type { AttemptReason } from "../../screens/waiting";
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
import { WaitMeter } from "../../work/visits";
import { callFor } from "../actions";
import { useApp, useDesk, useFeel, useKey, useStatus } from "../useApp";
import { Loading } from "./Small";

type Step =
  | { readonly at: "WHY" | "NOBODY" | "EARLY" | "REFUSED" | "SAVED" | "UNSAFE" }
  | {
      readonly at: "CHECK";
      readonly reason: AttemptReason;
      readonly from: "WHY" | "NOBODY" | "REFUSED";
    };

export interface CouldNotProps {
  readonly parcelId: string;
  readonly start: "ASK" | "NOBODY" | "UNSAFE";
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
  const { key } = useKey();
  const [step, setStep] = useState<Step>({
    at: props.start === "ASK" ? "WHY" : props.start,
  });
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

  const since = visit?.arrivedAtMs ?? clock.nowMs();
  const read = useMemo(() => {
    const meter = new WaitMeter(since, clock.nowMs(), phone.elapsedMs);
    return () => meter.read();
  }, [since, clock, phone]);
  const waitedMs = useTick(read, 1_000);

  const save = async (reason: AttemptReason): Promise<boolean> => {
    try {
      const event = await desk.record({
        kind: "ATTEMPT_FAILED",
        payload: { parcel_id: parcelId, leg_id: legOf(), reason },
        idempotencyKey: key(),
      });
      setSavedAt(event.occurred_at_ms);
      setProblem(null);
      await desk.visits.leave(parcelId, clock.nowMs()).catch(() => undefined);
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
  const legOf = () => desk.grantFor(parcelId, "HANDOVER")?.leg_id ?? null;
  const unsafe = async () => {
    setStep({ at: "UNSAFE" });
    await save("UNSAFE");
  };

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
        onSafe={go.home}
        onSaveAgain={() => save("UNSAFE")}
        onEmergency={() => void phone.open.dialler("999")}
      />
    );
  }
  if (step.at === "SAVED") {
    return (
      <StillHaveIt delivery={delivery} isSent={pendingCount === 0} takeTo={null} onNext={go.home} />
    );
  }
  if (step.at === "CHECK") {
    return (
      <CheckAttempt
        reason={step.reason}
        visit={visit}
        waitedMs={waitedMs}
        problem={problem}
        onSave={async () => {
          if (await save(step.reason)) setStep({ at: "SAVED" });
        }}
        onBack={() => setStep({ at: step.from })}
      />
    );
  }
  if (step.at === "REFUSED") {
    return (
      <TheyRefuse
        onNext={() => setStep({ at: "CHECK", reason: "REFUSED", from: "REFUSED" })}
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
        onLeave={async (reason) => {
          if (reason === "NOT_SAFE") return unsafe();
          setStep((await save("NOT_ANSWERING")) ? { at: "SAVED" } : checkNobody);
        }}
      />
    );
  }
  return (
    <NobodyAnswers
      delivery={delivery}
      visit={visit}
      waitedMs={waitedMs}
      onCall={() => callFor(app, parcelId)}
      onRecord={() => setStep(checkNobody)}
      onLeave={() => setStep({ at: "EARLY" })}
      onCame={() => go.swap({ name: "deliver", parcelId })}
      onNotSafe={unsafe}
    />
  );
}

const checkNobody: Step = { at: "CHECK", reason: "NOT_ANSWERING", from: "NOBODY" };
