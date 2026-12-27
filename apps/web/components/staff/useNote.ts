"use client";

import { useState } from "react";

import { type NoteProblem, noteProblem } from "./note";

/** The typed reason and what is wrong with it, said only once the person has tried to use it. */
export function useNote() {
  const [value, setValue] = useState("");
  const [problem, setProblem] = useState<NoteProblem | null>(null);
  return {
    value,
    problem,
    onChange: (next: string) => {
      setValue(next);
      setProblem(null);
    },
    /** The reason to send, or null after saying what is missing. */
    checked: (): string | null => {
      const found = noteProblem(value);
      setProblem(found);
      return found ? null : value.trim();
    },
    clear: () => {
      setValue("");
      setProblem(null);
    },
  };
}
