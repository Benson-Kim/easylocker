"use client";

import { ContactsOutlined, SaveOutlined } from "@ant-design/icons";
import { Button, Input } from "antd";
import { useRef, useState } from "react";

import { ConflictField } from "../../components/ConflictField";
import { Field } from "../../components/Field";
import { PartFailed } from "../../components/PartFailed";
import { ResponsiveDialog } from "../../components/ResponsiveDialog";
import { formatPhone, phoneInField } from "../../lib/format/phone";
import { holdsPhone } from "../../lib/format/phonesInText";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { LONGEST } from "../../lib/format/limits";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { useIsWide } from "../../theme/useIsWide";
import styles from "./Booking.module.css";
import { type BookingForm, type RecipientField, withRecipient } from "./model";
import type { BookingPort, SavedRecipient } from "./port";
import type { BookingWorkflow } from "./useBooking";
import { type RecipientSaving, useRecipientSaving, useRecipientSearch } from "./useSavedRecipients";

export interface RecipientAccess {
  canPick: boolean;
  canSave: boolean;
}

function PickerList({
  port,
  onPick,
}: {
  port: BookingPort;
  onPick: (recipient: SavedRecipient) => void;
}) {
  const { t } = useLanguage();
  const { text, setText, state, reload } = useRecipientSearch(port.recipients);
  return (
    <div className={styles.fields}>
      <Field label={t("book.pick.search")}>
        {(control) => (
          <Input
            {...control}
            type="search"
            maxLength={120}
            value={text}
            onChange={(event) => setText(event.target.value)}
          />
        )}
      </Field>
      {state.kind === "loading" ? <p role="status">{t("book.pick.loading")}</p> : null}
      {state.kind === "failed" ? (
        <PartFailed text={t("book.pick.failed")} failure={state.failure} onRetry={reload} />
      ) : null}
      {state.kind === "ready" && state.value.items.length === 0 ? (
        <p role="status">{t(text.trim() ? "book.pick.noMatch" : "book.pick.none")}</p>
      ) : null}
      {state.kind === "ready" ? (
        <ul className={styles.pick}>
          {state.value.items.map((recipient) => (
            <li key={recipient.id}>
              <button type="button" className={styles.pickButton} onClick={() => onPick(recipient)}>
                <span className={styles.optionWords}>
                  <span className={styles.strong}>{recipient.name}</span>
                  <span>{formatPhone(recipient.phone)}</span>
                </span>
              </button>
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  );
}

function Picker({ port, onPick }: { port: BookingPort; onPick: (one: SavedRecipient) => void }) {
  const { t } = useLanguage();
  const [open, setOpen] = useState(false);
  const opener = useRef<HTMLButtonElement>(null);
  const close = useRef<HTMLButtonElement>(null);
  return (
    <>
      <Button ref={opener} icon={<ContactsOutlined aria-hidden />} onClick={() => setOpen(true)}>
        {t("book.pick.pick")}
      </Button>
      <ResponsiveDialog
        open={open}
        title={t("book.pick.pick")}
        safeAction={close}
        showCloseButton
        onClose={() => setOpen(false)}
        onClosed={() => opener.current?.focus()}
      >
        <PickerList
          port={port}
          onPick={(recipient) => {
            onPick(recipient);
            setOpen(false);
          }}
        />
      </ResponsiveDialog>
    </>
  );
}

/** Both numbers of a clash in one form, or nobody could compare them. */
const shown = (field: RecipientField, value: string) =>
  field === "phone" ? formatPhone(value) : value;

const fieldLabels = {
  name: "book.name",
  phone: "book.phone",
  email: "book.email",
} as const;

function Saving({ saving, form, online }: SavingProps) {
  const { t } = useLanguage();
  const format = useTimeFormat();
  const { state, offer } = saving;
  if (state.kind === "clash") {
    return (
      <div className={styles.fields} role="group" aria-label={t("book.clash.title")}>
        <p role="alert" className={styles.strong}>
          {t("book.clash.title")}
        </p>
        <p>{t("book.clash.body")}</p>
        {state.fields.map((field) => (
          <ConflictField
            key={field}
            label={t(fieldLabels[field])}
            mine={shown(field, form[field])}
            theirs={shown(field, state.theirs[field] ?? "–")}
            theirName={t("person.inTeam.inSentence")}
            theirTime={state.savedAt === null ? "–" : format.time(state.savedAt)}
            value={state.choices[field] ?? "mine"}
            onChange={(choice) => saving.choose(field, choice)}
          />
        ))}
        <Button onClick={saving.settle}>{t("book.clash.use")}</Button>
      </div>
    );
  }
  const words = {
    idle: null,
    running: null,
    saved: "book.save.done",
    alreadySaved: "book.save.already",
    failed: "book.save.failed",
  } as const;
  const said = words[state.kind];
  return (
    <>
      {offer && state.kind !== "alreadySaved" ? (
        <Button
          icon={<SaveOutlined aria-hidden />}
          loading={state.kind === "running"}
          disabled={!online}
          onClick={saving.run}
        >
          {t(`book.save.${offer}`)}
        </Button>
      ) : null}
      <p role="status">{said ? t(said) : null}</p>
    </>
  );
}

interface SavingProps {
  saving: RecipientSaving;
  form: BookingForm;
  online: boolean;
}

export interface RecipientSectionProps {
  workflow: BookingWorkflow;
  port: BookingPort;
  access: RecipientAccess;
}

const fields = [
  {
    name: "name",
    label: "book.name",
    type: "text",
    autoComplete: "off",
    longest: LONGEST.recipientName,
  },
  {
    name: "phone",
    label: "book.phone",
    type: "tel",
    autoComplete: "off",
    maxLength: 24,
    hint: "book.phone.hint",
  },
  { name: "phoneAgain", label: "book.phoneAgain", type: "tel", autoComplete: "off", maxLength: 24 },
  { name: "email", label: "book.email", type: "email", autoComplete: "off", maxLength: 254 },
] as const;

/** Where what is typed is, and how it goes away. The phone may be someone else's tomorrow. */
function Keeping({ workflow }: { workflow: BookingWorkflow }) {
  const { t } = useLanguage();
  const device = useIsWide() ? "computer" : "phone";
  const { keeping } = workflow;
  if (!keeping) return null;
  return (
    <p className={styles.quiet}>
      {t(keeping === "kept" ? `book.keeping.${device}` : "book.saved.notKept")}
    </p>
  );
}

export function RecipientFields({ workflow, port, access }: RecipientSectionProps) {
  const { form, problems, change, setForm, online } = workflow;
  const { t } = useLanguage();
  const saving = useRecipientSaving({ port, form, onForm: setForm });
  return (
    <div className={styles.fields}>
      {access.canPick ? (
        <div>
          <Picker port={port} onPick={(recipient) => setForm(withRecipient(form, recipient))} />
        </div>
      ) : null}
      {fields.map(({ name, label, type, autoComplete, ...rest }) => {
        const problem = problems[name];
        return (
          <Field
            key={name}
            label={t(label)}
            hint={"hint" in rest ? t(rest.hint) : undefined}
            problem={problem && t(problem)}
            warning={name === "name" && holdsPhone(form.name) ? t("field.holdsPhone") : null}
            {...("longest" in rest ? { limit: { value: form[name], longest: rest.longest } } : {})}
          >
            {(control) => (
              <Input
                {...control}
                type={type}
                autoComplete={autoComplete}
                maxLength={"maxLength" in rest ? rest.maxLength : undefined}
                value={type === "tel" ? phoneInField(form[name]) : form[name]}
                onChange={(event) => change({ [name]: event.target.value })}
              />
            )}
          </Field>
        );
      })}
      {access.canSave ? <Saving saving={saving} form={form} online={online} /> : null}
      <Keeping workflow={workflow} />
    </div>
  );
}
