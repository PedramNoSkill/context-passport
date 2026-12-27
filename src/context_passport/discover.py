"""Opt-in metadata-only discovery of local Claude Code and Codex sessions."""
from __future__ import annotations

from datetime import datetime, timezone
import os
from pathlib import Path

VALID_SOURCES = ("all", "claude-code", "codex")
MAX_FILE_BYTES = 25 * 1024 * 1024


def _source_roots(home: Path, source: str) -> list[tuple[str, Path]]:
    roots: list[tuple[str, Path]] = []
    if source in ("all", "claude-code"):
        roots.append(("claude-code", home / ".claude" / "projects"))
    if source in ("all", "codex"):
        roots.append(("codex", home / ".codex" / "sessions"))
    return roots


def _project_label(source: str, root: Path, path: Path) -> str:
    try:
        relative = path.parent.relative_to(root)
    except ValueError:
        return path.parent.name
    parts = relative.parts
    if not parts:
        return source
    if source == "claude-code":
        return parts[0]
    return "/".join(parts)


def discover_sessions(
    source: str = "all",
    limit: int = 10,
    home: Path | None = None,
    max_scan: int = 500,
) -> list[dict]:
    """List recent local session files without reading their contents."""
    if source not in VALID_SOURCES:
        raise ValueError("Unknown session source; choose all, claude-code, or codex.")
    if type(limit) is not int or limit < 1:
        raise ValueError("limit must be a positive integer.")
    if type(max_scan) is not int or max_scan < 1:
        raise ValueError("max_scan must be a positive integer.")

    base_home = Path.home() if home is None else Path(home)
    discovered: list[tuple[float, dict]] = []
    scanned = 0

    for tool, root in _source_roots(base_home, source):
        if not root.exists() or root.is_symlink() or not root.is_dir():
            continue
        for current, dirs, files in os.walk(root, followlinks=False):
            current_path = Path(current)
            # Prune symlinked subdirectories before descending.
            dirs[:] = [name for name in dirs if not (current_path / name).is_symlink()]
            for filename in files:
                if scanned >= max_scan:
                    break
                scanned += 1
                candidate = current_path / filename
                if candidate.suffix.lower() not in {".jsonl", ".ndjson"}:
                    continue
                if candidate.is_symlink():
                    continue
                try:
                    stat = candidate.stat()
                except OSError:
                    continue
                if stat.st_size <= 0 or stat.st_size > MAX_FILE_BYTES:
                    continue
                modified = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat()
                discovered.append((
                    stat.st_mtime,
                    {
                        "source": tool,
                        "path": str(candidate),
                        "name": candidate.name,
                        "project": _project_label(tool, root, candidate),
                        "size_bytes": stat.st_size,
                        "modified_at": modified,
                    },
                ))
            if scanned >= max_scan:
                break

    discovered.sort(key=lambda item: (item[0], item[1]["path"]), reverse=True)
    return [entry for _, entry in discovered[:limit]]


def latest_session(source: str = "all", home: Path | None = None) -> dict:
    """Return metadata for the single most recent local session."""
    sessions = discover_sessions(source=source, limit=1, home=home)
    if not sessions:
        hint = "Claude Code (~/.claude/projects) or Codex (~/.codex/sessions)"
        if source == "claude-code":
            hint = "Claude Code (~/.claude/projects)"
        elif source == "codex":
            hint = "Codex (~/.codex/sessions)"
        raise ValueError(
            f"No local {hint} sessions found. Pass an explicit file with --from PATH."
        )
    return sessions[0]
