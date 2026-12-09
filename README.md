# Walmart Gift Concierge (prototype)

Gift recommendation module: form + AI chat, rule-based ranking, FastAPI backend, Next.js front-end, SQLite.
Runs locally on Mac or Windows. Production design is a proposal (see the Engineering spec doc).

**Presenting the prototype?** Follow the [competition walkthrough](docs/competition-demo.md). The local demo works without an API key.

## Who owns what
| Folder | Owner | Notes |
|---|---|---|
| `backend/` (API, database, loader) | Tanusha | FastAPI, SQLite, consent/delete endpoints |
| `frontend/` | Olivia (to confirm) | Next.js, built from Product's wireframes |
| `backend/app/agents/` | Yikai (to confirm) | Recommendation agent, copilot agent |
| `backend/app/ranking/` | Data team | `recommend_gifts` |
| `data/raw/`, `docs/` | Data team | Source files and the Data and Model Spec |

Rule: only edit your own folder. If you need a change elsewhere, message the owner.

Olivia, Yikai, and the Data team: give your AI assistant `docs/ai_integration_instructions.md` before writing code. That file is the API contract. Tanusha maintains it with the backend.

## 1. Install once (same for everyone)
| Tool | Version | Check it worked |
|---|---|---|
| Git | any recent | `git --version` |
| Python | 3.11 or 3.12 | Mac: `python3 --version`. Windows: `py --version` |
| Node.js | 20 LTS or newer | `node --version` |
| Cursor (editor) | latest | open it once |

Windows: tick "Add Python to PATH" in the Python installer. Mac: Homebrew (`brew install git python node`) works if you have it.

## 2. Get the code
```
git clone <REPO-URL>
cd gift-concierge
```

## 3. Backend setup
Mac / Linux:
```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```
Windows (PowerShell):
```
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```
If PowerShell blocks the activate script, run once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then retry.
You know it worked when the terminal prompt starts with `(.venv)`.

A backend LLM key is optional for more flexible chat. Never commit `.env`.

Run the API:
```
cd backend
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000/health (should show `{"status":"ok"}`) and http://127.0.0.1:8000/docs.

Run tests (from `backend/`): `python -m pytest -q`

## 4. Front-end setup (Next.js, already in the repo)
The `frontend/` app already exists — do **not** run `create-next-app`, it would overwrite it. Just install and run:
```
cd frontend
npm install
npm run dev
```
Open http://localhost:3000. The front-end calls the API at http://127.0.0.1:8000.

The API base URL is set in `frontend/.env.local` (`NEXT_PUBLIC_API_BASE`); copy it from `frontend/.env.example` if it is missing. Start the backend (section 3) and load the database (section 5) first. Chat, ranking and editable gift notes work locally. More detail in `frontend/README.md`.

## 5. Data (build the database)
1. Put the Data team's files in `data/raw/` with these exact names:
   `walmart_products_master_data.xlsx`, `walmart_variant_options.xlsx`, `walmart_product_trend_scores.csv`
2. From the repo root, with the venv active:
   - Windows: `py backend\scripts\load_data.py`
   - Mac: `python3 backend/scripts/load_data.py`
3. You should see counts like 2242 products, 5050 variant options, 2242 trend scores, then the first 5 products.
The database `data/gift_concierge.db` is not committed. Rerun the loader any time the Data team updates a file.
Rules for filtering are in `docs/backend_filtering_rules.md`.

## 6. Git workflow (keep it simple, deadline is tight)
```
git checkout -b yourname/short-topic     # new branch for your work
git add .
git commit -m "what you changed"
git push -u origin yourname/short-topic  # then open a Pull Request on GitHub
git checkout main && git pull            # update before starting new work
```
Merge small changes often. Never commit `.env`, `node_modules/`, or API keys.

## 7. Scope notes
- Quality score Q stays in the prototype. Weights in `backend/app/config.py` are 0.5 preference, 0.3 trend, and 0.2 quality (`USE_QUALITY=true`). C and m are derived in `backend/app/quality.py`.
- Demographic personalization is deferred. Age and relationship are context only.
- Product data and trend scores come from the Data team. Social media and demographic signals are synthetic.

## Troubleshooting
- `python` not found: use `python3` (Mac) or `py` (Windows).
- `ModuleNotFoundError`: the venv is not active; activate it and run `pip install -r requirements.txt` again.
- Port already in use: add `--port 8001` to the uvicorn command.
