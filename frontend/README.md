# Frontend — Walmart Gift Concierge

Next.js (App Router) + Tailwind. Talks to the FastAPI backend using the frozen
contract in `docs/ai_integration_instructions.md`. The frontend never ranks or
recomputes scores — it renders what `POST /recommendations` returns.

## Run

```
cd frontend
npm install
npm run dev        # http://localhost:3000
```

The backend must be running at `http://127.0.0.1:8000` (see the repo README).
Set the base URL in `.env.local` (already provided):

```
NEXT_PUBLIC_API_BASE=http://127.0.0.1:8000
```

## Pages

| Route | Purpose |
|---|---|
| `/` | Preference form + trending + AI concierge drawer |
| `/results` | Ranked cards from `POST /recommendations` |
| `/refine` | Same form, prefilled, searches again |
| `/people` | Your People — consent, recipients, previous gifts |
| `/message` | Gift message for the selected product (`POST /gift-messages`) |
| `/delivery` | Delivery estimate for the selected product |

## How it maps to the contract

- All eight ranking fields plus `relationship`, `age_range`, `recipient_id`,
  `user_id`, `save_preferences` are built in `lib/constants.js:emptyRequest()`.
- `Interests` chips come from `GET /interest-tags`; the "Other…" box searches the
  full catalog tag list. Only exact catalog tags are sent.
- `Categories to avoid` chips come from `GET /categories`.
- `Delivery ZIP` is submitted as `null` until typed (placeholder `94704`).
- After a search, the eight ranking fields are replaced from `ranking_request`;
  context fields are kept as-is.
- `budget_expanded`, `ignored_interests`, `ignored_categories` render as notices.

## Current backend status

`recommend_gifts` (Data) and the three agent functions (Yikai) are not implemented
yet, so `/recommendations`, `/chat`, and `/gift-messages` return **503**. The UI
handles this: the form, Your People, consent, and delete all work; the results,
chat, and message screens show the backend's `detail` message and light up
automatically once those functions land. Nothing is faked client-side.
