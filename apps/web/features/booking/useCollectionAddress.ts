"use client";

import { useEffect, useState } from "react";

import { useMutation } from "../../lib/api/useMutation";
import { addressProblems, type AddressProblems, type AddressValues, listedArea } from "./model";
import type { BookingPort } from "./port";
import type { BookingWorkflow } from "./useBooking";

const empty: AddressValues = { area: "", text: "", landmark: "" };

/** Setting or changing the address that every parcel of the seller is picked up from. */
export function useCollectionAddress(workflow: BookingWorkflow, port: BookingPort) {
  const { known, rules } = workflow;
  const { collection } = known;
  const [values, setValues] = useState<AddressValues | null>(null);
  const [problems, setProblems] = useState<AddressProblems>({});
  const { state, run, again, reset } = useMutation(port.setCollectionAddress, () => {
    setValues(null);
    workflow.collectionMoved();
  });
  const isStale = state.kind === "failed" && state.failure.problem.code === "stale_version";
  const isUnknown = state.kind === "failed" && !state.failure.isRefusal;
  const { reload } = known;
  useEffect(() => {
    if (isStale) reload();
  }, [isStale, reload]);
  return {
    values,
    problems,
    isStale,
    hasFailed: state.kind === "failed",
    isUnknown,
    isSaving: state.kind === "running",
    open: () => {
      reset();
      setProblems({});
      setValues(
        collection
          ? { area: collection.area, text: collection.text, landmark: collection.landmark ?? "" }
          : empty,
      );
    },
    close: () => {
      setValues(null);
      // Only the server can say whether it was saved.
      if (isUnknown) reload();
    },
    change: (more: Partial<AddressValues>) => {
      setValues((before) => before && { ...before, ...more });
      setProblems((before) =>
        Object.fromEntries(Object.entries(before).filter(([name]) => !(name in more))),
      );
    },
    save: () => {
      if (isUnknown) return void again();
      if (!values) return;
      const found = addressProblems(values, rules);
      setProblems(found);
      if (Object.keys(found).length > 0) return;
      void run({
        version: collection?.version ?? 0,
        area: listedArea(values.area, rules),
        text: values.text.trim(),
        landmark: values.landmark.trim() || null,
      });
    },
  };
}
