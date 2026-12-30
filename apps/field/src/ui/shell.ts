import { createContext, type ReactNode, useContext } from "react";

import type { Tab, TabItem } from "./field";
import type { SyncWords } from "./syncWords";

export interface ShellState {
  readonly mark?: ReactNode;
  readonly now: () => number;
  readonly initials: string;
  /** Left out for a rider, who has the usual four. */
  readonly tabs?: readonly TabItem[];
  /** Whose name records carry on a phone that several people share. It is on every page. */
  readonly duty?: { readonly words: string; readonly onChange: () => void };
  readonly sync: SyncWords;
  readonly newNotices: number;
  readonly openTab: (tab: Tab) => void;
  /** Back from a tab. False lets the phone close the app. */
  readonly leaveTab: (tab: Tab) => boolean;
  readonly openRecords: () => void;
  readonly openNotices: () => void;
  readonly openHelp: () => void;
  readonly callSupport: () => void;
  /** False when this build was given no number. Then no button pretends to call. */
  readonly hasSupport: boolean;
  readonly otherLanguage: { readonly name: string; readonly choose: () => void } | null;
}

const nothing = () => undefined;

const Context = createContext<ShellState>({
  now: () => 0,
  initials: "",
  sync: { tone: null, icon: "dash", words: "" },
  newNotices: 0,
  openTab: nothing,
  leaveTab: () => false,
  openRecords: nothing,
  openNotices: nothing,
  openHelp: nothing,
  callSupport: nothing,
  hasSupport: true,
  otherLanguage: null,
});

/** What the frame of a screen needs and a screen itself does not care about. */
export const Shell = { Provider: Context.Provider, use: () => useContext(Context) };
