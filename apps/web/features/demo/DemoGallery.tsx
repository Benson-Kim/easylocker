"use client";

import "./messages";

import { Select } from "antd";
import { type ReactNode, useId } from "react";

import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { LANGUAGES } from "../../lib/i18n/translate";
import { roleList } from "../../lib/navigation/roles";
import styles from "./Demo.module.css";
import { DemoHeader } from "./DemoHeader";
import { PERSON_IDS, sampleSession } from "./sampleData";
import { SCENARIO_IDS, scenarios } from "./scenarios";
import { DEMO_SCREEN_IDS, type DemoScreenId, demoScreens, screenStates } from "./screens";
import { FRAME_WIDTHS, type FrameWidth, useDemoGallery } from "./useDemoGallery";

const WIDTHS = Object.keys(FRAME_WIDTHS) as FrameWidth[];

export function DemoGallery() {
  const messages = useLanguage();
  const { t } = messages;
  const demo = useDemoGallery();
  const session = sampleSession(demo.selection.person, demo.selection.organisation);

  const people = PERSON_IDS.map((id) => {
    const { personName, organisations } = sampleSession(id, null);
    const roles = roleList(organisations[0]?.roles ?? [], messages);
    return { value: id, label: `${personName} (${roles})` };
  });

  return (
    <main className={styles.page}>
      <DemoHeader current="screens" />
      <div className={styles.gallery}>
        <section className={styles.controls} aria-label={t("demo.controls")}>
          <Control label={t("demo.screen")}>
            {(id) => (
              <Select<DemoScreenId | "shell">
                id={id}
                value={demo.selection.screen?.id ?? "shell"}
                onChange={(value) => demo.setScreen(value === "shell" ? null : value)}
                options={[
                  { value: "shell", label: t("demo.screen.shell") },
                  ...DEMO_SCREEN_IDS.map((value) => ({
                    value,
                    label: t(demoScreens[value].label),
                  })),
                ]}
              />
            )}
          </Control>
          <Control label={t("demo.state")}>
            {(id) =>
              demo.selection.screen ? (
                <Select
                  id={id}
                  value={demo.selection.screen.state}
                  onChange={demo.setScreenState}
                  options={screenStates(demo.selection.screen.id).map(([value, { label }]) => ({
                    value,
                    label: t(label),
                  }))}
                />
              ) : (
                <Select
                  id={id}
                  value={demo.selection.scenario}
                  onChange={demo.setScenario}
                  options={SCENARIO_IDS.map((value) => ({
                    value,
                    label: t(scenarios[value].label),
                  }))}
                />
              )
            }
          </Control>
          <Control label={t("demo.role")}>
            {(id) => (
              <Select
                id={id}
                value={demo.selection.person}
                onChange={demo.setPerson}
                options={people}
              />
            )}
          </Control>
          <Control label={t("demo.organisation")}>
            {(id) => (
              <Select
                id={id}
                value={session.currentOrganisationId}
                onChange={demo.setOrganisation}
                options={session.organisations.map(({ id: value, name, roles }) => ({
                  value,
                  label: `${name} (${roleList(roles, messages)})`,
                }))}
              />
            )}
          </Control>
          <Control label={t("demo.language")}>
            {(id) => (
              <Select
                id={id}
                value={demo.language}
                onChange={demo.setLanguage}
                options={LANGUAGES.map((value) => ({ value, label: t(`language.${value}`) }))}
              />
            )}
          </Control>
          <Control label={t("demo.width")}>
            {(id) => (
              <Select
                id={id}
                value={demo.width}
                onChange={demo.setWidth}
                options={WIDTHS.map((value) => ({ value, label: t(`demo.width.${value}`) }))}
              />
            )}
          </Control>
          <a href={demo.src} target="_blank" rel="noopener" className={styles.alone}>
            {t("demo.openAlone")}
          </a>
        </section>
        <div className={styles.stage}>
          <iframe
            key={`${demo.src} ${demo.language}`}
            className={`${styles.frame} ${styles[demo.width]}`}
            title={t("demo.frame")}
            src={demo.src}
          />
        </div>
      </div>
    </main>
  );
}

function Control({ label, children }: { label: string; children: (id: string) => ReactNode }) {
  const id = useId();
  return (
    <div className={styles.control}>
      <label htmlFor={id}>{label}</label>
      {children(id)}
    </div>
  );
}
