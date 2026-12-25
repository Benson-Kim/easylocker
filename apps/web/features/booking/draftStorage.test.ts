import { beforeEach, describe, expect, test, vi } from "vitest";

import { afterRefusal, draftState, isKeySpent, newDraft } from "./drafts";
import { deviceDrafts } from "./draftStorage";
import { DRAFT_LIFE_MS, keptForm, UNFINISHED_LIFE_MS } from "./keeping";
import { bookingRequest } from "./model";
import { doorForm, fakeStorage, quoteOf } from "./testing";

let made = 0;
let now = 10;
const clock = () => now;
const newKey = () => `key-${(made += 1)}`;
/** As it comes back from the device. */
const draft = () => newDraft(newKey, 1, keptForm(doorForm));
function optionOf() {
  const [option] = quoteOf().options;
  if (!option) throw new Error("the sample quote has no option");
  return option;
}
const owner = { personId: "p", organisationId: "o" };
const elsewhere = { personId: "p", organisationId: "other" };
const stranger = { personId: "p2", organisationId: "o" };

beforeEach(() => {
  now = 10;
});

describe("drafts on this device", () => {
  test("what a person has to vouch for each time is not kept", () => {
    const storage = fakeStorage();
    const store = deviceDrafts(() => storage, new EventTarget(), clock);
    const mine = newDraft(newKey, 1, doorForm);
    store.save(owner, mine);
    store.keepUnfinished(owner, { draft: mine, step: "parcel", changedAt: now });
    const asked = { phoneAgain: "", refusedGoods: null, acceptsRule: false };
    expect(store.list(owner)[0]?.form).toEqual({ ...doorForm, ...asked });
    expect(store.unfinished(owner)?.draft.form).toEqual({ ...doorForm, ...asked });
    expect(JSON.stringify([storage.getItem("booking-drafts:1:p:o"), storage])).not.toContain(
      "listVersion",
    );
  });

  test("unfinished work lasts a day after the last change, and a draft seven", () => {
    now = 1_000;
    const store = deviceDrafts(() => shared, new EventTarget(), clock);
    const shared = fakeStorage();
    const mine = { ...draft(), savedAt: now };
    store.save(owner, mine);
    store.keepUnfinished(owner, { draft: draft(), step: "parcel", changedAt: now });
    now += UNFINISHED_LIFE_MS - 1;
    expect(store.unfinished(owner)).not.toBeNull();
    now += 1;
    expect(store.unfinished(owner)).toBeNull();
    expect(store.list(owner)).toHaveLength(1);
    now = 1_000 + DRAFT_LIFE_MS - 1;
    expect(store.list(owner)).toHaveLength(1);
    now += 1;
    expect(store.list(owner)).toEqual([]);
    expect(shared.length).toBe(2);
    store.tidy();
    expect(shared.length).toBe(0);
  });

  test("one that was sent stays until the outcome is known, however old it is", () => {
    now = 1_000;
    const storage = fakeStorage();
    const store = deviceDrafts(() => storage, new EventTarget(), clock);
    const request = bookingRequest(doorForm, optionOf(), "address", { payOnDelivery: true });
    const typed = { ...draft(), savedAt: now };
    const sent = { ...typed, attempt: { request, confirmedAt: now } };
    store.save(owner, sent);
    store.keepUnfinished(owner, { draft: typed, step: "review", changedAt: now });
    now += 30 * DRAFT_LIFE_MS;
    store.tidy();
    expect(store.list(owner)).toEqual([sent]);
    expect(store.unfinished(owner)?.draft.id).toBe(sent.id);
    expect(store.holdings("p")).toEqual({ drafts: 1, unanswered: 1, unfinished: 0 });
  });

  test("a clock that was ahead starts the day again instead of keeping it for ever", () => {
    now = 1_000;
    const storage = fakeStorage();
    const store = deviceDrafts(() => storage, new EventTarget(), clock);
    store.keepUnfinished(owner, { draft: draft(), step: "parcel", changedAt: now * 1_000_000 });
    expect(store.unfinished(owner)?.changedAt).toBe(now);
    now += UNFINISHED_LIFE_MS;
    expect(store.unfinished(owner)).toBeNull();
  });

  test("someone else signing in ends unfinished work, and leaves the drafts alone", () => {
    const store = deviceDrafts(() => shared, new EventTarget(), clock);
    const shared = fakeStorage();
    const half = { draft: draft(), step: "parcel", changedAt: now } as const;
    for (const one of [owner, stranger]) {
      store.keepUnfinished(one, half);
      store.save(one, { ...draft(), savedAt: now });
    }
    store.arrive("p2");
    expect(store.unfinished(owner)).toBeNull();
    expect(store.unfinished(stranger)).not.toBeNull();
    expect(store.list(owner)).toHaveLength(1);
    expect(store.holdings("p2")).toEqual({ drafts: 1, unanswered: 0, unfinished: 1 });
  });

  test("survive a new page and belong to one person in one organisation", () => {
    const storage = fakeStorage();
    const mine = draft();
    expect(deviceDrafts(() => storage, new EventTarget(), clock).save(owner, mine)).toBe(true);
    const later = deviceDrafts(() => storage, new EventTarget(), clock);
    expect(later.list(owner)).toEqual([mine]);
    expect(later.list(elsewhere)).toEqual([]);
    expect(later.list(stranger)).toEqual([]);
    expect(later.countElsewhere(elsewhere)).toBe(1);
  });

  test("a draft of an older page is kept, with the newer questions still open", () => {
    const storage = fakeStorage();
    const { refusedGoods, isDroppedOff, dropOff, ...older } = doorForm;
    expect([refusedGoods, isDroppedOff, dropOff]).not.toContain(undefined);
    storage.setItem("booking-drafts:1:p:o", JSON.stringify([{ ...draft(), form: older }]));
    const [found] = deviceDrafts(() => storage, new EventTarget(), clock).list(owner);
    expect(found?.form).toEqual(keptForm(doorForm));
  });

  test("a draft of an older page has its choices back as choices, not as measurements", () => {
    const storage = fakeStorage();
    const { sizePreset, weightBand, ...older } = doorForm;
    expect([sizePreset, weightBand]).toEqual([null, null]);
    const measured = { lengthCm: "55", widthCm: "35", heightCm: "16", weightKg: "5" };
    const form = { ...older, ...measured };
    storage.setItem("booking-drafts:1:p:o", JSON.stringify([{ ...draft(), form }]));
    const [found] = deviceDrafts(() => storage, new EventTarget(), clock).list(owner);
    expect(found?.form).toMatchObject({ sizePreset: "medium", weightBand: 5, lengthCm: "" });
  });

  test("signing out removes one person's drafts everywhere and nobody else's", () => {
    const store = deviceDrafts(() => fakeStorage(), new EventTarget(), clock);
    const shared = fakeStorage();
    const both = deviceDrafts(() => shared, new EventTarget(), clock);
    for (const one of [owner, elsewhere, stranger]) both.save(one, draft());
    both.removeAllOf("p");
    expect([owner, elsewhere, stranger].map((one) => both.list(one).length)).toEqual([0, 0, 1]);
    expect(store.list(owner)).toEqual([]);
  });

  test.each(["nonsense", '{"a":1}', '[{"id":1}]', "[null]"])(
    "a damaged entry %j is left out",
    (text) => {
      const storage = fakeStorage();
      storage.setItem("booking-drafts:1:p:o", text);
      expect(deviceDrafts(() => storage, new EventTarget(), clock).list(owner)).toEqual([]);
    },
  );

  test("a browser that keeps nothing still holds the draft while the page is open", () => {
    const store = deviceDrafts(
      () => {
        throw new DOMException("no storage", "SecurityError");
      },
      new EventTarget(),
      clock,
    );
    const mine = draft();
    expect(store.save(owner, mine)).toBe(false);
    expect(store.list(owner)).toEqual([mine]);
    store.removeAllOf("p");
    expect(store.list(owner)).toEqual([]);
  });

  test("unfinished work has a place of its own, and is never one of the drafts", () => {
    const storage = fakeStorage();
    const store = deviceDrafts(() => storage, new EventTarget(), clock);
    const half = { draft: draft(), step: "parcel", changedAt: 4 } as const;
    expect(store.keepUnfinished(owner, half)).toBe(true);
    const later = deviceDrafts(() => storage, new EventTarget(), clock);
    expect(later.unfinished(owner)).toEqual(half);
    expect(later.list(owner)).toEqual([]);
    expect(later.countElsewhere(elsewhere)).toBe(0);
    expect([elsewhere, stranger].map((one) => later.unfinished(one))).toEqual([null, null]);
    later.dropUnfinished(owner, "another");
    expect(later.unfinished(owner)).toEqual(half);
    later.remove(owner, half.draft.id);
    expect(later.unfinished(owner)).toBeNull();
    expect(storage.length).toBe(0);
  });

  test("signing out removes unfinished work too, but only of that person", () => {
    const store = deviceDrafts(fakeStorage, new EventTarget(), clock);
    const shared = fakeStorage();
    const both = deviceDrafts(() => shared, new EventTarget(), clock);
    const half = { draft: draft(), step: "parcel", changedAt: 4 } as const;
    for (const one of [owner, elsewhere, stranger]) both.keepUnfinished(one, half);
    both.removeAllOf("p");
    expect([owner, elsewhere, stranger].map((one) => both.unfinished(one) !== null)).toEqual([
      false,
      false,
      true,
    ]);
    expect(store.unfinished(owner)).toBeNull();
  });

  test.each(["nonsense", "[]", '{"draft":{},"step":"parcel","changedAt":1}'])(
    "damaged unfinished work %j is left out",
    (text) => {
      const storage = fakeStorage();
      storage.setItem("booking-unfinished:1:p:o", text);
      expect(deviceDrafts(() => storage, new EventTarget(), clock).unfinished(owner)).toBeNull();
    },
  );

  test("a browser that keeps nothing holds unfinished work while the page is open", () => {
    const store = deviceDrafts(
      () => {
        throw new DOMException("no storage", "SecurityError");
      },
      new EventTarget(),
      clock,
    );
    const half = { draft: draft(), step: "parcel", changedAt: 4 } as const;
    expect(store.keepUnfinished(owner, half)).toBe(false);
    expect(store.unfinished(owner)).toEqual(half);
    store.dropUnfinished(owner, half.draft.id);
    expect(store.unfinished(owner)).toBeNull();
  });

  test("a change in another tab is noticed", () => {
    const tab = new EventTarget();
    const onChange = vi.fn();
    const stop = deviceDrafts(() => fakeStorage(), tab, clock).subscribe(onChange);
    tab.dispatchEvent(new Event("storage"));
    stop();
    tab.dispatchEvent(new Event("storage"));
    expect(onChange).toHaveBeenCalledTimes(1);
  });
});

describe("the key of a draft", () => {
  const [option] = quoteOf().options;
  if (!option) throw new Error("the sample quote has no option");
  const attempt = {
    request: bookingRequest(doorForm, option, "a", { payOnDelivery: true }),
    price: option.total,
    confirmedAt: 0,
  };

  test("changes only after the server refused that very booking", () => {
    const sent = { ...draft(), attempt };
    expect(draftState(sent)).toBe("noReply");
    const refused = afterRefusal(sent, { code: "no_capacity", reference: null }, newKey);
    expect(draftState(refused)).toBe("refused");
    expect(refused.key).not.toBe(sent.key);
  });

  test("is not used after the server has forgotten it", () => {
    const hour = 60 * 60_000;
    const sent = { ...draft(), attempt };
    expect(isKeySpent(sent, 22 * hour)).toBe(false);
    expect(isKeySpent(sent, 24 * hour)).toBe(true);
  });
});
