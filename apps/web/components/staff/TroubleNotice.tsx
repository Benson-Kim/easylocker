"use client";

import {
  ClockCircleOutlined,
  CloseCircleFilled,
  ExclamationCircleOutlined,
  LockOutlined,
  LoginOutlined,
  QuestionCircleOutlined,
  SyncOutlined,
} from "@ant-design/icons";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

import { formatReference } from "../../lib/format/reference";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { signInHref } from "../../lib/navigation/returnPath";
import { ButtonLink } from "../ButtonLink";
import { Notice } from "../Notice";
import type { Trouble } from "./trouble";

const looks = {
  changed: { tone: "attention", Icon: SyncOutlined },
  gone: { tone: "failed", Icon: CloseCircleFilled },
  noPermission: { tone: "attention", Icon: LockOutlined },
  signInAgain: { tone: "attention", Icon: LoginOutlined },
  tooMany: { tone: "attention", Icon: ClockCircleOutlined },
  unknown: { tone: "unknown", Icon: QuestionCircleOutlined },
  refused: { tone: "attention", Icon: ExclamationCircleOutlined },
  broken: { tone: "failed", Icon: CloseCircleFilled },
} as const;

function SignInLink() {
  const { t } = useLanguage();
  const pathname = usePathname();
  return (
    <ButtonLink type="primary" href={signInHref(`${pathname}${window.location.search}`)}>
      {t("staff.trouble.signInAgain.open")}
    </ButtonLink>
  );
}

/** Why a decision was not kept, or why nobody can say yet whether it was. */
export function TroubleNotice({ trouble, action }: { trouble: Trouble; action?: ReactNode }) {
  const { t } = useLanguage();
  const format = useTimeFormat();
  const words =
    trouble.kind === "refused"
      ? {
          title: t(`staff.refused.${trouble.code}.title`),
          body: t(`staff.refused.${trouble.code}.body`),
        }
      : {
          title: t(`staff.trouble.${trouble.kind}.title`),
          body: t(`staff.trouble.${trouble.kind}.body`),
        };
  const more =
    trouble.kind === "broken" && trouble.reference
      ? t("sync.refused.reference", { reference: formatReference(trouble.reference) })
      : trouble.kind === "tooMany" && trouble.until !== null
        ? t("signIn.waitUntil", { time: format.time(trouble.until) })
        : "";
  return (
    <Notice
      {...looks[trouble.kind]}
      title={words.title}
      body={`${words.body} ${more}`.trim()}
      action={trouble.kind === "signInAgain" ? <SignInLink /> : action}
    />
  );
}
