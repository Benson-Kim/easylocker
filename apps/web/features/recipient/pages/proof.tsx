import { type AnyPage, type Asked, definePage, type Outcome, type Shown, wrong } from "../page";
import { Actions, Ask, Box, CallUs, Carried, Note, Press, TextField } from "../parts";
import { type PageId, PRESSED, typed, type View } from "../view";
import { matched, readDigits } from "./find";

export const TYPE_PROOF = "typeProof";
export const SEND_PROOF = "sendProof";
const SIX_DIGITS = /^\d{6}$/;
const LONGEST_CODE = 12;

/** Null when what was typed is no code of six digits. */
export function codeIn({ form }: Pick<Asked, "form">): string | null {
  const code = readDigits(form.text("code"));
  return SIX_DIGITS.test(code) ? code : null;
}

export async function typeProof(asked: Asked, go: PageId): Promise<Outcome> {
  const code = codeIn(asked);
  if (code === null) return wrong("code", asked.view.words.t("proof.missing"));
  return matched(await asked.port.proveThePhone({ code }), go);
}

/** For the act that was pressed before the code was asked for. */
export async function sendProof({ port, form, key, view }: Asked, page: AnyPage): Promise<Outcome> {
  const wish = page.phoneActs?.[form.text(PRESSED)];
  if (!wish) return { go: page.id };
  await port.askForProof({ wish, language: view.words.language }, key);
  return { problem: { kind: "proofAsked", asked: null } };
}

/** It looks and sounds unlike the code to collect, so that nobody types or says the wrong one. */
export function ProofForm({
  view,
  carried,
  acts,
}: {
  view: View;
  carried: Readonly<Record<string, readonly string[]>>;
  acts: { type: string; again: string };
}) {
  const { words, attempt } = view;
  const { t } = words;
  const problem = attempt?.problem;
  const isWrong = problem?.kind === "noMatch";
  return (
    <>
      <Ask view={view}>
        <Carried values={carried} />
        <TextField
          view={view}
          name="code"
          label={t("proof.code")}
          hint={t("proof.hint")}
          isDigits
          longest={LONGEST_CODE}
          complete="one-time-code"
          problem={isWrong ? words.count("proof.noMatch", problem.triesLeft) : null}
        />
        <Press action={acts.type} look="main">
          {t("proof.go")}
        </Press>
      </Ask>
      <Note tone="attention" icon="shield" title={t("proof.never")}>
        <p>{t("proof.never.body")}</p>
      </Note>
      <Box title={t("proof.notCome")}>
        <p>{t("proof.notCome.body")}</p>
        <Ask view={view}>
          <Carried values={carried} />
          <Actions>
            <Press action={acts.again} icon="message">
              {t("proof.again")}
            </Press>
            <CallUs words={words} look="plain" />
          </Actions>
        </Ask>
      </Box>
    </>
  );
}

/** Asked once on each phone, before the first thing that could cost this person the parcel. */
export const phonePage = (page: PageId) =>
  definePage<null>({
    id: page,
    needs: "reader",
    load: () => Promise.resolve(null),
    offline: (_, { words }) => words.runs("other.offline"),
    show: (_, view): Shown => {
      const { t } = view.words;
      const { attempt } = view;
      const carried = Object.fromEntries(
        Object.entries(attempt?.values ?? {}).filter(([name]) => name !== "code"),
      );
      const wasAskedAgain = attempt?.problem?.kind === "proofAsked";
      return {
        title: t("proof.title"),
        news: wasAskedAgain ? (
          <Note tone="neutral" icon="message" title={t("proof.asked")} isNews>
            <p>{t("proof.asked.body")}</p>
          </Note>
        ) : null,
        body: (
          <>
            <p>{t("proof.why")}</p>
            {typed(view, PRESSED) ? (
              <ProofForm
                view={view}
                carried={carried}
                acts={{ type: TYPE_PROOF, again: SEND_PROOF }}
              />
            ) : null}
          </>
        ),
      };
    },
  });
