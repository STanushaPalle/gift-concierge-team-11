# Gift Concierge — instructions for your AI assistant

Tanusha owns the FastAPI backend. This file is the contract. Give the whole file to your AI assistant with one of these first lines:

- Olivia: `I am Olivia. Read docs/ai_integration_instructions.md and implement only the Olivia section plus the shared contract. Do not edit the backend.`
- Yikai: `I am Yikai. Read docs/ai_integration_instructions.md and implement only the Yikai section plus the shared contract. Edit only backend/app/agents/.`

The Data team appendix is at the bottom so the ranking function matches this API. Olivia and Yikai do not implement that function.

## Shared contract

API base URL: `http://127.0.0.1:8000`

The browser app runs at `http://localhost:3000`. The API already allows that origin.

Interactive API docs: `http://127.0.0.1:8000/docs`

Errors look like `{"detail": "message"}`.

| Status | Meaning |
|---|---|
| 200 | Success |
| 204 | Deleted |
| 400 | `save_preferences` was true and `user_id` was missing |
| 404 | That user, recipient, or product does not exist |
| 409 | Saving a recipient while `save_preferences` is still false |
| 422 | The JSON shape is wrong (for example `budget_min` greater than `budget_max`, or a date that is not `YYYY-MM-DD`) |
| 503 | The database file is missing, or Yikai/Data has not filled in their function yet |

A 503 on `/recommendations`, `/chat`, or `/gift-messages` means that piece is not connected. The form, Your People, and delete still work. Show the `detail` string. Do not invent products to fill the gap.

### Who edits what

| Path | Owner |
|---|---|
| `frontend/` | Olivia |
| `backend/app/agents/` | Yikai |
| `backend/app/ranking/` | Data team |
| `backend/app/main.py`, `service.py`, `db.py`, `schemas.py`, `quality.py`, `config.py`, `backend/schema.sql`, `backend/scripts/` | Tanusha |

Work on a branch (`olivia/frontend`, `yikai/agents`, `data/ranking`). Do not commit `.env`, `.venv`, or `data/*.db`.

Field names below are frozen. Do not rename them. Do not add a second request shape.

### The form request

`POST /recommendations` and the `request` object inside `POST /chat` use this JSON. A blank text value is `null`. A blank list is `[]`.

```json
{
  "occasion": "Birthday",
  "interests": ["blocks"],
  "budget_min": null,
  "budget_max": 50,
  "delivery_zip_code": "94704",
  "desired_arrival_date": "2026-12-20",
  "exclude_keywords": ["socks"],
  "exclude_categories": ["Food"],
  "relationship": "Dad",
  "age_range": null,
  "recipient_id": null,
  "user_id": "demo",
  "save_preferences": false
}
```

| Field | Rule |
|---|---|
| `occasion` | Optional. Keyword context for ranking. |
| `interests` | Optional. Each entry must be a tag from `GET /interest-tags`. Unknown tags come back in `ignored_interests` and are not ranked. |
| `budget_min`, `budget_max` | Optional numbers. Leave either one `null` when the shopper did not set it. |
| `delivery_zip_code` | Optional. Send five digits. The sample catalog only has delivery data for `94704`. |
| `desired_arrival_date` | Optional `YYYY-MM-DD`. |
| `exclude_keywords` | Optional. Case-insensitive substring of `product_name`. Previous gifts are sent here as the gift's `product_name`. |
| `exclude_categories` | Optional. Exact `product_category` values from `GET /categories`. |
| `relationship`, `age_range` | Optional context for the copilot, Your People, and the gift message. Ranking does not filter on them. |
| `recipient_id` | Set when a saved person is selected. |
| `user_id` | Use `demo` for the prototype. Store it in `localStorage` under `gift-concierge-user-id`. |
| `save_preferences` | `true` only after the shopper chooses "Yes, save them". |

The backend ranks with only these eight keys: `occasion`, `interests`, `budget_min`, `budget_max`, `delivery_zip_code`, `desired_arrival_date`, `exclude_keywords`, `exclude_categories`. It strips blanks, turns `94704.0` into `94704`, and rewrites tags to the catalog spelling.

`relationship` and `age_range` are context only. Age does not filter or score products.

### The recommendation response

```json
{
  "results": [
    {
      "product_id": 1,
      "product_category": "Toys",
      "product_name": "Block Set",
      "price": 19.99,
      "url": "https://www.walmart.com/ip/example/1",
      "availability": "in_stock",
      "customer_rating": 4.0,
      "review_count": 10,
      "estimated_delivery_days": 3,
      "is_giftable": true,
      "trend_topic": "building toys",
      "variant_options": [
        {
          "option_type": "actual_color",
          "option_value": "Red",
          "linked_item_id": 55,
          "linked_item_url": "https://www.walmart.com/ip/example/55"
        }
      ],
      "scores": {"preference": 0.8, "trend": 0.2, "quality": 4.0, "final": 1.4},
      "reason": "Matches blocks.",
      "matched_interests": ["blocks"],
      "matched_occasion_keywords": ["Birthday"],
      "budget_excess": null
    }
  ],
  "budget_expanded": false,
  "ignored_interests": [],
  "ignored_categories": [],
  "ranking_request": {
    "occasion": "Birthday",
    "interests": ["blocks"],
    "budget_min": null,
    "budget_max": 50,
    "delivery_zip_code": "94704",
    "desired_arrival_date": "2026-12-20",
    "exclude_keywords": ["socks"],
    "exclude_categories": []
  }
}
```

The product key is both `product_id` and `product_category`. Keep both whenever you store or send a chosen product.

`variant_options` have no price and no stock. Show them as text. A link uses `linked_item_url` when it is present.

Keep the order of `results`. Do not sort again. Do not invent a product that was not in `results`.

`ranking_request` is the cleaned eight-field object. It does not include `relationship` or `save_preferences`. After a successful `POST /recommendations`, replace those eight fields in the form from `ranking_request`, and keep `relationship`, `age_range`, `recipient_id`, `user_id`, and `save_preferences` as the form already had them.

If `budget_expanded` is true, say that the budget was widened because nothing matched. If a row's `budget_excess` is a number, label that row "Over budget by $X".

If `ignored_interests` or `ignored_categories` is non-empty, tell the shopper those words are not in the catalog.

`reason` is the sentence on the card. `matched_interests` and `matched_occasion_keywords` are the only facts that sentence may use.

Quality score Q stays in the prototype: final score `S = 0.5P + 0.3T + 0.2Q`. C and m are derived in `backend/app/quality.py` from `customer_rating` and `review_count`. The frontend and the agents display `scores` and `reason`. They do not recompute Q or S.

Until the Data team fills in `recommend_gifts`, `POST /recommendations` returns 503. Build the results page against the JSON above anyway.

### Other endpoints

`GET /health` → `{"status":"ok"}`

`GET /config` → weights, `use_quality`, `database_path`, and `quality_prior` (`C`, `m`, `valid_products`) when the database exists.

`GET /categories` → `{"categories": ["Food", "Toys"]}`

`GET /interest-tags` → `{"interest_tags": ["blocks"]}`

`GET /users/demo/consent` → `{"user_id":"demo","save_preferences":false,"share_location":false}` when nothing is saved yet.

`PUT /users/demo/consent` with `{"save_preferences": true, "share_location": false}`

`DELETE /users/demo` deletes the user, consent, recipients, gifts, and saved searches. Response is empty, status 204.

`GET /users/demo/recipients` → `{"recipients": [ ... ]}`

`POST /users/demo/recipients` creates one person. Consent must already be on, or the response is 409.

```json
{
  "display_name": "Dad",
  "relationship": "Dad",
  "age_range": null,
  "interests": ["blocks"],
  "exclude_categories": ["Food"],
  "previous_gifts": [{"product_name": "socks", "occasion": "Birthday", "given_year": 2025}]
}
```

Response:

```json
{
  "recipient": {
    "recipient_id": "uuid",
    "user_id": "demo",
    "display_name": "Dad",
    "relationship": "Dad",
    "age_range": null,
    "interests": ["blocks"],
    "exclude_categories": ["Food"],
    "previous_gifts": [{"product_name": "socks", "occasion": "Birthday", "given_year": 2025, "gift_id": 1}]
  },
  "ignored_interests": [],
  "ignored_categories": []
}
```

`GET /recipients/{recipient_id}` returns the recipient object.

`PUT /recipients/{recipient_id}` sends the same body as create and replaces interests, categories, and previous gifts with that body. Consent must be on.

`DELETE /recipients/{recipient_id}` returns 204. Deleting is allowed even when save is off.

`POST /chat` and `POST /gift-messages` are specified in the Yikai section. Olivia calls them. She does not implement them.

There is no cart endpoint and no login. The delivery page links to `url`.

### Saving rules

1. "No, use them for this search only" sends `save_preferences: false`. Nothing is written.
2. "Yes, save them" sends `save_preferences: true` and `user_id: "demo"`. The search is stored. If `recipient_id` is set, that person's `relationship`, `age_range`, `interests`, and `exclude_categories` are updated from the form. An empty `interests` list clears saved interests. Previous gifts change only through the recipient PUT.
3. Creating or editing a person in Your People requires a prior `PUT /users/demo/consent` with `save_preferences: true`.
4. A ZIP on a saved search turns `share_location` on. A later search without a ZIP does not turn it off.
5. `DELETE /users/demo` is the "delete my data" control.

Selecting a saved person fills the form from `GET /users/demo/recipients`. The backend does not silently pull a profile during recommend. The client copies:

- `recipient_id`
- `relationship`
- `age_range`
- `interests`
- `exclude_categories`
- `exclude_keywords` = each previous gift's `product_name`

`display_name` is the label on the button. It is not a ranking field.

## Olivia — frontend

Build the Next.js app in `frontend/` only. From the repo root, the folder currently contains `.gitkeep`. If `npx create-next-app@latest frontend` says the folder is not empty, delete `.gitkeep` and run it again. Use the App Router and Tailwind. Do not create a second app folder.

Then:

```
cd frontend
npm install
npm run dev
```

Put this in `frontend/.env.local`:

```
NEXT_PUBLIC_API_BASE=http://127.0.0.1:8000
```

Read Product's wireframes in `docs/Irene_Yang_Product_Design (1).docx` for layout. The behavior below wins if a wireframe name disagrees with a field in this file.

Keep one React context for the whole app:

- `request`: the form request object
- `results`: the last `results` array, or `null`
- `budgetExpanded`: boolean
- `ignoredInterests`, `ignoredCategories`: string arrays
- `selected`: one result object, or `null`

Pages:

| Route | What it does |
|---|---|
| `/` | Preference form and the copilot chat side by side |
| `/results` | Ranked cards |
| `/refine` | The same form, already filled, calling `POST /recommendations` again |
| `/people` | Your People |
| `/message` | Gift message for `selected` |
| `/delivery` | Delivery estimate for `selected` and a link to `url` |

Form controls, all optional except the submit button:

| Control | Request field | If left blank |
|---|---|---|
| Occasion | `occasion` | `null`. General gifts. |
| Interests | `interests` | `[]`. Popular in-stock gifts. Load choices from `GET /interest-tags`. |
| Budget min and max | `budget_min`, `budget_max` | `null` for the one they skipped. |
| Delivery ZIP | `delivery_zip_code` | `null`. You may show `94704` as placeholder text. Submit `null` until they type a ZIP. |
| Desired arrival date | `desired_arrival_date` | `null`. Show each card's `estimated_delivery_days` and do not filter in the browser. |
| Gifts to avoid | `exclude_keywords` | `[]` |
| Categories to avoid | `exclude_categories` | `[]`. Load choices from `GET /categories`. |
| Relationship | `relationship` | `null` |
| Age range | `age_range` | `null` |
| Save these preferences? | `save_preferences` | Default false. |

The "Show recommendations" button calls `POST /recommendations` with the context request, then routes to `/results`.

Each result card shows `product_name`, `price`, `customer_rating`, `review_count`, `reason`, `estimated_delivery_days`, and `variant_options`. The product name links to `url`. Choosing a card sets `selected` and can go to `/message` or `/delivery`.

Chat panel on `/`: `POST /chat` with:

```json
{
  "messages": [{"role": "user", "content": "something for my dad who likes blocks"}],
  "request": { "...the current form request..." },
  "user_id": "demo"
}
```

On 200, replace the form request with `response.request` (the full object, including relationship and save flags). If `response.results` is not null, store `response.results.results` and open `/results`. On 503, show "Copilot is not connected yet" and keep the form working. The form must not depend on chat.

Your People:

1. On load, `GET /users/demo/consent` and `GET /users/demo/recipients`.
2. The save toggle calls `PUT /users/demo/consent`.
3. Add and edit call `POST /users/demo/recipients` and `PUT /recipients/{recipient_id}`. If the response is 409, turn the toggle on and ask them to save again.
4. Selecting a person copies their fields into the form request, as listed in the saving rules, and routes to `/`.
5. Delete one person with `DELETE /recipients/{recipient_id}`.
6. "Delete my saved data" calls `DELETE /users/demo`, then clears `recipient_id` in the form.

Message page: `POST /gift-messages` with `product_id`, `product_category`, and optional `recipient_name`, `relationship`, `occasion`, `tone`. Show `response.message` and `response.product_name`. On 503, leave an empty textarea the shopper can type in.

```json
{
  "recipient_name": "Dad",
  "relationship": "Dad",
  "occasion": "Birthday",
  "product_id": 1,
  "product_category": "Toys",
  "tone": null
}
```

Delivery page: show `estimated_delivery_days`, the form ZIP, and the arrival date. There is no cart call. The button is a link to `selected.url`.

Run the API from `backend/` with the virtual environment active: `uvicorn app.main:app --reload`. The database is built from the repo root with `py backend\scripts\load_data.py` (Mac: `python3 backend/scripts/load_data.py`). If the catalog endpoints return 503, the database has not been built.

## Yikai — AI layer

Edit `backend/app/agents/__init__.py` only, plus one new dependency line in `requirements.txt` if you pick an LLM SDK. Read `LLM_API_KEY` and `LLM_MODEL` from the environment. Never commit `.env` or a key.

Leave a function raising `NotImplementedError` until it works. The API turns that into 503, and Olivia's form still runs.

Implement these three functions. Do not change the names or the arguments.

```python
def explain_results(request: dict, results: list[dict]) -> list[dict]:
    ...

def copilot_turn(payload: dict) -> dict:
    ...

def draft_gift_message(payload: dict) -> str:
    ...
```

`request` / the ranking object has the eight ranking fields only.

`results` items already have real catalog fields filled from SQLite. You may change `reason` and nothing else. Return the same length, in the same order, with the same `product_id` and `product_category`. If you change a key or the length, the backend keeps the original reasons.

A reason may mention only strings in that row's `matched_interests` and `matched_occasion_keywords`. Do not claim a match that is not in those lists. Do not change `scores`. Do not reorder. The LLM does not rank products and does not invent products.

`copilot_turn` receives:

```json
{
  "messages": [{"role": "user", "content": "..."}],
  "request": { "...full form request..." },
  "user_id": "demo"
}
```

Return exactly:

```json
{
  "assistant_message": "Want me to look up blocks for a birthday?",
  "request": { "...full form request after this turn..." },
  "results": null
}
```

`request` in the return value is the full form object, not only the eight ranking fields. Copy every field the shopper did not talk about. `results` is `null` until they ask to see gifts. When they do, call the pipeline in process and put that return value in `results`:

```python
from app.schemas import RecommendationRequest
from app.service import run_recommendations

updated = RecommendationRequest.model_validate(payload["request"])
# set fields you understood, then:
found = run_recommendations(updated)
return {
    "assistant_message": "Here are a few that match.",
    "request": updated.model_dump(),
    "results": found.model_dump(),
}
```

Do not call `http://127.0.0.1:8000` from inside `copilot_turn`. A single uvicorn worker will deadlock if the request waits on itself.

Map free text onto tags with `GET` data, not with guesses. Inside the process, open the database the same way the API does:

```python
from app.db import connect, list_interest_tags, list_categories, list_recipients

connection = connect()
try:
    tags = list_interest_tags(connection)
    categories = list_categories(connection)
finally:
    connection.close()
```

If the shopper's words do not equal a tag or a category from those lists, ask a question and leave that list unchanged. Do not create a new tag.

`relationship` and `age_range` can be set from chat. They are not ranking filters. Still include them on the returned `request`.

`draft_gift_message` is optional. The payload already contains `product_name` loaded from the database for that `product_id` and `product_category`. Use that name. Return one string. If you are out of time, leave the `NotImplementedError` in place.

```python
def draft_gift_message(payload: dict) -> str:
    # payload["product_name"] is the real catalog name
    return "Happy birthday. I thought you would like this Block Set."
```

Do not implement `recommend_gifts`. That is the Data team's function. You call `run_recommendations`, which calls them.

## Data team appendix

Olivia and Yikai skip this section. Implement only `recommend_gifts` in `backend/app/ranking/__init__.py`. Do not change the signature.

```python
def recommend_gifts(request: dict, db_path: str) -> dict:
    ...
```

`request` contains only the eight ranking fields. `relationship`, `age_range`, `recipient_id`, `user_id`, and `save_preferences` are not included. Do not filter on age or relationship.

`db_path` is the SQLite file. Read products, tags, variant rows, and `trend_scores` from it. The product key is `(product_id, product_category)`.

Return:

```python
{
    "budget_expanded": False,
    "results": [
        {
            "product_id": 1,
            "product_category": "Toys",
            "scores": {"preference": 0.0, "trend": 0.0, "quality": 0.0, "final": 0.0},
            "reason": "Matches blocks for a birthday.",
            "matched_interests": ["blocks"],
            "matched_occasion_keywords": ["Birthday"],
            "budget_excess": None,
        }
    ],
}
```

The backend fills name, price, URL, rating, delivery days, and `variant_options` from SQLite. It drops a row that is missing, not `in_stock`, or not giftable. You do not need to attach variant options.

Filters are AND, from `docs/backend_filtering_rules.md`: in stock, giftable, optional budget, ZIP, arrival deadline, keyword exclusions, category exclusions. Arrival days use today's date in `America/Los_Angeles`. If nothing passes, you may rerun with a wider budget, set `budget_expanded` true, and set `budget_excess` to how far that row's price is above `budget_max`. Leave the other filters the same.

Preference is exact full-tag matches plus occasion keywords in `product_name` and `trend_topic`, blended 80/20. Trend is the precomputed score. Quality uses `backend/app/quality.py`:

```python
from app.quality import catalog_quality_prior, quality_score
from app.config import WEIGHTS
```

`C` is the mean rating of products with `review_count > 0` and a rating from 0 to 5. `m` is `max(1, round-half-up(25th percentile of those review counts))`, with linear interpolation at position `0.25 * (n - 1)`. `Q = (n / (n + m)) * r + (m / (n + m)) * C`. A product with no usable rating gets `Q = C`.

Final score uses `WEIGHTS` (`preference` 0.5, `trend` 0.3, `quality` 0.2 while `USE_QUALITY` is true). Make P and T comparable with Q, which is on the 0–5 rating scale, inside this function. Put the components you actually used in `scores`. The backend does not recompute `final`.

`reason`, `matched_interests`, and `matched_occasion_keywords` may mention only real matches. An empty interest list means broader popular gifts, not a made-up hobby.
