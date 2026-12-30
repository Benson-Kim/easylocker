"use client";

import { UploadOutlined } from "@ant-design/icons";
import { Button } from "antd";
import { useState } from "react";

import { DocumentUpload } from "../../components/DocumentUpload";
import { Section } from "../../components/Section";
import { StatusTag } from "../../components/StatusTag";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { DocumentKind } from "../registration/port";
import { troubleWords } from "../registration/troubleWords";
import { useDocuments } from "../registration/useDocuments";
import styles from "./Organisation.module.css";
import type { OrganisationDocument, OrganisationPort } from "./port";

export interface OrganisationDocumentsProps {
  documents: readonly OrganisationDocument[];
  organisationId: string;
  online: boolean;
  sendDocument: OrganisationPort["sendDocument"];
  onSent: () => void;
}

export default function OrganisationDocuments(props: OrganisationDocumentsProps) {
  const { documents, organisationId, online, sendDocument, onSent } = props;
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  const [replacing, setReplacing] = useState<DocumentKind | null>(null);
  const sending = useDocuments(sendDocument, () => {
    setReplacing(null);
    onSent();
  });
  const ending = ({ endsAt, hasEnded }: OrganisationDocument) =>
    endsAt === null
      ? t("organisation.document.noEnd")
      : t(hasEnded ? "organisation.document.ended" : "organisation.document.ends", {
          date: format.date(endsAt),
        });
  return (
    <Section title={t("organisation.documents")}>
      <ul className={styles.documents}>
        {documents.map((document) => {
          const { kind, review, hasEnded, endsAt } = document;
          const label = t(`register.document.${kind}`);
          const file = sending.chosen[kind];
          const isReplacing = replacing === kind;
          const mayReplace = sending.canSend && (endsAt !== null || review === "REJECTED");
          return (
            <li key={kind} className={styles.document}>
              <div className={styles.documentWords}>
                <span className={styles.strong}>{label}</span>
                <span className={styles.quiet}>{ending(document)}</span>
              </div>
              <div className={styles.documentActions}>
                <StatusTag domain="document" code={hasEnded ? "EXPIRED" : review} />
                {mayReplace && !isReplacing ? (
                  <Button
                    {...(hasEnded ? { type: "primary" } : {})}
                    icon={<UploadOutlined aria-hidden />}
                    disabled={!online}
                    aria-label={t("organisation.document.sendNamed", { name: label })}
                    onClick={() => setReplacing(kind)}
                  >
                    {t("organisation.document.send")}
                  </Button>
                ) : null}
              </div>
              {isReplacing ? (
                <div className={styles.replacing}>
                  <DocumentUpload
                    label={label}
                    hint={t("register.document.hint")}
                    fileName={file?.file.name ?? null}
                    preview={file?.preview ?? null}
                    check={t("register.document.check")}
                    problem={file?.trouble ? troubleWords(file.trouble, messages) : null}
                    acceptsPdf
                    isDisabled={sending.isSending}
                    onFile={(photo) => sending.choose(kind, photo)}
                  />
                  <div className={styles.actions}>
                    <Button
                      type="primary"
                      loading={sending.isSending}
                      disabled={!file || !online}
                      onClick={() => void sending.send(organisationId)}
                    >
                      {t("register.sendAgain")}
                    </Button>
                    <Button onClick={() => setReplacing(null)}>{t("recipients.cancel")}</Button>
                  </div>
                </div>
              ) : null}
            </li>
          );
        })}
      </ul>
    </Section>
  );
}
