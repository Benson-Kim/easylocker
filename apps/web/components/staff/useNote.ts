"use client";

import { useState } from "react";

import { type NoteProblem, noteProblem, SHORTEST_NOTE } from "./note";
import { useKept } from "./useKept";

/** Ends the name of every step that holds words somebody wrote. */
export const WRITTEN = ":text";

/** The typed reason and what is wrong with it, said only once the person has tried to use it. */
export function useNote(step: string, shortest = SHORTEST_NOTE) {
  const [value, setValue] = useKept(`${step}${WRITTEN}`, "");
  const [problem, setProblem] = useState<NoteProblem | null>(null);
  return {
    value,
    problem,
    shortest,
    onChange: (next: string) => {
      setValue(next);
      setProblem(null);
    },
    /** The reason to send, or null after saying what is missing. */
    checked: (): string | null => {
      const found = noteProblem(value, shortest);
      setProblem(found);
      return found ? null : value.trim();
    },
    clear: () => {
      setValue("");
      setProblem(null);
    },
  };
}
