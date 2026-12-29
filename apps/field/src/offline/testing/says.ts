import type { Answers } from "@easylocker/contracts";

/** `Response.json` is missing on a phone, where the demo answers itself. */
const answerWith = (body: object, { headers, ...init }: ResponseInit = {}): Response => {
  const all = new Headers(headers);
  all.set("Content-Type", "application/json");
  return new Response(JSON.stringify(body), { ...init, headers: all });
};

type Part<Value> = Value extends readonly (infer Item)[]
  ? readonly Part<Item>[]
  : Value extends object
    ? { readonly [Name in keyof Value]?: Part<Value[Name]> }
    : Value;

/**
 * An answer of a made-up server. It may leave out what the app does not read. A name or a word that
 * the real server does not have does not compile, so no test proves the app against a mistake.
 */
export const says = <At extends keyof Answers>(
  _address: At,
  body: Part<Answers[At]>,
  init?: ResponseInit,
): Response => answerWith(body, init);

/** What only a server of a later release could say. */
export const saysLater = (body: object): Response => answerWith(body);

/** An earlier release, in the words of its router. */
export const knowsNoSuchAddress = (): Response =>
  answerWith(
    { error: { code: "not_found", message: "Not Found", reference: "E9TR 4K7M" } },
    { status: 404 },
  );
