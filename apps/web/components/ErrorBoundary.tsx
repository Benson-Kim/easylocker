"use client";

import { Component, type ErrorInfo, type ReactNode } from "react";

import { type Clock, useClock } from "../lib/clock/ClockProvider";
import { useLanguage } from "../lib/i18n/LanguageProvider";
import { ErrorState } from "./ErrorState";

interface BoundaryProps {
  clock: Clock;
  onError: ((error: Error, info: ErrorInfo) => void) | undefined;
  fallback: (failure: { at: number; retry: () => void }) => ReactNode;
  children: ReactNode;
}

class Boundary extends Component<BoundaryProps, { failed: boolean; at: number }> {
  override state = { failed: false, at: 0 };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  override componentDidCatch(error: Error, info: ErrorInfo) {
    this.setState({ at: this.props.clock() });
    this.props.onError?.(error, info);
  }

  private readonly retry = () => this.setState({ failed: false });

  override render() {
    const { fallback, children } = this.props;
    return this.state.failed ? fallback({ at: this.state.at, retry: this.retry }) : children;
  }
}

/** Keeps the shell usable when one page breaks. */
export function ErrorBoundary({
  children,
  onError,
}: {
  children: ReactNode;
  onError?: (error: Error, info: ErrorInfo) => void;
}) {
  const { t } = useLanguage();
  const clock = useClock();
  return (
    <Boundary
      clock={clock}
      onError={onError}
      fallback={({ at, retry }) => (
        <ErrorState
          title={t("error.unexpected.title")}
          body={t("error.unexpected.body")}
          reference={null}
          at={at}
          onRetry={retry}
        />
      )}
    >
      {children}
    </Boundary>
  );
}
