"use client";

import { useEffect, useMemo, useState } from "react";

import type { ConflictChoice } from "../../components/ConflictField";
import { useMutation } from "../../lib/api/useMutation";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { usePaged } from "../../lib/usePaged";
import {
  type InviteField,
  inviteProblems,
  type InviteProblems,
  removalOrder,
  roleStep,
  sellerRoleOf,
  type TeamRow,
  teamRows,
  teamTrouble,
} from "./model";
import type { HeldRole, SellerRole, TeamPort } from "./port";

export type TeamDialog =
  { kind: "invite" } | { kind: "role"; row: TeamRow } | { kind: "remove"; row: TeamRow };

/** What was just done, for the page to say once. */
export type TeamNews =
  | { kind: "invited" | "added"; name: string; phone: string; role: SellerRole }
  | { kind: "roleChanged"; name: string; role: SellerRole }
  | { kind: "removed" | "withdrawn"; name: string }
  | { kind: "changed"; name: string }
  | { kind: "lastAdministrator"; name: string; isYou: boolean };

export interface TeamOptions {
  port: TeamPort;
  online: boolean;
  personId: string;
  organisationName: string;
  /** Hides the controls only. The server decides in the end. */
  canManage: boolean;
  signInHref: string;
  /** This person's own role changed, so what they may open has too. */
  onOwnRoleChanged: () => void;
  onLoaded?: ((asOf: number) => void) | undefined;
  startsAsking?: "invite" | { kind: "role" | "remove"; personId: string };
}

const emptyInvitation = { name: "", phone: "", role: "seller_staff" as SellerRole };

export function useTeam(options: TeamOptions) {
  const { port, online, personId, organisationName, canManage, signInHref } = options;
  const { onOwnRoleChanged, onLoaded, startsAsking } = options;
  const messages = useLanguage();
  const format = useTimeFormat();
  const list = usePaged({ load: port.list, online, onLoaded });
  const { state, reload, paging } = list;
  const isWhole = paging.page === 1 && paging.next === null;
  const rows = useMemo(
    () =>
      state.kind === "ready"
        ? teamRows(state.value.members, { personId, canManage, isWhole, format }, messages)
        : [],
    [state, personId, canManage, isWhole, format, messages],
  );

  const [asking, setAsking] = useState<TeamDialog | null>(null);
  const [isOpen, setIsOpen] = useState(false);
  const [news, setNews] = useState<TeamNews | null>(null);
  const [invitation, setInvitation] = useState(emptyInvitation);
  const [problems, setProblems] = useState<InviteProblems>({});
  const [corrections, setCorrections] = useState(0);
  const [role, setRole] = useState<SellerRole>("seller_staff");
  /** The newest copy of the role being changed, once somebody else has changed it too. */
  const [newer, setNewer] = useState<HeldRole | null>(null);
  const [choice, setChoice] = useState<ConflictChoice>("mine");

  const finish = (done: TeamNews) => {
    setNews(done);
    setIsOpen(false);
    reload();
  };
  const inviting = useMutation(port.invite, ({ status }, { name, phone, role: given }) =>
    finish({ kind: status === "active" ? "added" : "invited", name, phone, role: given }),
  );
  const changing = useMutation(port.setRole, () => {
    if (asking?.kind !== "role") return;
    finish({ kind: "roleChanged", name: asking.row.name, role });
    if (asking.row.isYou) onOwnRoleChanged();
  });
  const removing = useMutation(port.remove, () => {
    if (asking?.kind !== "remove") return;
    const { name, status } = asking.row;
    finish({ kind: status === "active" ? "removed" : "withdrawn", name });
  });
  const current =
    asking?.kind === "invite" ? inviting : asking?.kind === "role" ? changing : removing;
  const trouble = teamTrouble(current.state);
  const failed = current.state.kind === "failed" ? current.state.failure.problem : null;
  const found =
    asking?.kind === "role" && trouble?.kind === "changed" && failed ? port.inClash(failed) : null;
  /** Only worth asking about while the role is still there and is not the one that was wanted. */
  const theirs = found && found.status !== "removed" && found.role !== role ? found : null;
  const savedAt = failed?.clash?.saved_at ? Date.parse(failed.clash.saved_at) : null;

  /** Refusals that are about the team as it is now. The question was asked about an older one. */
  const sendsBack =
    trouble?.kind === "lastAdministrator" || (trouble?.kind === "changed" && !theirs);
  useEffect(() => {
    if (sendsBack) reload();
  }, [sendsBack, reload]);

  const open = (dialog: TeamDialog) => {
    for (const one of [inviting, changing, removing]) one.reset();
    setNews(null);
    setProblems({});
    setNewer(null);
    setChoice("mine");
    if (dialog.kind === "invite") setInvitation(emptyInvitation);
    if (dialog.kind === "role") setRole(sellerRoleOf(dialog.row.member) ?? "seller_staff");
    setAsking(dialog);
    setIsOpen(true);
  };
  const [isStarted, setIsStarted] = useState(false);
  if (startsAsking && !isStarted && rows.length > 0) {
    setIsStarted(true);
    const row =
      startsAsking === "invite"
        ? null
        : rows.find(({ member }) => member.personId === startsAsking.personId);
    if (startsAsking === "invite") open({ kind: "invite" });
    else if (row) open({ kind: startsAsking.kind, row });
  }

  const name = asking && asking.kind !== "invite" ? asking.row.name : "";
  const isYou = asking !== null && asking.kind !== "invite" && asking.row.isYou;
  const isUnknown = trouble?.kind === "unknown";
  const setRoleTo = (wanted: SellerRole) => {
    if (asking?.kind !== "role") return;
    const { member } = asking.row;
    const now = newer
      ? {
          ...member,
          roles: member.roles.map((held) => (held.memberId === newer.memberId ? newer : held)),
        }
      : member;
    const step = roleStep(now, wanted);
    if (step) void changing.run(step);
    else setIsOpen(false);
  };

  return {
    list,
    rows,
    isWhole,
    online,
    canManage,
    organisationName,
    signInHref,
    news: sendsBack
      ? trouble.kind === "lastAdministrator"
        ? ({ kind: "lastAdministrator", name, isYou } as const)
        : ({ kind: "changed", name } as const)
      : news,
    open,
    dialog: {
      asking,
      isOpen: isOpen && !sendsBack,
      trouble: sendsBack || theirs ? null : trouble,
      isBusy: current.state.kind === "running",
      /** Asking again has to be about the very same change. */
      isUnknown,
      invitation,
      problems: {
        ...problems,
        ...(trouble?.kind === "badPhone" ? { phone: "admin.problem.phone" as const } : {}),
      } satisfies InviteProblems,
      corrections,
      role,
      clash: theirs && { theirs, savedAt, choice },
      setChoice,
      keepMine: () => {
        if (!theirs) return;
        setNewer(theirs);
        if (choice === "theirs") setIsOpen(false);
        changing.reset();
        reload();
      },
      discardMine: () => {
        setIsOpen(false);
        changing.reset();
        reload();
      },
      setRole: (next: SellerRole) => {
        setRole(next);
        if (trouble && !isUnknown) changing.reset();
      },
      type: (field: InviteField, value: string) => {
        setInvitation((before) => ({ ...before, [field]: value }));
        setProblems((before) =>
          Object.fromEntries(Object.entries(before).filter(([one]) => one !== field)),
        );
        if (trouble && !isUnknown) inviting.reset();
      },
      setInvitedRole: (next: SellerRole) => {
        setInvitation((before) => ({ ...before, role: next }));
        if (trouble && !isUnknown) inviting.reset();
      },
      close: () => {
        setIsOpen(false);
        // Only the server can say whether it happened.
        if (isUnknown) reload();
      },
      confirm: () => {
        if (!asking) return;
        if (asking.kind === "role") return setRoleTo(role);
        if (asking.kind === "remove") {
          return void removing.run(removalOrder(asking.row.member.roles));
        }
        const found = inviteProblems(invitation);
        setProblems(found);
        if (Object.keys(found).length > 0) return setCorrections((count) => count + 1);
        void inviting.run({
          name: invitation.name.trim(),
          phone: invitation.phone.trim(),
          role: invitation.role,
        });
      },
    },
  };
}

export type TeamWorkflow = ReturnType<typeof useTeam>;
