import { awayPage, NONCE_LATER } from "./page";

interface Happening extends Event {
  waitUntil: (work: Promise<unknown>) => void;
}
export interface Asked extends Happening {
  request: Request;
  preloadResponse?: Promise<Response | undefined>;
  respondWith: (answer: Promise<Response>) => void;
}
export interface Worker {
  addEventListener: (type: string, listener: (event: never) => void) => void;
  skipWaiting: () => Promise<void>;
  clients: { claim: () => Promise<void> };
  registration: {
    navigationPreload?: { enable: () => Promise<void> };
    unregister: () => Promise<boolean>;
  };
}

/**
 * Shows our own page when a page of ours cannot be reached. The browser runs it as it stands, so it
 * uses nothing from outside itself. It stores nothing at all: phones are shared, and what a cache
 * holds outlives signing out. It sees no call to the API and no form that is sent.
 */
function standIn(worker: Worker, page: string, nonceLater: string): void {
  worker.addEventListener("install", () => void worker.skipWaiting());
  worker.addEventListener("activate", (event: Happening) => {
    const { navigationPreload } = worker.registration;
    event.waitUntil(Promise.all([navigationPreload?.enable(), worker.clients.claim()]));
  });

  const ourPage = () => {
    const nonce = crypto.randomUUID();
    const policy = [
      "default-src 'none'",
      `style-src 'nonce-${nonce}'`,
      `script-src 'nonce-${nonce}'`,
      "img-src data:",
      "base-uri 'none'",
      "form-action 'none'",
      "frame-ancestors 'none'",
    ];
    return new Response(page.split(nonceLater).join(nonce), {
      status: 503,
      headers: {
        "Content-Type": "text/html; charset=utf-8",
        "Content-Security-Policy": policy.join("; "),
        "Cache-Control": "no-store",
      },
    });
  };
  /** Whatever stands in front of our server answers for it when it is down. Our pages have a policy. */
  const isFromUs = ({ status, headers }: Response) =>
    status < 502 || status > 504 || headers.has("Content-Security-Policy");
  const open = async ({ request, preloadResponse }: Asked) => {
    try {
      const answer = (await preloadResponse) ?? (await fetch(request));
      return isFromUs(answer) ? answer : ourPage();
    } catch {
      return ourPage();
    }
  };
  worker.addEventListener("fetch", (event: Asked) => {
    const { mode, method } = event.request;
    if (mode === "navigate" && method === "GET") event.respondWith(open(event));
  });
}

/** Takes itself off the phone. It keeps the name of the one it replaces, or that one would stay. */
function leave(worker: Worker): void {
  worker.addEventListener("install", () => void worker.skipWaiting());
  worker.addEventListener("activate", (event: Happening) =>
    event.waitUntil(worker.registration.unregister()),
  );
}

export function workerScript(isWanted: boolean): string {
  return isWanted
    ? `(${standIn.toString()})(self, ${JSON.stringify(awayPage)}, ${JSON.stringify(NONCE_LATER)});`
    : `(${leave.toString()})(self);`;
}
