import type { ApiClient } from "../../lib/api/client";
import type { Problem } from "../../lib/api/problem";
import type { RecipientAddress, RecipientsPort, SavedRecipient } from "./port";

const PAGE_SIZE = 25;

type RecipientDto = Awaited<ReturnType<ApiClient["recipient"]>>;
type Shown = Pick<RecipientDto, "id" | "version" | "name" | "phone" | "email" | "address">;

function savedRecipient({ id, version, name, phone, email, address }: Shown): SavedRecipient {
  return {
    id,
    version,
    name,
    phone,
    email,
    address: address && {
      area: address.area ?? "",
      text: address.text,
      landmark: address.landmark,
    },
  };
}

/** The newest copy, from the answer to a change made on an old one. */
export function recipientInClash({ clash }: Problem): SavedRecipient | null {
  if (!clash) return null;
  const values = clash.values as Partial<RecipientDto>;
  const { id, name, phone, email = null, address = null } = values;
  if (typeof id !== "string" || typeof name !== "string" || typeof phone !== "string") return null;
  return savedRecipient({ id, name, phone, email, address, version: clash.version });
}

export function recipientsAdapter(api: ApiClient): RecipientsPort {
  /** Two writes under one intent: a repeat enters the same address once and points to it once. */
  const enter = async ({ area, text, landmark }: RecipientAddress, key: string) =>
    (await api.enterAddress({ area, text, landmark }, `${key}-address`)).id;
  return {
    list: async (search, cursor, signal) => {
      const answer = await api.recipients(
        { search: search.trim() || null, cursor, limit: PAGE_SIZE },
        signal,
      );
      return {
        asOf: Date.parse(answer.as_of),
        nextCursor: answer.next_cursor,
        recipients: answer.items.map(savedRecipient),
      };
    },
    read: async (recipientId, signal) => savedRecipient(await api.recipient(recipientId, signal)),
    areas: async (signal) => (await api.areas(signal)).items.map(({ name }) => name),
    save: async ({ name, phone, email, address }, key) =>
      savedRecipient(
        await api.saveRecipient(
          {
            name,
            email,
            phone: { number: phone.number, confirmation: phone.again },
            address_id: address ? await enter(address, key) : null,
          },
          key,
        ),
      ),
    change: async ({ id, version, name, phone, email, address }, key) =>
      savedRecipient(
        await api.changeRecipient(
          id,
          {
            version,
            ...(name === undefined ? {} : { name }),
            ...(phone ? { phone: { number: phone.number, confirmation: phone.again } } : {}),
            ...(email === undefined ? {} : { email }),
            ...(address === undefined
              ? {}
              : { address_id: address ? await enter(address, key) : null }),
          },
          key,
        ),
      ),
  };
}
