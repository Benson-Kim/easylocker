"use client";

import { WarningOutlined } from "@ant-design/icons";
import { Button } from "antd";
import { useCallback, useState } from "react";

import { DetailList } from "../../components/DetailList";
import { Notice } from "../../components/Notice";
import { Section } from "../../components/Section";
import { DecisionDialog } from "../../components/staff/DecisionDialog";
import { DecisionNews } from "../../components/staff/DecisionNews";
import { HiddenPhone } from "../../components/staff/HiddenPhone";
import { NoteField } from "../../components/staff/NoteField";
import { OffWhy } from "../../components/staff/OffWhy";
import { RecordPage } from "../../components/staff/RecordPage";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { useDecision } from "../../components/staff/useDecision";
import { useKept } from "../../components/staff/useKept";
import { useNote } from "../../components/staff/useNote";
import { useRecord } from "../../components/staff/useRecord";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import { roleLabel, roleList } from "../../lib/navigation/roles";
import {
  administratorsIn,
  type EndingKind,
  endingOf,
  isAdministrator,
  mayDo,
  whyNotEnd,
} from "./model";
import { PersonTag } from "./PersonTag";
import type { HeldRole, People, PeoplePort, Person, Removal } from "./port";

const LONGEST_REASON = 500;

interface Ending {
  role: HeldRole;
  kind: EndingKind;
  name: string;
}

function Businesses({ person }: { person: Person }) {
  const messages = useLanguage();
  const { t } = messages;
  return (
    <Section title={t("person.both.title")}>
      <Notice
        tone="attention"
        Icon={WarningOutlined}
        title={person.businesses
          .map(({ name, roles }) =>
            t("person.both.as", { business: name, roles: roleList(roles, messages) }),
          )
          .join("; ")}
        body={t("person.both.body")}
      />
      <ul className={styles.points}>
        <li>{t("person.both.stays")}</li>
        <li>{t("person.both.leaves")}</li>
      </ul>
    </Section>
  );
}

interface RoleProps {
  people: People;
  person: Person;
  role: HeldRole;
  onEnd: (ending: Ending) => void;
}

function Role({ people, person, role, onEnd }: RoleProps) {
  const { t } = useLanguage();
  const { online, isMe, may } = useStaff();
  const off = whyNotEnd(people, role, { isMe: isMe(person.id), mayManage: may("staff.manage") });
  const kind = endingOf(person, role);
  const lines = mayDo(role.role);
  return (
    <Section title={t(roleLabel(role.role))}>
      {lines.length > 0 ? (
        <ul className={styles.points}>
          {lines.map((line) => (
            <li key={line}>{t(line)}</li>
          ))}
        </ul>
      ) : (
        <p>{t("person.role.unknown")}</p>
      )}
      {role.isActive ? null : <OffWhy>{t("person.role.waits")}</OffWhy>}
      {off ? (
        <OffWhy>{t(`person.${off}`)}</OffWhy>
      ) : (
        <div>
          <Button
            danger
            disabled={!online}
            onClick={() => onEnd({ role, kind, name: person.name || t("people.unnamed") })}
          >
            {t(`person.${kind}`)}
          </Button>
        </div>
      )}
    </Section>
  );
}

export function PersonPage({ port, personId }: { port: PeoplePort; personId: string }) {
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  const { online, onLoaded, isMe, may } = useStaff();
  const load = useCallback((signal: AbortSignal) => port.load(signal), [port]);
  const record = useRecord<People>({ load, online, onLoaded });
  const [ending, setEnding] = useState<Ending | null>(null);
  const [sentId, setSentId] = useKept<string | null>(`person:${personId}:role`, null);
  const note = useNote(`person:${personId}:why`);
  const all = record.state.kind === "ready" ? record.state.value : null;
  const find = ({ people }: People) => people.find(({ id }) => id === personId);
  const roles = (all && find(all)?.roles) ?? [];
  const asked = ending?.role.id ?? sentId;
  /** Zero once the role has ended, so that a lost answer can be looked up. */
  const version = all ? (roles.find(({ id }) => id === asked)?.version ?? 0) : null;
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
      head={(people) => {
        const person = find(people);
        if (!person) return { title: t("person.gone.title") };
        const name = person.name || t("people.unnamed");
        return {
          title: isMe(personId) ? t("people.you", { name }) : name,
          tag: <PersonTag person={person} />,
        };
      }}
    >
      {(people) => {
        const person = find(people);
        const isOneLeft =
          ending !== null &&
          isAdministrator(ending.role) &&
          people.isWhole &&
          administratorsIn(people).length === 2;
        const left = roles.filter(({ id, isActive }) => isActive && id !== ending?.role.id);
        const nowOnly = roleList(
          left.map(({ role }) => role),
          messages,
        );
        const changes =
          ending?.kind === "takeRole"
            ? [t("person.takeRole.change", { roles: nowOnly })]
            : ending?.kind === "withdraw"
              ? [t("person.withdraw.change")]
              : [t("person.remove.change"), t("person.remove.asked")];
        return (
          <>
            <DecisionNews
              decision={decision}
              done={{
                title: t(`person.${done}.done.title`, { name: ending?.name ?? "" }),
                body: t(`person.${done}.done.body`),
              }}
            />
            {person ? (
              <>
                {person.businesses.length > 0 ? <Businesses person={person} /> : null}
                {may("staff.manage") ? <OffWhy>{t("person.changeRole")}</OffWhy> : null}
                {person.roles.map((role) => (
                  <Role
                    key={role.id}
                    people={people}
                    person={person}
                    role={role}
                    onEnd={(next) => {
                      setEnding(next);
                      setSentId(next.role.id);
                      decision.openAbout(next.role.id);
                    }}
                  />
                ))}
                <DetailList
                  items={[
                    {
                      label: t("person.phone"),
                      value: person.phone ? (
                        <HiddenPhone phone={person.phone} />
                      ) : (
                        t("person.noPhone")
                      ),
                    },
                    {
                      label: t("person.since"),
                      value: format.date(Math.min(...person.roles.map(({ addedAt }) => addedAt))),
                    },
                  ]}
                />
              </>
            ) : (
              <p>{t("person.gone.body")}</p>
            )}
            {ending ? (
              <DecisionDialog
                decision={decision}
                title={t(`person.${ending.kind}.title`, {
                  name: ending.name,
                  role: t(roleLabel(ending.role.role)),
                })}
                consequence={{
                  changes: [...(isOneLeft ? [t("person.remove.oneLeft")] : []), ...changes],
                  stays:
                    ending.kind === "remove"
                      ? [t("person.remove.stay"), t("person.remove.work")]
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
