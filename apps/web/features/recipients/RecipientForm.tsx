"use client";

import { RecipientFormView } from "./RecipientFormView";
import { type RecipientFormOptions, useRecipientForm } from "./useRecipientForm";

export interface RecipientFormProps extends RecipientFormOptions {
  onCancel: () => void;
}

export function RecipientForm({ onCancel, ...options }: RecipientFormProps) {
  return <RecipientFormView {...useRecipientForm(options)} onCancel={onCancel} />;
}
