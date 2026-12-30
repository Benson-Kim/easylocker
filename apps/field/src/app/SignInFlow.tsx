import { useState } from "react";

import { newId } from "../offline/crypto";
import type { RandomSource } from "../offline/ports";
import { PhoneTaken, type PhoneState, SignInCode, SignInPhone } from "../screens/start";
import type { Session } from "../server/session";

/** The number, then the code. The same two pages let one more person work on a shop's phone. */
export function SignInFlow(props: {
  readonly session: Session;
  readonly random: RandomSource;
  readonly onDone: () => Promise<void>;
  /** For one more person on a shop's phone, who can still go back to whoever was here. */
  readonly onLeave?: () => void;
}) {
  const { session, random, onDone } = props;
  const [phone, setPhone] = useState("");
  const [page, setPage] = useState<"PHONE" | "CODE" | "TAKEN">("PHONE");
  const [state, setState] = useState<PhoneState>({ kind: "READY" });
  const [code, setCode] = useState<"TYPING" | "NOT_RIGHT" | "NO_NETWORK">("TYPING");
  const key = () => newId(random);

  const ask = async (number: string) => {
    setPhone(number);
    const answer = await session.requestCode(number, key());
    if (answer === "DONE") {
      setState({ kind: "READY" });
      setCode("TYPING");
      return setPage("CODE");
    }
    setPage("PHONE");
    if (answer.kind === "BAD_PHONE") return setState({ kind: "READY", isBad: true });
    if (answer.kind === "NOT_RIGHT") return setState({ kind: "BROKEN", reference: null });
    setState(answer);
  };
  if (page === "TAKEN") return <PhoneTaken onBack={() => setPage("PHONE")} />;
  if (page === "CODE") {
    return (
      <SignInCode
        phoneEnding={phone.replace(/\D/g, "").slice(-3)}
        state={code}
        onCode={async (typed) => {
          const answer = await session.signIn(phone, typed, key());
          if (answer === "DONE") return onDone();
          if (answer.kind === "NOT_RIGHT") return setCode("NOT_RIGHT");
          if (answer.kind === "NO_NETWORK") return setCode("NO_NETWORK");
          setPage("PHONE");
          setState(answer.kind === "BAD_PHONE" ? { kind: "READY", isBad: true } : answer);
        }}
        onNewCode={() => ask(phone)}
        onChangePhone={() => setPage("PHONE")}
      />
    );
  }
  return (
    <SignInPhone
      key={state.kind}
      state={state}
      start={phone}
      onSend={ask}
      onPhoneTaken={props.onLeave ? null : () => setPage("TAKEN")}
      onBack={props.onLeave ?? null}
    />
  );
}
