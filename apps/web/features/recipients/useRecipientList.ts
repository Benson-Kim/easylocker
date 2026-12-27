"use client";

import { useCallback, useMemo, useState } from "react";

import { useKeptPlace } from "../../lib/listPlace";
import { usePaged } from "../../lib/usePaged";
import { recipientRow } from "./model";
import type { RecipientsPort } from "./port";

export interface RecipientListOptions {
  port: RecipientsPort;
  online: boolean;
  /** Hides the controls only. The server decides in the end. */
  canManage: boolean;
  canBook: boolean;
  onLoaded?: ((asOf: number) => void) | undefined;
  startsWith?: string;
  /** Said once, on coming back from the form. */
  done?: RecipientDone | null;
}

export type RecipientDone = { kind: "saved"; name: string } | { kind: "deleted" };

export function useRecipientList(options: RecipientListOptions) {
  const { port, online, canManage, canBook, onLoaded, startsWith = "", done = null } = options;
  const kept = useKeptPlace();
  const [search, setSearch] = useState(kept?.question ?? startsWith);
  const [typed, setTyped] = useState(search);
  const load = useCallback(
    (cursor: string | null, signal: AbortSignal) => port.list(search, cursor, signal),
    [port, search],
  );
  const list = usePaged({ load, online, onLoaded, kept, question: search });
  const { state } = list;
  const rows = useMemo(
    () => (state.kind === "ready" ? state.value.recipients.map(recipientRow) : []),
    [state],
  );
  return {
    list,
    rows,
    online,
    done,
    canManage,
    canBook,
    typed,
    setTyped,
    search,
    find: () => setSearch(typed.trim()),
    clear: () => {
      setTyped("");
      setSearch("");
    },
  };
}

export type RecipientListWorkflow = ReturnType<typeof useRecipientList>;
