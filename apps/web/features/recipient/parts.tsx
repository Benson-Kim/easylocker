import { Fragment, type ReactNode } from "react";

import { formatReference } from "../../lib/format/reference";
import type { Money } from "../../lib/format/values";
import type { Tone } from "../../theme/tokens";
import { drawnToTheEdge, type IconName, icons } from "./icons";
import type { RecipientKey } from "./messages.en";
import { type Attempt, problemWith, typed, type View } from "./view";
import { type Run, unbroken, type Words } from "./words";

export function Icon({ name }: { name: IconName }) {
  return (
    <svg
      viewBox={drawnToTheEdge.has(name) ? "0 0 1024 1024" : "64 64 896 896"}
      aria-hidden="true"
      focusable="false"
    >
      <path d={icons[name]} />
    </svg>
  );
}

/** A sentence in which some words stand out. */
export function Rich({ runs }: { runs: readonly Run[] }) {
  return runs.map(({ text, isStrong }, index) =>
    isStrong ? <b key={index}>{text}</b> : <Fragment key={index}>{text}</Fragment>,
  );
}

export function Title({ children, isNews = false }: { children: ReactNode; isNews?: boolean }) {
  return (
    <h1 tabIndex={-1} data-arrive={isNews ? "" : undefined}>
      {children}
    </h1>
  );
}

export const Lead = ({ children }: { children: ReactNode }) => <p className="lead">{children}</p>;

export function Mark({ icon, tone }: { icon: IconName; tone: Tone }) {
  return (
    <div className={`mark ${tone}`}>
      <Icon name={icon} />
    </div>
  );
}

export const Done = () => <Mark icon="done" tone="done" />;

export function Box({ title, children }: { title?: string; children: ReactNode }) {
  return (
    <section className="box col tight">
      {title ? <h2>{title}</h2> : null}
      {children}
    </section>
  );
}

export type Fact = readonly [label: string, value: ReactNode];

export function Facts({ facts }: { facts: readonly (Fact | null)[] }) {
  return (
    <dl>
      {facts
        .filter((fact) => fact !== null)
        .map(([label, value]) => (
          <div key={label}>
            <dt>{label}</dt>
            <dd>{value}</dd>
          </div>
        ))}
    </dl>
  );
}

export function Steps({ steps }: { steps: readonly (readonly [string, ReactNode?])[] }) {
  return (
    <ol className="steps">
      {steps.map(([title, note], index) => (
        <li key={title}>
          <span className="num" aria-hidden="true">
            {index + 1}
          </span>
          <div>
            <b>{title}</b>
            {note ? <p>{note}</p> : null}
          </div>
        </li>
      ))}
    </ol>
  );
}

interface NoteProps {
  tone: Tone;
  icon: IconName;
  title: string;
  children?: ReactNode;
  isNews?: boolean;
  /** Which event of the browser shows it. It is hidden until then. */
  shownWhen?: string;
  isHidden?: boolean;
}

export function Note({ tone, icon, title, children, isNews, shownWhen, isHidden }: NoteProps) {
  return (
    <div
      className={`note ${tone}`}
      role="status"
      tabIndex={isNews ? -1 : undefined}
      data-arrive={isNews ? "" : undefined}
      data-when={shownWhen}
      hidden={isHidden}
    >
      <Icon name={icon} />
      <div>
        <p>
          <b>{title}</b>
        </p>
        {children}
      </div>
    </div>
  );
}

export function Tag({ tone, icon, children }: { tone: Tone; icon: IconName; children: ReactNode }) {
  return (
    <span className={`tag ${tone}`}>
      <Icon name={icon} />
      <span>{children}</span>
    </span>
  );
}

export function AsOf({ at, view: { words, now } }: { at: number; view: View }) {
  return (
    <span className="asof">
      <Icon name="clock" />
      <span>{words.t("asOf", { when: words.recent(at, now) })}</span>
    </span>
  );
}

export const Row = ({ children }: { children: ReactNode }) => <div className="row">{children}</div>;
export const Actions = ({ children }: { children: ReactNode }) => (
  <div className="col tight">{children}</div>
);

interface ButtonLook {
  look?: "main" | "risky" | "words" | "plain";
  icon?: IconName;
}

const buttonClass = (look: ButtonLook["look"] = "plain") =>
  look === "plain" ? "btn" : `btn ${look}`;

export function Go({ to, look, icon, children }: ButtonLook & { to: string; children: ReactNode }) {
  return (
    <a className={buttonClass(look)} href={to}>
      {icon ? <Icon name={icon} /> : null}
      <span>{children}</span>
    </a>
  );
}

export function Press({
  action,
  look,
  icon,
  children,
}: ButtonLook & { action: string; children: ReactNode }) {
  return (
    <button className={buttonClass(look)} type="submit" name="do" value={action}>
      {icon ? <Icon name={icon} /> : null}
      <span>{children}</span>
    </button>
  );
}

export function TextLink({
  to,
  icon,
  children,
}: {
  to: string;
  icon?: IconName;
  children: ReactNode;
}) {
  return (
    <a className="link" href={to}>
      {icon ? <Icon name={icon} /> : null}
      <span>{children}</span>
    </a>
  );
}

export function CallUs({
  words,
  look = "main",
  label = "shell.call",
}: {
  words: Words;
  look?: "main" | "plain";
  label?: RecipientKey;
}) {
  const { call } = words.contact;
  return call ? (
    <Go to={`tel:${call.dial}`} look={look} icon="phone">
      {words.t(label)}
    </Go>
  ) : null;
}

/** The shop can hand nothing over before the seller says yes, and nobody pays twice. */
export function SaidPaid({
  amount,
  seller,
  words,
}: {
  amount: Money;
  seller: string | null;
  words: Words;
}) {
  return (
    <Note tone="attention" icon="wallet" title={words.t("collect.said")}>
      <p>{words.t("collect.said.body", { amount: words.money(amount), seller })}</p>
    </Note>
  );
}

/** Every write goes back to the page it is on, with the key that makes it happen once. */
export function Ask({
  view,
  sendsPhotos = false,
  children,
}: {
  view: View;
  sendsPhotos?: boolean;
  children: ReactNode;
}) {
  return (
    <form
      className="col"
      method="post"
      encType={sendsPhotos ? "multipart/form-data" : undefined}
      noValidate
    >
      <input type="hidden" name="key" value={view.key} />
      {children}
    </form>
  );
}

/** Goes along with a form without being shown. */
export function Carried({ values }: { values: Attempt["values"] }) {
  return Object.entries(values).flatMap(([name, all]) =>
    all.map((value) => <input key={`${name} ${value}`} type="hidden" name={name} value={value} />),
  );
}

export function ProblemLine({ id, children }: { id: string; children: ReactNode }) {
  return (
    <p id={id} className="bad">
      <Icon name="failed" />
      <span>{children}</span>
    </p>
  );
}

interface FieldProps {
  view: View;
  name: string;
  label: string;
  hint?: string;
  /** Said when nothing was typed yet. */
  initial?: string;
  problem?: string | null;
}

function describe({ view, name, hint, initial = "", problem }: FieldProps) {
  const wrong = problem ?? problemWith(view, name);
  const described = [wrong ? `${name}-problem` : "", hint ? `${name}-hint` : ""].filter(Boolean);
  return {
    wrong,
    value: view.attempt ? typed(view, name) : initial,
    control: {
      id: name,
      name,
      autoFocus: Boolean(wrong),
      "aria-invalid": wrong ? true : undefined,
      "aria-describedby": described.join(" ") || undefined,
    },
  };
}

function FieldFrame({
  name,
  label,
  hint,
  wrong,
  children,
}: Pick<FieldProps, "name" | "label" | "hint"> & { wrong: string | null; children: ReactNode }) {
  return (
    <div className="field">
      <label htmlFor={name}>{label}</label>
      {children}
      {wrong ? <ProblemLine id={`${name}-problem`}>{wrong}</ProblemLine> : null}
      {hint ? (
        <p id={`${name}-hint`} className="quiet">
          {hint}
        </p>
      ) : null}
    </div>
  );
}

export function TextField({
  isDigits = false,
  longest,
  complete = "off",
  ...field
}: FieldProps & { isDigits?: boolean; longest: number; complete?: string }) {
  const { wrong, value, control } = describe(field);
  return (
    <FieldFrame {...field} wrong={wrong}>
      <input
        {...control}
        type="text"
        inputMode={isDigits ? "numeric" : undefined}
        autoComplete={complete}
        spellCheck={isDigits ? false : undefined}
        maxLength={longest}
        defaultValue={value}
      />
    </FieldFrame>
  );
}

export function TextBox(field: FieldProps) {
  const { wrong, value, control } = describe(field);
  return (
    <FieldFrame {...field} wrong={wrong}>
      <textarea {...control} rows={3} defaultValue={value} />
    </FieldFrame>
  );
}

/** The four digits that show whose parcel it is. Not a code, so no phone offers to fill one in. */
export function LastDigits(field: Omit<FieldProps, "name">) {
  return <TextField {...field} name="digits" isDigits longest={LONGEST_DIGITS} />;
}

const LONGEST_DIGITS = 8;

export interface Choice {
  value: string;
  label: string;
  note?: string;
}

export function Choices({
  view,
  name,
  legend,
  choices,
  initial = "",
}: {
  view: View;
  name: string;
  legend: string;
  choices: readonly Choice[];
  initial?: string;
}) {
  const wrong = problemWith(view, name);
  const chosen = view.attempt ? typed(view, name) : initial;
  return (
    <fieldset aria-describedby={wrong ? `${name}-problem` : undefined}>
      <legend>{legend}</legend>
      <div className="col near">
        {choices.map(({ value, label, note }, index) => (
          <label key={value} className="pick">
            <input
              type="radio"
              name={name}
              value={value}
              defaultChecked={value === chosen}
              autoFocus={Boolean(wrong) && index === 0}
              aria-invalid={wrong ? true : undefined}
            />
            <span>
              <b>{label}</b>
              {note ? <span className="quiet"> {note}</span> : null}
            </span>
          </label>
        ))}
        {wrong ? <ProblemLine id={`${name}-problem`}>{wrong}</ProblemLine> : null}
      </div>
    </fieldset>
  );
}

export function Reference({
  code,
  at,
  words,
  label = "reference",
  prefix,
}: {
  code: string;
  at: number;
  words: Words;
  label?: RecipientKey;
  prefix?: RecipientKey;
}) {
  const when = words.moment(at);
  return (
    <div className="item">
      <p className="quiet">{words.t(label)}</p>
      <p className="big">
        <b>{formatReference(code)}</b>
      </p>
      <p className="quiet">{prefix ? words.t(prefix, { when }) : when}</p>
    </div>
  );
}

export const Phone = ({ number }: { number: string }) => <>{unbroken(number)}</>;
