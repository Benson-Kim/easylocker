"use client";

import { useCallback, useMemo, useRef, useState } from "react";

import { type SyncState, unsentCount } from "../../components/syncNotices";
import { menuFor } from "../../lib/navigation/menu";
import { currentOrganisation, type Session, type ShellDialog, signOutStep } from "./model";

export interface ShellActions {
  switchOrganisation: (organisationId: string) => void;
  signOut: () => void;
}

export interface ShellOptions {
  session: Session;
  sync: SyncState;
  actions: ShellActions;
  initialDialog?: ShellDialog | null;
}

export function useShell({ session, sync, actions, initialDialog = null }: ShellOptions) {
  const [dialog, setDialog] = useState<ShellDialog | null>(initialDialog);
  const dialogNow = useRef(dialog);
  const opener = useRef<HTMLElement | null>(null);
  const main = useRef<HTMLElement>(null);

  const change = useCallback((next: ShellDialog | null) => {
    if (dialogNow.current === null && document.activeElement instanceof HTMLElement) {
      opener.current = document.activeElement;
    }
    dialogNow.current = next;
    setDialog(next);
  }, []);

  /** One dialog can hand over to the next, so focus goes back only once none is open. */
  const returnFocus = useCallback(() => {
    if (dialogNow.current !== null) return;
    const target = opener.current?.isConnected ? opener.current : main.current;
    target?.focus();
  }, []);

  const organisation = currentOrganisation(session);
  const menu = useMemo(() => menuFor(organisation.permissions), [organisation.permissions]);
  const unsent = unsentCount(sync);

  return {
    dialog,
    main,
    menu,
    organisation,
    unsent,
    open: change,
    close: () => change(null),
    returnFocus,
    switchOrganisation: (id: string) => {
      change(null);
      if (id !== organisation.id) actions.switchOrganisation(id);
    },
    requestSignOut: () => {
      if (signOutStep(unsent) === "confirm") change("signOut");
      else actions.signOut();
    },
    confirmSignOut: () => {
      change(null);
      actions.signOut();
    },
  };
}
