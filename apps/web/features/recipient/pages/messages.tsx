import { contact } from "../contact";
import { definePage } from "../page";
import { Ask, Box, Choices, Note, Press, TextLink } from "../parts";
import type { OptionalMessage, Preferences } from "../port";

const OPTIONAL: readonly OptionalMessage[] = ["leaves", "reminder", "collected"];

export const messagesPage = definePage<Preferences>({
  id: "messages",
  needs: "owner",
  load: (port) => port.preferences(),
  offline: (_, { words }) => words.runs("messages.offline"),
  failed: { save: ["messages.failed.title", "messages.failed.body"] },
  acts: {
    save: async ({ port, form, key }) => {
      const language = form.text("language") === "sw" ? "sw" : "en";
      const chosen = form.all("wanted");
      await port.savePreferences(
        { language, wanted: OPTIONAL.filter((one) => chosen.includes(one)) },
        key,
      );
      return { go: "messages", language };
    },
  },
  show: ({ language, wanted, savedAt }, view) => {
    const { words, href, now } = view;
    const { t } = words;
    return {
      title: t("shell.messages"),
      news:
        savedAt === null ? null : (
          <Note
            tone="done"
            icon="done"
            title={t("messages.saved", { time: words.recent(savedAt, now) })}
            isNews
          >
            <p>{t(`messages.saved.${language}`)}</p>
          </Note>
        ),
      body: (
        <>
          <Ask view={view}>
            <Choices
              view={view}
              name="language"
              legend={t("messages.language")}
              initial={language}
              choices={[
                { value: "en", label: t("messages.en") },
                { value: "sw", label: t("messages.sw") },
              ]}
            />
            <fieldset>
              <legend>{t("messages.about")}</legend>
              {OPTIONAL.map((one) => (
                <label key={one} className="pick plain">
                  <input
                    type="checkbox"
                    name="wanted"
                    value={one}
                    defaultChecked={wanted.includes(one)}
                  />
                  <span>{t(`messages.${one}`)}</span>
                </label>
              ))}
            </fieldset>
            <Note tone="neutral" icon="lock" title={t("messages.always")}>
              <p>{t("messages.always.body")}</p>
            </Note>
            <Press action="save" look="main">
              {t("messages.save")}
            </Press>
          </Ask>
          <Box title={t("messages.names")}>
            <ul className="col near">
              {contact.senders.map((name) => (
                <li key={name} className="item">
                  <b>{name}</b>
                </li>
              ))}
            </ul>
            <p>{t("messages.names.why")}</p>
            <TextLink to={href("realSms")}>{t("messages.checkSms")}</TextLink>
          </Box>
        </>
      ),
    };
  },
});
