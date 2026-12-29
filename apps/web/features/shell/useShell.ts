"use client";

import { useCallback, useMemo, useRef, useState } from "react";

import { type SyncState, unsentCount } from "../../components/syncNotices";
import type { PageId } from "../../lib/navigation/entries";
import { menuFor } from "../../lib/navigation/menu";
import {
  currentOrganisation,
  type Holdings,
  type Session,
  type ShellDialog,
  signOutStep,
} from "./model";

export const nothingHeld: Holdings = { drafts: 0, unanswered: 0, unfinished: 0 };

export interface ShellActions {
  switchOrganisation: (organisationId: string) => void;
  signOut: () => void;
}

export interface ShellOptions {
  session: Session;
  sync: SyncState;
  actions: ShellActions;
  holdings: () => Holdings;
  initialDialog?: ShellDialog | null;
  closedPages: readonly PageId[];
}

export function useShell(options: ShellOptions) {
  const { session, sync, actions, holdings, initialDialog = null, closedPages } = options;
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
  const menu = useMemo(
    () => menuFor(organisation.permissions, closedPages),
    [organisation.permissions, closedPages],
  );
  const unsent = unsentCount(sync);
  const [held, setHeld] = useState<Holdings>(nothingHeld);

  return {
    dialog,
    main,
    menu,
    organisation,
    unsent,
    held,
    open: change,
    close: () => change(null),
    returnFocus,
    switchOrganisation: (id: string) => {
      change(null);
      if (id !== organisation.id) actions.switchOrganisation(id);
    },
    requestSignOut: () => {
      const now = holdings();
      setHeld(now);
      if (signOutStep(unsent, now.unfinished) === "confirm") change("signOut");
      else actions.signOut();
    },
    confirmSignOut: () => {
      change(null);
      actions.signOut();
    },
  };
}
