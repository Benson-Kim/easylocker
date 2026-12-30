export interface Contact {
  /** Null until a number has been chosen. Then no page offers a call. */
  call: { phone: string; dial: string; opens: string; closes: string } | null;
  /** A menu on every phone, without data. Null while there is none, and then no page speaks of it. */
  menu: string | null;
  /** The names our messages come from. */
  senders: readonly string[];
}

/** For the demo, and for tests. The real pages ask the server. */
export const sampleContact: Contact = {
  call: { phone: "0700 000 000", dial: "+254700000000", opens: "08:00", closes: "20:00" },
  menu: null,
  senders: ["[Name]", "[Name2]"],
};

export const noContact: Contact = { call: null, menu: null, senders: [] };
