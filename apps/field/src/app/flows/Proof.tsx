import { useEffect, useRef, useState } from "react";

import type { Circumstances, TakenBy } from "../../offline/wire/payloads";
import { NO_CIRCUMSTANCES } from "../../offline/wire/payloads";
import { Keep, NotMatched, type Obstacle, TypeProof } from "../../screens/handover";
import { afterCheck, afterFailure } from "../codeOutcome";
import type { Grant } from "../desk";
import { useWork, useFeel, useKey } from "../useWork";

type Step =
  | { readonly at: "DIGITS" }
  | { readonly at: "CODE"; readonly wasWrong: boolean }
  | { readonly at: "NOT_MATCHED" }
  | { readonly at: "KEEP"; readonly obstacle: Obstacle };

export interface ProofProps {
  readonly purpose: "DELIVER" | "COLLECT" | "RETURN";
  readonly parcelId: string;
  readonly grant: () => Grant | null;
  /** One reading of the place, at the moment of the check. */
  readonly circumstances?: () => Promise<Circumstances>;
  /** Who stands there, when it is not the buyer. */
  readonly takenBy?: TakenBy | null;
  /** After the record is on the phone, and only then. */
  readonly onAccepted: (atMs: number) => void;
  readonly onNoCode: () => void;
  readonly onGoOn: () => void;
  readonly onBack: () => void;
}

/**
 * Digits, code and the check. What is typed lives here until it is checked, and nowhere else. The
 * screen cannot be photographed meanwhile.
 */
export function Proof(props: ProofProps) {
  const { desk, phone } = useWork();
  const feel = useFeel();
  const { key, renew } = useKey();
  const isDelivery = props.purpose === "DELIVER";
  const first: Step = isDelivery ? { at: "DIGITS" } : { at: "CODE", wasWrong: false };
  const [step, setStep] = useState<Step>(first);
  const [triesLeft, setTriesLeft] = useState<number | null>(null);
  const [isChecking, setChecking] = useState(false);
  const digits = useRef<string | null>(null);
  const { grant } = props;

  useEffect(() => {
    void phone.guardScreen(true);
    return () => void phone.guardScreen(false);
  }, [phone]);

  useEffect(() => {
    let isHere = true;
    const read = async () => {
      const held = grant();
      const left = held === null ? null : await desk.core.grants.triesLeft(held.grant_id);
      if (!isHere) return;
      setTriesLeft(left);
      if (left === 0) setStep({ at: "KEEP", obstacle: { kind: "LOCKED" } });
    };
    void read().catch(() => undefined);
    return () => {
      isHere = false;
    };
  }, [desk, grant]);

  const again = () => {
    digits.current = null;
    setStep(first);
  };

  const check = async (code: string) => {
    const held = grant();
    const entry = { code, phoneSuffix: digits.current };
    if (held === null) {
      digits.current = null;
      feel("WRONG");
      setStep({ at: "KEEP", obstacle: { kind: "NO_CHECK", isOnline: phone.isOnline() } });
      return;
    }
    setChecking(true);
    try {
      const circumstances = (await props.circumstances?.()) ?? NO_CIRCUMSTANCES;
      const { result, triesLeft: left } = await desk.check(
        held.grant_id,
        entry,
        key(),
        circumstances,
        props.takenBy ?? null,
      );
      renew();
      setTriesLeft(left);
      const after = afterCheck(result, left);
      feel(after.kind === "ACCEPTED" ? "RIGHT" : "WRONG");
      if (after.kind === "ACCEPTED") return props.onAccepted(after.atMs);
      if (after.kind === "KEEP") return setStep({ at: "KEEP", obstacle: after.obstacle });
      setStep(isDelivery ? { at: "NOT_MATCHED" } : { at: "CODE", wasWrong: true });
    } catch (error) {
      feel("WRONG");
      const view = desk.getView();
      const stored = [...view.toGive, ...view.held].find(
        ({ custody }) => custody.parcelId === props.parcelId && custody.release?.isProven,
      );
      if (isDelivery && stored?.custody.release) {
        renew();
        return props.onAccepted(stored.custody.release.atMs);
      }
      setStep({ at: "KEEP", obstacle: afterFailure(error, phone.isOnline()) });
    } finally {
      digits.current = null;
      setChecking(false);
    }
  };

  switch (step.at) {
    case "DIGITS":
      return (
        <TypeProof
          key="digits"
          step="DIGITS"
          purpose={props.purpose}
          triesLeft={triesLeft}
          number={desk.numberOf(props.parcelId)}
          onDone={(typed) => {
            digits.current = typed;
            setStep({ at: "CODE", wasWrong: false });
          }}
          onNoCode={props.onNoCode}
          onBack={props.onBack}
        />
      );
    case "CODE":
      return (
        <TypeProof
          key="code"
          step="CODE"
          purpose={props.purpose}
          triesLeft={triesLeft}
          wasWrong={step.wasWrong}
          isChecking={isChecking}
          number={desk.numberOf(props.parcelId)}
          onDone={check}
          onNoCode={props.onNoCode}
          onBack={isDelivery ? again : props.onBack}
        />
      );
    case "NOT_MATCHED":
      return <NotMatched triesLeft={triesLeft} onAgain={again} onNoCode={props.onNoCode} />;
    case "KEEP":
      return (
        <Keep
          obstacle={step.obstacle}
          purpose={isDelivery ? "DELIVER" : "COLLECT"}
          onAgain={async () => {
            if (step.obstacle.kind === "NO_CHECK") await desk.wake();
            again();
          }}
          onGoOn={props.onGoOn}
        />
      );
  }
}
