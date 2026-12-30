import type { ReactNode } from "react";

import type { Language } from "../../lib/i18n/translate";
import type { RecipientKey } from "./messages.en";
import type { RecipientPort, Standing, Wish } from "./port";
import type { PageId, Problem, Step, View } from "./view";
import type { Run } from "./words";

export interface Shown {
  title: string;
  /** Drawn above the title. */
  mark?: ReactNode;
  /** Something that just happened, said before the title. */
  news?: ReactNode;
  body: ReactNode;
  /** Has a photo field, so the page brings along what makes photos smaller. */
  takesPhotos?: boolean;
  /** Null where there is nothing to go back to. */
  back?: { to: string; label: RecipientKey } | null;
}

export interface Form {
  text: (name: string) => string;
  all: (name: string) => readonly string[];
  files: (name: string) => readonly File[];
}

export interface Asked {
  port: RecipientPort;
  form: Form;
  key: string;
  view: View;
}

export type Outcome = { go: PageId; step?: Step; language?: Language } | { problem: Problem };
export type Act = (asked: Asked) => Promise<Outcome>;

type Said = readonly [title: RecipientKey, body: RecipientKey];

export interface Page<Data> {
  id: PageId;
  /** What this browser must have shown before the page says anything. */
  needs: Standing | ((step: Step) => Standing);
  load: (port: RecipientPort) => Promise<Data>;
  show: (data: Data, view: View) => Shown;
  offline: (data: Data, view: View) => readonly Run[];
  failed?: { load?: Said; save?: Said };
  acts?: Readonly<Record<string, Act>>;
  /** Where an act with photos leads, for when only its answer was lost. */
  leadsTo?: Readonly<Record<string, { go: PageId; step?: Step }>>;
  /** Acts that a browser may do that opened the link and has not given the digits. */
  readerActs?: readonly string[];
  /** Acts that can cost this person the parcel, so they need its phone, and what the SMS says. */
  phoneActs?: Readonly<Record<string, Wish>>;
}

/** A page whose data only the page itself looks at. */
export type AnyPage = Page<unknown>;

export const definePage = <Data>(page: Page<Data>): AnyPage => page as unknown as AnyPage;

export const wrong = (field: string, message: string): Outcome => ({
  problem: { kind: "field", field, message },
});
