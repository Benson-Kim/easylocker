import type { Answers } from "@easylocker/contracts";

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
): Response => Response.json(body, init);

/** What only a server of a later release could say. */
export const saysLater = (body: object): Response => Response.json(body);

/** An earlier release, in the words of its router. */
export const knowsNoSuchAddress = (): Response =>
  Response.json(
    { error: { code: "not_found", message: "Not Found", reference: "E9TR 4K7M" } },
    { status: 404 },
  );
