"use client";

import { Button } from "antd";
import { useCallback, useState } from "react";

import type { Wait } from "../../lib/api/failure";
import { formatPhone } from "../../lib/format/phone";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "../HiddenPhone.module.css";
import { useWaitWords } from "../useWaitWords";
import { useStaff } from "./StaffContext";
import { useAsked } from "./useAsked";

export interface Contact {
  phone: string;
  email: string | null;
}

/** Each call is written down with who asked, and counts. */
export type ReadContact = (parcelId: string, signal: AbortSignal) => Promise<Contact>;

export function Refused({ wait }: { wait: Wait }) {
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
  const { state, ask } = useAsked(
    useCallback((signal: AbortSignal) => read(parcelId, signal), [read, parcelId]),
  );
  const [isHidden, setIsHidden] = useState(false);
  const contact = state.kind === "known" ? state.value : null;
  const isShown = contact !== null && !isHidden;
  return (
    <span className={styles.asked}>
      <span className={styles.line}>
        <span aria-live="polite">
          {isShown ? formatPhone(contact.phone) : t("phone.hidden")}
          {isShown && contact.email ? (
            <>
              <br />
              {contact.email}
            </>
          ) : null}
        </span>
        <Button
          loading={state.kind === "asking"}
          disabled={!online && contact === null}
          onClick={() => {
            if (contact === null) void ask();
            else setIsHidden(isShown);
          }}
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
              : contact
                ? "contact.recorded"
                : "contact.willBeRecorded",
          )
        )}
      </span>
    </span>
  );
}
