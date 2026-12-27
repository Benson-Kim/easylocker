export interface Contact {
  phone: string;
  dial: string;
  opens: string;
  closes: string;
  /** A menu on every phone, without data. Null while there is none, and then no page speaks of it. */
  menu: string | null;
  senders: readonly [string, string];
}

/** Placeholders until the owner has chosen them. These pages stay closed until then. */
export const contact: Contact = {
  phone: "0700 000 000",
  dial: "+254700000000",
  opens: "08:00",
  closes: "20:00",
  menu: null,
  senders: ["[Name]", "[Name2]"],
};
