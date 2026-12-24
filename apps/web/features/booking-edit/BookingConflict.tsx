"use client";

import { BookingConflictView } from "./BookingConflictView";
import type { BookingEdit } from "./model";
import { useBookingConflict } from "./useBookingConflict";

export interface BookingConflictProps {
  trackingNumber: string;
  recipientName: string;
  edit: BookingEdit;
}

export function BookingConflict({ edit, ...booking }: BookingConflictProps) {
  return <BookingConflictView {...booking} {...useBookingConflict(edit)} />;
}
