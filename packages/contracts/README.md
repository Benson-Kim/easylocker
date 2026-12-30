# Contracts

What the API promises its clients, in TypeScript. Web and mobile import from `@easylocker/contracts` and never write request or response types by hand.

| Path | Source |
|---|---|
| `openapi.json` | Written by `apps/api/app/export_openapi.py`. Do not edit |
| `src/generated/types.gen.ts` | Generated from `openapi.json`. Do not edit |
| `src/generated/refusals.gen.ts` | Every code of a refusal, read from the server's source. Do not edit |
| `src/problem.ts` | Written by hand: `parseProblem`, the one place an API error body is read |

## Commands

- `make contracts` regenerates both files. Run it after any change to a route, a request or response model, or the FastAPI version, and commit the result with the change.
- `make contracts-check` regenerates into a temporary folder and fails, naming the files, when the committed ones differ. `make check` runs it.

Both need `make install` first. Neither starts a server, reads settings or opens a database connection, so `app.main` must stay importable without any of those.

On a merge conflict in either generated file, resolve the API code first, then run `make contracts`.

## Using the types

Each model is exported under its own name. Each route is a namespace under the first part of its path:

```ts
import type { Health } from "@easylocker/contracts";

type Liveness = Health.LiveHealthLiveGet.ResponseBody;
```

`Answers` and `Questions` have the same types by method and path, so a client can take the address and get the body with it. A wrong path does not compile:

```ts
import type { Answers, Questions } from "@easylocker/contracts";

type Grants = Answers["POST /device-grants"];
type Shelf = Questions["PUT /locations/{locationId}/parcels/{parcelId}/shelf"];
```

Import generated names with `import type`; there is no runtime code behind them.

## Reading errors

```ts
const problem = parseProblem({
  status: response.status,
  bodyText: await response.text(),
  requestId: response.headers.get("X-Request-Id"),
});
```

`problem.code` is one of the codes that the server's source holds, so a comparison with any other word does not compile. A released app may still meet a code that is newer than itself: say then that it failed, with the reference, and never that it worked.

`parseProblem` never throws. It expects `{ error: { code, message, reference, fields } }`, where `fields` is a list of `{ location, kind, message }` and may be absent.

- `recognised` is false when the body is anything else, such as a gateway or captive portal page. The status alone then proves nothing about the API, so an offline client must not treat it as a refusal.
- `reference` falls back to the request id header, and is null when neither can be quoted. The API's placeholder `unknown` counts as missing.
- Malformed entries in `fields` are dropped; the rest are kept.
- FastAPI's default `{ "detail": ... }` body is not recognised.

## Why swagger-typescript-api

Compared on 2026-12-24, latest stable releases, installed with scripts off:

| | swagger-typescript-api 13.15.0 | @hey-api/openapi-ts 0.99.0 | openapi-typescript 7.13.0 | orval 8.55.0 |
|---|---|---|---|---|
| Install scripts | None | None | Not installed | Not tried |
| Types only | Yes, with `generateClient: false` | Yes | Yes | Built around clients |
| TypeScript 6.0 | Depends on ^6.0.3 | Accepted | Refused: peer is ^5 | Not tried |
| Node | >=20 | >=22.18 | Not declared | >=22.19 |
| Last stable release | November 2026 | June 2026 | February 2026 | December 2026 |
| Open advisories added | None | 2 critical, 3 high, 1 moderate | Not checked | Not checked |

`@hey-api/openapi-ts` also types error responses per route, but it pins versions of `cross-spawn`, `js-yaml` and `semver` with open advisories.

Two things to know about the choice:

- It depends on `swagger-schema-official` 2.0.0-bab6bed, a version with a pre-release tag. That package has no other current release.
- Route namespaces cover the success response only. Errors go through `parseProblem`.

Enums are generated as unions, because the default writes runtime code.
