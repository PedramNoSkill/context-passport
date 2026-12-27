from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import io
import unittest


class CliHelpTests(unittest.TestCase):
    def test_help_and_version_need_no_credentials(self):
        from context_passport.cli import main
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["--version"]), 0)
        self.assertIn("0.2.0", out.getvalue())
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main([]), 0)
        for command in ("create", "sessions", "inspect", "prompt", "conversations", "demo"):
            self.assertIn(command, out.getvalue())
        error = io.StringIO()
        with redirect_stderr(error):
            self.assertEqual(main(["not-a-command"]), 2)
        self.assertNotIn("Traceback", error.getvalue())

    def test_create_inspect_and_prompt_roundtrip(self):
        from context_passport.cli import main
        from pathlib import Path
        import json
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            source = root / "conversation.txt"
            source.write_text("User: Build a local notes app.\nAssistant: Decision: Keep data on disk.\nNext: Add keyboard shortcuts.\n")
            output = root / "passport"
            out = io.StringIO()
            with redirect_stdout(out):
                code = main(["create", "--from", str(source), "--out", str(output), "--target", "codex", "--goal", "Finish the notes app."])
            self.assertEqual(code, 0)
            self.assertTrue((output / "passport.json").is_file())
            data = json.loads((output / "passport.json").read_text(encoding="utf-8"))
            self.assertEqual(data["target"], "codex")
            self.assertEqual(data["sections"]["goal"][0]["text"], "Finish the notes app.")
            self.assertEqual(set(p.name for p in output.iterdir()), {"passport.json", "HANDOFF.md", "review.html"})
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(main(["inspect", str(output)]), 0)
            self.assertIn("Finish the notes app.", out.getvalue())
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(main(["prompt", str(output), "--target", "claude"]), 0)
            self.assertIn("Finish the notes app.", out.getvalue())
            error = io.StringIO()
            with redirect_stderr(error):
                self.assertEqual(main(["create", "--from", str(source), "--out", str(output)]), 2)
            self.assertNotIn("Traceback", error.getvalue())

    def test_redacted_demo_can_be_inspected_and_prompted_idempotently(self):
        from context_passport.cli import main
        from pathlib import Path
        import json
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp).resolve() / "demo"
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(["demo", "--out", str(output)]), 0)
            data = json.loads((output / "passport.json").read_text(encoding="utf-8"))
            self.assertGreater(data["redactions"]["total"], 0)
            stream = io.StringIO()
            with redirect_stdout(stream):
                self.assertEqual(main(["inspect", str(output), "--json"]), 0)
            inspected = json.loads(stream.getvalue())
            self.assertEqual(inspected["redactions"], data["redactions"])
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(["prompt", str(output)]), 0)
            self.assertNotIn("demo-only-not-a-real-credential", json.dumps(inspected))

    def test_sessions_and_create_latest_and_strict_flags(self):
        from context_passport.cli import main
        from pathlib import Path
        import json
        import os
        import tempfile
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            claude_dir = home / ".claude" / "projects" / "demo-proj"
            claude_dir.mkdir(parents=True)
            session = claude_dir / "latest.jsonl"
            session.write_text(
                '{"sessionId":"s1","message":{"role":"user","content":"Ship search feature."}}\n'
                '{"sessionId":"s1","message":{"role":"assistant","content":"Let\'s go with SQLite FTS5.\\nImplemented the tokenizer."}}\n',
                encoding="utf-8",
            )
            os.utime(session, (1700009000, 1700009000))

            with patch("pathlib.Path.home", return_value=home):
                out = io.StringIO()
                with redirect_stdout(out):
                    self.assertEqual(main(["sessions", "--json"]), 0)
                listed = json.loads(out.getvalue())
                self.assertEqual(len(listed), 1)
                self.assertEqual(listed[0]["source"], "claude-code")

                output_smart = home / "out-smart"
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(main(["create", "--latest", "claude-code", "--target", "cursor", "--out", str(output_smart)]), 0)
                smart_data = json.loads((output_smart / "passport.json").read_text(encoding="utf-8"))
                self.assertEqual(smart_data["target"], "cursor")
                self.assertTrue(smart_data["sections"]["decisions"])
                self.assertTrue(smart_data["sections"]["completed"])

                output_strict = home / "out-strict"
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(main(["create", "--latest", "--strict", "--out", str(output_strict)]), 0)
                strict_data = json.loads((output_strict / "passport.json").read_text(encoding="utf-8"))
                self.assertEqual(strict_data["sections"]["decisions"], [])
                self.assertEqual(strict_data["sections"]["completed"], [])

                text_out = io.StringIO()
                with redirect_stdout(text_out):
                    self.assertEqual(main(["sessions"]), 0)
                self.assertIn("claude-code", text_out.getvalue())
                self.assertIn("demo-proj", text_out.getvalue())

                copied = []
                with patch("context_passport.cli._copy_to_clipboard", side_effect=lambda txt: copied.append(txt) or True):
                    prompt_out = io.StringIO()
                    prompt_err = io.StringIO()
                    with redirect_stdout(prompt_out), redirect_stderr(prompt_err):
                        self.assertEqual(main(["prompt", str(output_smart), "--copy"]), 0)
                    self.assertEqual(len(copied), 1)
                    self.assertIn("Copied handoff to clipboard", prompt_err.getvalue())


if __name__ == "__main__":
    unittest.main()
