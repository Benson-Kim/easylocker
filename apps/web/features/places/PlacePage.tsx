"use client";

import { TeamOutlined } from "@ant-design/icons";
import { Button } from "antd";
import { useCallback, useState } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { DetailList } from "../../components/DetailList";
import { Notice } from "../../components/Notice";
import { RouteLink } from "../../components/RouteLink";
import { Section } from "../../components/Section";
import { DecisionDialog } from "../../components/staff/DecisionDialog";
import { DecisionNews } from "../../components/staff/DecisionNews";
import { NoteField } from "../../components/staff/NoteField";
import { OffWhy } from "../../components/staff/OffWhy";
import { RecordPage } from "../../components/staff/RecordPage";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { useDecision } from "../../components/staff/useDecision";
import { useNote } from "../../components/staff/useNote";
import { useRecord } from "../../components/staff/useRecord";
import { agoWords, momentWords } from "../../components/staff/words";
import { StatusTag } from "../../components/StatusTag";
import { useNow } from "../../lib/clock/ClockProvider";
import { sizeWords, weightWords } from "../../lib/format/parcel";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { placeLine } from "../../lib/format/place";
import { formatMoney } from "../../lib/format/values";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import "../../lib/i18n/placeWords";
import { openingHref, parcelHref, placeHref } from "../../lib/navigation/staffPaths";
import { HoursLines, noonOf } from "./HoursLines";
import { canBreak, canClose, canOpenPlace, stillInside } from "./model";
import type { PlaceDetails, PlacesPort, PlaceStep } from "./port";
import { missingIn, missingWords } from "./words";

export interface PlacePageProps {
  port: PlacesPort;
  placeId: string;
}

const STEPS = ["close", "reportFault", "clearFault"] as const;
type StepName = (typeof STEPS)[number];

function Space({ place }: { place: PlaceDetails }) {
  const { t } = useLanguage();
  const { space, status } = place;
  if (!space) return <p>{t("place.space.unread")}</p>;
  return (
    <DetailList
      items={[
        { label: t("place.space.takes"), value: t(status === "active" ? "staff.yes" : "staff.no") },
        { label: t("place.space.here"), value: String(space.here) },
        { label: t("place.space.coming"), value: String(space.reserved) },
        ...(space.evidence > 0
          ? [{ label: t("place.space.evidence"), value: String(space.evidence) }]
          : []),
        {
          label: t("place.space.most"),
          value: space.most === null ? t("staff.notKnown") : String(space.most),
        },
      ]}
    />
  );
}

function TermsLines({ place }: { place: PlaceDetails }) {
  const { t } = useLanguage();
  const format = useTimeFormat();
  const { terms, biggest, can } = place;
  const abilities = [
    can.checksId ? t("place.can.checksId") : null,
    can.takesPayment ? t("place.can.takesPayment") : null,
    can.prints ? t("place.can.prints") : null,
    can.letsBuyerLook ? t("place.can.letsBuyerLook") : null,
  ].filter((one) => one !== null);
  return (
    <DetailList
      items={[
        ...(terms?.state === "agreed"
          ? [
              { label: t("place.terms.paid"), value: formatMoney(terms.terms.commission) },
              { label: t("place.terms.parcels"), value: String(terms.terms.mostParcels) },
              { label: t("place.terms.days"), value: String(terms.terms.mostDays) },
              { label: t("place.terms.from"), value: format.date(noonOf(terms.terms.from)) },
            ]
          : [
              {
                label: t("place.terms"),
                value: t(terms ? "place.terms.none" : "staff.notKnown"),
              },
            ]),
        {
          label: t("place.biggest"),
          value: `${sizeWords(biggest, { t })}, ${weightWords(biggest.weightG, { t })}`,
        },
        { label: t("place.can"), value: abilities.join(", ") || t("staff.none") },
      ]}
    />
  );
}

/** What a closing place still waits for. Parcels are named only once somebody opens one. */
function StillThere({ place }: { place: PlaceDetails }) {
  const messages = useLanguage();
  const { t, plural } = messages;
  const format = useTimeFormat();
  const { may } = useStaff();
  const { held } = place;
  const left = stillInside(place);
  return (
    <Section title={t("place.closing")}>
      <p className={styles.strong}>
        {left === null ? t("place.space.unread") : plural("place.closing.left", left)}
      </p>
      <p>{t("place.closing.body")}</p>
      {held && held.items.length > 0 ? (
        <ul className={styles.cards}>
          {held.items.map(({ parcelId, kind, since }) => (
            <li key={parcelId} className={styles.card}>
              <span className={styles.strong}>{t(`place.held.${kind}`)}</span>
              <span>{t("place.held.since", { when: momentWords(since, format, messages) })}</span>
              {may("parcels.read") ? (
                <RouteLink href={parcelHref(parcelId)} className={styles.link}>
                  {t("problems.openParcel")}
                </RouteLink>
              ) : null}
            </li>
          ))}
        </ul>
      ) : null}
      {held?.hasMore ? <OffWhy>{t("place.held.more")}</OffWhy> : null}
    </Section>
  );
}

type RecordOf = ReturnType<typeof useRecord<PlaceDetails>>;

function Opening({
  port,
  place,
  record,
}: {
  port: PlacesPort;
  place: PlaceDetails;
  record: RecordOf;
}) {
  const messages = useLanguage();
  const { t } = messages;
  const { online, may } = useStaff();
  const note = useNote(`place:${place.id}:why`);
  const [requestId, setRequestId] = useState(place.waitingRequestId);
  const opening = useDecision<PlaceStep, unknown>({
    step: `place:${place.id}:open`,
    write: port.open,
    record,
  });
  const asking = useDecision({
    step: `place:${place.id}:askToOpen`,
    write: port.askToOpen,
    record,
    version: place.waitingRequestId === null ? 0 : 1,
    onDone: ({ requestId: made }: { requestId: string }) => setRequestId(made),
  });
  const { id: placeId, version, schedule, terms, kind } = place;
  const hasHours = (schedule?.weekly.length ?? 0) + (schedule?.days.length ?? 0) > 0;
  const needsTerms = kind === "point";
  const hasTerms = terms?.state === "agreed";
  const rows = [
    { key: "hours", isReady: hasHours, isKnown: schedule !== null },
    ...(needsTerms ? [{ key: "terms", isReady: hasTerms, isKnown: terms !== null } as const] : []),
  ] as const;
  const isReady = rows.every((row) => row.isReady);
  const refused = opening.problem?.kind === "refused" ? opening.problem : null;
  const missing = refused?.code === "location_not_ready" ? missingIn(refused.message) : [];
  const onlyRecords =
    missing.length > 0 && !missing.includes("opening hours") && !missing.includes("point terms");
  const waiting = requestId ?? place.waitingRequestId;
  const toOpen = {
    changes: [t("approval.approve.change.open_place")],
    stays: [t("place.open.stay")],
    told: [t("staff.happen.nobody")],
  };
  const toAsk = {
    changes: [t("story.takeIn.change")],
    stays: [t("place.askOpen.stay"), t("place.askOpen.same")],
    told: [t("story.ask.told")],
  };
  if (!may("locations.activate")) {
    return (
      <Section title={t("place.open.title")}>
        <OffWhy>{t("place.open.noRight")}</OffWhy>
      </Section>
    );
  }
  return (
    <Section title={t("place.open.title")}>
      <DecisionNews
        decision={opening}
        done={{ title: t("place.open.done.title"), body: t("place.open.done.body") }}
      />
      {asking.lost ? (
        <DecisionNews
          decision={asking}
          done={{ title: t("place.open.waiting.title"), body: t("place.open.waiting.body") }}
        />
      ) : null}
      {waiting ? (
        <Notice
          tone="attention"
          Icon={TeamOutlined}
          title={t("place.open.waiting.title")}
          body={t("place.open.waiting.body")}
          action={<ButtonLink href={openingHref(waiting)}>{t("story.asked.open")}</ButtonLink>}
        />
      ) : null}
      <DetailList
        items={rows.map(({ key, isReady: isDone, isKnown }) => ({
          label: t(`place.${key}`),
          value: t(isDone ? "place.ready" : isKnown ? "place.toDo" : "staff.notKnown"),
        }))}
      />
      {isReady ? null : <OffWhy>{t("place.open.first")}</OffWhy>}
      {isReady && !waiting ? (
        <Button type="primary" disabled={!online} onClick={opening.open}>
          {t("place.open")}
        </Button>
      ) : null}
      <DecisionDialog
        decision={opening}
        title={t("place.open.ask", { name: place.name })}
        consequence={onlyRecords ? toAsk : toOpen}
        safe={t("place.open.safe")}
        isNextStep={onlyRecords}
        confirm={t(onlyRecords ? "story.ask.confirm" : "place.open")}
        onConfirm={() => {
          if (onlyRecords) {
            opening.close();
            asking.open();
          } else opening.send({ placeId, version });
        }}
      >
        {missing.length > 0 ? (
          <p className={styles.strong}>
            {t("place.open.missing", { missing: missingWords(missing, messages) })}
          </p>
        ) : null}
      </DecisionDialog>
      <DecisionDialog
        decision={asking}
        title={t("place.askOpen.title")}
        consequence={toAsk}
        safe={t("story.ask.safe")}
        confirm={t("story.ask.confirm")}
        onConfirm={() => {
          const reason = note.checked();
          if (reason !== null) asking.send({ placeId, version, reason });
        }}
      >
        <NoteField
          label={t("place.askOpen.why")}
          value={note.value}
          problem={note.problem}
          onChange={note.onChange}
        />
      </DecisionDialog>
    </Section>
  );
}

export function PlacePage({ port, placeId }: PlacePageProps) {
  const messages = useLanguage();
  const { t } = messages;
  const { online, onLoaded, may } = useStaff();
  const now = useNow();
  const load = useCallback((signal: AbortSignal) => port.load(placeId, signal), [port, placeId]);
  const record = useRecord<PlaceDetails>({ load, online, onLoaded });
  const decisions = {
    close: useDecision<PlaceStep, unknown>({
      step: `place:${placeId}:close`,
      write: port.close,
      record,
    }),
    reportFault: useDecision<PlaceStep, unknown>({
      step: `place:${placeId}:reportFault`,
      write: port.reportFault,
      record,
    }),
    clearFault: useDecision<PlaceStep, unknown>({
      step: `place:${placeId}:clearFault`,
      write: port.clearFault,
      record,
    }),
  };
  return (
    <RecordPage
      record={record}
      name={t("places.place")}
      back={{ href: "/places", label: t("nav.places") }}
      head={(place) => ({
        title: place.name,
        tag: <StatusTag domain="location" code={place.status.toUpperCase()} />,
        detail: (
          <p className={styles.quiet}>
            {`${t(`places.kind.${place.kind}`)}, ${place.shortName}. ${t("problem.device.heard")}: ${
              place.lastHeardAt === null
                ? t("staff.never")
                : agoWords(place.lastHeardAt, now, messages)
            }`}
          </p>
        ),
      })}
    >
      {(place) => {
        const { version, status } = place;
        const offered: Record<StepName, boolean> = {
          close: canClose(place) && may("locations.operate"),
          reportFault: canBreak(place) && may("locations.maintain"),
          clearFault: status === "fault" && may("locations.maintain"),
        };
        const mayEdit = may("locations.manage");
        return (
          <>
            {STEPS.map((step) => (
              <DecisionNews
                key={step}
                decision={decisions[step]}
                done={{
                  title: t(`place.${step}.done.title`),
                  body: t(`place.${step}.done.body`),
                }}
              />
            ))}
            {status === "fault" || status === "suspended" || status === "offline" ? (
              <OffWhy>{t(`place.now.${status}`)}</OffWhy>
            ) : null}
            <div className={styles.columns}>
              <div className={styles.main}>
                {status === "draining" ? <StillThere place={place} /> : null}
                {canOpenPlace(place) ? (
                  <Opening key={version} port={port} place={place} record={record} />
                ) : null}
                <Section title={t("place.now")}>
                  <Space place={place} />
                </Section>
                <Section
                  title={t("place.agreed")}
                  action={
                    may("point_terms.manage") && place.terms ? (
                      <ButtonLink href={`${placeHref(placeId)}/terms`}>
                        {t("place.terms.change")}
                      </ButtonLink>
                    ) : null
                  }
                >
                  <TermsLines place={place} />
                </Section>
              </div>
              <div className={styles.aside}>
                <Section
                  title={t("place.hours")}
                  action={
                    mayEdit && place.schedule ? (
                      <ButtonLink href={`${placeHref(placeId)}/hours`}>
                        {t("place.hours.change")}
                      </ButtonLink>
                    ) : null
                  }
                >
                  {place.schedule ? (
                    <HoursLines schedule={place.schedule} />
                  ) : (
                    <p>{t("staff.notKnown")}</p>
                  )}
                </Section>
                <Section title={t("place.where")}>
                  <DetailList
                    items={[
                      {
                        label: t("approval.evidence.address"),
                        value: placeLine(place.address, place.landmark, place.area),
                      },
                      {
                        label: t("place.position"),
                        value: `${place.position.latitude}, ${place.position.longitude}`,
                      },
                    ]}
                  />
                </Section>
                {STEPS.some((step) => offered[step]) || may("settings.read") ? (
                  <Section title={t("place.steps")}>
                    <div className={styles.actions}>
                      {may("settings.read") ? (
                        <ButtonLink href={`/settings?place=${encodeURIComponent(placeId)}`}>
                          {t("place.rules")}
                        </ButtonLink>
                      ) : null}
                      {STEPS.map((step) =>
                        offered[step] ? (
                          <Button key={step} disabled={!online} onClick={decisions[step].open}>
                            {t(`place.${step}`)}
                          </Button>
                        ) : null,
                      )}
                    </div>
                    {canBreak(place) && !may("locations.maintain") ? (
                      <OffWhy>{t("place.fault.noRight")}</OffWhy>
                    ) : null}
                  </Section>
                ) : null}
              </div>
            </div>
            {STEPS.map((step) => (
              <DecisionDialog
                key={step}
                decision={decisions[step]}
                title={t(`place.${step}.title`, { name: place.name })}
                consequence={{
                  changes: [t(`place.${step}.change`), t(`place.${step}.change2`)],
                  stays: [t(`place.${step}.stay`)],
                  told: [t(step === "close" ? "staff.happen.nobody" : `place.${step}.told`)],
                }}
                safe={t(`place.${step}.safe`)}
                confirm={t(`place.${step}`)}
                isDangerous={step !== "clearFault"}
                onConfirm={() => decisions[step].send({ placeId, version })}
              />
            ))}
          </>
        );
      }}
    </RecordPage>
  );
}
