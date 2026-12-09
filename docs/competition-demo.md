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

For more examples, see the [English prompt guide](demo-prompt-guide.txt).

1. Open **Ask AI Gift Concierge** and enter “A Christmas gift for a friend who loves cooking. Under $50.”
2. Point out the shared preferences and click **Show gift ideas**. The drawer previews three catalog items.
3. Click **Likes gaming**. Gaming replaces Cooking and the picks refresh automatically. The occasion and budget stay in place.
4. Enter “Actually, keep it under $20.” Show how the shortlist changes. Select **View all gift ideas** to return to the first result.
5. Open **How this gift ranked**, then **Gift note**. Enter Alex, choose a tone and draft an editable note.

If a phrase is unclear, use **Edit** to adjust the form. For delivery, use ZIP 94704 and a future date. External Walmart links need internet access.

## What to tell the judges

The default guided chat recognizes common English requests locally. Recommendations run against a snapshot of 2,242 catalog records. The engine filters eligible products, skips missing or nonpositive prices and ranks by preference, trend and quality. Some returned alternatives may lack the selected interest tag. Prices and delivery estimates are snapshots. Images represent categories. Notes use templates. The prototype does not place orders.

## Optional live OpenAI chat

Stop the offline servers first. Double-click **Start-OpenAI.cmd** on Windows or run `python demo.py --openai`. Enter your own [project API key](https://platform.openai.com/api-keys) at the hidden terminal prompt. The launcher keeps a typed key for this session only. It can also read `OPENAI_API_KEY` from the environment or the ignored root `.env`. It accepts the existing `LLM_API_KEY` when configured for OpenAI. Never share keys or commit them.

Check [API billing](https://platform.openai.com/settings/organization/billing/overview) first. Online chat sends conversation history and editable preferences to OpenAI and may incur charges. Use fictional details. The default model is `gpt-4o-mini`. Set `LLM_MODEL` to another available Chat Completions model with function calling if needed.

To check a live turn, try “My sister is into skincare. Could you pick a birthday present for her? My ceiling is thirty dollars.” Check the preferences and watch for the offline demo indicator. A configured key alone does not prove the request succeeded. Provider failures fall back to local parsing. Shortcut buttons can run locally. Ranking, explanations and gift notes stay local.

Use **Start-Demo.cmd** for offline rehearsal. For a custom provider, see the [agent guide](../backend/app/agents/README.md) and launch with `python demo.py --model`.

## Optional checks

Run `python -m pytest -q` from backend. For a browser rehearsal, start the default demo, install Playwright with `python -m pip install playwright` in a second activated terminal and run `python scripts/rehearse.py` from the root with Chrome installed.
