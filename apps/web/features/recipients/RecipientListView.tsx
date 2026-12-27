"use client";

import {
  CheckCircleFilled,
  ContactsOutlined,
  PlusOutlined,
  SearchOutlined,
} from "@ant-design/icons";
import { Button, type InputRef } from "antd";
import type { TableProps } from "antd";
import { useRef } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { FocusOnShow } from "../../components/FocusOnShow";
import { HiddenPhone } from "../../components/HiddenPhone";
import { Notice } from "../../components/Notice";
import { type NothingToList, PagedView } from "../../components/PagedView";
import { RowsTable } from "../../components/RowsTable";
import { SearchBox } from "../../components/SearchBox";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { useIsWide } from "../../theme/useIsWide";
import type { RecipientRow } from "./model";
import styles from "./Recipients.module.css";
import type { RecipientDone, RecipientListWorkflow } from "./useRecipientList";

interface RowActionsProps {
  row: RecipientRow;
  canBook: boolean;
  canEdit: boolean;
}

function RowActions({ row, canBook, canEdit }: RowActionsProps) {
  const { t } = useLanguage();
  const { name } = row;
  return (
    <div className={styles.rowActions}>
      {canBook ? (
        <ButtonLink href={row.sendHref} aria-label={t("recipients.sendTo", { name })}>
          {t("recipients.send")}
        </ButtonLink>
      ) : null}
      {canEdit ? (
        <ButtonLink href={row.editHref} aria-label={t("recipients.editNamed", { name })}>
          {t("recipients.edit")}
        </ButtonLink>
      ) : null}
    </div>
  );
}

function Rows(props: Omit<RowActionsProps, "row"> & { rows: readonly RecipientRow[] }) {
  const { rows, ...can } = props;
  const { t } = useLanguage();
  const isWide = useIsWide();
  if (!isWide) {
    return (
      <ul className={styles.cards}>
        {rows.map((row) => (
          <li key={row.key} className={styles.card}>
            <p className={styles.name}>{row.name}</p>
            <HiddenPhone phone={row.phone} name={row.name} />
            {row.address ? <p>{row.address}</p> : null}
            <RowActions row={row} {...can} />
          </li>
        ))}
      </ul>
    );
  }
  const columns: NonNullable<TableProps<RecipientRow>["columns"]> = [
    { key: "name", dataIndex: "name", title: t("parcel.recipient.name"), width: "25%" },
    {
      key: "phone",
      title: t("parcel.recipient.phone"),
      width: "20%",
      render: (_, row) => <HiddenPhone phone={row.phone} name={row.name} />,
    },
    {
      key: "address",
      title: t("recipients.address"),
      render: (_, row) => row.address || t("recipients.address.none"),
    },
    {
      key: "actions",
      title: t("recipients.actions"),
      width: "28%",
      render: (_, row) => <RowActions row={row} {...can} />,
    },
  ];
  return (
    <RowsTable<RecipientRow>
      label={t("nav.recipients")}
      className={styles.table}
      columns={columns}
      rows={rows}
    />
  );
}

/** What was done on the page this one was opened from. */
function Done({ done }: { done: RecipientDone }) {
  const { t } = useLanguage();
  const isSaved = done.kind === "saved";
  return (
    <FocusOnShow>
      <Notice
        tone="done"
        Icon={CheckCircleFilled}
        title={
          isSaved ? t("recipients.saved.title", { name: done.name }) : t("recipients.deleted.title")
        }
        body={t(isSaved ? "recipients.saved.body" : "recipients.deleted.body")}
      />
    </FocusOnShow>
  );
}

export function RecipientListView(workflow: RecipientListWorkflow) {
  const { list, rows, online, canManage, canBook, search, done } = workflow;
  const { t } = useLanguage();
  const isWide = useIsWide();
  const searchBox = useRef<InputRef>(null);
  const add = !canManage ? null : online ? (
    <ButtonLink type="primary" icon={<PlusOutlined aria-hidden />} href="/recipients/new">
      {t("recipients.add")}
    </ButtonLink>
  ) : (
    <Button type="primary" disabled icon={<PlusOutlined aria-hidden />}>
      {t("recipients.add")}
    </Button>
  );
  const nothing: NothingToList | null =
    rows.length > 0
      ? null
      : search
        ? {
            Icon: SearchOutlined,
            title: t("recipients.noMatch.title", { search }),
            body: t("recipients.noMatch.body"),
            action: (
              <Button
                onClick={() => {
                  workflow.clear();
                  searchBox.current?.focus();
                }}
              >
                {t("recipients.showAll")}
              </Button>
            ),
            isPart: true,
          }
        : {
            Icon: ContactsOutlined,
            title: t("recipients.empty.title"),
            body: t("recipients.empty.body"),
            action: add,
          };
  return (
    <>
      {done ? <Done done={done} /> : null}
      <PagedView
        title={t("nav.recipients")}
        action={add}
        list={list}
        count={rows.length}
        isCards={!isWide}
        offline={t("recipients.offline")}
        nothing={nothing}
        words={{
          loading: t("book.pick.loading"),
          errorTitle: t("recipients.error.title"),
          errorBody: t("recipients.error.body"),
          pages: t("recipients.pages"),
        }}
        controls={
          <SearchBox
            inputRef={searchBox}
            label={t("recipients.find")}
            placeholder={t("book.pick.search")}
            value={workflow.typed}
            isDisabled={!online}
            onChange={workflow.setTyped}
            onFind={workflow.find}
          />
        }
      >
        <Rows rows={rows} canBook={canBook} canEdit={canManage && online} />
      </PagedView>
    </>
  );
}
