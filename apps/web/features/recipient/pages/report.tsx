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
  TextLink,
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

const AFTER: readonly ReportKind[] = [
  "NOT_RECEIVED",
  "WRONG_OR_EMPTY",
  "DAMAGED",
  "NOT_ORDERED",
  "PAYMENT",
  "OTHER",
];
const BEFORE: readonly ReportKind[] = ["CANNOT_COLLECT", "NOT_ORDERED", "PAYMENT", "OTHER"];
/** The seller hears nothing of these unless the buyer wants it. */
const NOT_FOR_THE_SELLER: readonly ReportKind[] = ["CANNOT_COLLECT", "OTHER"];
const WITHOUT_NOTE: readonly ReportKind[] = ["PAYMENT", "OTHER"];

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
  // Nobody has it yet, so it is refused, which costs nothing and needs no report.
  if (kind === "NOT_ORDERED" && form.text("when") === "before") {
    return Promise.resolve({ go: "refuse" });
  }
  return Promise.resolve({
    go: "report",
    step: kind === "NOT_RECEIVED" ? { step: "not-me" } : { about: kind },
  });
}

const TO_SENT = { go: "report", step: { step: "sent" } } as const;

async function send({ port, form, key, view }: Asked): Promise<Outcome> {
  const { t } = view.words;
  const kind = kindIn(form.text("kind"));
  if (kind === null) return { go: "report" };
  const words = form.text("words").trim();
  if (words === "") return wrong("words", t("report.what.missing"));
  const photos = photosIn(form);
  const problem = photoProblem(photos);
  if (problem) return { problem };
  const maySellerSee = form.text("share") === "yes";
  const report = { kind, words, trouble: null, mpesaNumber: null, photos, maySellerSee };
  const trouble = await port.sendReport(report, key);
  return trouble ? { problem: { kind: "photo", ...trouble } } : TO_SENT;
}

const NOTHING_MORE = { words: "", photos: [], maySellerSee: false } as const;

async function sendPayment({ port, form, key, view }: Asked): Promise<Outcome> {
  const { t } = view.words;
  const trouble = troubleIn(form.text("trouble"));
  if (trouble === null) return wrong("trouble", t("chooseOne"));
  const mpesaNumber = form.text("mpesa").replace(/\s/g, "").toUpperCase() || null;
  if (mpesaNumber !== null && !MPESA_NUMBER.test(mpesaNumber)) {
    return wrong("mpesa", t("report.pay.mpesa.wrong"));
  }
  await port.sendReport({ ...NOTHING_MORE, kind: "PAYMENT", trouble, mpesaNumber }, key);
  return { go: "report", step: { step: "sent", about: "PAYMENT" } };
}

async function notMine({ port, key }: Asked): Promise<Outcome> {
  const nothing = { trouble: null, mpesaNumber: null } as const;
  await port.sendReport({ ...NOTHING_MORE, ...nothing, kind: "NOT_RECEIVED" }, key);
  return { go: "report", step: { step: "sent", about: "NOT_RECEIVED" } };
}

function sent({ open, seller, handedOver }: Reporting, view: View): Shown | null {
  const { words, href } = view;
  const { t } = words;
  if (!open || open.number === null) return null;
  const { number, at, readBy, isSellerTold } = open;
  const hasGoods = handedOver !== null && view.step.about === undefined;
  return {
    title: t("report.sent"),
    mark: <Done />,
    body: (
      <>
        <Reference code={number} at={at} words={words} label="report.number" />
        <Box title={t("report.next")}>
          <Steps
            steps={[
              readBy === null
                ? [t("report.next.1")]
                : [t("report.next.1"), t("report.next.1.note", { when: words.moment(readBy) })],
              isSellerTold
                ? [t("report.next.seller", { seller }), t("report.next.seller.note")]
                : [t("report.next.look")],
              [t("report.next.3")],
            ]}
          />
        </Box>
        {hasGoods ? <p>{t("report.keep")}</p> : null}
        <p>{t("report.noPromise", { seller })}</p>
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
        {open.number === null ? (
          <p>{t("report.open.sent", { when: words.moment(open.at) })}</p>
        ) : (
          <Reference
            code={open.number}
            at={open.at}
            words={words}
            label="report.number"
            prefix="report.open.sent"
          />
        )}
        <div>
          <Tag {...reportLooks[open.status]}>{t(`mine.${open.status}`)}</Tag>
        </div>
        <Go to={href("myReport")} look="main">
          {t("parcel.seeReport")}
        </Go>
        {open.number === null ? <p>{t("report.open.phone")}</p> : null}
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
                handedOver.place === null ? null : [t("report.notMe.where"), handedOver.place],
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

function paymentQuestion({ seller }: Reporting, view: View): Shown {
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
        <Box title={t("report.pay.wrongTill")}>
          <p>{t("report.pay.wrongTill.body")}</p>
        </Box>
        <p>{t("report.noPromise", { seller })}</p>
      </Ask>
    ),
  };
}

function tellMore(kind: ReportKind, { seller }: Reporting, view: View): Shown {
  const { words, href } = view;
  const { t } = words;
  const hasPhotoProblem = view.attempt?.problem?.kind === "photo";
  return {
    title: t("report.tell"),
    takesPhotos: true,
    body: (
      <>
        {kind === "CANNOT_COLLECT" ? (
          <Box title={t("report.quicker")}>
            <div className="col stack">
              <TextLink to={href("time")}>{t("parcel.moreTime")}</TextLink>
              <TextLink to={href("someone")}>{t("parcel.someone")}</TextLink>
            </div>
          </Box>
        ) : null}
        <Ask view={view} sendsPhotos>
          <Facts facts={[[t("report.chose"), t(`report.kind.${kind}`)]]} />
          <input type="hidden" name="kind" value={kind} />
          <TextBox view={view} name="words" label={t("report.what")} hint={t("report.what.hint")} />
          <PhotoField view={view} />
          <label className="pick plain">
            <input
              type="checkbox"
              name="share"
              value="yes"
              defaultChecked={typed(view, "share") === "yes"}
            />
            <span>
              {t("report.share", { seller })}
              <span className="quiet">
                {" "}
                {t(
                  NOT_FOR_THE_SELLER.includes(kind) ? "report.share.nothing" : "report.share.note",
                )}
              </span>
            </span>
          </label>
          <Press action="send" look="main">
            {t(hasPhotoProblem ? "report.sendWithout" : "report.send")}
          </Press>
        </Ask>
      </>
    ),
  };
}

const hasNote = (kind: ReportKind): kind is Exclude<ReportKind, "PAYMENT" | "OTHER"> =>
  !WITHOUT_NOTE.includes(kind);

function whatIsWrong(isHandedOver: boolean, view: View): Shown {
  const { t } = view.words;
  const choices = (isHandedOver ? AFTER : BEFORE).map((value) => ({
    value,
    label: t(`report.kind.${value}`),
    ...(hasNote(value) ? { note: t(`report.kind.${value}.note`) } : {}),
  }));
  return {
    title: t("report.title"),
    body: (
      <Ask view={view}>
        <input type="hidden" name="when" value={isHandedOver ? "after" : "before"} />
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
    if (attempt?.action === "sendPayment") return paymentQuestion(reporting, view);
    const kind = attempt?.action === "send" ? kindIn(typed(view, "kind")) : kindIn(step.about);
    if (kind === "PAYMENT") return paymentQuestion(reporting, view);
    if (kind !== null) return tellMore(kind, reporting, view);
    return whatIsWrong(reporting.handedOver !== null, view);
  },
});
