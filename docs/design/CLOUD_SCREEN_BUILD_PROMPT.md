# Prompt for building designed screens in a cloud session

Use one cloud session per group of screens. Paste the prompt below and fill in the three bracketed parts. The session works on GitHub, so two things must be true before it starts:

1. The integration branch is pushed to GitHub. The cloud session starts from it and cannot see anything that is only on this machine.
2. The designs for the group are exported into `docs/design/canvas/` and committed on that branch. A link to the design canvas is not enough; the session reads files.

When the session finishes it pushes its own branch. The integrator fetches that branch here, merges it into the integration branch, runs the full check with the real API, and looks at the screens in a browser before accepting.

## Groups

Run them one at a time per app, in this order. Two sessions must not edit the same app at once.

| Group | App | Design prompt it was drawn from | Depends on API that exists |
|---|---|---|---|
| Seller A to C (home, parcels, booking, recipients) | `apps/web` | `SELLER_SCREENS_PROMPT.md` | Yes, mostly wired already; restyle and fill gaps |
| Operations: locations, settings, sellers, devices, custody exceptions | `apps/web` | `OPERATIONS_SCREENS_PROMPT.md` | Yes |
| Seller D and E (payment, account, team) | `apps/web` | `SELLER_SCREENS_PROMPT.md` | Team yes; payment no, build against the port with a fake |
| Carrier | `apps/web` | `CARRIER_SCREENS_PROMPT.md` | No, fake only |
| Recipient web pages | `apps/web` | `RECIPIENT_SCREENS_PROMPT.md` | No, fake only |
| Rider | `apps/field` | `RIDER_SCREENS_PROMPT.md` | Sync yes; jobs no, fake only |
| Point staff | `apps/field` | `POINT_STAFF_SCREENS_PROMPT.md` | Sync yes; the rest fake only |

## The prompt

```text
Build the [GROUP NAME] screens from the committed designs. Work only in [apps/web | apps/field].

Read first, in this order: CLAUDE.md; docs/design/DESIGN_BRIEF.md; docs/design/CANVAS_CORRECTIONS.md;
docs/design/[DESIGN PROMPT FILE] (the screen list, states and copy rules); the exported designs in
docs/design/canvas/ for this group; docs/OWNER_DECISIONS.md; and the README and existing features
of the app you are changing. In apps/web, features/parcels and features/booking are the pattern to
follow. Where a design and CANVAS_CORRECTIONS.md disagree, the corrections win. Where a design and
the API contract disagree, the contract wins and you list the difference in your report.

Screens to build: [LIST THE SCREEN IDS FROM THE DESIGN PROMPT, for example A1 to A4, B1 to B6].

Rules that are not negotiable:
- One feature folder per screen group: a port (what the screen needs), an adapter over the generated
  contract types in packages/contracts, a pure model.ts that derives everything shown, one workflow
  hook, and view components that only render. No business rule in a component.
- Use the generated types only. Do not change apps/api, packages/contracts or packages/rules. If the
  API lacks something a screen needs, build against the port with a fake, mark the screen as
  "fake only" in your report, and list exactly the route and fields needed.
- Ant Design components through the existing theme tokens. No new colours, sizes or fonts outside
  the tokens. No new dependency without saying why; latest stable versions only, pinned.
- Every screen has all of its states from the design prompt: loading, empty, error with a quotable
  reference, offline, stale, no permission, edited elsewhere, and unknown outcome where it writes.
- Every write carries an idempotency key that is kept with the pending record and reused on retry.
  A lost answer is retried with the same key and never sent twice.
- Permissions only hide controls; never assume the server agrees. Handle 401, 403, 409 and 429.
- In apps/web the browser talks only to the web app's own proxy. Add each new route to the proxy's
  explicit list. The session token stays in the HttpOnly cookie. Never render server text as HTML.
- All text through the i18n catalogue, in English and Swahili marked as draft. No text in components.
- Works at 360 px and 1280 px with no sideways scroll; touch targets at least 44 px; every control
  reachable by keyboard with a visible focus; labels on every input; contrast meets WCAG AA.
- No comments unless the code cannot say it. No plan or ticket ids in code. No secrets, codes or
  tokens in logs, storage or test fixtures.
- Add each screen and each of its states to the demo page so it can be viewed without an API.

Tests: the model as pure unit tests; the hook and view with the DOM test helpers already in the app
against a fake port; one test per state; one for a retried write using the same key.

Done means: format, lint, types and the JavaScript tests pass (run `npm run format:check`,
`npm run lint`, `npm run types`, `npm test` from the repository root; the Python part of
`make check` needs a database you may not have, so say whether you ran it); everything is committed
on a new branch named feat/[SLUG] and pushed; no pull request is merged by you. Do not add AI
attribution trailers to commits.

Report: screens built and the states of each; which screens run on the real contract and which on a
fake; every difference between design and contract; what the API still needs, by route and field;
what you could not verify (a real phone, a screen reader, native Swahili); and the commands you ran
with their last lines.
```

## What the integrator does afterwards

- Fetch the branch, merge it into a trial of the integration branch, regenerate contracts, run `make check` and `make secrets`.
- Run the screens against the local API for every screen reported as running on the real contract.
- Look at each screen at 360 px and 1280 px.
- Commission the usual reviews before the merge is final.
