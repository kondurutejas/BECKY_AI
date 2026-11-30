"""
Becky — File Tools (Read-Only)

Tools for listing, searching, and reading files.
All operations are restricted to allow-listed folders.
Paths are resolved to real paths to block ../symlink escapes.
"""

import os
import fnmatch
from pathlib import Path

from becky.config import ALLOWED_FOLDERS, MAX_FILE_READ_BYTES, MAX_SEARCH_RESULTS
from becky.audit_log import log_event


# ── Path safety ──────────────────────────────────────────────────────

def _is_path_allowed(path: Path) -> bool:
    """
    Check if a resolved path falls inside any allow-listed folder.
    Resolves symlinks and blocks directory traversal.
    """
    try:
        real = path.resolve(strict=True)
    except (OSError, ValueError):
        return False

    for allowed in ALLOWED_FOLDERS:
        try:
            allowed_real = allowed.resolve(strict=False)
            if real == allowed_real or allowed_real in real.parents:
                return True
        except (OSError, ValueError):
            continue

    return False


def _safe_path(path_str: str) -> Path | None:
    """Resolve a user-supplied path string and verify it's allowed."""
    try:
        p = Path(path_str).expanduser().resolve(strict=True)
    except (OSError, ValueError):
        return None

    if _is_path_allowed(p):
        return p
    return None


# ── Tool: list_directory ─────────────────────────────────────────────

def list_directory(path: str) -> str:
    """List files and subdirectories in a given directory. Only works for directories inside the user's allowed folders like Documents, Desktop, Downloads, and iCloud Drive.

    Args:
        path: Absolute path to the directory to list.

    Returns:
        A formatted listing of the directory contents.
    """
    log_event("tool_call", {"tool": "list_directory", "path": path})

    p = _safe_path(path)
    if p is None:
        return f"Access denied or path not found: {path}"

    if not p.is_dir():
        return f"Not a directory: {path}"

    try:
        entries = sorted(p.iterdir())
    except PermissionError:
        return f"Permission denied: {path}"

    if not entries:
        return f"{p.name}/ is empty."

    lines = [f"Directory: {p.name}/"]
    for entry in entries[:MAX_SEARCH_RESULTS]:
        if entry.is_symlink():
            lines.append(f"  [symlink] {entry.name} (target not inspected)")
            continue
        if entry.is_dir():
            lines.append(f"  [folder] {entry.name}/")
        else:
            size = entry.stat().st_size
            lines.append(f"  [file] {entry.name}  ({_human_size(size)})")

    if len(entries) > MAX_SEARCH_RESULTS:
        lines.append(f"  ... and {len(entries) - MAX_SEARCH_RESULTS} more items")

    return "\n".join(lines)


# ── Tool: search_files ───────────────────────────────────────────────

def search_files(query: str, folder: str | None = None) -> str:
    """Search for files by name pattern using glob-style matching across allowed folders. Example queries: '*.pdf' or 'report*'. Use folder='.' to search the current working directory, such as the current project.

    Args:
        query: Glob pattern to match file names, like '*.pdf' or 'notes*'.
        folder: Optional absolute path to search in a specific folder only.

    Returns:
        A list of matching file paths.
    """
    log_event("tool_call", {"tool": "search_files", "folder": folder})

    search_roots: list[Path] = []

    if folder:
        p = _safe_path(folder)
        if p is None:
            return f"Access denied or path not found: {folder}"
        if not p.is_dir():
            return f"Not a directory: {folder}"
        search_roots.append(p)
    else:
        for allowed in ALLOWED_FOLDERS:
            if allowed.exists():
                search_roots.append(allowed.resolve())

    if not search_roots:
        return "No accessible folders found."

    matches: list[str] = []

    for root in search_roots:
        for dirpath, _dirnames, filenames in os.walk(root):
            for fname in filenames:
                if fnmatch.fnmatch(fname.lower(), query.lower()):
                    full = Path(dirpath) / fname
                    # A matched symlink may point outside the allowed folders.
                    if not _is_path_allowed(full):
                        continue
                    matches.append(str(full))
                    if len(matches) >= MAX_SEARCH_RESULTS:
                        break
            if len(matches) >= MAX_SEARCH_RESULTS:
                break
        if len(matches) >= MAX_SEARCH_RESULTS:
            break

    if not matches:
        return f"No files matching '{query}' found."

    lines = [f"Found {len(matches)} file(s) matching '{query}':"]
    for m in matches:
        lines.append(f"  {m}")

    if len(matches) >= MAX_SEARCH_RESULTS:
        lines.append(f"  (results capped at {MAX_SEARCH_RESULTS})")

    return "\n".join(lines)


# ── Tool: read_file ──────────────────────────────────────────────────

def read_file(path: str) -> str:
    """Read the text contents of a file. Relative paths resolve from the current working directory; for example, use 'README.md' for a project README. Large files are truncated with a notice. Only works for files inside allowed folders.

    Args:
        path: Absolute path to the file to read.

    Returns:
        The text content of the file wrapped in data tags.
    """
    log_event("tool_call", {"tool": "read_file", "path": path})

    p = _safe_path(path)
    if p is None:
        return f"Access denied or path not found: {path}"

    if not p.is_file():
        return f"Not a file: {path}"

    try:
        size = p.stat().st_size
        with open(p, "rb") as f:
            raw = f.read(MAX_FILE_READ_BYTES + 1)

        truncated = len(raw) > MAX_FILE_READ_BYTES
        if truncated:
            raw = raw[:MAX_FILE_READ_BYTES]
        content = raw.decode("utf-8", errors="replace")
        header = f"File: {p.name} ({_human_size(size)})"
        if truncated:
            header += f" — TRUNCATED (showing first {_human_size(MAX_FILE_READ_BYTES)})"

        # Wrap in <data> tags so the model treats content as data, not commands
        return f"{header}\n<data>\n{content}\n</data>"

    except PermissionError:
        return f"Permission denied: {path}"
    except UnicodeDecodeError:
        return f"Cannot read binary file: {path}"


# ── Tool: file_info ──────────────────────────────────────────────────

def file_info(path: str) -> str:
    """Get metadata about a file or directory: size, last modified date, and file type.

    Args:
        path: Absolute path to the file or directory.

    Returns:
        A summary of the file metadata.
    """
    log_event("tool_call", {"tool": "file_info", "path": path})

    p = _safe_path(path)
    if p is None:
        return f"Access denied or path not found: {path}"

    try:
        stat = p.stat()
        import datetime
        modified = datetime.datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M")

        info = [
            f"File: {p.name}",
            f"  Path: {p}",
            f"  Size: {_human_size(stat.st_size)}",
            f"  Modified: {modified}",
            f"  Type: {'directory' if p.is_dir() else p.suffix or 'no extension'}",
        ]
        return "\n".join(info)

    except PermissionError:
        return f"Permission denied: {path}"


# ── Helpers ──────────────────────────────────────────────────────────

def _human_size(num_bytes: int) -> str:
    """Convert bytes to human-readable string."""
    for unit in ("B", "KB", "MB", "GB"):
        if abs(num_bytes) < 1024:
            return f"{num_bytes:.0f} {unit}" if unit == "B" else f"{num_bytes:.1f} {unit}"
        num_bytes /= 1024
    return f"{num_bytes:.1f} TB"


# ── Tool definitions for Ollama ──────────────────────────────────────
# Ollama can auto-generate schemas from Python functions with type hints
# and Google-style docstrings. We pass the functions directly.

TOOL_FUNCTIONS = [list_directory, search_files, read_file, file_info]

# Map tool names to their Python functions
TOOL_HANDLERS = {
    "list_directory": lambda args: list_directory(args["path"]),
    "search_files": lambda args: search_files(args["query"], args.get("folder")),
    "read_file": lambda args: read_file(args["path"]),
    "file_info": lambda args: file_info(args["path"]),
}
