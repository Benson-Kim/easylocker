"use client";

import { CloseOutlined } from "@ant-design/icons";
import { Drawer, Modal } from "antd";
import { type ReactNode, type RefObject, useCallback, useId } from "react";

import { useLanguage } from "../lib/i18n/LanguageProvider";
import { measure } from "../theme/tokens";
import { useIsWide } from "../theme/useIsWide";
import styles from "./ResponsiveDialog.module.css";

export interface ResponsiveDialogProps {
  open: boolean;
  title: string;
  /** Focused on opening: the choice that loses nothing, or the first field of a form. */
  safeAction: RefObject<{ focus: () => void } | null>;
  onClose: () => void;
  /** After the dialog is gone, so focus can go back to whatever opened it. */
  onClosed: () => void;
  showCloseButton?: boolean;
  children: ReactNode;
}

/** A dialog on wide screens and a sheet from the bottom on phones. */
export function ResponsiveDialog(props: ResponsiveDialogProps) {
  const { open, title, safeAction, onClose, onClosed, showCloseButton = false, children } = props;
  const isWide = useIsWide();
  const { t } = useLanguage();
  const titleId = useId();

  const afterOpenChange = (isOpen: boolean) => {
    if (isOpen) safeAction.current?.focus();
    else onClosed();
  };
  /** Ant names the frame around a modal and leaves the dialog itself without a name. */
  const nameDialog = useCallback(
    (inside: HTMLDivElement | null) =>
      inside?.closest("[role=dialog]")?.setAttribute("aria-labelledby", titleId),
    [titleId],
  );
  const content = (
    <div ref={nameDialog} className={styles.content}>
      <div className={styles.header}>
        <h2 id={titleId} className={styles.title}>
          {title}
        </h2>
        {showCloseButton ? (
          <button
            type="button"
            ref={safeAction as RefObject<HTMLButtonElement | null>}
            className={styles.close}
            aria-label={t("action.close")}
            onClick={onClose}
          >
            <CloseOutlined aria-hidden />
          </button>
        ) : null}
      </div>
      {children}
    </div>
  );
  const focusable = { trap: true, focusTriggerAfterClose: false };

  if (isWide) {
    return (
      <Modal
        open={open}
        centered
        width={measure.dialogWidth}
        footer={null}
        closable={false}
        destroyOnHidden
        focusable={focusable}
        onCancel={onClose}
        afterOpenChange={afterOpenChange}
      >
        {content}
      </Modal>
    );
  }
  return (
    <Drawer
      open={open}
      placement="bottom"
      size="auto"
      closable={false}
      destroyOnHidden
      focusable={focusable}
      onClose={onClose}
      afterOpenChange={afterOpenChange}
      aria-labelledby={titleId}
      classNames={{ section: styles.sheet ?? "", body: styles.sheetBody ?? "" }}
    >
      {content}
    </Drawer>
  );
}
