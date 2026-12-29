import { useState } from "react";

import { useSaving } from "../../app/flows/CommonPages";
import { Scan } from "../../app/flows/Scan";
import { useText } from "../../i18n/translate";
import { AfterProblem, WhatIsWrong } from "../../screens/shop/handOut";
import { Words } from "../../ui/basics";
import type { ShopProblem } from "../../work/shopPorts";
import { mayTakeBack } from "../../work/takeBack";
import { useApp, useFeel, useKey, useStatus } from "../useApp";

/** At the door, after the hand-over: the buyer opens it and says that something is wrong. */
export function AfterGiven(props: {
  readonly parcelId: string;
  readonly givenAtMs: number;
  readonly onBack: () => void;
}) {
  const { parcelId } = props;
  const { desk, clock, go } = useApp();
  const { t } = useText();
  const feel = useFeel();
  const putBack = useKey();
  const report = useKey();
  const { pendingCount } = useStatus();
  const [step, setStep] = useState<"WHAT" | "SCAN" | "BACK" | "THEIRS">("WHAT");
  const [what, setWhat] = useState<ShopProblem>("DAMAGED");
  const [reference, setReference] = useState<string | null>(null);
  const saving = useSaving(props.onBack);
  if (saving.page) return saving.page;
  const number = desk.numberOf(parcelId);
  const { canTakeBackAtDoor } = desk.server;
  const tell = async (said: ShopProblem) => {
    const asked = desk.server.shop?.problem(parcelId, said, "", report.key());
    const answer = (await asked?.catch(() => null)) ?? null;
    setReference(answer?.state === "OK" ? answer.value : null);
  };
  switch (step) {
    case "WHAT":
      return (
        <WhatIsWrong
          number={number}
          isTooLate={!mayTakeBack(props.givenAtMs, clock.nowMs())}
          onTakeBack={
            canTakeBackAtDoor
              ? (said) => {
                  setWhat(said);
                  setStep("SCAN");
                }
              : null
          }
          onTheyKeep={async (said) => {
            await tell(said);
            setStep("THEIRS");
          }}
          onBack={props.onBack}
        />
      );
    case "SCAN":
      return (
        <Scan
          title={t("after.wrong")}
          prompt={t("after.scan")}
          onNumber={(seen) => {
            const isRight = seen === number;
            feel(isRight ? "RIGHT" : "WRONG");
            if (!isRight) return setStep("WHAT");
            return saving.save(async () => {
              await desk.putBack(parcelId, putBack.key());
              await tell(what);
              setStep("BACK");
            });
          }}
          onBack={() => setStep("WHAT")}
        >
          <Words>{t("after.asItIs")}</Words>
        </Scan>
      );
    case "BACK":
    case "THEIRS":
      return (
        <AfterProblem
          number={number}
          isBack={step === "BACK"}
          reference={reference}
          isSent={pendingCount === 0}
          onNext={go.home}
        />
      );
  }
}
