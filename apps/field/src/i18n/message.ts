export interface Message {
  readonly en: string;
  readonly sw: string;
}

/** Both languages stand side by side, so neither can be forgotten. */
export const m = <const En extends string>(en: En, sw: string) => ({ en, sw });
