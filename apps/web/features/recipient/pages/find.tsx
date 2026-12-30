import { findTrackingNumber } from "@easylocker/rules";

import { type Asked, definePage, type Outcome, type Shown, wrong } from "../page";
import {
  Actions,
  Ask,
  Box,
  CallUs,
  Carried,
  LastDigits,
  Mark,
  Note,
  Press,
  Rich,
  TextField,
} from "../parts";
import type { Match } from "../port";
import { type PageId, typed, type View } from "../view";
import { codeIn, ProofForm } from "./proof";

const FOUR_DIGITS = /^\d{4}$/;
/** Room for a whole message, because that is what people paste. */
const LONGEST_NUMBER = 600;
/** What ties the code to the browser that asked for it. Only ever inside a form. */
const ASKED = "asked";

export const readDigits = (text: string) => text.replace(/[\s-]/g, "");

/** The same words whether the number does not exist or the digits belong to someone else. */
export function matched(match: Match, go: PageId): Outcome {
  switch (match.kind) {
    case "matched":
      return { go };
    case "noMatch":
      return { problem: { kind: "noMatch", triesLeft: match.triesLeft } };
    case "locked":
      return { problem: { kind: "locked", until: match.until } };
  }
}

/** With the number still in the form, a code to the phone of the parcel opens it at once. */
export function lockedPage(until: number, view: View): Shown {
  const { words, now } = view;
  const { t } = words;
  const number = typed(view, "number");
  return {
    title: t("locked.title", { time: words.recent(until, now) }),
    mark: <Mark icon="lock" tone="neutral" />,
    back: null,
    body: (
      <>
        <p>{t("locked.body")}</p>
        <Box title={t("locked.now")}>
          <p>{number ? t("locked.byPhone") : <Rich runs={words.runs("locked.dial")} />}</p>
          {number ? (
            <form className="col" method="post" action={view.href("find")}>
              <input type="hidden" name="key" value={view.key} />
              <Carried values={{ number: [number] }} />
              <Press action="askToOpen" look="main" icon="message">
                {t("locked.send")}
              </Press>
            </form>
          ) : null}
        </Box>
        <CallUs words={words} {...(number ? { look: "plain" as const } : {})} />
      </>
    ),
  };
}

async function askToOpen({ port, form, view }: Asked): Promise<Outcome> {
  const number = findTrackingNumber(form.text("number"));
  if (number === null) return wrong("number", view.words.t("find.numberMissing"));
  const token = await port.askToOpen({ number, language: view.words.language });
  return { problem: { kind: "proofAsked", asked: token } };
}

async function openWithProof(asked: Asked): Promise<Outcome> {
  const code = codeIn(asked);
  if (code === null) return wrong("code", asked.view.words.t("proof.missing"));
  const token = asked.form.text(ASKED);
  return matched(await asked.port.openWithProof({ asked: token, code }), "parcel");
}

function typeIt(token: string, view: View): Shown {
  const { t } = view.words;
  return {
    title: t("proof.title"),
    back: null,
    body: (
      <>
        <p>{t("proof.open.why")}</p>
        <ProofForm
          view={view}
          carried={{ number: [typed(view, "number")], [ASKED]: [token] }}
          acts={{ type: "openWithProof", again: "askToOpen" }}
        />
      </>
    ),
  };
}

async function find({ port, form, view }: Asked): Promise<Outcome> {
  const { t } = view.words;
  const written = form.text("number");
  const number = findTrackingNumber(written);
  if (number === null) {
    const isMistyped = /^\d{13}$/.test(readDigits(written));
    return wrong("number", t(isMistyped ? "find.mistyped" : "find.numberMissing"));
  }
  const lastDigits = readDigits(form.text("digits"));
  if (!FOUR_DIGITS.test(lastDigits)) return wrong("digits", t("digits.missing"));
  return matched(await port.findParcel({ number, lastDigits }), "parcel");
}

export async function prove({ port, form, view }: Asked, go: PageId): Promise<Outcome> {
  const lastDigits = readDigits(form.text("digits"));
  if (!FOUR_DIGITS.test(lastDigits)) return wrong("digits", view.words.t("digits.missing"));
  return matched(await port.proveItIsMe({ lastDigits }), go);
}

export const findPage = definePage<null>({
  id: "find",
  needs: "nobody",
  load: () => Promise.resolve(null),
  offline: (_, { words }) => words.runs("find.offline"),
  failed: { save: ["find.failed.title", "find.failed.body"] },
  acts: { find, askToOpen, openWithProof },
  show: (_, view) => {
    const { words, attempt, step } = view;
    const { t } = words;
    const problem = attempt?.problem;
    const token = problem?.kind === "proofAsked" ? problem.asked : typed(view, ASKED);
    if (token) return typeIt(token, view);
    return {
      title: t("find.title"),
      back: null,
      news:
        step.step === "old-link" ? (
          <Note tone="neutral" icon="link" title={t("find.oldLink.title")}>
            <p>{t("find.oldLink.body")}</p>
          </Note>
        ) : null,
      body: (
        <>
          <p>{t("find.intro")}</p>
          <Ask view={view}>
            {problem?.kind === "noMatch" ? (
              <Note tone="failed" icon="failed" title={t("find.noMatch.title")} isNews>
                <p>{words.count("find.noMatch.body", problem.triesLeft)}</p>
              </Note>
            ) : null}
            <TextField
              view={view}
              name="number"
              label={t("find.number")}
              hint={t("find.number.hint")}
              isDigits
              longest={LONGEST_NUMBER}
            />
            <LastDigits view={view} label={t("find.digits")} />
            <Actions>
              <Press action="find" look="main">
                {t("find.go")}
              </Press>
            </Actions>
          </Ask>
          <Box title={t("find.short.title")}>
            <p>
              <Rich runs={words.runs("find.short.dial")} />
            </p>
            <p>{t("find.short.call")}</p>
          </Box>
        </>
      ),
    };
  },
});
