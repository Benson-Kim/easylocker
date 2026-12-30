import { useSyncExternalStore } from "react";

import { useWork, type WorkValue } from "../app/useWork";
import type { ShopRoute } from "./route";
import type { ShopDesk, ShopView } from "./shopDesk";

export type ShopValue = WorkValue<ShopDesk, ShopRoute>;

export const useShop = (): ShopValue => useWork<ShopDesk, ShopRoute>();

export function useCounter(): ShopView {
  const { desk } = useShop();
  return useSyncExternalStore(desk.subscribe, desk.getView);
}
