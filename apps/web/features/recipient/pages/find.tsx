import { parseTrackingNumber } from "@easylocker/rules";

import { type Asked, definePage, type Outcome, type Shown, wrong } from "../page";
import {
  Actions,
  Ask,
  Box,
  CallUs,
  LastDigits,
  Mark,
  Note,
  Press,
  Rich,
  TextField,
} from "../parts";
import type { Match } from "../port";
import type { PageId, View } from "../view";

const FOUR_DIGITS = /^\d{4}$/;
/** Thirteen digits, and room for the spaces people put between them. */
const LONGEST_NUMBER = 24;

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

export function lockedPage(until: number, { words }: View): Shown {
  const { t } = words;
  return {
    title: t("locked.title", { time: words.recent(until, until) }),
    mark: <Mark icon="lock" tone="neutral" />,
    back: null,
    body: (
      <>
        <p>{t("locked.body")}</p>
        <Box title={t("locked.now")}>
          <p>
            <Rich runs={words.runs("locked.dial")} />
          </p>
        </Box>
        <CallUs words={words} />
      </>
    ),
  };
}

async function find({ port, form, view }: Asked): Promise<Outcome> {
  const { t } = view.words;
  const typed = form.text("number");
  const compact = readDigits(typed);
  if (!/^\d{13}$/.test(compact)) return wrong("number", t("find.numberMissing"));
  const number = parseTrackingNumber(typed);
  if (number === null) return wrong("number", t("find.mistyped"));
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
  acts: { find },
  show: (_, view) => {
    const { words, attempt, step } = view;
    const { t } = words;
    const problem = attempt?.problem;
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
