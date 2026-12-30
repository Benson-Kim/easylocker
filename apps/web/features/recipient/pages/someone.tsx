import { type Asked, definePage, type Outcome, type Shown, wrong } from "../page";
import { Actions, Ask, Box, Done, Go, Note, Press, Steps, TextField } from "../parts";
import type { SomeoneElse } from "../port";
import type { View } from "../view";
import { parcelDigits, type Words } from "../words";

const LONGEST_NAME = 80;
const firstName = (name: string) => name.trim().split(/\s+/)[0] ?? name;

async function allow({ port, form, key, view }: Asked): Promise<Outcome> {
  const name = form.text("name").trim().replace(/\s+/g, " ");
  const names = name.split(" ").filter((part) => /\p{L}{2}/u.test(part));
  if (names.length < 2) return wrong("name", view.words.t("someone.nameShort"));
  await port.allowSomeone(name, key);
  return { go: "someone" };
}

function Needs({ title, number, words }: { title: string; number: string; words: Words }) {
  const { t } = words;
  return (
    <Box title={title}>
      <Steps
        steps={[
          [t("collect.tell.number"), parcelDigits(number).end],
          [t("someone.needs.id"), t("someone.needs.id.note")],
          [t("collect.tell.digits"), t("someone.needs.digits.note")],
          [t("collect.tell.code"), t("someone.needs.code.note")],
        ]}
      />
    </Box>
  );
}

function nameForm(number: string, before: string, view: View): Shown {
  const { words } = view;
  const { t } = words;
  return {
    title: t("someone.title"),
    body: (
      <>
        <Ask view={view}>
          <TextField
            view={view}
            name="name"
            label={t("someone.name")}
            initial={before}
            longest={LONGEST_NAME}
          />
          <Press action="allow" look="main">
            {t("someone.allow")}
          </Press>
        </Ask>
        <Needs title={t("someone.needs")} number={number} words={words} />
        <p>{t("someone.still")}</p>
      </>
    ),
  };
}

function removed(gone: { name: string; at: number }, view: View): Shown {
  const { words, href, now } = view;
  const { t } = words;
  return {
    title: t("someone.removed"),
    mark: <Done />,
    body: (
      <>
        <p>{t("someone.removed.body", { name: gone.name, time: words.recent(gone.at, now) })}</p>
        <Actions>
          <Go to={href("collect")} look="main">
            {t("parcel.howToCollect")}
          </Go>
          <Go to={href("someone", { step: "name" })}>{t("someone.again")}</Go>
        </Actions>
      </>
    ),
  };
}

export const someonePage = definePage<SomeoneElse>({
  id: "someone",
  needs: "owner",
  load: (port) => port.someoneElse(),
  offline: (_, { words }) => words.runs("someone.offline"),
  failed: { save: ["someone.failed.title", "someone.failed.body"] },
  acts: {
    allow,
    remove: async ({ port, key }) => {
      await port.removeSomeone(key);
      return { go: "someone" };
    },
  },
  show: (someone, view) => {
    const { words, href, step, attempt } = view;
    const { t } = words;
    const isNaming = step.step === "name" || attempt?.action === "allow";
    switch (someone.kind) {
      case "nobody":
        return someone.removed && !isNaming
          ? removed(someone.removed, view)
          : nameForm(someone.number, "", view);
      case "allowed": {
        const { name, number, shop, until } = someone;
        const short = { name: firstName(name) };
        if (isNaming) return nameForm(number, name, view);
        if (step.step === "remove") {
          return {
            title: t("someone.remove.title", { name }),
            body: (
              <>
                <p>{t("someone.remove.body", short)}</p>
                <Note tone="attention" icon="shield" title={t("someone.remove.code")}>
                  <p>{t("someone.remove.code.body", short)}</p>
                </Note>
                <Ask view={view}>
                  <Actions>
                    <Press action="remove" look="risky">
                      {t("someone.remove.yes")}
                    </Press>
                    <Go to={href("someone")}>{t("someone.remove.no", short)}</Go>
                  </Actions>
                </Ask>
              </>
            ),
          };
        }
        return {
          title: t("someone.allowed", { name }),
          mark: <Done />,
          body: (
            <>
              <p>{t("someone.allowed.body", { shop, when: words.moment(until) })}</p>
              <Needs title={t("someone.needsName", short)} number={number} words={words} />
              <Actions>
                <Go to={href("someone", { step: "name" })} icon="edit">
                  {t("someone.change")}
                </Go>
                <Go to={href("someone", { step: "remove" })} look="risky">
                  {t("someone.remove", short)}
                </Go>
              </Actions>
            </>
          ),
        };
      }
      case "collected":
        return {
          title: t("someone.collected"),
          body: (
            <>
              <p>
                {t("someone.collected.body", {
                  when: words.moment(someone.at),
                  name: someone.name,
                })}
              </p>
              <Actions>
                <Go to={href("report", { step: "not-me" })} look="main">
                  {t("someone.unknown")}
                </Go>
                <Go to={href("parcel")}>{t("seeParcel")}</Go>
              </Actions>
            </>
          ),
        };
    }
  },
});
