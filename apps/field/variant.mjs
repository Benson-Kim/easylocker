import process from "node:process";

const asked = process.env.FIELD_VARIANT ?? "";
if (asked !== "" && asked !== "demo") throw new Error(`there is no variant called ${asked}`);

/** The app for trying out, with made-up work. It has its own id, so it never replaces the real one. */
export const isDemo = asked === "demo";
