"use client";

import { SearchOutlined, UserAddOutlined } from "@ant-design/icons";
import { Select } from "antd";
import { useCallback, useMemo, useState } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { Field } from "../../components/Field";
import { SearchBox } from "../../components/SearchBox";
import { Chips } from "../../components/staff/Chips";
import { useStaff } from "../../components/staff/StaffContext";
import { type StaffColumn, StaffList, type StaffRow } from "../../components/staff/StaffList";
import { agoWords } from "../../components/staff/words";
import { useNow } from "../../lib/clock/ClockProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { roleLabel, roleList, STAFF_ROLES } from "../../lib/navigation/roles";
import { personHref } from "../../lib/navigation/staffPaths";
import { useLoad } from "../../lib/useLoad";
import { usePaged } from "../../lib/usePaged";
import { AroundNotices } from "./AroundNotices";
import { canBeLookedFor, toldApartBy } from "./model";
import { PersonTags } from "./PersonTag";
import { PEOPLE_VIEWS, type PeopleFilter, type PeoplePort, type Person } from "./port";

export interface PeopleListProps {
  port: PeoplePort;
  filter: Omit<PeopleFilter, "search">;
  onFilter: (filter: Omit<PeopleFilter, "search">) => void;
}

type Row = StaffRow & { person: Person };

export function PeopleList({ port, filter, onFilter }: PeopleListProps) {
  const messages = useLanguage();
  const { t } = messages;
  const { online, onLoaded, isMe, may } = useStaff();
  const now = useNow();
  const { view, role } = filter;
  const [text, setText] = useState("");
  const [search, setSearch] = useState("");
  const [isTooShort, setIsTooShort] = useState(false);
  const load = useCallback(
    (cursor: string | null, signal: AbortSignal) =>
      port.list({ view, role, search }, cursor, signal),
    [port, view, role, search],
  );
  const list = usePaged({ load, online, onLoaded });
  const { state: aroundState } = useLoad(port.around);
  const around = aroundState.kind === "ready" ? aroundState.value : null;
  const people = list.state.kind === "ready" ? list.state.value.people : [];
  const columns = useMemo<StaffColumn<Row>[]>(
    () => [
      {
        key: "roles",
        title: t("people.column.roles"),
        cell: ({ person: { roles } }) =>
          roles.length === 0
            ? t("people.noRole")
            : roleList(
                roles.map((one) => one.role),
                messages,
              ),
      },
      {
        key: "seen",
        title: t("people.column.seen"),
        cell: ({ person: { lastSignInAt } }) =>
          lastSignInAt === null ? t("staff.never") : agoWords(lastSignInAt, now, messages),
      },
      {
        key: "now",
        title: t("people.column.now"),
        isPlain: true,
        cell: ({ person }) => <PersonTags person={person} around={around} />,
      },
    ],
    [t, messages, now, around],
  );
  const titleOf = (person: Person) => {
    const name = person.name || t("people.unnamed");
    const end = toldApartBy(person, people);
    const told = end ? t("people.toldApart", { name, digits: end }) : name;
    return isMe(person.id) ? t("people.you", { name: told }) : told;
  };
  return (
    <StaffList
      title={t("people.title")}
      first={t("people.column.who")}
      intro={t("people.intro")}
      list={list}
      rows={people.map((person) => ({
        key: person.id,
        href: personHref(person.id),
        title: titleOf(person),
        person,
      }))}
      columns={columns}
      action={
        may("staff.manage") ? (
          <ButtonLink type="primary" icon={<UserAddOutlined aria-hidden />} href="/users/new">
            {t("people.add")}
          </ButtonLink>
        ) : undefined
      }
      controls={
        <>
          {around ? <AroundNotices around={around} /> : null}
          <SearchBox
            label={t("people.find")}
            placeholder=""
            value={text}
            isDisabled={!online}
            onChange={(next) => {
              setText(next);
              setIsTooShort(false);
              if (next === "") setSearch("");
            }}
            onFind={() => {
              const isFine = text.trim() === "" || canBeLookedFor(text);
              setIsTooShort(!isFine);
              if (isFine) setSearch(text.trim());
            }}
          />
          <p role="status">{isTooShort ? t("people.find.short") : ""}</p>
          <Field label={t("people.role")}>
            {({ id }) => (
              <Select
                id={id}
                value={role ?? "every"}
                disabled={!online}
                options={[
                  { value: "every", label: t("people.role.every") },
                  ...STAFF_ROLES.map((value) => ({ value, label: t(roleLabel(value)) })),
                ]}
                onChange={(value) =>
                  onFilter({ view, role: STAFF_ROLES.find((one) => one === value) ?? null })
                }
              />
            )}
          </Field>
          <Chips
            label={t("people.view")}
            value={view}
            options={PEOPLE_VIEWS.map((value) => ({ value, label: t(`people.view.${value}`) }))}
            isDisabled={!online}
            onChange={(next) => onFilter({ view: next, role })}
          />
        </>
      }
      nothing={{
        Icon: SearchOutlined,
        title: t("people.none.title"),
        body: t(search ? "people.none.search" : "people.none.view"),
      }}
    />
  );
}
