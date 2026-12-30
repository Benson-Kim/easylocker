import type { FieldCore } from "../offline/fieldCore";
import { httpSyncTransport } from "../offline/adapters/httpSyncTransport";
import { signerFrom } from "../offline/crypto";
import { readLogOwner } from "../offline/eventLog";
import type { DurableStore } from "../offline/ports";
import { type FieldStart, startField } from "../offline/startField";
import { signRequest } from "../offline/wire/deviceRequest";
import { ApiClient } from "../server/apiClient";
import { askAgain } from "../server/askAgain";
import { fetchCodes } from "../server/fetchCodes";
import { handInLeft } from "../server/handInLeft";
import { RiderServer } from "../server/riderServer";
import { Session } from "../server/session";
import { ShopServer } from "../server/shopServer";
import { AppRecords } from "../work/appRecords";
import { keepingOutcomes } from "../work/outcomes";
import type { DeskOptions } from "./desk";
import type { Environment } from "./environment";

const unopened = new AppRecords({
  transaction: () => Promise.reject(new Error("the store is not open")),
});

export interface Started {
  readonly start: FieldStart;
  readonly records: AppRecords;
}

export type Services = ReturnType<typeof servicesFor>;

/** Joins the phone's own parts with the one server that this build may speak to. */
export function servicesFor(environment: Environment, address: string) {
  const { keys, signingKeys, clock, timer, random, fetch, marker, server, phone } = environment;
  const token = () => Session.tokenIn(keys, clock);
  const api = new ApiClient({ address, fetch, timer, token });
  let records: AppRecords | null = null;
  const http = httpSyncTransport({
    url: `${address}/device-events`,
    fetch,
    sign: async (body) => {
      const key = await signingKeys.find();
      return key === null ? null : signRequest("sync", body, signerFrom(key));
    },
  });
  const transport = keepingOutcomes(environment.transport ?? http, () => records);
  return {
    api,
    session: new Session(api, keys, clock),
    async start(): Promise<Started> {
      let store: DurableStore | null = null;
      const openStore = async () => {
        const opening = await environment.openStore();
        if (opening.state === "OPEN") store = opening.store;
        return opening;
      };
      const start = await startField({
        openStore,
        keys,
        signingKeys,
        marker,
        transport,
        clock,
        timer,
        random,
      });
      records = store === null ? null : new AppRecords(store);
      return { start, records: records ?? unopened };
    },
    /** What every desk needs, whoever the phone speaks for. */
    async deskOptions(core: FieldCore, kept: AppRecords): Promise<DeskOptions> {
      const owner = await kept.within(readLogOwner);
      const key = await signingKeys.find();
      if (owner === null || key === null) throw new Error("the pairing changed while starting");
      const { deviceId } = owner;
      const signer = signerFrom(key);
      return {
        core,
        deviceId,
        records: kept,
        server,
        phone,
        clock,
        shopServer: (placeId) => new ShopServer({ api, placeId, deviceId, signer, clock }),
        visitServer: new RiderServer({ api, clock }),
        fetchCodes: () => fetchCodes({ api, deviceId, signer, grants: core.grants, records: kept }),
        askAgain: (asking, isWanted) =>
          askAgain({ api, deviceId, signer, records: kept, clock, asking, isWanted }),
        handInLeft: () => handInLeft({ api, deviceId, signer, left: core.left, clock, random }),
      };
    },
  };
}
