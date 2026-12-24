import { InvalidRuleInputError } from "./errors";

export type FitProblem = "TOO_LARGE" | "TOO_HEAVY";

export interface ParcelSize {
  readonly lengthMm: number;
  readonly widthMm: number;
  readonly heightMm: number;
  readonly weightG: number;
}

function sortedSides(size: ParcelSize): number[] {
  const sides = [size.lengthMm, size.widthMm, size.heightMm];
  if (![...sides, size.weightG].every((value) => Number.isSafeInteger(value) && value > 0)) {
    throw new InvalidRuleInputError("sizes and weights must be positive whole numbers");
  }
  return sides.sort((a, b) => a - b);
}

export function fitProblems(parcel: ParcelSize, limit: ParcelSize): FitProblem[] {
  const problems: FitProblem[] = [];
  const allowed = sortedSides(limit);
  if (sortedSides(parcel).some((side, index) => side > (allowed[index] ?? 0))) {
    problems.push("TOO_LARGE");
  }
  if (parcel.weightG > limit.weightG) {
    problems.push("TOO_HEAVY");
  }
  return problems;
}

export function parcelFits(parcel: ParcelSize, limit: ParcelSize): boolean {
  return fitProblems(parcel, limit).length === 0;
}
