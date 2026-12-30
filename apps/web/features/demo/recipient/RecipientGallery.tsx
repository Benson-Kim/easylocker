"use client";

import "../messages";

import { Select } from "antd";
import { useState } from "react";

import { useLanguage } from "../../../lib/i18n/LanguageProvider";
import { LANGUAGES } from "../../../lib/i18n/translate";
import { addressOf } from "../../recipient/address";
import { PAGE_IDS, type PageId } from "../../recipient/view";
import { Control } from "../Control";
import styles from "../Demo.module.css";
import { DemoHeader } from "../DemoHeader";
import { FRAME_WIDTHS, type FrameWidth } from "../useDemoGallery";
import { RECIPIENT_DEMO_PATH, recipientState, recipientStates } from "./states";

const WIDTHS = Object.keys(FRAME_WIDTHS) as FrameWidth[];

/** The pages for the person who gets a parcel, which have no menu, no session and their own address. */
export function RecipientGallery() {
  const { t, language, setLanguage } = useLanguage();
  const [page, setPage] = useState<PageId>("parcel");
  const [state, setState] = useState(() => recipientState("parcel", null));
  const [width, setWidth] = useState<FrameWidth>("phone");
  const src = `${addressOf(RECIPIENT_DEMO_PATH, page)}?state=${state}`;
  return (
    <main className={styles.page}>
      <DemoHeader current="recipient" />
      <div className={styles.gallery}>
        <section className={styles.controls} aria-label={t("demo.controls")}>
          <Control label={t("demo.screen")}>
            {(id) => (
              <Select<PageId>
                id={id}
                value={page}
                onChange={(next) => {
                  setPage(next);
                  setState(recipientState(next, null));
                }}
                options={PAGE_IDS.map((value) => ({
                  value,
                  label: recipientStates[value].label[language],
                }))}
              />
            )}
          </Control>
          <Control label={t("demo.state")}>
            {(id) => (
              <Select
                id={id}
                value={state}
                onChange={setState}
                options={Object.entries(recipientStates[page].states).map(([value, name]) => ({
                  value,
                  label: name[language],
                }))}
              />
            )}
          </Control>
          <Control label={t("demo.language")}>
            {(id) => (
              <Select
                id={id}
                value={language}
                onChange={setLanguage}
                options={LANGUAGES.map((value) => ({ value, label: t(`language.${value}`) }))}
              />
            )}
          </Control>
          <Control label={t("demo.width")}>
            {(id) => (
              <Select
                id={id}
                value={width}
                onChange={setWidth}
                options={WIDTHS.map((value) => ({ value, label: t(`demo.width.${value}`) }))}
              />
            )}
          </Control>
          <a href={src} target="_blank" rel="noopener" className={styles.alone}>
            {t("demo.openAlone")}
          </a>
        </section>
        <div className={styles.stage}>
          <iframe
            key={`${src} ${language}`}
            className={`${styles.frame} ${styles[width]}`}
            title={t("demo.frame")}
            src={src}
          />
        </div>
      </div>
    </main>
  );
}
