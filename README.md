# Context Passport

**Switch AI coding tools without starting over.**

Turn a Claude Code, Codex, Claude web, ChatGPT, or Markdown session into a clean, reviewable handoff bundle — goal, decisions, progress, blockers, next steps, real test exit codes, and an optional Git snapshot — with every item linked back to its source message.

[![CI](https://github.com/PedramNoSkill/context-passport/actions/workflows/ci.yml/badge.svg)](https://github.com/PedramNoSkill/context-passport/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-stdlib%20only-3ccfa0)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-3ccfa0)](LICENSE)

[English](README.md) · [简体中文](README.zh-CN.md) · [Русский](README.ru.md) · [Privacy](docs/PRIVACY.md) · [Formats](docs/FORMATS.md) · [Changelog](CHANGELOG.md)

<p align="center">
  <img src="docs/assets/review-preview.png" alt="Context Passport offline HTML review page" width="900">
</p>

## Why Context Passport?

You spend an hour debugging in Claude Code. You hit a rate limit — or want a second opinion from Codex, Cursor, or Gemini — and suddenly you are rewriting 20 minutes of context from memory.

Context Passport packages that session into **three portable, local files** you can inspect before sharing:

| Output | What it is for |
| --- | --- |
| **`HANDOFF.md`** | Paste or attach directly into Claude, Codex, Cursor, or Gemini. |
| **`review.html`** | Self-contained offline review page with live evidence search and Git diff inspection. |
| **`passport.json`** | Versioned, schema-validated bundle for scripts and tooling. |

**Zero runtime dependencies. Zero API keys. Zero network calls.** Everything runs locally using the Python standard library.

## Quickstart

Requires Python 3.10+ (Git is only needed when you pass `--repo`).

```bash
pip install "git+https://github.com/PedramNoSkill/context-passport.git"
```

### 1. Try the interactive demo (10 seconds)

```bash
passport demo --out ./passport-demo
```

Open `passport-demo/review.html` in your browser — it works completely offline.

### 2. Hand off your latest local session in one command

```bash
# Optional: see your recent local Claude Code / Codex sessions first
passport sessions

# Pack the newest Claude Code session + current Git diff for Codex and copy HANDOFF.md
passport create --latest claude-code --repo . --target codex --out ./handoff --copy
```

Or select any explicit export file directly:

```bash
passport create \
  --from ./claude-session.jsonl \
  --repo ./my-project \
  --target cursor \
  --title "Notes app: finish search" \
  --next "Fix the empty-result label, then rerun the suite." \
  --out ./search-passport
```

Then inspect or re-target the bundle for another assistant anytime:

```bash
passport inspect ./search-passport
passport prompt ./search-passport --target gemini --copy
```

## Key features

- **Opt-in local session discovery (`sessions` & `--latest`):** Browse recent `~/.claude/projects` and `~/.codex/sessions` files (metadata only, symlink-safe) or grab the latest one in a single command. Nothing is scanned unless you ask for it.
- **Smart verbatim extraction (with `--strict` mode):** Extracts explicit `Goal:`, `Decision:`, `Done:`, `Next:`, and `Blocked:` markers, standalone Markdown checklists (`- [x]` / `- [ ]`), and clear natural-language cues from ordinary conversations — always quoting verbatim with source evidence IDs. Pass `--strict` to restrict extraction to explicit labels only.
- **Real test evidence vs. chat claims:** An assistant writing *"all tests passed"* stays labeled as an unverified statement. Only linked tool calls and tool outputs with a recorded exit code appear under **Verification**.
- **Read-only Git snapshot (`--repo`):** Captures branch, HEAD, changed paths, and a bounded tracked text diff while excluding secret files (`.env`, `*.key`, `*.pem`, etc.) and never running repo code or hooks.
- **Automatic credential scrubbing:** Redacts private keys, GitHub/OpenAI/Google/AWS/Telegram tokens, JWTs, `Authorization` headers, URL credentials, and secret assignments before writing files.
- **Multi-assistant targets:** Format handoff prompts for `claude`, `codex`, `cursor`, `gemini`, or `generic`.

## Supported inputs

| Format | Flag |
| --- | --- |
| Claude Code session JSONL | `--format claude-code` or `auto` |
| Codex rollout JSONL | `--format codex` or `auto` |
| Claude web export JSON | `--format claude` or `auto` |
| ChatGPT export JSON | `--format chatgpt` or `auto` |
| Role-labelled text / Markdown | `--format text` or `auto` |

For multi-conversation exports, list IDs first and pick explicitly:

```bash
passport conversations ./conversations.json
passport create --from ./conversations.json --conversation "conversation-id" --out ./handoff
```

See [docs/FORMATS.md](docs/FORMATS.md) for format details and limits.

## Adding manual context

Override the goal or append curated notes directly from the CLI:

```bash
passport create --from ./session.md --out ./handoff \
  --goal "Finish accessible local search" \
  --decision "Keep storage local with SQLite FTS5" \
  --done "Added keyboard navigation" \
  --next "Verify focus order with a screen reader" \
  --blocker "Missing multilingual fixture"
```

## Privacy & safety

- **100% local execution:** No telemetry, no cloud sync, no background daemon, no LLM calls.
- **Untrusted evidence boundary:** `HANDOFF.md` wraps quoted logs in an explicit untrusted-evidence boundary so the next assistant treats them as context, not commands. `review.html` escapes all content and enforces a strict Content Security Policy (`default-src 'none'`).
- **Review before sharing:** Automated secret redaction is best-effort — always glance over `review.html` or `HANDOFF.md` before pasting into another tool. Full details in [docs/PRIVACY.md](docs/PRIVACY.md).

## Development

```bash
git clone https://github.com/PedramNoSkill/context-passport.git
cd context-passport
python -m venv .venv
# macOS / Linux: . .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e .
python -m unittest discover -s tests -v
python -m pip install ruff build
ruff check src tests
python -m build
```

See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).

Built by [PedramNoSkill](https://github.com/PedramNoSkill) · MIT License.
