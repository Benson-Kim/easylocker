"use client";

import { useRef, useState } from "react";

import { ApiFailure } from "../../lib/api/failure";
import { type Intent, intentAfter, intentFor, newIdempotencyKey } from "../../lib/api/intent";
import type { PreparedPhoto } from "../../lib/preparePhoto";
import type { DocumentKind, RegistrationPort } from "./port";

export type DocumentTrouble = { kind: "unknown" } | { kind: "refused"; reference: string | null };

export interface ChosenDocument {
  file: File;
  preview: string | null;
  isSent: boolean;
  trouble: DocumentTrouble | null;
}

export type ChosenDocuments = Partial<Record<DocumentKind, ChosenDocument>>;

/** What makes a file the same one, because a File itself has no readable content here. */
const signature = ({ name, size, lastModified }: File) => ({ name, size, lastModified });

/**
 * The files chosen on this device. Each is sent under its own key, which is kept until the server
 * answers, so one that arrived is never sent twice because its neighbour failed.
 */
export function useDocuments(
  sendDocument: RegistrationPort["sendDocument"],
  onAllSent: () => void,
) {
  const [chosen, setChosen] = useState<ChosenDocuments>({});
  const [isSending, setIsSending] = useState(false);
  const intents = useRef<Partial<Record<DocumentKind, Intent | null>>>({});
  const running = useRef(false);

  const mark = (kind: DocumentKind, change: Partial<ChosenDocument>) =>
    setChosen((before) => {
      const document = before[kind];
      return document ? { ...before, [kind]: { ...document, ...change } } : before;
    });

  const send = async (organisationId: string): Promise<boolean> => {
    if (!sendDocument || running.current) return false;
    running.current = true;
    setIsSending(true);
    let isComplete = true;
    for (const [name, document] of Object.entries(chosen)) {
      const kind = name as DocumentKind;
      if (document.isSent) continue;
      const { file } = document;
      const input = { organisationId, kind, ...signature(file) };
      const intent = intentFor(intents.current[kind] ?? null, input, newIdempotencyKey);
      intents.current[kind] = intent;
      try {
        await sendDocument({ organisationId, kind, file }, intent.key);
        intents.current[kind] = null;
        mark(kind, { isSent: true, trouble: null });
      } catch (error) {
        isComplete = false;
        intents.current[kind] = intentAfter(intent, error);
        const isRefusal = error instanceof ApiFailure && error.isRefusal;
        const reference = error instanceof ApiFailure ? error.problem.reference : null;
        mark(kind, { trouble: isRefusal ? { kind: "refused", reference } : { kind: "unknown" } });
      }
    }
    running.current = false;
    setIsSending(false);
    if (isComplete) onAllSent();
    return isComplete;
  };

  return {
    canSend: sendDocument !== undefined,
    chosen,
    isSending,
    hasTrouble: Object.values(chosen).some(({ trouble }) => trouble !== null),
    choose: (kind: DocumentKind, { file, preview }: PreparedPhoto) =>
      setChosen((before) => ({
        ...before,
        [kind]: { file, preview, isSent: false, trouble: null },
      })),
    send,
  };
}

export type DocumentsWorkflow = ReturnType<typeof useDocuments>;
