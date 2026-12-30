import { useCallback, useState } from "react";

import { useText } from "../../i18n/translate";
import {
  Collected,
  DamagedBefore,
  LookItOver,
  MayNotTake,
  Measure,
  type Measured,
  MeasureResult,
  NotCollected,
  SellerNoCode,
  ToCollect,
} from "../../screens/collect";
import { Button } from "../../ui/basics";
import { useApp, useDesk, useFeel, useAnswer } from "../useApp";
import { Proof } from "../../app/flows/Proof";
import { Scan } from "../../app/flows/Scan";

type Step =
  | { readonly at: "SCAN" | "CANNOT_RECORD" }
  | { readonly at: "NOT_MINE"; readonly number: string }
  | { readonly at: "BLOCKED"; readonly parcelId: string; readonly why: "FEE" | "FIRST_PARCEL" }
  | {
      readonly at: "LOOK" | "MEASURE" | "DAMAGED" | "PROOF" | "NO_CODE";
      readonly parcelId: string;
    }
  | { readonly at: "MEASURED"; readonly parcelId: string; readonly measured: Measured }
  | { readonly at: "DONE"; readonly parcelId: string; readonly atMs: number };

export interface CollectProps {
  readonly jobId: string | null;
  readonly parcelId: string | null;
  readonly purpose: "COLLECT" | "RETURN";
}

/** Takes parcels from a seller, or gives one back. Both end with the seller's own code. */
export function Collect(props: CollectProps) {
  const { purpose } = props;
  const { desk, go } = useApp();
  const { t, times } = useText();
  const feel = useFeel();
  const view = useDesk();
  const isReturn = purpose === "RETURN";
  const jobs = view.work?.state === "OK" ? view.work.value.jobs : [];
  const job = jobs.find(({ id }) => id === props.jobId) ?? null;
  const [done, setDone] = useState<ReadonlySet<string>>(new Set());

  const firstStep = (parcelId: string): Step => {
    if (isReturn) return { at: "PROOF", parcelId };
    const parcel = desk.jobOf(parcelId)?.parcels.find((one) => one.parcelId === parcelId);
    if (parcel?.blockedBy) return { at: "BLOCKED", parcelId, why: parcel.blockedBy };
    return { at: "LOOK", parcelId };
  };
  const [step, setStep] = useState<Step>(
    props.parcelId === null ? { at: "SCAN" } : firstStep(props.parcelId),
  );
  const parcelId = "parcelId" in step ? step.parcelId : null;
  const answer = useAnswer("parcelId" in step ? [step.parcelId] : []);
  const grant = useCallback(
    () => (parcelId === null ? null : desk.grantFor(parcelId, purpose)),
    [desk, parcelId, purpose],
  );
  const booked =
    desk.jobOf(parcelId ?? "")?.parcels.find((one) => one.parcelId === parcelId)?.booked ?? null;
  const toScan = () => setStep({ at: "SCAN" });

  switch (step.at) {
    case "SCAN":
      return (
        <Scan
          title={t(isReturn ? "return.title" : "collect.title")}
          step={t("door.step", { n: 1, of: 4 })}
          onNumber={(number) => {
            const found = desk.parcelIdOf(number);
            const isMine =
              found !== null &&
              (desk.grantFor(found, purpose) !== null ||
                (job?.parcels.some((one) => one.parcelId === found) ?? false));
            const isHeld = view.held.some(({ custody }) => custody.parcelId === found);
            feel(isMine && !isHeld ? "RIGHT" : isHeld ? "AGAIN" : "WRONG");
            if (isHeld && found !== null && !isReturn)
              return go.swap({ name: "parcel", parcelId: found });
            setStep(isMine && found !== null ? firstStep(found) : { at: "NOT_MINE", number });
          }}
          onBack={go.back}
          footer={
            !isReturn && (
              <Button
                kind="second"
                icon="forbidden"
                label={t("collect.nothingReady")}
                onPress={() => setStep({ at: "CANNOT_RECORD" })}
              />
            )
          }
        >
          {job !== null && <ToCollect parcels={job.parcels} done={done} />}
        </Scan>
      );
    case "NOT_MINE":
      return (
        <MayNotTake why="OTHER_RIDER" number={step.number} onAgain={toScan} onLeave={go.home} />
      );
    case "BLOCKED":
      return (
        <MayNotTake
          why={step.why}
          number={desk.numberOf(step.parcelId) ?? ""}
          onAgain={async () => {
            await desk.wake();
            setStep(step.why === "FEE" ? firstStep(step.parcelId) : { at: "SCAN" });
          }}
          onLeave={go.home}
        />
      );
    case "MEASURE":
      return booked === null ? null : (
        <Measure
          number={desk.numberOf(step.parcelId) ?? ""}
          booked={booked}
          onMeasured={(measured) => setStep({ at: "MEASURED", parcelId: step.parcelId, measured })}
          onDamaged={() => setStep({ at: "DAMAGED", parcelId: step.parcelId })}
          onBack={() => setStep({ at: "LOOK", parcelId: step.parcelId })}
        />
      );
    case "MEASURED":
      return booked === null ? null : (
        <MeasureResult
          measured={step.measured}
          booked={booked}
          onNext={() => setStep({ at: "PROOF", parcelId: step.parcelId })}
          onMeasureAgain={() => setStep({ at: "MEASURE", parcelId: step.parcelId })}
          onDamaged={() => setStep({ at: "DAMAGED", parcelId: step.parcelId })}
          onLeave={toScan}
        />
      );
    case "LOOK":
      return (
        <LookItOver
          number={desk.numberOf(step.parcelId)}
          booked={booked}
          onMeasure={
            booked === null ? null : () => setStep({ at: "MEASURE", parcelId: step.parcelId })
          }
          onNext={() => setStep({ at: "PROOF", parcelId: step.parcelId })}
          onDamaged={() => setStep({ at: "DAMAGED", parcelId: step.parcelId })}
          onBack={go.back}
        />
      );
    case "DAMAGED":
      return <DamagedBefore onPacked={() => setStep(firstStep(step.parcelId))} onLeave={toScan} />;
    case "PROOF":
      return (
        <Proof
          key={step.parcelId}
          purpose={purpose}
          parcelId={step.parcelId}
          grant={grant}
          onAccepted={(atMs) => {
            setDone(new Set([...done, step.parcelId]));
            setStep({ at: "DONE", parcelId: step.parcelId, atMs });
          }}
          onNoCode={() => setStep({ at: "NO_CODE", parcelId: step.parcelId })}
          onGoOn={go.home}
          onBack={isReturn ? go.back : () => setStep(firstStep(step.parcelId))}
        />
      );
    case "NO_CODE":
      return (
        <SellerNoCode
          onHasIt={() => setStep({ at: "PROOF", parcelId: step.parcelId })}
          onLeave={isReturn ? go.home : toScan}
        />
      );
    case "DONE": {
      const delivery = desk.jobOf(step.parcelId);
      return (
        <Collected
          parcel={{
            number: desk.numberOf(step.parcelId),
            goesTo: delivery?.kind === "DELIVER" ? delivery.place.name : null,
            by: null,
          }}
          at={times.clock(step.atMs)}
          answer={answer}
          isReturn={isReturn}
          onNext={toScan}
          onDone={go.home}
        />
      );
    }
    case "CANNOT_RECORD":
      return (
        <NotCollected
          state="NOT_AVAILABLE"
          arrived={null}
          onSave={() => undefined}
          onDone={go.home}
          onBack={toScan}
        />
      );
  }
}
