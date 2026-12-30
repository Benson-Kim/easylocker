import { useState } from "react";

import { SignInFlow } from "../../app/SignInFlow";
import { useOnline } from "../../app/useWork";
import type { RandomSource } from "../../offline/ports";
import { MakePin, NoPin, type PinState, TypePin } from "../../screens/shop/pin";
import type { Person, Session } from "../../server/session";
import type { CheckedBy } from "../people";
import type { ShopDesk } from "../shopDesk";
import { useShop } from "../useShop";

export type PinStep =
  | { readonly at: "TYPE"; readonly waitMs: number }
  | { readonly at: "NONE"; readonly why: "NONE_YET" | "FORGOT"; readonly keeper: Person | null }
  | { readonly at: "KEEPER"; readonly keeper: Person }
  | { readonly at: "SMS" }
  /** They have shown who they are. `isServing` when they did so by signing in. */
  | { readonly at: "MAKE"; readonly maker: Person; readonly isServing: boolean };

const TYPING: PinState = { kind: "TYPING" };
const stateAfter = (waitMs: number, nowMs: number): PinState =>
  waitMs > 0 ? { kind: "WAIT", untilMs: nowMs + waitMs } : TYPING;

/** What stands between a tapped name and serving under it. Null when nothing does. */
export async function pinStepFor(desk: ShopDesk, person: Person): Promise<PinStep | null> {
  if (!desk.asksForPins) return null;
  if (await desk.pins.has(person.id)) {
    return { at: "TYPE", waitMs: await desk.pins.waitMs(person.id) };
  }
  if (!(await desk.offersPin(person))) return null;
  return { at: "NONE", why: "NONE_YET", keeper: null };
}

/** The person proves who they are, or goes on without. It never stops anybody from serving. */
export function PinFlow(props: {
  readonly person: Person;
  readonly start: PinStep;
  readonly session: Session;
  readonly random: RandomSource;
  /** They signed in with the SMS code, and are on duty already. */
  readonly onSignedIn: () => Promise<Person | null>;
  readonly onDone: () => void;
  readonly onBack: () => void;
}) {
  const { person, onDone, onBack } = props;
  const { desk, clock } = useShop();
  const isOnline = useOnline();
  const [step, setStep] = useState<PinStep>(props.start);
  const [state, setState] = useState<PinState>(() =>
    props.start.at === "TYPE" ? stateAfter(props.start.waitMs, clock.nowMs()) : TYPING,
  );
  const serve = async (checkedBy: CheckedBy) => {
    await desk.serve(person, checkedBy);
    onDone();
  };
  const goOn = () => serve(null);
  const move = (next: PinStep) => {
    setState(TYPING);
    setStep(next);
  };
  const typed = (whose: Person, onRight: () => Promise<unknown>) => async (pin: string) => {
    const answer = await desk.pins.check(whose.id, pin);
    if (answer.state === "RIGHT") return onRight();
    if (answer.state === "WAIT") {
      return setState(stateAfter(answer.forMs, clock.nowMs()));
    }
    setState({ kind: "WRONG", triesLeft: answer.triesLeft });
  };

  switch (step.at) {
    case "TYPE":
      return (
        <TypePin
          name={person.name}
          state={state}
          nowMs={() => clock.nowMs()}
          onPin={typed(person, () => serve("PIN"))}
          onForgot={async () =>
            move({ at: "NONE", why: "FORGOT", keeper: await desk.clearerFor(person) })
          }
          onGoOn={goOn}
          onBack={onBack}
        />
      );
    case "NONE": {
      const { keeper, why } = step;
      return (
        <NoPin
          name={person.name}
          why={why}
          isOnline={isOnline}
          keeper={keeper?.name ?? null}
          onCode={() => move({ at: "SMS" })}
          onKeeper={() => keeper && move({ at: "KEEPER", keeper })}
          onGoOn={goOn}
          onBack={onBack}
        />
      );
    }
    case "KEEPER":
      return (
        <TypePin
          name={step.keeper.name}
          clearsFor={person.name}
          state={state}
          nowMs={() => clock.nowMs()}
          onPin={typed(step.keeper, async () => {
            await desk.pins.forget(person.id);
            move({ at: "MAKE", maker: person, isServing: false });
          })}
          onForgot={null}
          onGoOn={goOn}
          onBack={onBack}
        />
      );
    case "SMS":
      return (
        <SignInFlow
          session={props.session}
          random={props.random}
          onDone={async () => {
            const who = await props.onSignedIn();
            if (who === null) return onBack();
            const isForgotten = who.id === person.id;
            if (!isForgotten && (await desk.pins.has(who.id))) return onDone();
            move({ at: "MAKE", maker: who, isServing: true });
          }}
          onLeave={() => move({ at: "NONE", why: "NONE_YET", keeper: null })}
        />
      );
    case "MAKE":
      return (
        <MakePin
          name={step.maker.name}
          onMade={async (pin) => {
            await desk.pins.set(step.maker.id, pin);
            return step.isServing ? onDone() : serve("PIN");
          }}
          onLater={() => (step.isServing ? onDone() : goOn())}
        />
      );
  }
}
