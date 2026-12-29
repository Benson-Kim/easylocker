import { definePage, type Shown } from "../page";
import { Actions, Box, CallUs, Go, Note, Reference, Rich, Steps } from "../parts";
import type { SentMessages } from "../port";
import type { View } from "../view";
import { parcelDigits, senderNames, type Words } from "../words";

function HowToKnowUs({ words: { t } }: { words: Words }) {
  const rules = [
    ["real.know.money", "real.know.money.body"],
    ["real.know.code", "real.know.code.body"],
    ["real.know.dial", "real.know.dial.body"],
  ] as const;
  return (
    <Box title={t("real.know")}>
      <ul className="col near">
        {rules.map(([rule, why]) => (
          <li key={rule} className="item">
            <b>{t(rule)}</b>
            <p>{t(why)}</p>
          </li>
        ))}
      </ul>
    </Box>
  );
}

function doNotTrust(messages: SentMessages | null, view: View): Shown {
  const { words, href } = view;
  const { t } = words;
  const waiting = messages?.waitingAt ?? null;
  return {
    title: t("real.not.title"),
    back: { to: href("realSms"), label: "real.back" },
    body: (
      <>
        <Box title={t("real.not.what")}>
          <Steps
            steps={[
              [t("real.not.1"), t("real.not.1.note")],
              [t("real.not.2"), t("real.not.2.note")],
              [t("real.not.3"), t("real.not.3.note")],
            ]}
          />
        </Box>
        <CallUs words={words} />
        {messages ? (
          <Note tone="neutral" icon="inbox" title={t("real.not.safe")}>
            {waiting ? (
              <p>
                {t("real.not.safe.at", {
                  shop: waiting.shop,
                  when: words.moment(waiting.collectBy),
                })}
              </p>
            ) : null}
          </Note>
        ) : null}
        <p>{t("real.not.other")}</p>
        <p>{t("real.not.paid")}</p>
      </>
    ),
  };
}

function SentList({ messages, view }: { messages: SentMessages; view: View }) {
  const { words, now } = view;
  const { t } = words;
  const { number, seller, sent } = messages;
  return (
    <Box title={t("real.list", { number: parcelDigits(number).end })}>
      {sent.length === 0 ? <p>{t("real.empty")}</p> : null}
      <ul className="col near">
        {sent.map(({ at, kind }) => (
          <li key={`${kind} ${at}`} className="item">
            <b>
              {words.isSameDay(at, now)
                ? t("real.todayAt", { time: words.time(at) })
                : words.moment(at)}
            </b>
            <p className="quiet">{t(`real.kind.${kind}`, { seller })}</p>
          </li>
        ))}
      </ul>
      <p>{t("real.codeHidden")}</p>
    </Box>
  );
}

/** Said in place of the list, because someone may be about to act on a false message. */
export function listFailed(reference: string | null, at: number, view: View): Shown {
  const { words, href } = view;
  const { t, runs } = words;
  return {
    title: t("real.title"),
    body: (
      <>
        <Note tone="failed" icon="failed" title={t("real.failed.title")}>
          <p>
            <Rich runs={runs("real.failed.body")} />
          </p>
        </Note>
        {reference === null ? null : <Reference code={reference} at={at} words={words} />}
        <Actions>
          <CallUs words={words} />
          <Go to={href("realSms")} icon="again">
            {t("again")}
          </Go>
        </Actions>
        <HowToKnowUs words={words} />
      </>
    ),
  };
}

export const realSmsPage = definePage<SentMessages | null>({
  id: "realSms",
  needs: "nobody",
  load: (port) => port.sentMessages(),
  offline: (_, { words }) => words.runs("real.offline"),
  show: (messages, view) => {
    const { words, href } = view;
    const { t, runs } = words;
    const senders = senderNames(words, "and");
    if (view.step.step === "not-listed") return doNotTrust(messages, view);
    if (messages === null) {
      return {
        title: t("real.title"),
        back: null,
        body: (
          <>
            <p>{t("real.general")}</p>
            <Go to={href("find")} look="main">
              {t("find.go")}
            </Go>
            <HowToKnowUs words={words} />
            {senders ? (
              <Box title={t("messages.names")}>
                <p>
                  <Rich runs={runs("real.names.body", { names: senders })} />
                </p>
              </Box>
            ) : null}
          </>
        ),
      };
    }
    return {
      title: t("real.title"),
      body: (
        <>
          <p>{t("real.compare")}</p>
          <SentList messages={messages} view={view} />
          <Go to={href("realSms", { step: "not-listed" })} look="main">
            {t("real.notListed")}
          </Go>
          <p>{t("real.copyName")}</p>
          <HowToKnowUs words={words} />
        </>
      ),
    };
  },
});
