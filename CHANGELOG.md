# Changelog

## 0.2.0

Usability, discovery, and extraction upgrade — still 100% local and stdlib-only.

- Added opt-in local session discovery via `passport sessions` and `passport create --latest [all|claude-code|codex]` (metadata-only, bounded, symlink-safe).
- Added smart verbatim extraction (`extraction="smart"` by default) for standalone Markdown checkboxes and high-confidence natural-language decision, progress, next-step, and blocker cues outside code fences, plus `--strict` to keep pure explicit-label behavior.
- Added `cursor` and `gemini` handoff targets alongside `claude`, `codex`, and `generic`.
- Added `--copy` flag on `create` and `prompt` to copy rendered `HANDOFF.md` to the system clipboard with graceful fallback.
- Added visual preview screenshot of `review.html` and streamlined documentation.

## 0.1.0

First public release.

- Explicit local transcript import for Claude, Claude Code, Codex, ChatGPT and role-labelled text.
- Deterministic extraction of handoff sections with source references and user notes.
- Recorded test-run evidence separated from assistant claims.
- Optional read-only Git status/diff capture with credential-path exclusions.
- Best-effort credential redaction before export.
- JSON bundle, Markdown handoff and an offline HTML review page.
- File-based target prompts for Claude, Codex or another assistant.
- Synthetic demo and English, Simplified Chinese, and Russian documentation.
