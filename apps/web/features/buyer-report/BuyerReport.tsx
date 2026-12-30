"use client";

import { EyeOutlined } from "@ant-design/icons";
import { Button } from "antd";
import { useCallback, useState } from "react";

import { Section } from "../../components/Section";
import { formatReference } from "../../lib/format/reference";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { MessageKey } from "../../lib/i18n/translate";
import { useLoad } from "../../lib/useLoad";
import styles from "./BuyerReport.module.css";
import type { BuyerReportPort, BuyersEntry, EntryKind, Problem } from "./port";

/** What a press without words says. */
const WITHOUT_WORDS: Partial<Record<EntryKind, MessageKey>> = {
  opened: "buyerReport.said.opened",
  objected: "buyerReport.said.objected",
  settled: "buyerReport.said.settled",
};

/** A name that ends in "other" would be taken for a plural. */
const problemWords = (problem: Problem | null): MessageKey =>
  problem === "other"
    ? "buyerReport.problem.elsewhere"
    : `buyerReport.problem.${problem ?? "unknown"}`;

function Photo({ load, number }: { load: () => Promise<string>; number: number }) {
  const { t } = useLanguage();
  const [shown, setShown] = useState<string | "busy" | "failed" | null>(null);
  if (shown?.startsWith("data:")) {
    return <img className={styles.photo} src={shown} alt={t("buyerReport.photo", { number })} />;
  }
  return (
    <div>
      <Button
        icon={<EyeOutlined aria-hidden />}
        loading={shown === "busy"}
        onClick={() => {
          setShown("busy");
          load().then(setShown, () => setShown("failed"));
        }}
      >
        {t("buyerReport.photo.show", { number })}
      </Button>
      <p role="status">{shown === "failed" ? t("buyerReport.photo.failed") : null}</p>
    </div>
  );
}

interface EntryProps {
  entry: BuyersEntry;
  photo: (photoId: string) => Promise<string>;
}

function Entry({ entry: { kind, at, words, photos }, photo }: EntryProps) {
  const { t } = useLanguage();
  const format = useTimeFormat();
  const instead = WITHOUT_WORDS[kind];
  return (
    <li>
      <p className={styles.quiet}>
        {t("reference.at", { date: format.date(at), time: format.time(at) })}
      </p>
      <p className={styles.words}>{words || (instead ? t(instead) : null)}</p>
      {photos.map(({ id, isGone }, index) =>
        isGone ? (
          <p key={id} className={styles.quiet}>
            {t("buyerReport.photo.gone")}
          </p>
        ) : (
          <Photo key={id} number={index + 1} load={() => photo(id)} />
        ),
      )}
    </li>
  );
}

/** Nothing at all while there is none. That it could not be asked is said, because it may matter. */
export function BuyerReport({ port, parcelId }: { port: BuyerReportPort; parcelId: string }) {
  const { t } = useLanguage();
  const format = useTimeFormat();
  const load = useCallback((signal: AbortSignal) => port.load(parcelId, signal), [port, parcelId]);
  const { state, reload } = useLoad(load);
  if (state.kind === "loading") return null;
  if (state.kind === "failed") {
    if (state.failure.kind === "notFound") return null;
    return (
      <Section title={t("buyerReport.title")}>
        <p>{t("buyerReport.failed")}</p>
        <div>
          <Button onClick={reload}>{t("buyerReport.again")}</Button>
        </div>
      </Section>
    );
  }
  const report = state.value;
  if (!report) return null;
  const { number, problem, at, isClosed, maySee, entries } = report;
  return (
    <Section title={t("buyerReport.title")}>
      <p className={styles.strong}>{t(problemWords(problem))}</p>
      <p className={styles.quiet}>
        {t("buyerReport.number", {
          number: formatReference(number),
          date: format.date(at),
          time: format.time(at),
        })}
      </p>
      <p>{t(isClosed ? "buyerReport.closed" : "buyerReport.open")}</p>
      {maySee ? (
        <ul className={styles.entries} aria-label={t("buyerReport.words")}>
          {entries.map((entry, index) => (
            <Entry key={index} entry={entry} photo={(id) => port.photo(parcelId, id)} />
          ))}
        </ul>
      ) : (
        <p className={styles.quiet}>{t("buyerReport.hidden")}</p>
      )}
    </Section>
  );
}
