import { type DeskOptions, NOTHING_READ, type Other, WorkDesk, type WorkView } from "../app/desk";
import type { CodeEntry } from "@easylocker/rules";
import type { HolderRef } from "../offline/wire/holder";
import type { Circumstances, TakenBy } from "../offline/wire/payloads";
import type { FieldRecord, RecordableKind } from "../offline/recorder";
import type { DeviceEvent } from "../offline/wire/deviceEvent";
import type { ShownRecord } from "../screens/records";
import type { ApiClient } from "../server/apiClient";
import type { KnownParcel } from "../server/fetchCodes";
import { type Place, type PlaceState, readPlace, worksAt } from "../server/places";
import type { Person, Session } from "../server/session";
import { type Answer, answered } from "../work/answer";
import { type Book, type Custody, isBack } from "../work/parcelBook";
import { REFUSED_AT_THE_DOOR, SAYS_WHO_SERVES } from "../offline/wire/payloads";
import { inEarlierWords, REFUSED_AS } from "../work/refusals";
import type { Leaving, NotWanted, ParcelDetail, ShopPort } from "../work/shopPorts";
import { isFullCountDue, isSameDay, type ShelfToday } from "./closing";
import { type Hold, type HoldReason, Holds } from "./holds";
import { actorOf, type CheckedBy, type Duty, mustAskWho, People, rememberActor } from "./people";
import type { Pins } from "./pins";
import { EVIDENCE, NO_SHELF, type OnShelf, OUT, shelfChoices, Shelves } from "./shelves";

/** A parcel as the people at the counter need it: its number, its shelf, and what to know. */
export interface ShopParcel {
  readonly parcelId: string;
  readonly number: string | null;
  readonly shelf: string | null;
  readonly custody: Custody | null;
  /** Null while only this phone's own records speak. */
  readonly detail: ParcelDetail | null;
  /** Whether a buyer's code can be checked here. */
  readonly canHandOver: boolean;
  /** Someone has a question about it. It goes to nobody until that is decided. */
  readonly isKept: boolean;
  /** The seller may fetch it with the return code. */
  readonly goesBack: boolean;
  /** Our office stopped it. */
  readonly mustStay: boolean;
}

export interface NotFound {
  readonly parcelId: string;
  readonly atMs: number;
  readonly reference: string | null;
}

interface Days {
  readonly lastFullCountMs: number | null;
  readonly closedMs: number | null;
}

/** Every shelf, and which of them today had something to do with. */
export interface TonightPlan {
  readonly isFull: boolean;
  readonly shelves: readonly ShelfToday[];
}

export interface ShopView extends WorkView {
  readonly here: readonly ShopParcel[];
  /** A code for them is on this phone and nobody has taken them in on it. */
  readonly expected: readonly ShopParcel[];
  readonly refused: readonly Custody[];
  readonly stillHere: readonly Custody[];
  readonly unconfirmed: readonly { readonly custody: Custody }[];
  readonly givenToday: readonly Custody[];
  readonly place: Answer<PlaceState> | null;
  readonly details: Answer<readonly ParcelDetail[]> | null;
  readonly leaving: Answer<readonly Leaving[]> | null;
  readonly holds: readonly Hold[];
  readonly notFound: readonly NotFound[];
  readonly shelfNames: readonly string[];
  readonly people: readonly Person[];
  readonly duty: Duty | null;
  readonly days: Days;
}

const NO_DAYS: Days = { lastFullCountMs: null, closedMs: null };
const NOTHING_YET: ShopView = {
  ...NOTHING_READ,
  here: [],
  expected: [],
  refused: [],
  stillHere: [],
  unconfirmed: [],
  givenToday: [],
  place: null,
  details: null,
  leaving: null,
  holds: [],
  notFound: [],
  shelfNames: [],
  people: [],
  duty: null,
  days: NO_DAYS,
};

const DETAILS = "shop_details";
const PLACE_STATE = "shop_place";
const NOT_FOUND = "shop_not_found";
const DAYS = "shop_days";

type Kept<Value> = Extract<Answer<Value>, { readonly state: "OK" }>;

export interface ShopDeskOptions extends DeskOptions {
  readonly place: Place;
  readonly session: Session;
  readonly api: ApiClient;
  readonly pins: Pins;
}

/** One shop's phone. The shop holds the parcels, and each record remembers whose press made it. */
export class ShopDesk extends WorkDesk<ShopView> {
  readonly place: Place;
  readonly counter: ShopPort;
  private readonly people: People;
  private readonly shelves: Shelves;
  private readonly holds: Holds;
  private onShelf: ReadonlyMap<string, OnShelf> = new Map();

  constructor(private readonly shop: ShopDeskOptions) {
    super(shop, { kind: "LOCATION", id: shop.place.id }, NOTHING_YET);
    this.place = shop.place;
    this.counter = shop.server.shop ?? shop.shopServer(shop.place.id);
    this.people = new People(shop.records);
    this.shelves = new Shelves(shop.records);
    this.holds = new Holds(shop.records);
  }

  // Who is at the counter

  mustAskWho(): boolean {
    return mustAskWho(this.view.duty, this.shop.clock.nowMs());
  }

  get pins(): Pins {
    return this.shop.pins;
  }

  /** One person alone has nobody to be told apart from. */
  get asksForPins(): boolean {
    return this.view.people.length > 1;
  }

  /** To somebody without a number, once a day, and only while one can be made. */
  async offersPin(person: Person): Promise<boolean> {
    const now = this.shop.clock.nowMs();
    if (!this.shop.phone.isOnline() || (await this.people.isPinOffered(person.id, now))) {
      return false;
    }
    await this.people.pinOffered(person.id, now);
    return true;
  }

  /** Who can clear somebody's forgotten number here, without network. */
  async clearerFor(person: Person): Promise<Person | null> {
    const keeper = await this.people.keeper();
    if (keeper === null || keeper.id === person.id) return null;
    return (await this.pins.has(keeper.id)) ? keeper : null;
  }

  async serve(person: Person, checkedBy: CheckedBy = null): Promise<void> {
    await this.shop.session.become(person);
    const now = this.shop.clock.nowMs();
    const { duty } = this.view;
    const isSame =
      duty?.kind === "SERVING" && duty.person.id === person.id && isSameDay(duty.sinceMs, now);
    const sinceMs = isSame ? duty.sinceMs : now;
    await this.people.setDuty({ kind: "SERVING", person, sinceMs, lastActMs: now, checkedBy });
    await this.refresh();
    await this.tellDuty();
  }

  /**
   * One record for each change, in front of whatever this person records. It is made late when the
   * server said only later that it reads it, and a phone that cannot write it goes on working.
   */
  private async tellDuty(): Promise<void> {
    const { duty } = this.view;
    if (duty?.kind !== "SERVING" || duty.isTold) return;
    if (!(await this.core.serverReads(SAYS_WHO_SERVES))) return;
    const { person, checkedBy = null } = duty;
    await super.record({
      kind: "ON_DUTY",
      payload: { person_id: person.id, checked_by: checkedBy },
      idempotencyKey: this.newKey(),
    });
    await this.people.setDuty({ ...duty, isTold: true });
    await this.refresh();
  }

  private async tellNobody(): Promise<void> {
    const { duty } = this.view;
    if (duty?.kind !== "SERVING" || !duty.isTold) return;
    const payload = { person_id: null, checked_by: null };
    await super.record({ kind: "ON_DUTY", payload, idempotencyKey: this.newKey() });
  }

  async watch(): Promise<void> {
    await this.tellNobody();
    const now = this.shop.clock.nowMs();
    await this.people.setDuty({ kind: "WATCHING", sinceMs: now, lastActMs: now });
    await this.refresh();
  }

  async nobody(): Promise<void> {
    await this.tellNobody();
    await this.people.setDuty(null);
    await this.refresh();
  }

  /** After a sign-in on this phone. The server says whether they work here. */
  async welcome(): Promise<"WELCOME" | "NOT_HERE" | "NO_NETWORK"> {
    const person = await this.shop.session.person();
    if (person === null) return "NOT_HERE";
    const answer = await worksAt(this.shop.api, this.place.id, this.shop.clock.nowMs());
    if (answer.state === "NO_NETWORK") return "NO_NETWORK";
    if (answer.state !== "OK" || person.role !== "SHOP") {
      await this.shop.session.signOut(this.newKey());
      return "NOT_HERE";
    }
    await this.people.know(person);
    await this.serve(person, "SIGN_IN");
    return "WELCOME";
  }

  /** Takes the person on duty off this phone. Their name stays on what they recorded. */
  async leavePhone(): Promise<void> {
    const person = this.actor;
    if (person === null) return;
    await this.shop.session.signOut(this.newKey());
    await this.people.forget(person.id);
    await this.pins.forget(person.id);
    await this.nobody();
  }

  /** Whose press made a record of this phone. */
  async nameOn(sequence: number): Promise<string | null> {
    const [kept] = await this.core.log.after(sequence - 1, 1);
    if (kept?.event.sequence !== sequence) return null;
    return (await actorOf(this.shop.records, kept.event.idempotency_key))?.name ?? null;
  }

  /** Whether a buyer can still come for it with a code. */
  isAwaited(parcelId: string): boolean {
    return this.grantFor(parcelId, "HANDOVER") !== null && !this.isRefusedHere(parcelId);
  }

  private isRefusedHere(parcelId: string): boolean {
    return this.shelfOf(parcelId) === OUT;
  }

  /** Keeps the name while somebody uses the phone. It never brings back one that has to be asked. */
  touch(): void {
    const { duty } = this.view;
    if (duty === null || this.mustAskWho()) return;
    const next: Duty = { ...duty, lastActMs: this.shop.clock.nowMs() };
    this.update({ duty: next });
    void this.people.setDuty(next).catch(() => undefined);
  }

  private get actor(): Person | null {
    const { duty } = this.view;
    return duty?.kind === "SERVING" ? duty.person : null;
  }

  /** Written first: a name without a record does no harm, a record without a name would. */
  private async sign(key: string): Promise<void> {
    const person = this.actor;
    if (person === null) throw new Error("nobody is on duty");
    await this.tellDuty();
    await rememberActor(this.shop.records, { key, personId: person.id, name: person.name });
    this.touch();
  }

  override async record<Kind extends RecordableKind>(
    entry: FieldRecord<Kind>,
  ): Promise<DeviceEvent> {
    if (entry.kind !== "HEARTBEAT") await this.sign(entry.idempotencyKey);
    return super.record(entry);
  }

  override async check(
    grantId: string,
    entry: CodeEntry,
    idempotencyKey: string,
    circumstances: Circumstances,
    takenBy: TakenBy | null = null,
  ) {
    await this.sign(idempotencyKey);
    return super.check(grantId, entry, idempotencyKey, circumstances, takenBy);
  }

  // Parcels that come and go

  override async giveTo(parcel: KnownParcel, other: Other, key: string): Promise<void> {
    await super.giveTo(parcel, other, key);
    await this.leaves(parcel.parcelId);
    await this.refresh();
  }

  private async leaves(parcelId: string): Promise<void> {
    await this.shelves.leave(parcelId, this.shop.clock.nowMs());
    await this.holds.end(parcelId);
  }

  override async putBack(parcelId: string, key: string): Promise<void> {
    await super.putBack(parcelId, key);
    await this.shelve([parcelId], EVIDENCE);
  }

  override async gave(parcelId: string): Promise<void> {
    await this.leaves(parcelId);
    await super.gave(parcelId);
  }

  async shelve(parcelIds: readonly string[], shelf: string): Promise<void> {
    const by = this.actor?.name ?? null;
    const now = this.shop.clock.nowMs();
    await this.shelves.put(parcelIds, shelf, now, by, () => this.newKey());
    await this.refresh();
    void this.sendShelves();
  }

  /**
   * The server takes a shelf only once it knows that the parcel is here, so this is tried again
   * after each time that records were sent.
   */
  private async sendShelves(): Promise<void> {
    if (!this.shop.phone.isOnline()) return;
    for (const { parcelId, shelf, unsentKey: key } of (await this.shelves.all()).values()) {
      if (key === undefined) continue;
      const name = shelf === OUT || shelf === EVIDENCE || shelf === NO_SHELF ? null : shelf;
      const answer = await this.counter.shelve(parcelId, name, key).catch(() => null);
      if (answer?.state === "OK") await this.shelves.sent(parcelId, key).catch(() => undefined);
      else if (answer?.state === "NO_NETWORK" || answer?.state === "NOT_AVAILABLE") return;
    }
  }

  /** The buyer saw it and does not want it. An earlier server knows only that they refused. */
  async refused(parcelId: string, said: NotWanted, idempotencyKey: string): Promise<void> {
    if (await this.core.serverReads(REFUSED_AT_THE_DOOR)) {
      const payload = { parcel_id: parcelId, reason: REFUSED_AS[said], visit: null };
      await this.record({ kind: "RECIPIENT_REFUSED", payload, idempotencyKey });
      return;
    }
    if (await this.core.serverReads("RECIPIENT_REFUSED")) {
      const payload = { parcel_id: parcelId, reason: inEarlierWords(said) };
      await this.record({ kind: "RECIPIENT_REFUSED", payload, idempotencyKey });
      return;
    }
    const leg_id = this.grantFor(parcelId, "HANDOVER")?.leg_id ?? null;
    const payload = { parcel_id: parcelId, leg_id, reason: "REFUSED" } as const;
    await this.record({ kind: "ATTEMPT_FAILED", payload, idempotencyKey });
  }

  async hold(parcelId: string, why: HoldReason): Promise<void> {
    const sinceMs = this.shop.clock.nowMs();
    await this.holds.put({ parcelId, why, sinceMs, by: this.actor?.name ?? null });
    await this.refresh();
  }

  async endHold(parcelId: string): Promise<void> {
    await this.holds.end(parcelId);
    await this.refresh();
  }

  /** Kept here first. The answer is the number of the search, or null while nobody was told. */
  async sayNotFound(parcelId: string): Promise<string | null> {
    const key = this.newKey();
    await this.keepNotFound({ parcelId, atMs: this.shop.clock.nowMs(), reference: null });
    const answer = await this.counter.notFound(parcelId, key).catch(() => null);
    if (answer?.state !== "OK") return null;
    const atMs = this.shop.clock.nowMs();
    await this.keepNotFound({ parcelId, atMs, reference: answer.value }).catch(() => undefined);
    return answer.value;
  }

  private async keepNotFound(found: NotFound): Promise<void> {
    const others = this.view.notFound.filter((one) => one.parcelId !== found.parcelId);
    await this.shop.records.write("app_state", NOT_FOUND, { list: [...others, found] });
    await this.refresh();
  }

  async sayFound(parcelId: string): Promise<void> {
    const list = this.view.notFound.filter((one) => one.parcelId !== parcelId);
    await this.shop.records.write("app_state", NOT_FOUND, { list });
    await this.refresh();
    void this.counter.found(parcelId, this.newKey()).catch(() => undefined);
  }

  parcel(parcelId: string): ShopParcel | null {
    const { here, expected } = this.view;
    return [...here, ...expected].find((one) => one.parcelId === parcelId) ?? null;
  }

  shelfOf(parcelId: string): string | null {
    const mine = this.onShelf.get(parcelId);
    const isApart = mine?.shelf === EVIDENCE || mine?.shelf === OUT;
    if (mine !== undefined && (mine.unsentKey !== undefined || isApart)) return mine.shelf;
    return this.detailOf(parcelId)?.shelf ?? mine?.shelf ?? null;
  }

  // The end of the day

  async tonight(): Promise<TonightPlan> {
    const now = this.shop.clock.nowMs();
    const { here, unconfirmed, refused, notFound, days, givenToday } = this.view;
    const doubtful = new Set([...refused, ...notFound].map(({ parcelId }) => parcelId));
    const left = [...givenToday, ...unconfirmed.map(({ custody }) => custody)].filter(
      ({ release }) => release !== null && isSameDay(release.atMs, now),
    );
    const cameToday = here.filter(
      ({ custody }) => custody !== null && isSameDay(custody.takenAtMs, now),
    );
    const names = here.map(({ shelf }) => shelf ?? NO_SHELF);
    const emptied = await this.shelves.leftOn(now);
    const shelves = [...new Set([...names, ...emptied])].sort().map((shelf): ShelfToday => {
      const on = here.filter((one) => (one.shelf ?? NO_SHELF) === shelf);
      const isMovedToday = ({ parcelId, custody }: ShopParcel) =>
        isSameDay(this.onShelf.get(parcelId)?.atMs ?? custody?.takenAtMs ?? 0, now);
      return {
        shelf,
        parcelIds: on.map(({ parcelId }) => parcelId),
        hasMoved: emptied.includes(shelf) || on.some(isMovedToday),
        isInDoubt: on.some(({ parcelId }) => doubtful.has(parcelId)),
      };
    });
    const firstParcelMs = here.reduce<number | null>(
      (first, { custody }) =>
        custody === null ? first : Math.min(first ?? custody.takenAtMs, custody.takenAtMs),
      null,
    );
    const isFull = isFullCountDue(
      {
        lastFullCountMs: days.lastFullCountMs,
        firstParcelMs,
        movementsToday: cameToday.length + left.length,
      },
      now,
    );
    return { isFull, shelves };
  }

  async closeDay(isFullCount: boolean): Promise<void> {
    const now = this.shop.clock.nowMs();
    const { days } = this.view;
    const next: Days = {
      lastFullCountMs: isFullCount ? now : days.lastFullCountMs,
      closedMs: now,
    };
    await this.shop.records.write("app_state", DAYS, next);
    await this.refresh();
  }

  // Reading

  protected async readOwn(book: Book): Promise<Partial<ShopView>> {
    const { records, clock } = this.shop;
    const now = clock.nowMs();
    this.onShelf = await this.shelves.all();
    const released = [...book.given, ...book.unconfirmed];
    const lists = {
      refused: book.refused,
      stillHere: book.stillHere,
      unconfirmed: book.unconfirmed.map((custody) => ({ custody })),
      toGive: book.toGive.map((custody) => ({ custody })),
      held: book.held.map((custody) => ({ custody })),
      givenToday: released.filter(
        ({ release }) => release !== null && isSameDay(release.atMs, now),
      ),
    };
    const here = book.held.map((custody) => this.parcelOf(custody.parcelId, custody));
    const taken = new Set([...book.held, ...released, ...book.toGive].map((one) => one.parcelId));
    const comes = new Set(
      this.view.grants
        .filter(({ purpose, from_holder }) => purpose === "HANDOVER" && this.isMe(from_holder))
        .map(({ parcel_id }) => parcel_id),
    );
    for (const { parcelId } of this.detailList()) comes.add(parcelId);
    const kept = await records.read<{ list: readonly NotFound[] }>("app_state", NOT_FOUND);
    return {
      ...lists,
      here,
      expected: [...comes]
        .filter((parcelId) => !taken.has(parcelId))
        .map((parcelId) => this.parcelOf(parcelId, null)),
      holds: await this.holds.all(),
      notFound: kept?.list ?? [],
      shelfNames: shelfChoices(this.onShelf.values()),
      people: await this.knownPeople(),
      duty: await this.people.duty(),
      days: (await records.read<Days>("app_state", DAYS)) ?? NO_DAYS,
    };
  }

  /** Whoever paired the phone has just signed in on it. They still tap their name to serve. */
  private async knownPeople(): Promise<readonly Person[]> {
    const people = await this.people.all();
    if (people.length > 0) return people;
    const person = await this.shop.session.person();
    if (person?.role !== "SHOP") return people;
    await this.people.know(person);
    return [person];
  }

  protected async loadOwn(): Promise<void> {
    const { api, clock } = this.shop;
    await this.sendShelves().catch(() => undefined);
    const [place, details, leaving] = await Promise.all([
      this.orKept(readPlace(api, this.place.id, clock.nowMs()), PLACE_STATE),
      this.orKept(this.counter.parcels(), DETAILS),
      this.counter.leaving().catch(() => ({ state: "UNKNOWN" }) as const),
    ]);
    this.update({ place, details, leaving });
    await this.learn(this.detailList()).catch(() => undefined);
  }

  protected personOf(parcelId: string): string | null {
    return this.detailOf(parcelId)?.person ?? null;
  }

  protected listedNumbers(): readonly KnownParcel[] {
    return this.detailList();
  }

  protected override async shown(
    line: Omit<ShownRecord, "number" | "person">,
  ): Promise<ShownRecord> {
    const by = await actorOf(this.shop.records, line.event.idempotency_key);
    return { ...(await super.shown(line)), by: by?.name ?? null };
  }

  /** With no network the last answer stays, with its time. */
  private async orKept<Value>(asked: Promise<Answer<Value>>, name: string): Promise<Answer<Value>> {
    const { records } = this.shop;
    const answer = await asked.catch((): Answer<Value> => ({ state: "UNKNOWN" }));
    if (answer.state === "OK") {
      await records.write("app_state", name, answer).catch(() => undefined);
      return answer;
    }
    if (answer.state !== "NO_NETWORK") return answer;
    const kept = await records.read<Kept<Value>>("app_state", name).catch(() => null);
    return kept === null ? answer : answered(kept.value, kept.asOfMs);
  }

  private parcelOf(parcelId: string, custody: Custody | null): ShopParcel {
    const grantOf = (purpose: string) =>
      this.view.grants.some(
        (grant) =>
          grant.parcel_id === parcelId && grant.purpose === purpose && this.isMe(grant.from_holder),
      );
    return {
      parcelId,
      custody,
      number: this.numberOf(parcelId),
      shelf: this.shelfOf(parcelId),
      detail: this.detailOf(parcelId),
      isKept: isBack(custody) || (this.detailOf(parcelId)?.isKeptAsEvidence ?? false),
      canHandOver: grantOf("HANDOVER"),
      goesBack: grantOf("RETURN"),
      mustStay: this.view.mustStay.has(parcelId),
    };
  }

  private isMe(holder: HolderRef): boolean {
    return holder.kind === this.me.kind && holder.id === this.me.id;
  }

  private detailList(): readonly ParcelDetail[] {
    const { details } = this.view;
    return details?.state === "OK" ? details.value : [];
  }

  /** What the server said about a parcel, also while it is on its way out of the door. */
  detailOf(parcelId: string): ParcelDetail | null {
    return this.detailList().find((one) => one.parcelId === parcelId) ?? null;
  }
}
