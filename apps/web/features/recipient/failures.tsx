import type { AnyPage, Shown } from "./page";
import { Actions, CallUs, Go, Icon, Mark, Note, Reference, Rich, Tag } from "./parts";
import { listFailed } from "./pages/realSms";
import { refusalUnknown } from "./pages/refuse";
import type { RecipientFailure } from "./port";
import { statusTag } from "./statusTag";
import type { View } from "./view";

/** Asks what became of a sending instead of repeating it. */
export const CHECK = "check";
export const CHECKED = "checked";
export const PHOTOS_SENT = "photosSent";

/** Said above the form, which has everything in it again except the photos. */
export function notSent(page: AnyPage, reference: string | null, { words, now }: View) {
  const [title, body] = page.failed?.save ?? ["failed.save.title", "failed.save.body"];
  return (
    <>
      <Note tone="failed" icon="failed" title={words.t(title)} isNews>
        <p>{words.t(body)}</p>
      </Note>
      {reference === null ? null : <Reference code={reference} at={now} words={words} />}
    </>
  );
}

/** Sends again what was typed, under the same key, so that nothing happens twice. */
function SendAgain({ view, label }: { view: View; label: "again" | "checkAgain" }) {
  const { attempt, key, words } = view;
  if (!attempt) return null;
  const { photos = 0 } = attempt;
  return (
    <form className="col" method="post">
      <input type="hidden" name="key" value={key} />
      {Object.entries(attempt.values).flatMap(([name, values]) =>
        values.map((value) => (
          <input key={`${name} ${value}`} type="hidden" name={name} value={value} />
        )),
      )}
      {photos > 0 ? (
        <>
          <input type="hidden" name={CHECKED} value={attempt.action} />
          <input type="hidden" name={PHOTOS_SENT} value={photos} />
        </>
      ) : null}
      <button
        className="btn main"
        type="submit"
        name="do"
        value={photos > 0 ? CHECK : attempt.action}
      >
        <Icon name="again" />
        <span>{words.t(label)}</span>
      </button>
    </form>
  );
}

function unknownPage(reference: string | null, view: View): Shown {
  const { words, now } = view;
  const { t } = words;
  return {
    title: t("noAnswer.title"),
    body: (
      <>
        <div>
          <Tag {...statusTag("UNKNOWN")}>{t("status.UNKNOWN")}</Tag>
        </div>
        <p>{t("noAnswer.body", { time: words.time(now) })}</p>
        {reference === null ? null : <Reference code={reference} at={now} words={words} />}
        <SendAgain view={view} label="checkAgain" />
        <CallUs words={words} look="plain" />
      </>
    ),
  };
}

export function notAvailable({ words }: View): Shown {
  const { t, runs } = words;
  return {
    title: t("notAvailable.title"),
    back: null,
    body: (
      <>
        <p>
          <Rich runs={runs("notAvailable.body")} />
        </p>
        <CallUs words={words} />
      </>
    ),
  };
}

export function refusedRequest(kind: "notOurs" | "tooLarge", page: AnyPage, view: View): Shown {
  const { t } = view.words;
  return {
    title: t(`${kind}.title`),
    back: null,
    body: (
      <>
        <p>{t(`${kind}.body`)}</p>
        <Go to={view.href(page.id)} look="main" icon="again">
          {t("again")}
        </Go>
      </>
    ),
  };
}

/** What to say when the server did not do, or did not show, what was asked. */
export function failurePage(page: AnyPage, failure: RecipientFailure, view: View): Shown {
  const { words, now, attempt } = view;
  const { t } = words;
  const { kind, reference } = failure;
  if (kind === "notAvailable") return notAvailable(view);
  if (kind === "noAnswer" && attempt) {
    return page.id === "refuse"
      ? refusalUnknown(now, reference, view)
      : unknownPage(reference, view);
  }
  if (page.id === "realSms") return listFailed(reference, now, view);
  const [title, body] = attempt
    ? (page.failed?.save ?? ["failed.save.title", "failed.save.body"])
    : (page.failed?.load ?? ["failed.load.title", "failed.load.body"]);
  return {
    title: t(title),
    mark: <Mark icon="failed" tone="failed" />,
    ...(page.needs === "nobody" ? { back: null } : {}),
    body: (
      <>
        <p>{t(body)}</p>
        {reference === null ? null : <Reference code={reference} at={now} words={words} />}
        <Actions>
          {attempt ? (
            <SendAgain view={view} label="again" />
          ) : (
            <Go to={view.href(page.id, view.step)} look="main" icon="again">
              {t("again")}
            </Go>
          )}
          <CallUs words={words} look="plain" label="callReference" />
        </Actions>
      </>
    ),
  };
}
