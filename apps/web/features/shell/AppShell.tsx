"use client";

import { ConfigProvider, Layout } from "antd";
import type { ReactNode } from "react";

import { BottomNav } from "../../components/BottomNav";
import { SupportPhoneProvider } from "../../components/CallSupport";
import { ErrorBoundary } from "../../components/ErrorBoundary";
import { OrgSwitcher } from "../../components/OrgSwitcher";
import { SyncBanner } from "../../components/SyncBanner";
import type { SyncState } from "../../components/syncNotices";
import { TimeZoneProvider } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { PageId } from "../../lib/navigation/entries";
import { onInkTheme } from "../../theme/antTheme";
import { useIsWide } from "../../theme/useIsWide";
import styles from "./AppShell.module.css";
import { ChangeOrganisationContext } from "./ChangeOrganisationContext";
import { LanguageSwitch } from "./LanguageSwitch";
import { deviceKind, type Holdings, type Session, type ShellDialog } from "./model";
import type { MenuBadges } from "./MenuList";
import { MoreMenu } from "./MoreMenu";
import { SideNav } from "./SideNav";
import { SignOutDialog } from "./SignOutDialog";
import { nothingHeld, type ShellActions, useShell } from "./useShell";

export interface AppShellProps extends ShellActions {
  session: Session;
  sync: SyncState;
  /** What signing out would delete beyond what `sync` counts. */
  holdings?: () => Holdings;
  currentPage: PageId | null;
  onOpenRefused: () => void;
  initialDialog?: ShellDialog | null;
  /** Pages this deployment does not have, whatever the person may open. */
  closedPages?: readonly PageId[];
  /** In the top bar, such as the search of our own staff. */
  tools?: ReactNode;
  /** How many wait behind an entry of the menu, as words. */
  badges?: MenuBadges;
  children: ReactNode;
}

const none: readonly PageId[] = [];

const MAIN_ID = "main";

export function AppShell(props: AppShellProps) {
  const { session, sync, currentPage, onOpenRefused, initialDialog = null, children } = props;
  const { switchOrganisation, signOut, holdings = () => nothingHeld, closedPages = none } = props;
  const { tools, badges } = props;
  const { t } = useLanguage();
  const device = deviceKind(useIsWide());
  const shell = useShell({
    session,
    sync,
    actions: { switchOrganisation, signOut },
    holdings,
    initialDialog,
    closedPages,
  });
  const changeOrganisation =
    session.organisations.length > 1 ? () => shell.open("organisations") : null;

  return (
    <TimeZoneProvider timeZone={shell.organisation.timeZone}>
      <SupportPhoneProvider phone={session.supportPhone}>
        <Layout className={styles.shell ?? ""}>
          <a className={styles.skip} href={`#${MAIN_ID}`}>
            {t("skip.toContent")}
          </a>
          <Layout.Header className={styles.topBar ?? ""}>
            <ConfigProvider theme={onInkTheme}>
              <div className={styles.topBarStart}>
                <span className={styles.service}>{t("app.name")}</span>
                <OrgSwitcher
                  organisations={session.organisations}
                  current={shell.organisation}
                  open={shell.dialog === "organisations"}
                  onOpen={() => shell.open("organisations")}
                  onClose={shell.close}
                  onClosed={shell.returnFocus}
                  onSwitch={shell.switchOrganisation}
                />
              </div>
              {tools}
              <div className={styles.topBarEnd}>
                <LanguageSwitch />
                <span className={styles.person}>{session.personName}</span>
              </div>
            </ConfigProvider>
          </Layout.Header>
          <SyncBanner {...sync} device={device} onOpenRefused={onOpenRefused} />
          <div className={styles.columns}>
            <SideNav
              entries={shell.menu.all}
              current={currentPage}
              badges={badges}
              onSignOut={shell.requestSignOut}
            />
            <main id={MAIN_ID} ref={shell.main} tabIndex={-1} className={styles.main}>
              <ErrorBoundary>
                <ChangeOrganisationContext value={changeOrganisation}>
                  {children}
                </ChangeOrganisationContext>
              </ErrorBoundary>
            </main>
          </div>
          <BottomNav
            tabs={shell.menu.tabs}
            current={currentPage}
            moreOpen={shell.dialog === "more"}
            onOpenMore={() => shell.open("more")}
          />
        </Layout>
        <MoreMenu
          open={shell.dialog === "more"}
          entries={shell.menu.more}
          current={currentPage}
          badges={badges}
          personName={session.personName}
          organisation={shell.organisation}
          onChangeOrganisation={changeOrganisation}
          onSignOut={shell.requestSignOut}
          onClose={shell.close}
          onClosed={shell.returnFocus}
        />
        <SignOutDialog
          open={shell.dialog === "signOut"}
          unsent={shell.unsent}
          unfinished={shell.held.unfinished}
          unanswered={shell.held.unanswered}
          device={device}
          onStay={shell.close}
          onSignOut={shell.confirmSignOut}
          onClosed={shell.returnFocus}
        />
      </SupportPhoneProvider>
    </TimeZoneProvider>
  );
}
