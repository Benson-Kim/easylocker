"use client";

import { CameraOutlined, PaperClipOutlined, UploadOutlined } from "@ant-design/icons";
import { Button } from "antd";
import { type ReactNode, useId, useRef } from "react";

import { useLanguage } from "../lib/i18n/LanguageProvider";
import styles from "./DocumentUpload.module.css";

export interface DocumentUploadProps {
  label: string;
  hint: string;
  /** What was chosen on this device, or what the server holds. */
  fileName: string | null;
  /** How the review stands, once there is one. */
  status?: ReactNode;
  /** Why it has to be sent again, or could not be sent. */
  problem?: string | null;
  acceptsPdf?: boolean;
  isDisabled?: boolean;
  onFile: (file: File) => void;
}

/** One photo or file. The camera has its own button, because a file dialog hides it. */
export function DocumentUpload(props: DocumentUploadProps) {
  const { label, hint, fileName, status, problem, acceptsPdf = false, onFile } = props;
  const { isDisabled = false } = props;
  const { t } = useLanguage();
  const camera = useRef<HTMLInputElement>(null);
  const files = useRef<HTMLInputElement>(null);
  const id = useId();
  const input = (kind: "camera" | "files") => (
    <input
      ref={kind === "camera" ? camera : files}
      type="file"
      hidden
      aria-label={`${label}: ${t(`document.${kind}`)}`}
      accept={acceptsPdf && kind === "files" ? "image/*,application/pdf" : "image/*"}
      {...(kind === "camera" ? { capture: "environment" as const } : {})}
      onChange={(event) => {
        const [file] = event.target.files ?? [];
        event.target.value = "";
        if (file) onFile(file);
      }}
    />
  );
  return (
    <div
      role="group"
      aria-labelledby={id}
      className={`${styles.document} ${problem ? styles.wrong : fileName ? "" : styles.empty}`}
    >
      <p id={id} className={styles.label}>
        {label}
      </p>
      {fileName ? (
        <p className={styles.file}>
          <PaperClipOutlined aria-hidden />
          <span>{fileName}</span>
        </p>
      ) : (
        <p className={styles.hint}>{hint}</p>
      )}
      {status ? <div>{status}</div> : null}
      {problem ? (
        <p role="alert" className={styles.problem}>
          {problem}
        </p>
      ) : null}
      {input("camera")}
      {input("files")}
      <div className={styles.actions}>
        <Button
          disabled={isDisabled}
          icon={<CameraOutlined aria-hidden />}
          aria-label={`${label}: ${t("document.camera")}`}
          onClick={() => camera.current?.click()}
        >
          {t("document.camera")}
        </Button>
        <Button
          disabled={isDisabled}
          icon={<UploadOutlined aria-hidden />}
          aria-label={`${label}: ${t("document.files")}`}
          onClick={() => files.current?.click()}
        >
          {t("document.files")}
        </Button>
      </div>
    </div>
  );
}
