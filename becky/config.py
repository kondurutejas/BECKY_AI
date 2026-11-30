"""
Becky — Configuration

Allow-listed folders, model IDs, and settings.
No secrets needed. Downloaded models run locally on your Mac.
"""

from pathlib import Path

# ── Allow-listed folders (read-only access) ──────────────────────────
# Becky can ONLY see files inside these directories.
# Add or remove paths to suit your setup.
ALLOWED_FOLDERS: list[Path] = [
    Path.home() / "Documents",
    Path.home() / "Desktop",
    Path.home() / "Downloads",
    # iCloud Drive (default macOS location)
    Path.home() / "Library" / "Mobile Documents" / "com~apple~CloudDocs",
]

# ── Model IDs (Ollama local models) ─────────────────────────────────
MODEL_SMART = "qwen3:8b"      # Smart tasks — strong reasoning + tool use
MODEL_FAST  = "qwen3:1.7b"    # Quick commands — ultra fast on M4

# ── File safety limits ───────────────────────────────────────────────
MAX_FILE_READ_BYTES = 100_000        # ~100 KB — truncate with notice
MAX_SEARCH_RESULTS  = 25             # Cap search results returned

# ── Logging ──────────────────────────────────────────────────────────
LOG_DIR = Path(__file__).resolve().parent.parent / "logs"
LOG_DIR.mkdir(exist_ok=True)
AUDIT_LOG_FILE = LOG_DIR / "audit.jsonl"

# ── Server (Phase 2) ────────────────────────────────────────────────
SERVER_PORT = 8326
SERVER_HOST = "127.0.0.1"  # localhost only — Tailscale Serve proxies to tailnet
