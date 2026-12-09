# Competition rehearsal

![Gift concierge after switching to gaming and lowering the budget](competition-demo.png)

## Prepare before going on stage

Use Python 3.11 or 3.12 and Node 20 or newer. From the repository root, install the dependencies once while online. On Windows, use the following commands.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
cd frontend
npm ci
npm run build
cd ..
.\.venv\Scripts\python demo.py
```

On macOS or Linux, create the environment with `python3 -m venv .venv` and use `.venv/bin/python` in place of the Windows Python path. Rebuild the frontend after pulling UI changes. Stop other servers on ports 3000 and 8000 first.

For subsequent runs, double-click **Start-Demo.cmd** on Windows or run **python demo.py** with the environment activated. Leave the terminal open. The launcher creates the default database if missing, starts both servers on loopback and opens the browser. Ctrl+C stops the demo. Use the default local API and database settings. Refresh the browser to start a new chat.

## One-minute walkthrough

1. Open **Ask AI Gift Concierge** and enter “A Christmas gift for a friend who loves cooking. Under $50.”
2. Point out the shared preferences and click **Show gift ideas**. The drawer previews three catalog items.
3. Click **Likes gaming**. Gaming replaces Cooking and the picks refresh automatically. The occasion and budget stay in place.
4. Enter “Actually, keep it under $20.” Show how the shortlist changes. Select **View all gift ideas** to return to the first result.
5. Open **How this gift ranked**, then **Gift note**. Enter Alex, choose a tone and draft an editable note.

If a phrase is unclear, use **Edit** to adjust the form. For delivery, use ZIP 94704 and a future date. External Walmart links need internet access.

## What to tell the judges

The default guided chat recognizes common English requests locally. Recommendations run against a snapshot of 2,242 catalog records. The engine filters eligible products, skips missing or nonpositive prices and ranks by preference, trend and quality. Some returned alternatives may lack the selected interest tag. Prices and delivery estimates are snapshots. Images represent categories. Notes use templates. The prototype does not place orders.

For optional model-assisted language understanding, configure the backend-only key and model as described in the [agent guide](../backend/app/agents/README.md), then launch with `python demo.py --model`. This can send conversation and preference data to the configured provider. Use synthetic examples. Provider errors fall back to guided chat. The default launcher ignores any configured key for a predictable rehearsal.

## Optional checks

Run `python -m pytest -q` from backend. For a browser rehearsal, start the default demo, install Playwright with `python -m pip install playwright` in a second activated terminal and run `python scripts/rehearse.py` from the root with Chrome installed.
