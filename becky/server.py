"""
Becky — FastAPI Server (Phase 2)

A lightweight HTTP server so Becky can be reached from iPhone (via Siri Shortcut)
and other devices on your Tailscale network.

Endpoints:
  POST /chat  — send a message, get Becky's reply (plain text, voice-friendly)
  GET  /ping  — health check
  POST /reset — clear conversation memory

Security:
  - Server binds to localhost ONLY
  - Tailscale Serve handles remote access + authentication
  - No bearer token needed — Tailscale ACLs control who can connect
"""

from pathlib import Path
from threading import Lock

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel, field_validator
import uvicorn

from becky.agent import BeckyAgent
from becky.audit_log import log_event
from becky.config import SERVER_HOST, SERVER_PORT
from becky.speech import spoken_reply


# ── App setup ────────────────────────────────────────────────────────

app = FastAPI(
    title="Becky AI Assistant",
    description="Personal voice AI assistant — local & free",
    version="0.2.0",
)

# Single agent instance for the server
_agent = BeckyAgent()
_conversation_lock = Lock()


@app.get("/", include_in_schema=False)
def companion():
    return FileResponse(Path(__file__).with_name("companion.html"))


@app.get("/state")
def state():
    return {"thinking": _conversation_lock.locked()}



# ── Request/Response models ──────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str

    @field_validator("message")
    @classmethod
    def message_must_be_nonempty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("message must not be empty")
        if len(v) > 4000:
            raise ValueError("message too long (max 4000 chars)")
        return v


class ChatResponse(BaseModel):
    reply: str


# ── Endpoints ────────────────────────────────────────────────────────

@app.get("/ping")
async def ping():
    """Health check."""
    return {"status": "ok", "assistant": "Becky"}


@app.post("/chat", response_class=PlainTextResponse)
def chat(req: ChatRequest):
    """
    Send a message to Becky and get her reply.
    Returns short, voice-friendly plain text.
    """
    log_event("server_request", {
        "message_length": len(req.message),
    })

    try:
        with _conversation_lock:
            reply = spoken_reply(_agent.chat(req.message))
    except Exception as e:
        log_event("server_error", {"error": str(e)})
        raise HTTPException(status_code=503, detail="Becky could not process the request.")

    log_event("server_response", {
        "reply_length": len(reply),
    })

    return reply


@app.post("/reset")
def reset():
    """Reset Becky's conversation memory."""
    with _conversation_lock:
        _agent.reset()
    log_event("server_reset", {})
    return {"status": "reset"}


# ── Run ──────────────────────────────────────────────────────────────

def main():
    """Start the Becky server."""
    print()
    print("╔══════════════════════════════════════════════════════════╗")
    print("║                                                          ║")
    print("║   🤖  Becky Server — Phase 2                            ║")
    print("║       Powered by Ollama — 100% local & free!             ║")
    print("║                                                          ║")
    print(f"║   Listening on: http://{SERVER_HOST}:{SERVER_PORT}          ║")
    print("║                                                          ║")
    print("║   Use 'tailscale serve 8326' to expose to your tailnet   ║")
    print("║                                                          ║")
    print("╚══════════════════════════════════════════════════════════╝")
    print()

    uvicorn.run(
        app,
        host=SERVER_HOST,
        port=SERVER_PORT,
        log_level="info",
    )


if __name__ == "__main__":
    main()
