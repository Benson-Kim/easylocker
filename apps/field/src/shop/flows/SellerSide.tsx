import { useCallback, useState } from "react";

import { Proof } from "../../app/flows/Proof";
import { Scan } from "../../app/flows/Scan";
import { useFeel, useStatus } from "../../app/useWork";
import { useText } from "../../i18n/translate";
import {
  Collected,
  DamagedBefore,
  LookItOver,
  MayNotTake,
  SellerNoCode,
} from "../../screens/collect";
import { FetchIt } from "../../screens/shop/handOut";
import { useShop } from "../useShop";

/** A seller who fetches a parcel again, with the return code. */
export function SellerBack(props: { readonly parcelId: string; readonly scannedAt?: number }) {
  const { parcelId } = props;
  const { desk, go } = useShop();
  const { t, times } = useText();
  const feel = useFeel();
  const { pendingCount } = useStatus();
  const [step, setStep] = useState<"FETCH" | "SCAN" | "PROOF" | "NO_CODE" | "DONE">("FETCH");
  const [atMs, setAt] = useState(0);
  const [shelf] = useState(() => desk.shelfOf(parcelId));
  const [isScanned, setScanned] = useState(props.scannedAt !== undefined);
  const grant = useCallback(() => desk.grantFor(parcelId, "RETURN"), [desk, parcelId]);
  const number = desk.numberOf(parcelId);
  switch (step) {
    case "FETCH":
      return (
        <FetchIt
          title={t("back.title")}
          delivery={{ person: null, place: null, directions: null, number }}
          shelf={shelf}
          pays={false}
          isScanned={isScanned}
          onScan={() => setStep(isScanned ? "PROOF" : "SCAN")}
          onNotFound={() => go.swap({ name: "lost", parcelId })}
          onHold={null}
          onSomeoneElse={null}
          onBack={go.back}
        />
      );
    case "SCAN":
      return (
        <Scan
          title={t("back.title")}
          prompt={t("back.fetch")}
          onNumber={(seen) => {
            const isRight = seen === number;
            feel(isRight ? "RIGHT" : "WRONG");
            setScanned(isRight);
            setStep(isRight ? "PROOF" : "FETCH");
          }}
          onBack={() => setStep("FETCH")}
        />
      );
    case "PROOF":
      return (
        <Proof
          purpose="RETURN"
          parcelId={parcelId}
          grant={grant}
          onAccepted={async (at) => {
            setAt(at);
            await desk.gave(parcelId).catch(() => undefined);
            setStep("DONE");
          }}
          onNoCode={() => setStep("NO_CODE")}
          onGoOn={go.home}
          onBack={() => setStep("FETCH")}
        />
      );
    case "NO_CODE":
      return <SellerNoCode onHasIt={() => setStep("PROOF")} onLeave={go.home} />;
    case "DONE":
      return (
        <Collected
          parcel={{ number, goesTo: null, by: null }}
          at={times.clock(atMs)}
          isSent={pendingCount === 0}
          isReturn
          onNext={go.home}
          onDone={go.home}
        />
      );
  }
}

type Step =
  | { readonly at: "SCAN" }
  | { readonly at: "NOT_OURS"; readonly number: string }
  | { readonly at: "LOOK" | "DAMAGED" | "PROOF" | "NO_CODE"; readonly parcelId: string };

/** A seller who leaves a parcel at the counter, with the collect code. */
export function FromSeller() {
  const { desk, go } = useShop();
  const { t } = useText();
  const feel = useFeel();
  const [step, setStep] = useState<Step>({ at: "SCAN" });
  const parcelId = "parcelId" in step ? step.parcelId : null;
  const grant = useCallback(
    () => (parcelId === null ? null : desk.grantFor(parcelId, "COLLECT")),
    [desk, parcelId],
  );
  switch (step.at) {
    case "SCAN":
      return (
        <Scan
          title={t("more.fromSeller")}
          onNumber={(number) => {
            const found = desk.parcelIdOf(number);
            if (found !== null && desk.getView().here.some((one) => one.parcelId === found)) {
              feel("AGAIN");
              return go.swap({ name: "parcel", parcelId: found });
            }
            const isOurs = found !== null && desk.grantFor(found, "COLLECT") !== null;
            feel(isOurs ? "RIGHT" : "WRONG");
            setStep(isOurs ? { at: "LOOK", parcelId: found } : { at: "NOT_OURS", number });
          }}
          onBack={go.back}
        />
      );
    case "NOT_OURS":
      return (
        <MayNotTake
          why="OTHER_RIDER"
          number={step.number}
          onAgain={async () => {
            await desk.wake();
            setStep({ at: "SCAN" });
          }}
          onLeave={go.home}
        />
      );
    case "LOOK":
      return (
        <LookItOver
          number={desk.numberOf(step.parcelId)}
          booked={null}
          onMeasure={null}
          onNext={() => setStep({ at: "PROOF", parcelId: step.parcelId })}
          onDamaged={() => setStep({ at: "DAMAGED", parcelId: step.parcelId })}
          onBack={() => setStep({ at: "SCAN" })}
        />
      );
    case "DAMAGED":
      return (
        <DamagedBefore
          onPacked={() => setStep({ at: "LOOK", parcelId: step.parcelId })}
          onLeave={() => setStep({ at: "SCAN" })}
        />
      );
    case "PROOF":
      return (
        <Proof
          purpose="COLLECT"
          parcelId={step.parcelId}
          grant={grant}
          onAccepted={() => go.swap({ name: "shelf", parcelIds: [step.parcelId] })}
          onNoCode={() => setStep({ at: "NO_CODE", parcelId: step.parcelId })}
          onGoOn={go.home}
          onBack={() => setStep({ at: "LOOK", parcelId: step.parcelId })}
        />
      );
    case "NO_CODE":
      return (
        <SellerNoCode
          onHasIt={() => setStep({ at: "PROOF", parcelId: step.parcelId })}
          onLeave={go.home}
        />
      );
  }
}
