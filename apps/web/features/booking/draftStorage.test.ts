import { describe, expect, test, vi } from "vitest";

import { afterRefusal, draftState, isKeySpent, newDraft } from "./drafts";
import { deviceDrafts } from "./draftStorage";
import { bookingRequest } from "./model";
import { doorForm, fakeStorage, quoteOf } from "./testing";

let made = 0;
const newKey = () => `key-${(made += 1)}`;
const draft = () => newDraft(newKey, 1, doorForm);
const owner = { personId: "p", organisationId: "o" };
const elsewhere = { personId: "p", organisationId: "other" };
const stranger = { personId: "p2", organisationId: "o" };

describe("drafts on this device", () => {
  test("survive a new page and belong to one person in one organisation", () => {
    const storage = fakeStorage();
    const mine = draft();
    expect(deviceDrafts(() => storage, new EventTarget()).save(owner, mine)).toBe(true);
    const later = deviceDrafts(() => storage, new EventTarget());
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
    const [found] = deviceDrafts(() => storage, new EventTarget()).list(owner);
    expect(found?.form).toEqual({ ...doorForm, refusedGoods: null });
  });

  test("signing out removes one person's drafts everywhere and nobody else's", () => {
    const store = deviceDrafts(() => fakeStorage(), new EventTarget());
    const shared = fakeStorage();
    const both = deviceDrafts(() => shared, new EventTarget());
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
      expect(deviceDrafts(() => storage, new EventTarget()).list(owner)).toEqual([]);
    },
  );

  test("a browser that keeps nothing still holds the draft while the page is open", () => {
    const store = deviceDrafts(() => {
      throw new DOMException("no storage", "SecurityError");
    }, new EventTarget());
    const mine = draft();
    expect(store.save(owner, mine)).toBe(false);
    expect(store.list(owner)).toEqual([mine]);
    store.removeAllOf("p");
    expect(store.list(owner)).toEqual([]);
  });

  test("unfinished work has a place of its own, and is never one of the drafts", () => {
    const storage = fakeStorage();
    const store = deviceDrafts(() => storage, new EventTarget());
    const half = { draft: draft(), step: "parcel", changedAt: 4 } as const;
    expect(store.keepUnfinished(owner, half)).toBe(true);
    const later = deviceDrafts(() => storage, new EventTarget());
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
    const store = deviceDrafts(fakeStorage, new EventTarget());
    const shared = fakeStorage();
    const both = deviceDrafts(() => shared, new EventTarget());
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
      expect(deviceDrafts(() => storage, new EventTarget()).unfinished(owner)).toBeNull();
    },
  );

  test("a browser that keeps nothing holds unfinished work while the page is open", () => {
    const store = deviceDrafts(() => {
      throw new DOMException("no storage", "SecurityError");
    }, new EventTarget());
    const half = { draft: draft(), step: "parcel", changedAt: 4 } as const;
    expect(store.keepUnfinished(owner, half)).toBe(false);
    expect(store.unfinished(owner)).toEqual(half);
    store.dropUnfinished(owner, half.draft.id);
    expect(store.unfinished(owner)).toBeNull();
  });

  test("a change in another tab is noticed", () => {
    const tab = new EventTarget();
    const onChange = vi.fn();
    const stop = deviceDrafts(() => fakeStorage(), tab).subscribe(onChange);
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
    request: bookingRequest(doorForm, option, "a"),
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
