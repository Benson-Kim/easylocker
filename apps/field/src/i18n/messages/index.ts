import { collect } from "./collect";
import { common } from "./common";
import { handover } from "./handover";
import { home } from "./home";
import { jobs } from "./jobs";
import { me } from "./me";
import { payment } from "./payment";
import { records } from "./records";
import { scan } from "./scan";
import { start } from "./start";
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
} as const;

export type MessageKey = keyof typeof messages;
