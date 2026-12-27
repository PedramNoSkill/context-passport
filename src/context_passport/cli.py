"""Context Passport command-line interface."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
from importlib.resources import files
import json
from pathlib import Path
import shutil
import subprocess
import sys

from . import __version__

_TARGETS = ("generic", "claude", "codex", "cursor", "gemini")


def _parser():
    parser = argparse.ArgumentParser(
        prog="context-passport",
        description="Switch AI coding tools without starting over. Local, reviewable handoffs with source evidence.",
    )
    parser.add_argument("--version", action="version", version=f"Context Passport {__version__}")
    commands = parser.add_subparsers(dest="command")

    create = commands.add_parser("create", help="Create a handoff from a transcript file or latest local session")
    source_group = create.add_mutually_exclusive_group(required=True)
    source_group.add_argument("--from", dest="source", help="Export JSON, JSONL, or text file")
    source_group.add_argument(
        "--latest",
        nargs="?",
        const="all",
        choices=("all", "claude-code", "codex"),
        help="Opt-in: pick the most recent local Claude Code or Codex session",
    )
    create.add_argument("--format", default="auto", choices=("auto", "claude", "claude-code", "codex", "chatgpt", "text"))
    create.add_argument("--conversation", help="Exact conversation id or title for multi-chat exports")
    create.add_argument("--repo", help="Explicit Git worktree path; omitted by default")
    create.add_argument("--no-diff", action="store_true", help="Record changed paths but omit diff text")
    create.add_argument("--title", help="Display title for the handoff")
    create.add_argument("--target", choices=_TARGETS, default="generic")
    create.add_argument("--out", required=True, help="Private output directory")
    create.add_argument("--strict", action="store_true", help="Extract explicit Goal:/Decision:/Next: labels only")
    create.add_argument("--copy", action="store_true", help="Copy rendered HANDOFF.md to the system clipboard")
    create.add_argument("--goal", action="append", default=[])
    create.add_argument("--decision", action="append", default=[])
    create.add_argument("--done", action="append", default=[])
    create.add_argument("--next", dest="next_step", action="append", default=[])
    create.add_argument("--blocker", action="append", default=[])
    create.add_argument("--force", action="store_true", help="Replace the three managed outputs only")

    sessions = commands.add_parser("sessions", help="Opt-in: list recent local Claude Code and Codex session files")
    sessions.add_argument("--source", default="all", choices=("all", "claude-code", "codex"))
    sessions.add_argument("--limit", type=int, default=10, help="Maximum sessions to display")
    sessions.add_argument("--json", action="store_true", help="Emit session metadata as JSON")

    inspect = commands.add_parser("inspect", help="Validate and summarize a passport")
    inspect.add_argument("path", help="passport.json file or output directory")
    inspect.add_argument("--json", action="store_true", help="Emit the sanitized JSON bundle")

    prompt = commands.add_parser("prompt", help="Print a validated handoff for the next assistant")
    prompt.add_argument("path", help="passport.json file or output directory")
    prompt.add_argument("--target", choices=_TARGETS)
    prompt.add_argument("--copy", action="store_true", help="Copy rendered handoff to the system clipboard")

    conversations = commands.add_parser("conversations", help="List available chats without their contents")
    conversations.add_argument("path", help="Export JSON file")

    demo = commands.add_parser("demo", help="Create a passport from a bundled synthetic session")
    demo.add_argument("--out", required=True)
    demo.add_argument("--target", choices=_TARGETS, default="codex")
    demo.add_argument("--force", action="store_true")
    return parser


def _copy_to_clipboard(text: str) -> bool:
    candidates: list[list[str]]
    if sys.platform == "win32":
        candidates = [["clip"]]
    elif sys.platform == "darwin":
        candidates = [["pbcopy"]]
    else:
        candidates = [["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"]]
    for command in candidates:
        executable = shutil.which(command[0])
        if not executable:
            continue
        try:
            subprocess.run(
                [executable, *command[1:]],
                input=text.encode("utf-8"),
                check=True,
                timeout=5,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return True
        except (OSError, subprocess.SubprocessError):
            continue
    return False


def _format_size(size_bytes: int) -> str:
    if size_bytes >= 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MiB"
    if size_bytes >= 1024:
        return f"{size_bytes / 1024:.1f} KiB"
    return f"{size_bytes} B"


def _sanitized(data):
    from .redact import redact_value

    # Redaction counts are validated metadata, not credential-bearing content.
    # A category named "secret" must not cause its integer count to be scrubbed.
    previous = data.get("redactions", {}).get("counts", {}) if isinstance(data, dict) else {}
    content = {key: value for key, value in data.items() if key != "redactions"} if isinstance(data, dict) else data
    clean, counts = redact_value(content)
    if isinstance(clean, dict) and isinstance(data, dict) and "redactions" in data:
        merged = Counter(previous)
        merged.update(counts)
        clean["redactions"] = {"counts": dict(merged), "total": sum(merged.values())}
    return clean


def _valid_bundle(path):
    from .core import validate_passport
    from .storage import load_json

    raw = load_json(path)
    errors = validate_passport(raw)
    if errors:
        raise ValueError("Invalid passport: " + "; ".join(errors[:4]))
    return _sanitized(raw)


def _resolve_source(args, source=None) -> Path:
    if source is not None:
        return Path(source).expanduser()
    if getattr(args, "latest", None):
        from .discover import latest_session

        picked = latest_session(source=args.latest)
        print(f"Selected latest {picked['source']} session: {picked['path']}")
        return Path(picked["path"])
    return Path(args.source).expanduser()


def _create(args, source=None, synthetic=False):
    from .core import build_passport, validate_passport
    from .git_capture import capture_git
    from .render import render_html, render_markdown
    from .storage import write_files
    from .transcripts import load_transcript

    path = _resolve_source(args, source=source)
    transcript = load_transcript(
        path,
        format=getattr(args, "format", "auto"),
        conversation=getattr(args, "conversation", None),
    )
    git = (
        capture_git(Path(args.repo).expanduser(), include_diff=not args.no_diff)
        if getattr(args, "repo", None)
        else None
    )
    notes = {
        key: getattr(args, flag, [])
        for key, flag in (
            ("goal", "goal"),
            ("decisions", "decision"),
            ("completed", "done"),
            ("next_steps", "next_step"),
            ("blockers", "blocker"),
        )
    }
    # The parser already bounded the input; read at most that same limit for provenance.
    with path.open("rb") as stream:
        raw = stream.read(25 * 1024 * 1024 + 1)
    if len(raw) > 25 * 1024 * 1024:
        raise ValueError("Transcript exceeds the 25 MiB input limit")
    extraction = "strict" if getattr(args, "strict", False) else "smart"
    data = build_passport(
        transcript,
        title=getattr(args, "title", None) or ("Notes app · synthetic demo" if synthetic else None),
        target=args.target,
        git=git,
        notes=notes,
        source_name=path.name,
        source_sha256=hashlib.sha256(raw).hexdigest(),
        extraction=extraction,
    )
    if synthetic:
        data["warnings"].insert(0, "SYNTHETIC DEMO: conversation and historical test output are fictional examples.")
    data = _sanitized(data)
    errors = validate_passport(data)
    if errors:
        raise ValueError("Cannot export invalid passport: " + "; ".join(errors[:4]))
    handoff_md = render_markdown(data)
    payload = {
        "passport.json": json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        "HANDOFF.md": handoff_md,
        "review.html": render_html(data),
    }
    output = write_files(Path(args.out).expanduser(), payload, force=args.force, protected=[path])
    print(f"Created {data['title']}")
    print(
        f"  {len(data['evidence'])} evidence records · {len(data['test_runs'])} recorded test runs"
        f" · {data['redactions']['total']} redactions"
    )
    for name, target in output.items():
        print(f"  {name}: {target}")
    if getattr(args, "copy", False):
        if _copy_to_clipboard(handoff_md):
            print("  clipboard: copied HANDOFF.md")
        else:
            print("  clipboard: unavailable on this system (open HANDOFF.md directly)")
    print("Review the files before sharing. Secret detection is best-effort, not a guarantee.")
    return 0


def _sessions(args):
    from .discover import discover_sessions

    items = discover_sessions(source=args.source, limit=args.limit)
    if args.json:
        print(json.dumps(items, ensure_ascii=False, indent=2))
        return 0
    if not items:
        print("No local Claude Code (~/.claude/projects) or Codex (~/.codex/sessions) sessions found.")
        return 0
    for index, item in enumerate(items, 1):
        print(
            f"{index:>2}. [{item['source']}] {item['project']} · {item['modified_at'][:19]}Z"
            f" · {_format_size(item['size_bytes'])}"
        )
        print(f"    {item['path']}")
    print("\nTip: run `passport create --latest --target codex --out ./handoff` to pack the newest session.")
    return 0


def _dispatch(args):
    if args.command == "create":
        return _create(args)
    if args.command == "sessions":
        return _sessions(args)
    if args.command == "demo":
        return _create(args, source=files("context_passport").joinpath("data/demo-session.jsonl"), synthetic=True)
    if args.command == "conversations":
        from .redact import redact_value
        from .transcripts import list_conversations

        options, _ = redact_value(list_conversations(Path(args.path).expanduser()))
        print(json.dumps(options, ensure_ascii=False, indent=2))
        return 0
    data = _valid_bundle(Path(args.path).expanduser())
    if args.command == "prompt":
        from .render import render_markdown

        rendered = render_markdown(data, target=args.target)
        print(rendered, end="")
        if getattr(args, "copy", False):
            if _copy_to_clipboard(rendered):
                print("\n[Copied handoff to clipboard]", file=sys.stderr)
            else:
                print("\n[Clipboard unavailable on this system]", file=sys.stderr)
    elif args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(f"{data['title']}\nSchema {data['schema_version']} · target: {data['target']}")
        for item in data["sections"]["goal"]:
            print(f"Goal: {item['text']}")
        print(f"Evidence: {len(data['evidence'])} · recorded test runs: {len(data['test_runs'])}")
        print(f"Redactions: {data['redactions']['total']} · warnings: {len(data['warnings'])}")
        print("Validation: passed. Review source statements before continuing.")
    return 0


def main(argv=None):
    parser = _parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as error:
        return int(error.code)
    if not args.command:
        parser.print_help()
        return 0
    try:
        return _dispatch(args)
    except (ValueError, OSError, RecursionError) as error:
        from .redact import redact

        message = redact(str(error)).text[:700]
        print(f"context-passport: {message}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("context-passport: cancelled", file=sys.stderr)
        return 130
