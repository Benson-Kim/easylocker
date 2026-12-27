"use client";

import { CheckCircleOutlined } from "@ant-design/icons";
import { useCallback, useMemo } from "react";

import { Choice } from "../../components/Choice";
import { Chips } from "../../components/staff/Chips";
import { useStaff } from "../../components/staff/StaffContext";
import { type StaffColumn, StaffList, type StaffRow } from "../../components/staff/StaffList";
import { agoWords, momentWords } from "../../components/staff/words";
import { useNow } from "../../lib/clock/ClockProvider";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { usePaged } from "../../lib/usePaged";
import { inOrder, requestHref } from "./model";
import { type ApprovalsPort, type Request, REQUEST_STATUSES, type RequestFilter } from "./port";
import { RequestTag } from "./RequestTag";

export interface ApprovalListProps {
  port: ApprovalsPort;
  filter: RequestFilter;
  onFilter: (filter: RequestFilter) => void;
}

type Row = StaffRow & { request: Request };

export function ApprovalList({ port, filter, onFilter }: ApprovalListProps) {
  const messages = useLanguage();
  const { t } = messages;
  const { online, onLoaded, isMe, may } = useStaff();
  const now = useNow();
  const format = useTimeFormat();
  const { group, status } = filter;
  const load = useCallback(
    (cursor: string | null, signal: AbortSignal) => port.list({ group, status }, cursor, signal),
    [port, group, status],
  );
  const list = usePaged({ load, online, onLoaded });
  const { state, paging } = list;
  const isWhole = paging.page === 1 && paging.next === null;
  const requests = state.kind === "ready" ? inOrder(state.value.requests, isWhole) : [];
  const columns = useMemo<StaffColumn<Row>[]>(
    () => [
      {
        key: "who",
        title: t("approvals.column.who"),
        cell: ({ request }) => t(isMe(request.askedBy) ? "staff.you" : "staff.colleague"),
      },
      {
        key: "asked",
        title: t("approvals.column.asked"),
        cell: ({ request }) => agoWords(request.askedAt, now, messages),
      },
      {
        key: "ends",
        title: t("approvals.column.ends"),
        cell: ({ request: { endsAt } }) =>
          endsAt === null ? t("approvals.noEnd") : momentWords(endsAt, format, messages),
      },
      {
        key: "now",
        title: t("approvals.column.now"),
        isPlain: true,
        cell: ({ request }) => <RequestTag request={request} />,
      },
    ],
    [t, messages, isMe, now, format],
  );
  return (
    <StaffList
      title={t("nav.approvals")}
      first={t("approvals.column.what")}
      intro={`${t("approvals.intro")} ${
        requests.length > 0 && !isWhole ? t("staff.list.newestFirst") : ""
      }`.trim()}
      list={list}
      rows={requests.map((request) => ({
        key: request.id,
        href: requestHref(group, request.id),
        title: request.subjectName
          ? t("approvals.about.open_named", { name: request.subjectName })
          : t(`approvals.about.${request.about}`),
        request,
      }))}
      columns={columns}
      controls={
        <>
          {may("locations.activate") ? (
            <Choice
              label={t("approvals.group")}
              value={group}
              options={(["parcels", "places"] as const).map((value) => ({
                value,
                label: t(`approvals.group.${value}`),
              }))}
              isDisabled={!online}
              onChange={(next) => onFilter({ group: next, status })}
            />
          ) : null}
          <Chips
            label={t("approvals.view")}
            value={status}
            options={REQUEST_STATUSES.filter(
              (value) => group === "parcels" || value !== "used",
            ).map((value) => ({ value, label: t(`approvals.view.${value}`) }))}
            isDisabled={!online}
            onChange={(next) => onFilter({ group, status: next })}
          />
        </>
      }
      nothing={{
        Icon: CheckCircleOutlined,
        title: t("approvals.empty.title"),
        body: t(status === "open" ? "approvals.empty.waiting" : "approvals.empty.body"),
      }}
    />
  );
}
