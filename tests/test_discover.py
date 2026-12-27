"""Opt-in local session discovery must stay metadata-only, bounded, and symlink-safe."""
from __future__ import annotations

import os
from pathlib import Path
import tempfile
import unittest


class DiscoverSessionsTests(unittest.TestCase):
    def test_discovers_claude_code_and_codex_sessions_newest_first(self):
        from context_passport.discover import discover_sessions, latest_session

        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            claude_dir = home / ".claude" / "projects" / "my-notes-app"
            codex_dir = home / ".codex" / "sessions" / "2026" / "12" / "27"
            claude_dir.mkdir(parents=True)
            codex_dir.mkdir(parents=True)

            older = claude_dir / "session-old.jsonl"
            older.write_text('{"sessionId":"s1","message":{"role":"user","content":"Old"}}\n', encoding="utf-8")
            os.utime(older, (1700000000, 1700000000))

            newer = codex_dir / "rollout-new.jsonl"
            newer.write_text('{"type":"session_meta","payload":{"id":"c1"}}\n', encoding="utf-8")
            os.utime(newer, (1700005000, 1700005000))

            # Empty files and non-jsonl files are ignored.
            (claude_dir / "empty.jsonl").write_text("", encoding="utf-8")
            (codex_dir / "notes.txt").write_text("ignore", encoding="utf-8")

            all_sessions = discover_sessions(source="all", limit=10, home=home)
            self.assertEqual(len(all_sessions), 2)
            self.assertEqual(all_sessions[0]["source"], "codex")
            self.assertEqual(all_sessions[0]["name"], "rollout-new.jsonl")
            self.assertEqual(all_sessions[0]["path"], str(newer))
            self.assertEqual(all_sessions[1]["source"], "claude-code")
            self.assertEqual(all_sessions[1]["project"], "my-notes-app")

            claude_only = discover_sessions(source="claude-code", limit=10, home=home)
            self.assertEqual(len(claude_only), 1)
            self.assertEqual(claude_only[0]["name"], "session-old.jsonl")

            latest = latest_session(source="all", home=home)
            self.assertEqual(latest["path"], str(newer))

            latest_claude = latest_session(source="claude-code", home=home)
            self.assertEqual(latest_claude["path"], str(older))

    def test_validates_arguments_and_handles_missing_directories(self):
        from context_passport.discover import discover_sessions, latest_session

        with tempfile.TemporaryDirectory() as tmp:
            empty_home = Path(tmp).resolve()
            self.assertEqual(discover_sessions(source="all", home=empty_home), [])
            with self.assertRaisesRegex(ValueError, "No local"):
                latest_session(source="claude-code", home=empty_home)
            with self.assertRaisesRegex(ValueError, "Unknown session source"):
                discover_sessions(source="invalid", home=empty_home)
            with self.assertRaisesRegex(ValueError, "limit"):
                discover_sessions(limit=0, home=empty_home)

    def test_limit_and_max_scan_bound_results(self):
        from context_passport.discover import discover_sessions

        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            claude_dir = home / ".claude" / "projects" / "app"
            claude_dir.mkdir(parents=True)
            for idx in range(5):
                f = claude_dir / f"s{idx}.jsonl"
                f.write_text('{"message":{"role":"user","content":"hi"}}\n', encoding="utf-8")
                os.utime(f, (1700000000 + idx * 10, 1700000000 + idx * 10))
            limited = discover_sessions(source="claude-code", limit=2, home=home)
            self.assertEqual([item["name"] for item in limited], ["s4.jsonl", "s3.jsonl"])


if __name__ == "__main__":
    unittest.main()
