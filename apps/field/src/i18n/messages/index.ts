import { closing } from "./closing";
import { collect } from "./collect";
import { common } from "./common";
import { handover } from "./handover";
import { handOut } from "./handOut";
import { home } from "./home";
import { jobs } from "./jobs";
import { me } from "./me";
import { paper } from "./paper";
import { payment } from "./payment";
import { records } from "./records";
import { scan } from "./scan";
import { shop } from "./shop";
import { shopHandOffs } from "./shopHandOffs";
import { start } from "./start";
import { trips } from "./trips";
import { visits } from "./visits";
import { waiting } from "./waiting";

/** Swahili here is a draft until a native speaker has read it. */
export const messages = {
  ...common,
  ...start,
  ...home,
  ...scan,
  ...collect,
  ...handover,
  ...payment,
  ...waiting,
  ...jobs,
  ...records,
  ...me,
  ...shop,
  ...handOut,
  ...closing,
  ...trips,
  ...paper,
  ...shopHandOffs,
  ...visits,
} as const;

export type MessageKey = keyof typeof messages;
