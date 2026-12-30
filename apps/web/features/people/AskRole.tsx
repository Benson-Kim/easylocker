"use client";

import { WarningOutlined } from "@ant-design/icons";
import { normalisePhone } from "@easylocker/rules";
import { Button, Input } from "antd";
import { useState } from "react";

import { Field } from "../../components/Field";
import { Notice } from "../../components/Notice";
import { Section } from "../../components/Section";
import { DecisionDialog } from "../../components/staff/DecisionDialog";
import { NoteField } from "../../components/staff/NoteField";
import { OffWhy } from "../../components/staff/OffWhy";
import { Options } from "../../components/staff/Options";
import { useStaff } from "../../components/staff/StaffContext";
import { useDecision } from "../../components/staff/useDecision";
import { useKept } from "../../components/staff/useKept";
import { useNote } from "../../components/staff/useNote";
import { DEFAULT_COUNTRY } from "../../lib/format/defaults";
import { formatPhone } from "../../lib/format/phone";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { roleLabel, STAFF_ROLES } from "../../lib/navigation/roles";
import { activeRoles, whyNotGive } from "./model";
import type { Around, Asked, Candidate, HeldRole, PeoplePort, Person, Role } from "./port";
import { RoleDifference } from "./RoleDifference";

const SHORTEST_REASON = 5;
const LONGEST_REASON = 300;
const LONGEST_NAME = 200;

export interface AskRoleProps {
  port: Pick<PeoplePort, "ask">;
  around: Around;
  /** Null for somebody who is not here yet. */
  person: Person | null;
  /** The role that the new one takes the place of. Null to give one more. */
  instead: HeldRole | null;
  /** With the request that waits now, or null when the role was given at once. */
  onAsked: (requestId: string | null) => void;
}

export function AskRole({ port, around, person, instead, onAsked }: AskRoleProps) {
  const { t } = useLanguage();
  const { online, isMe } = useStaff();
  const here = `person:${person?.id ?? "new"}:${instead?.id ?? "role"}`;
  const [name, setName] = useKept(`${here}:name`, "");
  const [phone, setPhone] = useKept(`${here}:phone`, "");
  const [role, setRole] = useKept<Role | null>(`${here}:role`, null);
  const note = useNote(`${here}:why`, SHORTEST_REASON);
  const [isAsked, setIsAsked] = useState(false);
  const [ready, setReady] = useState<Asked | null>(null);
  const asking = useDecision<Asked, { requestId: string | null }>({
    step: `${here}:ask`,
    write: port.ask,
    record: null,
    onDone: ({ requestId }) => {
      note.clear();
      onAsked(requestId);
    },
  });

  const isAlone = person === null && around.isFirst;
  const before = person ? activeRoles(person) : [];
  const kept = before.filter((one) => one !== instead?.role);
  const reasons = STAFF_ROLES.map((one) => ({
    role: one,
    why: one === instead?.role ? ("has" as const) : whyNotGive(one, { kept, isAlone }),
  }));
  const possible = reasons.filter(({ why }) => why === null).map((one) => one.role);
  const chosen = possible.find((one) => one === role) ?? null;
  const number = normalisePhone(phone, DEFAULT_COUNTRY);
  const others = (around.approvers ?? []).filter(({ id }) => !isMe(id) && id !== person?.id);
  const who: Candidate | null = instead
    ? { kind: "instead", roleId: instead.id, version: instead.version }
    : person
      ? person.phone
        ? { kind: "new", name: person.name, phone: person.phone }
        : null
      : name.trim() !== "" && number
        ? { kind: "new", name: name.trim(), phone: number }
        : null;
  const called = person?.name || name.trim() || t("people.unnamed");
  const roleName = chosen ? t(roleLabel(chosen)) : "";

  const review = () => {
    setIsAsked(true);
    const reason = note.checked();
    if (!who || !chosen || reason === null) return;
    setReady({ who, role: chosen, reason, isAlone });
    asking.open();
  };

  return (
    <>
      {isAlone ? (
        <Notice
          tone="attention"
          Icon={WarningOutlined}
          title={t("ask.alone.title")}
          body={t("ask.alone.body")}
        />
      ) : null}
      {person ? null : (
        <Section title={t("ask.who")}>
          <Field
            label={t("ask.name")}
            hint={t("ask.name.hint")}
            problem={isAsked && name.trim() === "" ? t("ask.name.problem") : null}
          >
            {(control) => (
              <Input
                {...control}
                autoComplete="off"
                maxLength={LONGEST_NAME}
                value={name}
                onChange={(event) => setName(event.target.value)}
              />
            )}
          </Field>
          <Field
            label={t("ask.phone")}
            hint={t("ask.phone.hint")}
            problem={isAsked && number === null ? t("ask.phone.problem") : null}
          >
            {(control) => (
              <Input
                {...control}
                type="tel"
                autoComplete="off"
                value={phone}
                onChange={(event) => setPhone(event.target.value)}
              />
            )}
          </Field>
        </Section>
      )}
      <Section title={t(instead ? "ask.role.instead" : "ask.role")}>
        <Options
          legend={t("ask.role.legend")}
          value={chosen}
          options={possible.map((value) => ({ value, label: t(roleLabel(value)) }))}
          problem={isAsked && !chosen ? t("setting.choose") : null}
          onChange={setRole}
        />
        {reasons.map(({ role: one, why }) =>
          why && why !== "has" ? (
            <OffWhy key={one}>{t(`ask.off.${why}`, { role: t(roleLabel(one)) })}</OffWhy>
          ) : null,
        )}
        {chosen ? <RoleDifference before={before} after={[...kept, chosen]} /> : null}
      </Section>
      <Section title={t("ask.why")}>
        <NoteField
          label={t(isAlone ? "ask.reason.alone" : "ask.reason")}
          value={note.value}
          problem={note.problem}
          shortest={SHORTEST_REASON}
          longest={LONGEST_REASON}
          onChange={note.onChange}
        />
        {isAlone ? null : (
          <OffWhy>
            {around.approvers === null
              ? t("ask.second.unread")
              : others.length === 0
                ? t("ask.second.nobody")
                : t(others.length === 1 ? "ask.second.only" : "ask.second.some", {
                    names: others.map((one) => one.name).join(", "),
                  })}
          </OffWhy>
        )}
        <div>
          <Button type="primary" disabled={!online} onClick={review}>
            {t("staff.save")}
          </Button>
        </div>
      </Section>
      <DecisionDialog
        decision={asking}
        title={t(isAlone ? "ask.alone.confirm.title" : "ask.confirm.title", {
          name: called,
          role: roleName,
        })}
        lookAt="/approvals?about=people"
        consequence={{
          changes: [
            isAlone
              ? t("ask.alone.change", { name: called })
              : person && before.length > 0
                ? t(instead ? "ask.change.instead" : "ask.change.more", { role: roleName })
                : t("ask.change.new"),
          ],
          stays: [t(isAlone ? "ask.alone.stay" : "ask.stay")],
          told: [t(isAlone ? "ask.alone.told" : "ask.told")],
        }}
        safe={t("person.remove.back")}
        confirm={t(isAlone ? "ask.alone.confirm" : "setting.ask")}
        onConfirm={() => {
          if (ready) asking.send(ready);
        }}
      >
        {person ? null : (
          <p>
            {called}, {formatPhone(phone)}
          </p>
        )}
      </DecisionDialog>
    </>
  );
}
