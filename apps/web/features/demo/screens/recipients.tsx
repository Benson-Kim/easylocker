"use client";

import { useRouter } from "next/navigation";
import { useMemo } from "react";

import { useResolveHref } from "../../../components/RouteLink";
import { emptyForm, formOf } from "../../recipients/model";
import type { RecipientsPort, SavedRecipient } from "../../recipients/port";
import { RecipientForm } from "../../recipients/RecipientForm";
import { RecipientList } from "../../recipients/RecipientList";
import { answerFor, noAnswer, refusal } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { usePressed } from "../usePressed";
import { demoScreen, type DemoScreenProps } from "./types";

const states = {
  ready: { label: "demo.state.ready" },
  noMatch: { label: "demo.state.noMatch" },
  add: { label: "demo.state.add" },
  editing: { label: "demo.state.editing" },
  fieldErrors: { label: "demo.state.fieldErrors" },
  duplicate: { label: "demo.state.duplicate" },
  edited: { label: "demo.state.edited" },
  unknown: { label: "demo.state.unknown" },
  deleteAsk: { label: "demo.state.deleteAsk" },
  loading: { label: "demo.state.loading" },
  empty: { label: "demo.state.empty" },
  error: { label: "demo.state.error" },
  noPermission: { label: "demo.state.noPermission" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type State = keyof typeof states;

const achieng: SavedRecipient = {
  id: "r1",
  version: 2,
  name: "Achieng Odhiambo",
  phone: "+254700000412",
  email: null,
  address: { area: "Kisumu", text: "Milimani, House 3", landmark: "Green gate" },
};
const people: readonly SavedRecipient[] = [
  achieng,
  {
    ...achieng,
    id: "r2",
    name: "Brian Mutua",
    phone: "+254700000433",
    address: { area: "Thika", text: "Section 9, House 4", landmark: null },
  },
  { ...achieng, id: "r3", name: "Halima Yusuf", phone: "+254700000447", address: null },
];

const HOUR = 60 * 60_000;
const editedElsewhere = () =>
  refusal(409, "stale_version", {
    clash: {
      version: 3,
      saved_at: new Date(DEMO_NOW - 3 * 60_000).toISOString(),
      saved_by: { kind: "person", organisation_id: null, role: "seller_staff" } as never,
      values: {
        id: achieng.id,
        name: achieng.name,
        phone: "+254700000421",
        email: null,
        address: null,
      },
    },
  });

function samplePort(state: State): RecipientsPort {
  const save = () => {
    if (state === "duplicate") return Promise.reject(refusal(409, "recipient_already_saved"));
    if (state === "edited") return Promise.reject(editedElsewhere());
    if (state === "unknown") return Promise.reject(noAnswer());
    return Promise.resolve(achieng);
  };
  return {
    list: (search) => {
      const isKept = state !== "empty" && state !== "noMatch" && search !== "Wanjala";
      const recipients = isKept ? people : [];
      const asOf = state === "stale" ? DEMO_NOW - 6 * HOUR : DEMO_NOW;
      return answerFor(state, { asOf, recipients, nextCursor: null });
    },
    read: (id) => Promise.resolve(people.find((one) => one.id === id) ?? achieng),
    areas: () => Promise.resolve(["Kisumu", "Thika", "Nakuru"]),
    save,
    change: save,
    remove: () => Promise.resolve({}),
  };
}

const typedNew = {
  ...emptyForm,
  name: "Achieng O.",
  phone: "0700 000 412",
  phoneAgain: "0700 000 412",
};
const forms: Partial<Record<State, { id: string | null; form?: typeof emptyForm }>> = {
  add: { id: null },
  editing: { id: "r1" },
  fieldErrors: { id: null, form: { ...typedNew, name: "", phoneAgain: "0700 000 413" } },
  duplicate: { id: null, form: typedNew },
  edited: {
    id: "r1",
    form: { ...formOf(achieng), phone: "0700 000 499", phoneAgain: "0700 000 499" },
  },
  unknown: { id: null, form: typedNew },
  deleteAsk: { id: "r1" },
};
const PRESSED: readonly State[] = ["fieldErrors", "duplicate", "edited", "unknown"];

function Screen({ state, online }: DemoScreenProps<State>) {
  const router = useRouter();
  const resolve = useResolveHref();
  const port = useMemo(() => samplePort(state), [state]);
  usePressed(PRESSED.includes(state));
  const editor = forms[state];
  const toList = () => router.push(resolve("/recipients"));
  if (editor) {
    return (
      <RecipientForm
        port={port}
        recipientId={editor.id}
        online={online}
        onDone={toList}
        onCancel={toList}
        onOpen={(id) => router.push(resolve(`/recipients/${id}`))}
        startsAsking={state === "deleteAsk"}
        {...(editor.form ? { startsWith: editor.form } : {})}
      />
    );
  }
  return (
    <RecipientList
      port={port}
      online={online}
      canManage
      canBook
      startsWith={state === "noMatch" ? "Wanjala" : ""}
    />
  );
}

export const recipientsScreen = demoScreen({
  label: "demo.screen.C3",
  menuPage: "recipients",
  states,
  Screen,
});
