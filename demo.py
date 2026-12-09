"""Run both local servers for the competition. Ctrl+C stops both."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.request
import webbrowser

root = Path(__file__).resolve().parent
ui = root / "frontend"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--model", action="store_true", help="Allow the backend to use the configured model key.")
parser.add_argument("--no-browser", action="store_true")
args = parser.parse_args()
env = dict(os.environ, NEXT_TELEMETRY_DISABLED="1")
if not args.model:
    env["LLM_API_KEY"] = "your-key-here"
if not (root / "data/gift_concierge.db").exists():
    subprocess.run([sys.executable, "backend/scripts/load_data.py"], cwd=root, check=True)
next_cli = ui / "node_modules/next/dist/bin/next"
if not next_cli.exists():
    sys.exit("Run npm ci in frontend first.")
if not (ui / ".next/BUILD_ID").exists():
    subprocess.run(["node", next_cli, "build"], cwd=ui, env=env, check=True)
servers = []
try:
    servers.append(subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"], cwd=root / "backend", env=env))
    servers.append(subprocess.Popen(["node", next_cli, "start", "-H", "127.0.0.1", "-p", "3000"], cwd=ui, env=env))
    url = "http://127.0.0.1:3000"
    for attempt in range(60):
        if any(p.poll() is not None for p in servers):
            sys.exit("A demo server stopped. Check the errors above and ports 3000 and 8000.")
        try:
            for endpoint in ("http://127.0.0.1:8000/interest-tags", url):
                with urllib.request.urlopen(endpoint, timeout=2) as response:
                    response.read()
            break
        except OSError:
            time.sleep(.5)
    else:
        sys.exit("Could not start the demo. Check the database and server logs.")
    print("Ready at", url, " | Press Ctrl+C to stop.", flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    while all(p.poll() is None for p in servers):
        time.sleep(1)
except KeyboardInterrupt:
    pass
finally:
    for server in servers:
        if server.poll() is None:
            server.terminate()
