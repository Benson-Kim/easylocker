"use client";

import { DisconnectOutlined } from "@ant-design/icons";
import { Button } from "antd";
import { useRef, useState } from "react";

import dialog from "../../components/DialogActions.module.css";
import { Notice } from "../../components/Notice";
import { ResponsiveDialog } from "../../components/ResponsiveDialog";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { useSession } from "./useSession";

type Elsewhere = NonNullable<ReturnType<typeof useSession>["elsewhere"]>;

interface QuestionProps {
  elsewhere: Elsewhere;
  isOpen: boolean;
  onClosed: () => void;
}

function Question({ elsewhere, isOpen, onClosed }: QuestionProps) {
  const { shown, opened, canGoBack, returning, goBack, open } = elsewhere;
  const { t } = useLanguage();
  const first = useRef<HTMLButtonElement>(null);
  const before = useRef(document.activeElement);
  const names = { shown: shown.name, opened: opened.name };
  const isBusy = returning.kind === "running";
  return (
    <ResponsiveDialog
      open={isOpen}
      title={t("session.elsewhere.title", names)}
      safeAction={first}
      isBusy={isBusy}
      onClose={() => first.current?.focus()}
      onClosed={() => {
        if (before.current instanceof HTMLElement) before.current.focus();
        onClosed();
      }}
    >
      <p>{t("session.elsewhere.opened", names)}</p>
      <p>{t(canGoBack ? "session.elsewhere.typed" : "session.elsewhere.gone", names)}</p>
      {returning.kind === "failed" ? (
        <Notice
          tone="failed"
          Icon={DisconnectOutlined}
          title={t("session.switchFailed.title")}
          body={t("session.elsewhere.notBack")}
        />
      ) : null}
      {canGoBack ? <p>{t("session.elsewhere.leaves", names)}</p> : null}
      <div className={dialog.actions}>
        {canGoBack ? (
          <Button ref={first} type="primary" loading={isBusy} onClick={goBack}>
            {t("session.elsewhere.back", names)}
          </Button>
        ) : null}
        <Button
          {...(canGoBack ? {} : { ref: first, type: "primary" as const })}
          disabled={isBusy}
          onClick={open}
        >
          {t("session.elsewhere.open", names)}
        </Button>
      </div>
    </ResponsiveDialog>
  );
}

/** Says that this page shows one organisation while another one is open, and offers both. */
export function OpenElsewhere({ elsewhere }: { elsewhere: Elsewhere | null }) {
  const [last, setLast] = useState(elsewhere);
  if (elsewhere && elsewhere !== last) setLast(elsewhere);
  const asked = elsewhere ?? last;
  return asked ? (
    <Question elsewhere={asked} isOpen={elsewhere !== null} onClosed={() => setLast(null)} />
  ) : null;
}
