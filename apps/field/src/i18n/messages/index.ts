import { common } from "./common";
import { start } from "./start";

export const messages = { ...common, ...start } as const;
export type MessageKey = keyof typeof messages;
