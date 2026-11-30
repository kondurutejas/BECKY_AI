# Becky — Personal Voice AI Assistant

Becky runs local Qwen3 models through Ollama. Phase 1 provides terminal chat and read-only file tools. Phase 2 adds a FastAPI server that stays bound to localhost; Tailscale Serve and your tailnet access controls provide remote access. No API key or bearer token is used.


Open a terminal inside your cloned BECKY folder for the commands below. See [the phase plan](ROADMAP.md) for device setup, milestones and remaining work.

## Setup

1. Install Ollama for Mac from [ollama.com/download](https://ollama.com/download/mac), then open the app so its local service is running.
2. In Terminal, move to this project and create a Python environment:

   ```sh
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   ```

3. Download the two local models Becky routes between. Each command opens an Ollama chat; enter `/bye` after the download finishes:

   ```sh
   ollama run qwen3:1.7b
   ollama run qwen3:8b
   ```

## Phase 1: terminal chat

Start Becky:

```sh
python -m becky.cli
```

Run the local tests (Python 3.10 or newer):

```sh
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```

Becky can list folders, search names, read text files, and return file metadata. Paths must resolve inside the allow-listed folders in `becky/config.py`. Reads are capped at 100 KB, file text is marked as data, and audit logs omit prompts and file contents.

## Phase 2: local server and Tailscale

1. Make sure Tailscale is installed and connected on the Mac and iPhone. Sign in through the Tailscale apps; never paste credentials into Becky.
2. In Terminal, start Becky's localhost-only server:

   ```sh
   # From inside the BECKY repository
   source .venv/bin/activate
   python -m becky.server
   ```

   Becky listens on `127.0.0.1:8326` and prints that address. Leave this Terminal window running.

3. Open a second Terminal window and run:

   ```sh
   tailscale serve 8326
   ```

   Tailscale Serve prints the HTTPS address available on your tailnet. It may prompt you to enable HTTPS for the tailnet. Serve is tailnet-only; do not use Tailscale Funnel.

4. Check the local health endpoint in a third Terminal window:

   ```sh
   curl http://127.0.0.1:8326/ping
   ```

   Expected response: `{"status":"ok","assistant":"Becky"}`.

The server has `POST /chat` with JSON `{"message":"..."}` and returns a short `text/plain` reply suited to voice playback. There is no bearer token: remote access depends on Tailscale connectivity and the tailnet's ACL rules. Any device allowed by those rules can use the chat endpoint.

## Animated companion

With the server running, open http://127.0.0.1:8326/ on the Mac, or the Tailscale Serve HTTPS address on the iPhone. Leave the page visible and ask a question from the Shortcut. The ring pulses while the Mac handles a request and settles when the reply is ready. It also shows when the connection drops. Reduced Motion is supported.

## Project layout

```text
becky/
  agent.py             — Ollama tool-use loop and model routing
  approvals.py         — terminal approval gate for non-read actions
  audit_log.py         — append-only JSONL audit log
  cli.py               — terminal chat interface
  config.py            — allow-listed folders, models, and server port
  prompts.py           — Becky's personality and safety rules
  secrets.py           — no secrets used in the Ollama/Tailscale flow
  server.py            — localhost-only FastAPI app
  start_tailscale.py   — starts the server and prints the manual Serve step
  tools/files.py       — allow-listed read-only file tools
tests/
  test_phase1.py       — Phase 1 security, approval, routing, and audit tests
  test_phase2.py       — server endpoints and local-only configuration tests
```
