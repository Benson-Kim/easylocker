import { createContext, useContext } from "react";

import type { Tab } from "./field";
import type { SyncWords } from "./syncWords";

export interface ShellState {
  readonly now: () => number;
  readonly initials: string;
  readonly sync: SyncWords;
  readonly newNotices: number;
  readonly openTab: (tab: Tab) => void;
  readonly openRecords: () => void;
  readonly openNotices: () => void;
  readonly openHelp: () => void;
  readonly callSupport: () => void;
  readonly otherLanguage: { readonly name: string; readonly choose: () => void } | null;
}

const nothing = () => undefined;

const Context = createContext<ShellState>({
  now: () => 0,
  initials: "",
  sync: { tone: null, icon: "dash", words: "" },
  newNotices: 0,
  openTab: nothing,
  openRecords: nothing,
  openNotices: nothing,
  openHelp: nothing,
  callSupport: nothing,
  otherLanguage: null,
});

/** What the frame of a screen needs and a screen itself does not care about. */
export const Shell = { Provider: Context.Provider, use: () => useContext(Context) };
