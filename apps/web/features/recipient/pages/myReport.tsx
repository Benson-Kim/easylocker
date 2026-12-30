import { formatReference } from "../../../lib/format/reference";
import { type Asked, definePage, type Outcome, type Shown, wrong } from "../page";
import {
  Actions,
  AsOf,
  Ask,
  Box,
  CallUs,
  Facts,
  Go,
  Note,
  Press,
  Row,
  Tag,
  TextBox,
} from "../parts";
import { PhotoField, photoProblem, photosIn } from "../photos";
import type { EntryKind, MyReport, ReportEntry } from "../port";
import { reportLooks } from "../statusTag";
import type { View } from "../view";
import { parcelDigits } from "../words";

const ADDED = { go: "myReport", step: { step: "added" } } as const;

async function add({ port, form, key, view }: Asked): Promise<Outcome> {
  const words = form.text("words").trim();
  const photos = photosIn(form);
  if (words === "" && photos.length === 0) return wrong("words", view.words.t("mine.note.missing"));
  const problem = photoProblem(photos);
  if (problem) return { problem };
  const trouble = await port.addToReport({ words, photos }, key);
  return trouble ? { problem: { kind: "photo", ...trouble } } : ADDED;
}

const answering =
  (isSettled: boolean) =>
  async ({ port, key }: Asked): Promise<Outcome> => {
    await port.answerReport(isSettled, key);
    return { go: "myReport" };
  };

const showing =
  (maySee: boolean) =>
  async ({ port, key }: Asked): Promise<Outcome> => {
    await port.letSellerSee(maySee, key);
    return { go: "myReport" };
  };

/** What a press without words says in the list. */
const withoutWords = ({ kind }: ReportEntry) =>
  kind === "objected" || kind === "settled" || kind === "opened"
    ? (`mine.said.${kind}` as const)
    : null;

function Entries({ entries, view }: { entries: readonly ReportEntry[]; view: View }) {
  const { words } = view;
  const { t, count, appName } = words;
  return (
    <ul className="col tight">
      {entries.map((entry, index) => {
        const { isOurs, at, words: said, photos } = entry;
        const instead = withoutWords(entry);
        return (
          <li key={entries.length - index} className="item col close">
            <div className="apart">
              <b>{isOurs ? appName : t("mine.you")}</b>
              <span className="quiet">{words.moment(at)}</span>
            </div>
            <p className="typed">{said || (instead ? t(instead) : null)}</p>
            {photos > 0 ? <p className="quiet">{count("mine.photos", photos)}</p> : null}
          </li>
        );
      })}
    </ul>
  );
}

function NoteForm({ isAnswer, view }: { isAnswer: boolean; view: View }) {
  const { t } = view.words;
  return (
    <Box title={t(isAnswer ? "mine.answer" : "mine.add")}>
      <Ask view={view} sendsPhotos>
        <TextBox view={view} name="words" label={t("mine.note")} />
        <PhotoField view={view} />
        <Press action="add" {...(isAnswer ? { look: "main" as const } : {})}>
          {t(isAnswer ? "mine.answer.send" : "mine.send")}
        </Press>
      </Ask>
    </Box>
  );
}

function Said({ title, words }: { title: string; words: string }) {
  return (
    <Note tone="attention" icon="message" title={title}>
      <p className="typed">{words}</p>
    </Note>
  );
}

const newest = (entries: readonly ReportEntry[], kind: EntryKind) =>
  entries.find((entry) => entry.kind === kind) ?? null;

/** What stands at the top of the page already. */
function saidAbove({ status, entries }: MyReport): ReportEntry | null {
  if (status === "WAITING_FOR_YOU") return newest(entries, "question");
  return status === "ANSWERED" ? newest(entries, "answer") : null;
}

/** What it waits for, and until when. */
function Waiting({ report, view }: { report: MyReport; view: View }) {
  const { words, now } = view;
  const { t } = words;
  const { status, readBy, waitsUntil, hasObjected, entries } = report;
  switch (status) {
    case "OPEN":
    case "IN_PROGRESS": {
      const when = readBy === null ? null : words.moment(readBy);
      if (when !== null && readBy !== null && now > readBy) {
        return (
          <Note tone="attention" icon="clock" title={t("mine.wait.late", { when })}>
            <CallUs words={words} look="plain" />
          </Note>
        );
      }
      if (status === "IN_PROGRESS" || when === null) return <p>{t("mine.wait.read")}</p>;
      return <p>{t(hasObjected ? "mine.wait.again" : "mine.wait", { when })}</p>;
    }
    case "WAITING_FOR_YOU":
      return (
        <>
          <Said title={t("mine.question")} words={newest(entries, "question")?.words ?? ""} />
          {waitsUntil === null ? null : (
            <p>{t("mine.silent", { when: words.moment(waitsUntil) })}</p>
          )}
        </>
      );
    case "ANSWERED":
      return (
        <>
          <Said title={t("mine.answered")} words={newest(entries, "answer")?.words ?? ""} />
          <Ask view={view}>
            <Actions>
              <Press action="settle" look="main">
                {t("mine.fine")}
              </Press>
              <Press action="disagree">{t("mine.disagree")}</Press>
            </Actions>
          </Ask>
          {waitsUntil === null ? null : (
            <p>{t("mine.silent.answer", { when: words.moment(waitsUntil) })}</p>
          )}
        </>
      );
    case "CLOSED":
      return (
        <>
          {report.closedAt === null ? null : (
            <p>{t("mine.closedOn", { when: words.moment(report.closedAt) })}</p>
          )}
          {report.wasSilent ? <p>{t("mine.closed.silent")}</p> : null}
        </>
      );
    case "UNKNOWN":
      return <CallUs words={words} />;
  }
}

function SellerSees({ report, view }: { report: MyReport; view: View }) {
  const { t } = view.words;
  const { seller, maySellerSee, isSellerTold } = report;
  const sees = maySellerSee ? "all" : isSellerTold ? "kind" : "nothing";
  return (
    <Box title={t("mine.seller", { seller })}>
      <p>{t(`mine.seller.${sees}`)}</p>
      <Ask view={view}>
        <Press action={maySellerSee ? "hideFromSeller" : "showSeller"} icon="eye">
          {t(maySellerSee ? "mine.seller.hide" : "mine.seller.show")}
        </Press>
      </Ask>
    </Box>
  );
}

function needsPhone(view: View): Shown {
  const { t } = view.words;
  return {
    title: t("mine.phone"),
    body: (
      <>
        <p>{t("mine.phone.body")}</p>
        <Ask view={view}>
          <Press action="see" look="main" icon="message">
            {t("mine.phone.go")}
          </Press>
        </Ask>
      </>
    ),
  };
}

function shown(report: MyReport, view: View): Shown {
  const { words, step, href } = view;
  const { t } = words;
  const { status, entries, photosGoneAt } = report;
  const above = saidAbove(report);
  const isWithUs = status === "OPEN" || status === "IN_PROGRESS";
  const isAsked = status === "WAITING_FOR_YOU";
  return {
    title: t(`mine.title.${status}`),
    takesPhotos: isAsked || isWithUs,
    news:
      step.step === "added" ? (
        <Note tone="done" icon="done" title={t("mine.sent")} isNews>
          <p>{t("mine.sent.body")}</p>
        </Note>
      ) : null,
    body: (
      <>
        <Row>
          <Tag {...reportLooks[status]}>{t(`mine.${status}`)}</Tag>
          <AsOf at={report.asOf} view={view} />
        </Row>
        <Waiting report={report} view={view} />
        {isAsked ? <NoteForm isAnswer view={view} /> : null}
        <Facts
          facts={[
            [t("report.number"), formatReference(report.number)],
            [t("mine.parcel"), parcelDigits(report.parcelNumber).whole],
            [t("mine.what"), t(`report.kind.${report.kind}`)],
            report.trouble === null ? null : [t("mine.payment"), t(`report.pay.${report.trouble}`)],
          ]}
        />
        <Entries entries={entries.filter((entry) => entry !== above)} view={view} />
        {photosGoneAt === null ? null : (
          <p>{t("mine.photosGone", { when: words.moment(photosGoneAt) })}</p>
        )}
        {isWithUs ? <NoteForm isAnswer={false} view={view} /> : null}
        {status === "CLOSED" ? (
          <>
            <p>{t("mine.stillWrong")}</p>
            <Go to={href("report")}>{t("mine.reportAgain")}</Go>
          </>
        ) : (
          <SellerSees report={report} view={view} />
        )}
        {isWithUs || isAsked ? (
          <Ask view={view}>
            <Press action="settle">{t("mine.settle")}</Press>
          </Ask>
        ) : null}
      </>
    ),
  };
}

export const myReportPage = definePage<MyReport | null>({
  id: "myReport",
  needs: "owner",
  load: (port) => port.myReport(),
  offline: (report, { words, now }) =>
    words.runs("mine.offline", { time: words.time(report?.asOf ?? now) }),
  failed: {
    load: ["mine.failed.title", "mine.failed.body"],
    save: ["mine.failed.save", "report.failed.body"],
  },
  leadsTo: { add: ADDED },
  acts: {
    see: () => Promise.resolve({ go: "myReport" }),
    add,
    settle: answering(true),
    disagree: answering(false),
    showSeller: showing(true),
    hideFromSeller: showing(false),
  },
  phoneActs: {
    see: "see",
    add: "see",
    settle: "see",
    disagree: "see",
    showSeller: "see",
    hideFromSeller: "see",
  },
  show: (report, view) => (report === null ? needsPhone(view) : shown(report, view)),
});
