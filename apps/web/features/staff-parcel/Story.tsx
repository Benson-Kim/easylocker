"use client";

import {
  CheckCircleFilled,
  ClockCircleOutlined,
  EditOutlined,
  FileTextOutlined,
  HourglassOutlined,
  KeyOutlined,
  LockOutlined,
  MobileOutlined,
  QuestionCircleOutlined,
  SendOutlined,
  StopOutlined,
  SwapOutlined,
  WarningOutlined,
} from "@ant-design/icons";
import { Button } from "antd";
import { type ReactNode, useState } from "react";

import { RouteLink } from "../../components/RouteLink";
import { Chips } from "../../components/staff/Chips";
import styles from "../../components/staff/Staff.module.css";
import { ToneTag } from "../../components/staff/ToneTag";
import { momentWords } from "../../components/staff/words";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { STORY_VIEWS, type StoryEvent, type StoryMark, type StoryView } from "./model";
import story from "./StaffParcel.module.css";

const SHOWN_AT_FIRST = 20;

const markLooks = {
  unconfirmed: { tone: "unknown", Icon: QuestionCircleOutlined },
  corrected: { tone: "attention", Icon: EditOutlined },
  onPaper: { tone: "neutral", Icon: FileTextOutlined },
  heardLate: { tone: "neutral", Icon: ClockCircleOutlined },
  doesNotCount: { tone: "attention", Icon: WarningOutlined },
  "code.issued": { tone: "moving", Icon: SendOutlined },
  "code.pushed": { tone: "moving", Icon: SendOutlined },
  "code.armed": { tone: "moving", Icon: MobileOutlined },
  "code.consumed": { tone: "done", Icon: CheckCircleFilled },
  "code.revoked": { tone: "neutral", Icon: StopOutlined },
  "code.locked": { tone: "attention", Icon: LockOutlined },
  "code.expired": { tone: "neutral", Icon: HourglassOutlined },
} as const satisfies Record<StoryMark, object>;

const icons = { handoffs: SwapOutlined, codes: KeyOutlined, problems: WarningOutlined } as const;

export interface StoryProps {
  events: readonly StoryEvent[];
  /** Steps that belong to one event, such as sending a code again. */
  steps?: (event: StoryEvent) => ReactNode;
}

/** Everything that happened in one order. What does not count stays in its place, marked. */
export function Story({ events, steps }: StoryProps) {
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  const [view, setView] = useState<StoryView>("everything");
  const [shown, setShown] = useState(SHOWN_AT_FIRST);
  const found = view === "everything" ? events : events.filter((one) => one.view === view);
  return (
    <>
      <Chips
        label={t("story.view")}
        value={view}
        options={STORY_VIEWS.map((value) => ({ value, label: t(`story.view.${value}`) }))}
        onChange={(next) => {
          setView(next);
          setShown(SHOWN_AT_FIRST);
        }}
      />
      {found.length === 0 ? <p role="status">{t("story.nothing")}</p> : null}
      <ol className={story.events}>
        {found.slice(0, shown).map((event) => {
          const Icon = icons[event.view];
          return (
            <li
              key={event.key}
              className={`${story.event} ${event.marks.includes("doesNotCount") ? story.open : ""}`}
            >
              <span className={story.icon} aria-hidden>
                <Icon />
              </span>
              <div className={story.words}>
                <p className={story.head}>
                  <span className={styles.strong}>{event.title}</span>
                  <span className={styles.quiet}>{momentWords(event.at, format, messages)}</span>
                </p>
                {event.lines.map((line) => (
                  <p key={line}>
                    {event.href ? (
                      <RouteLink href={event.href} className={styles.link}>
                        {line}
                      </RouteLink>
                    ) : (
                      line
                    )}
                  </p>
                ))}
                {event.marks.length > 0 ? (
                  <p className={styles.line}>
                    {event.marks.map((mark) => (
                      <ToneTag key={mark} {...markLooks[mark]}>
                        {t(`story.mark.${mark}`)}
                      </ToneTag>
                    ))}
                  </p>
                ) : null}
                {steps?.(event)}
              </div>
            </li>
          );
        })}
      </ol>
      {found.length > shown ? (
        <Button onClick={() => setShown((count) => count + SHOWN_AT_FIRST)}>
          {t("story.more")}
        </Button>
      ) : null}
    </>
  );
}
