import contextlib
from datetime import datetime
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins/handoff-kit/scripts"))
import main
import settings

NOW = datetime.fromisoformat("2026-02-03T10:05:00+09:00")
FILLED = """# Sample

## Goal
Reach the goal.

## Reason
- The session is nearly full.
- source: `notes.md`

## Done when
- [ ] Count the lines | check: `ls | wc -l` prints 3 | result:

## Session id
- first

## Start prompt
Run `count.py` and compare the result with `notes.md`.

## Log
- 2026-01-01T10:00:00+09:00 | created | first
"""


def quiet(call, *args, **kwargs):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        result = call(*args, **kwargs)
    return result, out.getvalue()


def notes(text):
    return {key: found for key, found in main.judge(text)}


class HandoffTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        env = patch.dict(os.environ, {"HOME": str(self.root)}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        self.cfg = settings.load(str(self.root))

    def test_missing_folder_says_what_to_do(self):
        with self.assertRaisesRegex(ValueError, "Run setup --directory"):
            settings.load()
        with self.assertRaisesRegex(ValueError, "Folder not found: .*absent"):
            settings.load(str(self.root / "absent"))

    def put(self, text=FILLED, ident="20260101-1000-sample"):
        path = self.root / (ident + ".md")
        path.write_text(text, encoding="utf-8")
        return path

    def test_new_stamps_the_time_and_looks_up_the_session(self):
        with patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "abc"}):
            path, _ = quiet(main.new, self.cfg, "sample", now=NOW)
        self.assertEqual(path.name, "20260203-1005-sample.md")
        self.assertIn("2026-02-03T10:05:00+09:00 | created | abc", path.read_text(encoding="utf-8"))

    def test_new_does_not_replace_a_file(self):
        path, _ = quiet(main.new, self.cfg, "sample", now=NOW)
        path.write_text("kept", encoding="utf-8")
        with self.assertRaises(OSError):
            main.new(self.cfg, "sample", now=NOW)
        self.assertEqual(path.read_text(encoding="utf-8"), "kept")
        with self.assertRaises(ValueError):
            main.new(self.cfg, "../outside", now=NOW)

    def test_blank_template_is_not_ready_in_both_languages(self):
        for lang in ("en", "ko"):
            path, _ = quiet(main.new, dict(self.cfg, language=lang), "blank-" + lang, now=NOW)
            found = notes(path.read_text(encoding="utf-8"))
            self.assertEqual([key for key, value in found.items() if value], ["goal", "reason", "done", "prompt"])

    def test_filled_handoff_is_ready_and_prints_the_prompt(self):
        ready, text = quiet(main.report, "sample", FILLED, "en")
        self.assertTrue(ready)
        self.assertIn("Run `count.py` and compare", text)

    def test_korean_handoff_is_ready(self):
        text = FILLED
        for key, names in main.TITLES.items():
            text = text.replace("## " + names["en"], "## " + names["ko"])
        text = text.replace("- source:", "- 근거 파일:").replace("check:", "확인:").replace("result:", "결과:")
        self.assertFalse(any(notes(text).values()))

    def test_vague_criteria_are_rejected(self):
        for check in ("it works well", "`run.py` works correctly", "잘 동작함", "`run.py` 정상 작동"):
            text = FILLED.replace("`ls | wc -l` prints 3", check)
            self.assertIn("vague words", notes(text)["done"][0])

    def test_criterion_needs_a_target_and_an_outcome(self):
        done = lambda check: notes(FILLED.replace("`ls | wc -l` prints 3", check))["done"]
        self.assertIn("backticks", done("three lines are printed")[0])
        self.assertIn("passing looks like", done("`ls`")[0])
        self.assertIn("no check", done("")[0])
        self.assertEqual(done("the title says `works well`"), [])

    def test_reason_needs_a_sentence_and_a_source(self):
        self.assertEqual(notes(FILLED.replace("- source: `notes.md`\n", ""))["reason"], ["no source file"])
        self.assertEqual(notes(FILLED.replace("- The session is nearly full.\n", ""))["reason"], ["no sentence that says why"])

    def test_unknown_session_needs_a_reason(self):
        self.assertTrue(notes(FILLED.replace("- first\n", "- unknown\n"))["session"])
        self.assertFalse(notes(FILLED.replace("- first\n", "- unknown: started by hand\n"))["session"])

    def test_take_appends_one_line_and_only_once(self):
        path = self.put()
        self.assertTrue(quiet(main.move, path, "taken", "second", "en", NOW)[0])
        text = path.read_text(encoding="utf-8")
        self.assertEqual(text, FILLED + "- 2026-02-03T10:05:00+09:00 | taken | second\n")
        with self.assertRaises(ValueError):
            main.move(path, "taken", "third", "en", NOW)
        self.assertEqual(path.read_text(encoding="utf-8"), text)

    def test_take_refuses_a_handoff_that_is_not_ready(self):
        text = FILLED.replace("`ls | wc -l` prints 3", "it works well")
        path = self.put(text)
        self.assertFalse(quiet(main.move, path, "taken", "second", "en", NOW)[0])
        self.assertEqual(path.read_text(encoding="utf-8"), text)

    def test_close_needs_a_checked_box_and_a_result(self):
        path = self.put()
        with self.assertRaises(ValueError):
            main.move(path, "closed", "second", "en", NOW)
        quiet(main.move, path, "taken", "second", "en", NOW)
        taken = path.read_text(encoding="utf-8")
        for text in (taken, taken.replace("- [ ]", "- [x]"), taken.replace("result:", "result: 3")):
            path.write_text(text, encoding="utf-8")
            self.assertFalse(quiet(main.move, path, "closed", "second", "en", NOW)[0])
            self.assertEqual(path.read_text(encoding="utf-8"), text)
        path.write_text(taken.replace("- [ ]", "- [x]").replace("result:", "result: 3"), encoding="utf-8")
        self.assertTrue(quiet(main.move, path, "closed", "second", "en", NOW)[0])
        self.assertIn("| closed | second", path.read_text(encoding="utf-8"))

    def test_list_keeps_old_open_handoffs_visible(self):
        self.put()
        taken = self.put(ident="20250101-1000-older")
        quiet(main.move, taken, "taken", "second", "en", NOW)
        self.put("# Broken\n", "20260101-1001-broken")
        self.put("# Notes\n", "README")
        text = quiet(main.listing, self.cfg, now=NOW)[1]
        self.assertIn("20260101-1000-sample | waiting | 33 |", text)
        self.assertIn("20250101-1000-older | taken | 33 |", text)
        self.assertIn("20260101-1001-broken | unreadable", text)
        self.assertNotIn("README", text)
        self.assertIn("Waiting 1 | Taken 1 | Closed 0 | Unreadable 1", text)

    def test_find_accepts_a_unique_short_name(self):
        path = self.put()
        self.assertEqual(main.find(self.cfg, "sample"), path)
        self.put(ident="20260102-1000-sample")
        with self.assertRaises(ValueError):
            main.find(self.cfg, "sample")

    def test_log_must_stay_last(self):
        with self.assertRaises(ValueError):
            main.judge(FILLED + "\n## Extra\ntext\n")

    def test_example_runs_from_vague_to_closed(self):
        text = quiet(main.example)[1]
        self.assertIn('vague words "works well"', text)
        self.assertIn("Not closed. 2 of 2", text)
        self.assertIn("Closed at 2026-01-07T09:45:00+09:00", text)


if __name__ == "__main__":
    unittest.main()
