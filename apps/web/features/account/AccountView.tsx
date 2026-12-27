"use client";

import "../../lib/i18n/admin";

import { DisconnectOutlined, LockOutlined } from "@ant-design/icons";
import { Button, Skeleton } from "antd";
import { lazy, type ReactNode, Suspense } from "react";

import { AsOf } from "../../components/AsOf";
import { ButtonLink } from "../../components/ButtonLink";
import { CallSupport } from "../../components/CallSupport";
import { DetailList } from "../../components/DetailList";
import { FailureState } from "../../components/FailureState";
import { Notice } from "../../components/Notice";
import { OfflineNote } from "../../components/OfflineNote";
import { PageHeader } from "../../components/PageHeader";
import { Section } from "../../components/Section";
import { formatPhone } from "../../lib/format/phone";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { PASSWORD_PATH } from "../../lib/navigation/entries";
import { roleList } from "../../lib/navigation/roles";
import styles from "./Account.module.css";
import type { Detail } from "./model";
import type { Account } from "./port";
import { SignOutEverywhere } from "./SignOutEverywhere";
import type { AccountWorkflow } from "./useAccount";

/** Loaded only when the server can do what they are for. */
const DetailsForm = lazy(() => import("./DetailsForm"));
const Devices = lazy(() => import("./Devices"));

export interface AccountViewProps extends AccountWorkflow {
  invitations: ReactNode;
  startsWith?: Partial<Record<Detail, string>>;
}

function Details({ account, props }: { account: Account; props: AccountViewProps }) {
  const { t } = useLanguage();
  const { details, online, startsWith } = props;
  const { name, phone, email } = account;
  return (
    <Section title={t("account.details")}>
      {details ? (
        <Suspense fallback={null}>
          <DetailsForm port={details} account={account} online={online} startsWith={startsWith} />
        </Suspense>
      ) : (
        <>
          <DetailList
            items={[
              { label: t("account.name"), value: name },
              {
                label: t("signIn.phone"),
                value: phone ? formatPhone(phone) : t("recipients.address.none"),
              },
              { label: t("signIn.email"), value: email ?? t("recipients.address.none") },
            ]}
          />
          <p className={styles.quiet}>{t("account.details.change")}</p>
          <div>
            <CallSupport />
          </div>
        </>
      )}
    </Section>
  );
}

function Password({ account, online }: { account: Account; online: boolean }) {
  const { t } = useLanguage();
  const format = useTimeFormat();
  const { hasPassword, passwordChangedAt } = account;
  const words = t(hasPassword ? "account.password.change" : "account.password.set");
  return (
    <Section title={t("signIn.password")}>
      <p>
        {passwordChangedAt !== null
          ? t("account.password.changed", { date: format.date(passwordChangedAt) })
          : t(hasPassword ? "account.password.has" : "account.password.none")}
      </p>
      <div>
        {online ? (
          <ButtonLink icon={<LockOutlined aria-hidden />} href={PASSWORD_PATH}>
            {words}
          </ButtonLink>
        ) : (
          <Button icon={<LockOutlined aria-hidden />} disabled>
            {words}
          </Button>
        )}
      </div>
    </Section>
  );
}

function SignedIn({ account, props }: { account: Account; props: AccountViewProps }) {
  const { t } = useLanguage();
  const format = useTimeFormat();
  const { signedInUntil: until } = account;
  return (
    <Section title={t("account.devices")}>
      {props.devices ? (
        <Suspense fallback={null}>
          <Devices port={props.devices} online={props.online} />
        </Suspense>
      ) : (
        <>
          <p>
            {t("account.devices.until", {
              when: t("reference.at", { date: format.date(until), time: format.time(until) }),
            })}
          </p>
          <p>{t("account.everywhere.hint")}</p>
        </>
      )}
      <SignOutEverywhere workflow={props} />
    </Section>
  );
}

export function AccountView(props: AccountViewProps) {
  const { state, reload, online, staleAfter, organisationName, roles, invitations } = props;
  const messages = useLanguage();
  const { t } = messages;
  if (state.kind === "failed") {
    return (
      <FailureState
        failure={state.failure}
        title={t("account.error.title")}
        body={t("organisation.error.body")}
        onRetry={reload}
      />
    );
  }
  if (state.kind === "loading") {
    return (
      <>
        <PageHeader title={t("nav.account")} detail={<p role="status">{t("account.loading")}</p>} />
        <div aria-hidden>
          <Skeleton active={false} paragraph={{ rows: 6 }} />
        </div>
      </>
    );
  }
  const account = state.value;
  return (
    <>
      <PageHeader
        title={t("nav.account")}
        detail={
          <AsOf at={account.asOf} staleAfter={staleAfter} onRefresh={reload} subject="page" />
        }
      />
      {state.isRefreshFailed ? (
        <Notice
          tone="attention"
          Icon={DisconnectOutlined}
          title={t("home.refreshFailed.title")}
          body={t("parcels.refreshFailed.body")}
          action={<Button onClick={reload}>{t("action.tryAgain")}</Button>}
        />
      ) : null}
      {online ? null : <OfflineNote>{t("account.offline")}</OfflineNote>}
      {invitations}
      <div className={styles.columns}>
        <div className={styles.column}>
          <Details account={account} props={props} />
          <Password account={account} online={online} />
        </div>
        <div className={styles.column}>
          <SignedIn account={account} props={props} />
          <Section title={t("account.roles")}>
            <p>
              {t("organisation.roleAt", {
                roles: roleList(roles, messages),
                organisation: organisationName,
              })}
            </p>
          </Section>
        </div>
      </div>
    </>
  );
}
