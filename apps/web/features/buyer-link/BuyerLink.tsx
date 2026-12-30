"use client";

import { BuyerLinkView } from "./BuyerLinkView";
import { type BuyerLinkOptions, useBuyerLink } from "./useBuyerLink";

export function BuyerLinkMaker(options: BuyerLinkOptions) {
  return <BuyerLinkView {...useBuyerLink(options)} />;
}
