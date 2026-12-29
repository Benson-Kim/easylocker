import type { ComponentType } from "react";

import type { MessageKey } from "../../../lib/i18n/translate";
import type { PageId } from "../../../lib/navigation/entries";
import type { Session } from "../../shell/model";
import type { PersonId, sampleSync } from "../sampleData";

export interface DemoState {
  label: MessageKey;
  sync?: keyof typeof sampleSync;
}

export interface DemoScreenProps<State extends string = string> {
  state: State;
  session: Session;
  online: boolean;
}

export interface DemoScreen {
  label: MessageKey;
  menuPage: PageId;
  /** Who opens it when nobody is named. A seller, unless it is a page of our own staff. */
  person?: PersonId;
  /** The first one is shown when none is named. */
  states: Readonly<Record<string, DemoState>>;
  Screen: ComponentType<DemoScreenProps>;
  /** Shown before anyone has signed in, so without the shell. */
  isPublic?: boolean;
}

/** Ties the states a screen lists to the ones it can draw. */
export function demoScreen<State extends string>(
  screen: Omit<DemoScreen, "states" | "Screen"> & {
    states: Readonly<Record<State, DemoState>>;
    Screen: ComponentType<DemoScreenProps<State>>;
  },
): DemoScreen {
  return screen as unknown as DemoScreen;
}
