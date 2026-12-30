import { definePage, type Shown, wrong } from "../page";
import {
  Actions,
  Ask,
  Box,
  Facts,
  Go,
  Lead,
  Note,
  Press,
  Rich,
  Steps,
  TextBox,
  TextLink,
} from "../parts";
import type { Rider, RiderVisit } from "../port";
import type { View } from "../view";
import { parcelDigits, unbroken, type Words } from "../words";

const PICTURE = /^data:image\/(?:jpeg|png|webp);base64,[A-Za-z0-9+/=]+$/;

type Coming = Extract<RiderVisit, { kind: "coming" }>;

function RiderCard({ rider, view }: { rider: Rider; view: View }) {
  const { words, now } = view;
  const { t } = words;
  const { name, photo, vehicle, carrier, lastArea, lastSeenAt } = rider;
  const said = { rider: name };
  return (
    <Box>
      <div className="who">
        {photo !== null && PICTURE.test(photo) ? (
          <img className="photo" src={photo} alt={t("rider.photo", said)} />
        ) : (
          <div className="photo">{t("rider.noPhoto")}</div>
        )}
        <div>
          <b>{name}</b>
          <p>{t(`rider.by.${vehicle}`)}</p>
          <p>{t("rider.for", { carrier })}</p>
        </div>
      </div>
      <Facts
        facts={[
          [
            t("rider.last", said),
            t("rider.last.at", { area: lastArea, time: words.recent(lastSeenAt, now) }),
          ],
        ]}
      />
    </Box>
  );
}

function WhatTheRiderAsks({
  rider,
  isPaid,
  words,
}: {
  rider: string;
  isPaid: boolean;
  words: Words;
}) {
  const { t } = words;
  return (
    <Box title={t("rider.asks", { rider })}>
      <Steps steps={[[t("collect.tell.digits")], [t("collect.tell.code"), t("rider.asks.code")]]} />
      {isPaid ? (
        <Note tone="neutral" icon="wallet" title={t("rider.money")}>
          <p>{t("rider.money.body")}</p>
        </Note>
      ) : null}
    </Box>
  );
}

function News({ visit, view }: { visit: Coming; view: View }) {
  const { words, now } = view;
  const { t } = words;
  const { rider, riderBefore, spot, address } = visit;
  const said = { rider: rider.name };
  return (
    <>
      {riderBefore === null ? null : (
        <Note
          tone="attention"
          icon="swap"
          title={t("rider.changed.now", { ...said, before: riderBefore })}
        >
          <p>{t("rider.changed.body")}</p>
        </Note>
      )}
      {spot === null ? null : (
        <>
          <Note
            tone={spot.isSeen ? "done" : "unknown"}
            icon={spot.isSeen ? "done" : "question"}
            title={
              spot.isSeen
                ? t("rider.spot.seen", said)
                : t("rider.spot.sent", { ...said, time: words.recent(spot.sentAt, now) })
            }
          >
            {spot.isSeen ? null : <p>{t("rider.spot.sent.body", said)}</p>}
          </Note>
          <Facts
            facts={[
              [t("rider.spot.new"), spot.words],
              [t("rider.spot.old"), address.near],
            ]}
          />
        </>
      )}
    </>
  );
}

function coming(visit: Coming, view: View): Shown {
  const { words, href } = view;
  const { t, runs } = words;
  const { rider, riderBefore, spot, address, toPay, seller } = visit;
  const said = { rider: rider.name };
  const hasNews = riderBefore !== null || spot !== null;
  return {
    title: riderBefore === null ? t("rider.title", said) : t("rider.changed"),
    body: (
      <>
        <News visit={visit} view={view} />
        {toPay ? (
          <Lead>
            <Rich runs={runs("rider.pay.lead", { seller, amount: words.money(toPay) })} />
          </Lead>
        ) : hasNews ? null : (
          <Lead>{t("rider.lead", { near: address.near })}</Lead>
        )}
        <RiderCard rider={rider} view={view} />
        {rider.photo === null ? (
          <p>
            <Rich
              runs={runs("rider.noPhoto.body", { ...said, digits: parcelDigits(visit.number).end })}
            />
          </p>
        ) : null}
        {toPay ? (
          <Note tone="attention" icon="wallet" title={t("rider.pay")}>
            <p>{t("rider.pay.body", said)}</p>
          </Note>
        ) : null}
        <Actions>
          <Go to={`tel:${rider.phone.replace(/\s/g, "")}`} look="main" icon="phone">
            {t("rider.call", said)}
          </Go>
          <Go to={href("rider", { step: "spot" })} icon="pin">
            {t("rider.spot")}
          </Go>
        </Actions>
        <p className="quiet">{t("rider.number", { ...said, phone: unbroken(rider.phone) })}</p>
        {toPay ? <TextLink to={href("payment")}>{t("parcel.pay.how")}</TextLink> : null}
        <WhatTheRiderAsks rider={rider.name} isPaid={toPay === null} words={words} />
      </>
    ),
  };
}

function spotForm({ rider, address }: Coming, view: View): Shown {
  const { t } = view.words;
  const said = { rider: rider.name };
  return {
    title: t("rider.spot.title", said),
    body: (
      <>
        <p>{t("rider.spot.body", { near: address.near })}</p>
        <Ask view={view}>
          <TextBox
            view={view}
            name="spot"
            label={t("rider.spot.field")}
            hint={t("rider.spot.hint")}
          />
          <Press action="spot" look="main">
            {t("rider.spot.send", said)}
          </Press>
        </Ask>
        <p>{t("rider.spot.note", said)}</p>
      </>
    ),
  };
}

export const riderPage = definePage<RiderVisit>({
  id: "rider",
  needs: ({ step }) => (step === "spot" ? "owner" : "reader"),
  load: (port) => port.riderVisit(),
  offline: (visit, { words }) =>
    visit.kind === "coming"
      ? words.runs("rider.offline", {
          time: words.time(visit.asOf),
          rider: visit.rider.name,
        })
      : words.runs("other.offline"),
  failed: { load: ["rider.failed.title", "rider.failed.body"] },
  acts: {
    spot: async ({ port, form, key, view }) => {
      const words = form.text("spot").trim();
      if (words === "") return wrong("spot", view.words.t("rider.spot.missing"));
      await port.proposeSpot(words, key);
      return { go: "rider" };
    },
  },
  show: (visit, view) => {
    const { words, href, step, attempt, now } = view;
    const { t } = words;
    if (visit.kind === "notComing") {
      return {
        title: t("rider.notComing", { rider: visit.riderName }),
        body: (
          <>
            <p>
              {t("rider.notComing.body", { hub: visit.hub, time: words.recent(visit.at, now) })}
            </p>
            <Go to={href("missed")} look="main">
              {t("parcel.missed.choose")}
            </Go>
          </>
        ),
      };
    }
    return step.step === "spot" || attempt?.action === "spot"
      ? spotForm(visit, view)
      : coming(visit, view);
  },
});
