import type { Translator } from "../../lib/i18n/translate";
import { CHANNELS, CHOICE_EVENTS, type ChoiceEvent, type Choices } from "./port";

export const changedEvents = (mine: Choices, base: Choices): ChoiceEvent[] =>
  CHOICE_EVENTS.filter((event) =>
    CHANNELS.some((channel) => mine[event][channel] !== base[event][channel]),
  );

export const channelsInWords = (
  choices: Choices,
  event: ChoiceEvent,
  { t }: Pick<Translator, "t">,
): string =>
  [...CHANNELS.filter((channel) => choices[event][channel]), "portal" as const]
    .map((channel) => t(`choices.channel.${channel}`))
    .join(", ");

/** Their newer copy, with what was changed here and is to be kept. */
export function settled(
  mine: Choices,
  base: Choices,
  theirs: Choices,
  keepsMine: (event: ChoiceEvent) => boolean,
): Choices {
  const kept = changedEvents(mine, base).filter(keepsMine);
  return { ...theirs, ...Object.fromEntries(kept.map((event) => [event, mine[event]])) };
}
