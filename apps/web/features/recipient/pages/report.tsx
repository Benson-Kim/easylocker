import { type Asked, definePage, type Outcome, type Shown, wrong } from "../page";
import {
  Actions,
  Ask,
  Box,
  Choices,
  Done,
  Facts,
  Go,
  Press,
  Reference,
  Steps,
  Tag,
  TextBox,
  TextField,
} from "../parts";
import { PhotoField, photoProblem, photosIn } from "../photos";
import {
  PAYMENT_TROUBLES,
  type PaymentTrouble,
  REPORT_KINDS,
  type Reporting,
  type ReportKind,
} from "../port";
import { reportLooks } from "../statusTag";
import { typed, type View } from "../view";
import { unbroken } from "../words";

const AFTER: readonly ReportKind[] = ["NOT_RECEIVED", "WRONG_OR_EMPTY", "DAMAGED"];
const BEFORE: readonly ReportKind[] = ["CANNOT_COLLECT", "PAYMENT", "OTHER"];

const MPESA_NUMBER = /^[A-Z0-9]{10}$/;
const LONGEST_MPESA_NUMBER = 14;

const kindIn = (text: string | undefined): ReportKind | null =>
  REPORT_KINDS.find((kind) => kind === text) ?? null;

const troubleIn = (text: string): PaymentTrouble | null =>
  PAYMENT_TROUBLES.find((one) => one === text) ?? null;

function choose({ form, view }: Asked): Promise<Outcome> {
  const kind = kindIn(form.text("about"));
  if (kind === null) {
    return Promise.resolve(wrong("about", view.words.t("chooseOne")));
  }
  return Promise.resolve({
    go: "report",
    step: kind === "NOT_RECEIVED" ? { step: "not-me" } : { about: kind },
  });
}

const TO_SENT = { go: "report", step: { step: "sent" } } as const;

async function send({ port, form, key, view }: Asked): Promise<Outcome> {
  const { t } = view.words;
  const kind = kindIn(form.text("kind")) ?? "OTHER";
  const words = form.text("words").trim();
  if (words === "") return wrong("words", t("report.what.missing"));
  const photos = photosIn(form);
  const problem = photoProblem(photos);
  if (problem) return { problem };
  await port.sendReport({ kind, words, trouble: null, mpesaNumber: null, photos }, key);
  return TO_SENT;
}

async function sendPayment({ port, form, key, view }: Asked): Promise<Outcome> {
  const { t } = view.words;
  const trouble = troubleIn(form.text("trouble"));
  if (trouble === null) return wrong("trouble", t("chooseOne"));
  const mpesaNumber = form.text("mpesa").replace(/\s/g, "").toUpperCase() || null;
  if (mpesaNumber !== null && !MPESA_NUMBER.test(mpesaNumber)) {
    return wrong("mpesa", t("report.pay.mpesa.wrong"));
  }
  await port.sendReport({ kind: "PAYMENT", words: "", trouble, mpesaNumber, photos: [] }, key);
  return { go: "report", step: { step: "sent" } };
}

async function notMine({ port, key }: Asked): Promise<Outcome> {
  await port.sendReport(
    { kind: "NOT_RECEIVED", words: "", trouble: null, mpesaNumber: null, photos: [] },
    key,
  );
  return { go: "report", step: { step: "sent" } };
}

function sent(reporting: Reporting, view: View): Shown | null {
  const { words, href } = view;
  const { t } = words;
  const { open, seller, daysSinceCollected } = reporting;
  const { call } = words.contact;
  if (!open) return null;
  const isLate = daysSinceCollected !== null;
  return {
    title: t("report.sent"),
    mark: <Done />,
    body: (
      <>
        <Reference code={open.number} at={open.at} words={words} label="report.number" />
        {isLate ? (
          <>
            <p>{t("report.window", { days: words.count("days", daysSinceCollected) })}</p>
            <p>{t("report.window.still")}</p>
          </>
        ) : (
          <>
            <Box title={t("report.next")}>
              <Steps
                steps={[
                  call
                    ? [t("report.next.1"), t("report.next.1.note", { phone: unbroken(call.phone) })]
                    : [t("report.next.1")],
                  [t("report.next.2")],
                  [t("report.next.3")],
                ]}
              />
            </Box>
            <p>{t("report.noPromise", { seller })}</p>
          </>
        )}
        <Go to={href("myReport")} look="main">
          {t("parcel.seeReport")}
        </Go>
      </>
    ),
  };
}

function alreadyOpen(open: NonNullable<Reporting["open"]>, view: View): Shown {
  const { words, href } = view;
  const { t } = words;
  return {
    title: t("report.open"),
    body: (
      <>
        <Reference
          code={open.number}
          at={open.at}
          words={words}
          label="report.number"
          prefix="report.open.sent"
        />
        <div>
          <Tag {...reportLooks[open.status]}>{t(`mine.${open.status}`)}</Tag>
        </div>
        <Actions>
          <Go to={href("myReport", { step: "add" })} look="main">
            {t("report.open.add")}
          </Go>
          <Go to={href("myReport")}>{t("report.open.see")}</Go>
        </Actions>
      </>
    ),
  };
}

function notReceived({ handedOver, seller }: Reporting, view: View): Shown {
  const { words, href } = view;
  const { t } = words;
  return {
    title: t("report.notMe"),
    body: (
      <>
        {handedOver ? (
          <Box title={t("report.notMe.have")}>
            <Facts
              facts={[
                [t("report.notMe.at"), words.moment(handedOver.at)],
                [t("report.notMe.where"), `${handedOver.shop}, ${handedOver.town}`],
                [t("report.notMe.with"), t("report.notMe.code")],
              ]}
            />
          </Box>
        ) : null}
        <p>{t("report.notMe.ask")}</p>
        <Ask view={view}>
          <Actions>
            <Press action="notMine" look="main">
              {t("report.notMe.yes")}
            </Press>
            <Go to={href("parcel")}>{t("report.notMe.no")}</Go>
          </Actions>
        </Ask>
        <p>{t("report.notMe.free", { seller })}</p>
      </>
    ),
  };
}

function paymentQuestion(view: View): Shown {
  const { t } = view.words;
  return {
    title: t("report.pay.title"),
    body: (
      <Ask view={view}>
        <Choices
          view={view}
          name="trouble"
          legend={t("door.choose")}
          choices={PAYMENT_TROUBLES.map((value) => ({ value, label: t(`report.pay.${value}`) }))}
        />
        <TextField
          view={view}
          name="mpesa"
          label={t("report.pay.mpesa")}
          hint={t("report.pay.mpesa.hint")}
          longest={LONGEST_MPESA_NUMBER}
        />
        <Press action="sendPayment" look="main">
          {t("report.send")}
        </Press>
        <p>{t("report.pay.pin")}</p>
      </Ask>
    ),
  };
}

function tellMore(kind: ReportKind, view: View): Shown {
  const { t } = view.words;
  const hasPhotoProblem = view.attempt?.problem?.kind === "photo";
  return {
    title: t("report.tell"),
    takesPhotos: true,
    body: (
      <Ask view={view} sendsPhotos>
        <Facts facts={[[t("report.chose"), t(`report.kind.${kind}`)]]} />
        <input type="hidden" name="kind" value={kind} />
        <TextBox view={view} name="words" label={t("report.what")} hint={t("report.what.hint")} />
        <PhotoField view={view} />
        <Press action="send" look="main">
          {t(hasPhotoProblem ? "report.sendWithout" : "report.send")}
        </Press>
      </Ask>
    ),
  };
}

function whatIsWrong(isHandedOver: boolean, view: View): Shown {
  const { t } = view.words;
  const choices = (isHandedOver ? AFTER : BEFORE).map((value) => ({
    value,
    label: t(`report.kind.${value}`),
    ...(value === "PAYMENT" || value === "OTHER" ? {} : { note: t(`report.kind.${value}.note`) }),
  }));
  return {
    title: t("report.title"),
    body: (
      <Ask view={view}>
        <Choices view={view} name="about" legend={t("door.choose")} choices={choices} />
        <Press action="choose" look="main">
          {t("report.go")}
        </Press>
      </Ask>
    ),
  };
}

export const reportPage = definePage<Reporting>({
  id: "report",
  needs: "owner",
  load: (port) => port.reporting(),
  offline: (_, { words }) => words.runs("report.offline"),
  failed: { save: ["report.failed.title", "report.failed.body"] },
  acts: { choose, send, sendPayment, notMine },
  leadsTo: { send: TO_SENT },
  show: (reporting, view) => {
    const { step, attempt } = view;
    if (step.step === "sent") {
      const shown = sent(reporting, view);
      if (shown) return shown;
    }
    if (reporting.open) return alreadyOpen(reporting.open, view);
    if (step.step === "not-me") return notReceived(reporting, view);
    if (attempt?.action === "sendPayment") return paymentQuestion(view);
    const kind = attempt?.action === "send" ? kindIn(typed(view, "kind")) : kindIn(step.about);
    if (kind === "PAYMENT") return paymentQuestion(view);
    if (kind !== null) return tellMore(kind, view);
    return whatIsWrong(reporting.handedOver !== null, view);
  },
});
