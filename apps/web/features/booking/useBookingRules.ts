"use client";

import { useCallback, useEffect, useRef } from "react";

import { type LoadState, useLoad } from "../../lib/useLoad";
import type { BookingPort, CollectionAddress, RefusedGoodsList } from "./port";

export interface KnownRules {
  areas: readonly string[] | null;
  goods: RefusedGoodsList | null;
  /** Null when the seller has none, undefined while nobody can say. */
  collection: CollectionAddress | null | undefined;
  payOnDelivery: boolean | null;
  hasFailed: boolean;
  isLoading: boolean;
  reload: () => void;
}

const valueOf = <Value>(state: LoadState<Value>) =>
  state.kind === "ready" ? state.value : undefined;

/** What the server decides about any booking of this seller. */
export function useBookingRules(port: BookingPort, online: boolean): KnownRules {
  const areas = useLoad(port.areas);
  const goods = useLoad(port.refusedGoods);
  const collection = useLoad(port.collectionAddress);
  const payment = useLoad(port.takesPayOnDelivery);

  const { reload: reloadAreas } = areas;
  const { reload: reloadGoods } = goods;
  const { reload: reloadCollection } = collection;
  const { reload: reloadPayment } = payment;
  const reload = useCallback(() => {
    reloadAreas();
    reloadGoods();
    reloadCollection();
    reloadPayment();
  }, [reloadAreas, reloadGoods, reloadCollection, reloadPayment]);

  const wasOnline = useRef(online);
  useEffect(() => {
    if (online && !wasOnline.current) reload();
    wasOnline.current = online;
  }, [online, reload]);

  return {
    areas: valueOf(areas.state) ?? null,
    goods: valueOf(goods.state) ?? null,
    collection: valueOf(collection.state),
    payOnDelivery: valueOf(payment.state) ?? null,
    hasFailed: [areas, goods, collection].some(({ state }) => state.kind === "failed"),
    isLoading: [areas, goods, collection, payment].some(({ isLoading }) => isLoading),
    reload,
  };
}
