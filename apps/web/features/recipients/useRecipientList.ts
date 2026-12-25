"use client";

import { useCallback, useMemo, useState } from "react";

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
  const [typed, setTyped] = useState(startsWith);
  const [search, setSearch] = useState(startsWith);
  const load = useCallback(
    (cursor: string | null, signal: AbortSignal) => port.list(search, cursor, signal),
    [port, search],
  );
  const list = usePaged({ load, online, onLoaded });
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
