import { formatReference } from "../../../lib/format/reference";
import { type Asked, definePage, type Outcome, wrong } from "../page";
import { Actions, AsOf, Ask, Box, Facts, Note, Press, Row, Tag, TextBox } from "../parts";
import { PhotoField, photoProblem, photosIn } from "../photos";
import type { MyReport, ReportEntry } from "../port";
import { reportLooks } from "../statusTag";
import type { View } from "../view";
import { parcelDigits } from "../words";

async function add({ port, form, key, view }: Asked): Promise<Outcome> {
  const words = form.text("words").trim();
  const photos = photosIn(form);
  if (words === "" && photos.length === 0) return wrong("words", view.words.t("mine.note.missing"));
  const problem = photoProblem(photos);
  if (problem) return { problem };
  await port.addToReport({ words, photos }, key);
  return { go: "myReport" };
}

const answering =
  (isSettled: boolean) =>
  async ({ port, key }: Asked): Promise<Outcome> => {
    await port.answerReport(isSettled, key);
    return { go: "myReport" };
  };

function Entries({ entries, view }: { entries: readonly ReportEntry[]; view: View }) {
  const { words } = view;
  const { t, count, appName } = words;
  return (
    <ul className="col tight">
      {entries.map(({ by, at, words: said, photos }) => (
        <li key={`${by} ${at}`} className="item col close">
          <div className="apart">
            <b>{by === "you" ? t("mine.you") : appName}</b>
            <span className="quiet">{words.moment(at)}</span>
          </div>
          <p>{[said, photos > 0 ? count("mine.photos", photos) : ""].filter(Boolean).join(" ")}</p>
        </li>
      ))}
    </ul>
  );
}

function NoteForm({ question, view }: { question: string | null; view: View }) {
  const { t } = view.words;
  return (
    <Box title={t(question === null ? "mine.add" : "mine.answer")}>
      <Ask view={view} sendsPhotos>
        <TextBox view={view} name="words" label={question ?? t("mine.note")} />
        <PhotoField view={view} />
        <Press action="add" {...(question === null ? {} : { look: "main" as const })}>
          {t(question === null ? "mine.send" : "mine.answer.send")}
        </Press>
      </Ask>
    </Box>
  );
}

function Summary({ report, view }: { report: MyReport; view: View }) {
  const { words } = view;
  const { t } = words;
  const { status, summary, closedAt } = report;
  const title = summary?.title ?? "";
  switch (status) {
    case "OPEN":
    case "IN_PROGRESS":
      return <p>{t("mine.wait")}</p>;
    case "WAITING_FOR_YOU":
      return summary ? (
        <Note tone="attention" icon="message" title={title}>
          <p>{[summary.body, t("mine.silent")].filter(Boolean).join(" ")}</p>
        </Note>
      ) : null;
    case "ANSWERED":
      return (
        <>
          {summary ? (
            <Note tone="neutral" icon="message" title={title}>
              <p>{summary.body}</p>
            </Note>
          ) : null}
          <Ask view={view}>
            <Actions>
              <Press action="settle" look="main">
                {t("mine.fine")}
              </Press>
              <Press action="disagree">{t("mine.disagree")}</Press>
            </Actions>
          </Ask>
        </>
      );
    case "CLOSED":
      return summary ? (
        <Note tone="done" icon="done" title={title}>
          {closedAt === null ? null : <p>{t("mine.closedOn", { when: words.moment(closedAt) })}</p>}
        </Note>
      ) : null;
  }
}

export const myReportPage = definePage<MyReport>({
  id: "myReport",
  needs: "owner",
  load: (port) => port.myReport(),
  offline: ({ asOf }, { words }) => words.runs("mine.offline", { time: words.time(asOf) }),
  failed: {
    load: ["mine.failed.title", "mine.failed.body"],
    save: ["mine.failed.save", "report.failed.body"],
  },
  leadsTo: { add: { go: "myReport" } },
  acts: { add, settle: answering(true), disagree: answering(false) },
  show: (report, view) => {
    const { words, now } = view;
    const { t } = words;
    const { status, addedAt, summary, entries } = report;
    const isAsked = status === "WAITING_FOR_YOU";
    const list = <Entries entries={entries} view={view} />;
    return {
      title: t(`mine.title.${status}`),
      takesPhotos: isAsked || status === "OPEN" || status === "IN_PROGRESS",
      news:
        addedAt === null ? null : (
          <Note
            tone="done"
            icon="done"
            title={t("mine.sent", { time: words.recent(addedAt, now) })}
            isNews
          >
            <p>{t("mine.sent.body")}</p>
          </Note>
        ),
      body: (
        <>
          <Row>
            <Tag {...reportLooks[status]}>{t(`mine.${status}`)}</Tag>
            <AsOf at={report.asOf} view={view} />
          </Row>
          <Facts
            facts={[
              [t("report.number"), formatReference(report.number)],
              [t("mine.parcel"), parcelDigits(report.parcelNumber).whole],
              [t("mine.what"), t(`report.kind.${report.kind}`)],
            ]}
          />
          <Summary report={report} view={view} />
          {isAsked ? <NoteForm question={summary?.question ?? null} view={view} /> : null}
          {list}
          {status === "OPEN" || status === "IN_PROGRESS" ? (
            <NoteForm question={null} view={view} />
          ) : null}
          {status === "CLOSED" ? <p>{t("mine.stillWrong")}</p> : null}
        </>
      ),
    };
  },
});
