"use client";

import { Button } from "antd";
import { useEffect, useRef, useState } from "react";

import { manyParcels, type Wait } from "../../lib/api/failure";
import { formatPhone } from "../../lib/format/phone";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "../HiddenPhone.module.css";
import { useWaitWords } from "../useWaitWords";
import { useStaff } from "./StaffContext";

export interface Contact {
  phone: string;
  email: string | null;
}

/** Each call is written down with who asked, and counts. */
export type ReadContact = (parcelId: string, signal: AbortSignal) => Promise<Contact>;

type State =
  | { kind: "hidden"; contact: Contact | null }
  | { kind: "asking" }
  | { kind: "shown"; contact: Contact }
  | { kind: "waiting"; wait: Wait }
  | { kind: "failed" };

function Refused({ wait }: { wait: Wait }) {
  const { t } = useLanguage();
  const { when } = useWaitWords(wait);
  return <>{`${t("contact.tooMany")} ${when}`}</>;
}

/**
 * How to reach the buyer of one parcel. The server is asked only when somebody presses, never
 * before and never again by itself, because it writes down who saw the number.
 */
export function AskedPhone({ parcelId, read }: { parcelId: string; read: ReadContact }) {
  const { t } = useLanguage();
  const { online } = useStaff();
  const [state, setState] = useState<State>({ kind: "hidden", contact: null });
  const asked = useRef<AbortController | null>(null);
  useEffect(() => () => asked.current?.abort(), []);

  const show = async (known: Contact | null) => {
    if (known) return setState({ kind: "shown", contact: known });
    const asking = new AbortController();
    asked.current = asking;
    setState({ kind: "asking" });
    try {
      const contact = await read(parcelId, asking.signal);
      if (!asking.signal.aborted) setState({ kind: "shown", contact });
    } catch (error) {
      if (asking.signal.aborted) return;
      const wait = manyParcels(error);
      setState(wait ? { kind: "waiting", wait } : { kind: "failed" });
    }
  };
  const isShown = state.kind === "shown";
  const known = state.kind === "hidden" ? state.contact : null;
  return (
    <span className={styles.asked}>
      <span className={styles.line}>
        <span aria-live="polite">
          {isShown ? formatPhone(state.contact.phone) : t("phone.hidden")}
          {isShown && state.contact.email ? (
            <>
              <br />
              {state.contact.email}
            </>
          ) : null}
        </span>
        <Button
          loading={state.kind === "asking"}
          disabled={!online && !isShown && !known}
          onClick={() =>
            isShown ? setState({ kind: "hidden", contact: state.contact }) : void show(known)
          }
        >
          {t(isShown ? "phone.hide" : "phone.show")}
        </Button>
      </span>
      <span className={styles.note} role="status">
        {state.kind === "waiting" ? (
          <Refused wait={state.wait} />
        ) : (
          t(
            state.kind === "failed"
              ? "contact.failed"
              : isShown || known
                ? "contact.recorded"
                : "contact.willBeRecorded",
          )
        )}
      </span>
    </span>
  );
}
