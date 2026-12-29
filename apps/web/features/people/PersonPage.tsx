"use client";

import { AlertOutlined, WarningOutlined } from "@ant-design/icons";
import { Button } from "antd";
import { useCallback, useState } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { DetailList } from "../../components/DetailList";
import { Notice } from "../../components/Notice";
import { Section } from "../../components/Section";
import { DecisionDialog } from "../../components/staff/DecisionDialog";
import { DecisionNews } from "../../components/staff/DecisionNews";
import { ColleaguePhone } from "../../components/staff/ColleaguePhone";
import { NoteField } from "../../components/staff/NoteField";
import { OffWhy } from "../../components/staff/OffWhy";
import { RecordPage } from "../../components/staff/RecordPage";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { useDecision } from "../../components/staff/useDecision";
import { useKept } from "../../components/staff/useKept";
import { useNote } from "../../components/staff/useNote";
import { useRecord } from "../../components/staff/useRecord";
import { momentWords } from "../../components/staff/words";
import { useNow } from "../../lib/clock/ClockProvider";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import { roleLabel, roleList } from "../../lib/navigation/roles";
import { personRoleHref, staffRequestHref } from "../../lib/navigation/staffPaths";
import {
  hasEnded,
  administratorsIn,
  type EndingKind,
  endingOf,
  isAdministrator,
  marksOf,
  mayDo,
  mayNot,
  whyNotEnd,
} from "./model";
import { PersonHistory } from "./PersonHistory";
import { PersonTags } from "./PersonTag";
import type { Business, HeldRole, PeoplePort, PersonDetails, Removal } from "./port";

const SHORTEST_REASON = 5;
const LONGEST_REASON = 300;

interface Ending {
  role: HeldRole;
  kind: EndingKind;
}

function Businesses({ businesses }: { businesses: readonly Business[] }) {
  const messages = useLanguage();
  const { t } = messages;
  return (
    <Section title={t("person.both.title")}>
      <p>{t("person.both.body")}</p>
      {businesses.map(({ id, name, roles, hasAdministrator, isOnlyAdministrator }) => (
        <div key={id} className={styles.stack}>
          <p className={styles.strong}>
            {t("person.both.as", { business: name, roles: roleList(roles, messages) })}
          </p>
          <p>
            {t(
              isOnlyAdministrator
                ? "person.both.only"
                : hasAdministrator
                  ? "person.both.stays"
                  : "person.both.none",
            )}
          </p>
        </div>
      ))}
      <p>{t("person.both.leaves")}</p>
    </Section>
  );
}

function Marks({ details }: { details: PersonDetails }) {
  const { t } = useLanguage();
  const now = useNow();
  const { person, around, waiting } = details;
  const marks = marksOf(person, around, now);
  const businesses = around.businesses?.[person.id] ?? [];
  const unagreed = (around.unagreed ?? []).filter(({ roleId }) =>
    person.roles.some(({ id }) => id === roleId),
  );
  return (
    <>
      {unagreed.map(({ requestId, how }) => (
        <Notice
          key={requestId}
          tone={how === "emergency" ? "failed" : "attention"}
          Icon={how === "emergency" ? AlertOutlined : WarningOutlined}
          title={t(`person.${how}.title`)}
          body={t(`person.${how}.body`)}
          action={
            <ButtonLink href={staffRequestHref(requestId)}>{t("person.unagreed.look")}</ButtonLink>
          }
        />
      ))}
      {marks.includes("bothRoles") ? (
        <Notice
          tone="attention"
          Icon={WarningOutlined}
          title={t("person.bothRoles.title")}
          body={t("person.bothRoles.body")}
        />
      ) : null}
      {businesses.length > 0 ? <Businesses businesses={businesses} /> : null}
      {around.businesses === null ? <OffWhy>{t("people.both.unread")}</OffWhy> : null}
      {waiting !== null && waiting !== "unread" ? (
        <Notice
          tone="attention"
          Icon={WarningOutlined}
          title={t("person.waiting.title", {
            role: t(roleLabel(waiting.role)),
            who: waiting.byName ?? t("staff.colleague"),
          })}
          body={t("person.waiting.body")}
          action={
            <ButtonLink href={staffRequestHref(waiting.id)}>{t("person.waiting.look")}</ButtonLink>
          }
        />
      ) : null}
      {waiting === "unread" ? <OffWhy>{t("person.waiting.unread")}</OffWhy> : null}
    </>
  );
}

interface RoleProps {
  details: PersonDetails;
  role: HeldRole;
  onEnd: (ending: Ending) => void;
}

function RoleCard({ details, role, onEnd }: RoleProps) {
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  const now = useNow();
  const { online, isMe, may } = useStaff();
  const { person, around, waiting } = details;
  const viewer = { isMe: isMe(person.id), mayManage: may("staff.manage") };
  const off = whyNotEnd(around, role, viewer);
  const kind = endingOf(person, role);
  const canChange = viewer.mayManage && !viewer.isMe && (waiting === null || waiting === "unread");
  const lines = mayDo(role.role);
  const limit = mayNot(role.role);
  return (
    <Section title={t(roleLabel(role.role))}>
      {lines.length > 0 ? (
        <ul className={styles.points}>
          {lines.map((line) => (
            <li key={line}>{t(line)}</li>
          ))}
          {limit ? <li>{t(limit)}</li> : null}
        </ul>
      ) : (
        <p>{t("person.role.unknown")}</p>
      )}
      {role.isActive ? null : hasEnded(role, now) ? (
        <OffWhy>{t("person.role.ended")}</OffWhy>
      ) : (
        <OffWhy>
          {[
            t("person.role.waits"),
            ...(role.endsAt === null
              ? []
              : [t("person.role.until", { when: momentWords(role.endsAt, format, messages) })]),
          ].join(" ")}
        </OffWhy>
      )}
      {off ? <OffWhy>{t(`person.${off}`)}</OffWhy> : null}
      {off === null || canChange ? (
        <div className={styles.line}>
          {canChange ? (
            <ButtonLink href={personRoleHref(person.id, role.id)}>
              {t("person.changeRole")}
            </ButtonLink>
          ) : null}
          {off === null ? (
            <Button danger disabled={!online} onClick={() => onEnd({ role, kind })}>
              {t(`person.${kind}`)}
            </Button>
          ) : null}
        </div>
      ) : null}
    </Section>
  );
}

export function PersonPage({ port, personId }: { port: PeoplePort; personId: string }) {
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  const { online, onLoaded, isMe, may } = useStaff();
  const load = useCallback(
    (signal: AbortSignal) => port.person(personId, signal),
    [port, personId],
  );
  const record = useRecord<PersonDetails>({ load, online, onLoaded });
  const [ending, setEnding] = useState<Ending | null>(null);
  const [sentId, setSentId] = useKept<string | null>(`person:${personId}:ending`, null);
  const note = useNote(`person:${personId}:why`, SHORTEST_REASON);
  const roles = record.state.kind === "ready" ? record.state.value.person.roles : null;
  const asked = ending?.role.id ?? sentId;
  /** Zero once the role has ended, so that a lost answer can be looked up. */
  const version = roles && (roles.find(({ id }) => id === asked)?.version ?? 0);
  const decision = useDecision<Removal, unknown>({
    step: `person:${personId}:end`,
    write: port.endRole,
    record,
    version,
    onDone: note.clear,
  });
  const done = ending?.kind ?? "takeRole";
  return (
    <RecordPage
      record={record}
      name={t("person.name")}
      back={{ href: pages.users.path, label: t("people.title") }}
      head={({ person, around }) => {
        const name = person.name || t("people.unnamed");
        return {
          title: isMe(personId) ? t("people.you", { name }) : name,
          tag: <PersonTags person={person} around={around} />,
        };
      }}
    >
      {(details) => {
        const { person, around, waiting } = details;
        const name = person.name || t("people.unnamed");
        const isOneLeft =
          ending !== null && isAdministrator(ending.role) && administratorsIn(around) === 2;
        const left = roleList(
          person.roles
            .filter(({ id, isActive }) => isActive && id !== ending?.role.id)
            .map(({ role }) => role),
          messages,
        );
        const canGive =
          may("staff.manage") && !isMe(personId) && (waiting === null || waiting === "unread");
        const changes =
          ending?.kind === "takeRole"
            ? [t("person.takeRole.change", { roles: left })]
            : ending?.kind === "withdraw"
              ? [t("person.withdraw.change")]
              : [t("person.remove.change"), t("person.remove.asked")];
        return (
          <>
            <DecisionNews
              decision={decision}
              done={{
                title: t(`person.${done}.done.title`, { name }),
                body: t(`person.${done}.done.body`),
              }}
            />
            <Marks details={details} />
            {person.roles.length === 0 ? <p>{t("person.left")}</p> : null}
            {person.roles.map((role) => (
              <RoleCard
                key={role.id}
                details={details}
                role={role}
                onEnd={(next) => {
                  setEnding(next);
                  setSentId(next.role.id);
                  decision.openAbout(next.role.id);
                }}
              />
            ))}
            {canGive ? (
              <div>
                <ButtonLink href={personRoleHref(personId, null)}>
                  {t(person.roles.length === 0 ? "person.giveAgain" : "person.giveMore")}
                </ButtonLink>
              </div>
            ) : null}
            <DetailList
              items={[
                {
                  label: t("person.phone"),
                  value: person.phone ? (
                    <ColleaguePhone phone={person.phone} />
                  ) : (
                    t("person.noPhone")
                  ),
                },
                {
                  label: t("people.column.seen"),
                  value:
                    person.lastSignInAt === null
                      ? t("staff.never")
                      : momentWords(person.lastSignInAt, format, messages),
                },
              ]}
            />
            <PersonHistory history={details.history} />
            {ending ? (
              <DecisionDialog
                decision={decision}
                title={t(`person.${ending.kind}.title`, {
                  name,
                  role: t(roleLabel(ending.role.role)),
                })}
                consequence={{
                  changes: [...(isOneLeft ? [t("person.remove.oneLeft")] : []), ...changes],
                  stays:
                    ending.kind === "remove"
                      ? [t("person.remove.stay")]
                      : [t(`person.${ending.kind}.stay`)],
                  told: [t("staff.happen.nobody")],
                }}
                safe={t("person.remove.back")}
                confirm={t(`person.${ending.kind}`)}
                isDangerous
                onConfirm={() => {
                  const reason = note.checked();
                  if (reason === null) return;
                  const { id, version: seen } = ending.role;
                  decision.send({ roleId: id, version: seen, reason });
                }}
              >
                <NoteField
                  label={t("person.remove.why")}
                  value={note.value}
                  problem={note.problem}
                  shortest={SHORTEST_REASON}
                  longest={LONGEST_REASON}
                  onChange={note.onChange}
                />
              </DecisionDialog>
            ) : null}
          </>
        );
      }}
    </RecordPage>
  );
}
