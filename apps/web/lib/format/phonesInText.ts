const BETWEEN = "[\\s().-]*";
/** Kenyan numbers however they are written, and any other with its country in front. */
const NUMBER = [
  `[(+]*(?<!\\d)(?:254|0)${BETWEEN}[17](?:${BETWEEN}\\d){8}`,
  "(?<!\\d)[17]\\d{8}(?!\\d)",
  "\\+\\d(?:[\\s().-]*\\d){8,}",
].join("|");
/** What people write in front of a number, which leads nowhere once the number is gone. */
const LEADS_TO_IT =
  "(?:(?<![\\p{L}\\d])(?:please|just|call|phone|telephone|tel|mobile|cell|ring|whatsapp|number|no|on|or" +
  "|tafadhali|piga|pigia|simu|nambari|namba|au|kwa)(?![\\p{L}\\d])[\\s.:-]*)*";

const phones = () => new RegExp(`${LEADS_TO_IT}(?:${NUMBER})`, "giu");

export const holdsPhone = (text: string): boolean => phones().test(text);

/** The text without any number and without what only led to it: `Blue gate, call 0712…` is `Blue gate`. */
export const withoutPhones = (text: string): string =>
  text
    .replace(phones(), " ")
    .replace(/\(\s*\)/g, " ")
    .replace(/\s+(?=[\s,.;]|$)/g, "")
    .replace(/([,;])(?:\s*[,;])+/g, "$1")
    .replace(/^[\s,.;:-]+|[\s,;:-]+$/g, "");
