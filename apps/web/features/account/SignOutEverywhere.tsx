"use client";

import { LogoutOutlined } from "@ant-design/icons";
import { Button } from "antd";
import { useRef } from "react";

import { ResponsiveDialog } from "../../components/ResponsiveDialog";
import { WriteProblem } from "../../components/WriteProblem";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { useIsWide } from "../../theme/useIsWide";
import { deviceKind } from "../shell/model";
import styles from "./Account.module.css";
import type { AccountWorkflow } from "./useAccount";

export function SignOutEverywhere({ workflow }: { workflow: AccountWorkflow }) {
  const { online, everywhere } = workflow;
  const { held, isAsking, trouble, isBusy, ask, close, confirm } = everywhere;
  const { t, plural } = useLanguage();
  const device = deviceKind(useIsWide());
  const opener = useRef<HTMLButtonElement>(null);
  const stay = useRef<HTMLButtonElement>(null);
  const { drafts = 0, unfinished = 0, unanswered = 0 } = held ?? {};
  const isLosing = drafts + unfinished > 0;
  return (
    <>
      <Button
        ref={opener}
        danger
        icon={<LogoutOutlined aria-hidden />}
        disabled={!online}
        onClick={ask}
      >
        {t("account.everywhere")}
      </Button>
      <ResponsiveDialog
        open={isAsking}
        title={t("account.everywhere.title")}
        safeAction={stay}
        onClose={close}
        onClosed={() => opener.current?.focus()}
      >
        <p>{t("account.everywhere.body")}</p>
        {drafts > 0 ? <p>{plural(`signOut.consequence.${device}`, drafts)}</p> : null}
        {unfinished > 0 ? <p>{t("signOut.unfinishedToo")}</p> : null}
        {unanswered > 0 ? <p>{t("signOut.unknown")}</p> : null}
        {trouble ? <WriteProblem problem={trouble} /> : null}
        <div className={styles.dialogActions}>
          <Button ref={stay} type="primary" onClick={close}>
            {t("signOut.stay")}
          </Button>
          <Button danger icon={<LogoutOutlined aria-hidden />} loading={isBusy} onClick={confirm}>
            {t(
              trouble?.kind === "unknown"
                ? "parcel.action.checkAgain"
                : isLosing
                  ? "account.everywhere.delete"
                  : "account.everywhere",
            )}
          </Button>
        </div>
      </ResponsiveDialog>
    </>
  );
}
