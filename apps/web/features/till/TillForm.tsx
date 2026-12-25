"use client";

import { TillFormView } from "./TillFormView";
import { type TillFormOptions, useTillForm } from "./useTillForm";

export function TillForm(options: TillFormOptions) {
  return <TillFormView {...useTillForm(options)} />;
}
