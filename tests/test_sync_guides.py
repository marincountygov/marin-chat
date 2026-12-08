#!/usr/bin/env python3
"""Offline tests for scripts/sync-guides.py, with a made-up marin-skills folder."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("sync_guides", ROOT / "scripts/sync-guides.py")
assert SPEC and SPEC.loader
SYNC = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SYNC)


class SyncGuidesTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.app = Path(temp.name) / "app"
        self.skills = Path(temp.name) / "skills"
        self.app.mkdir()
        for name in ("index.html", "security.json"):
            shutil.copy(ROOT / name, self.app / name)
        patch = mock.patch.object(SYNC, "commit_of", return_value="abc123")
        patch.start()
        self.addCleanup(patch.stop)
        self.guide("first", "First thing")
        self.guide("second", "Second thing")

    def guide(self, gid: str, title: str, status: str = "approved", body: str = "## What you do\n\n- Go.\n",
              prompt: str = "Do <this> & that.\n", **extra):
        folder = self.skills / "skill/guides" / gid
        (folder / "steps").mkdir(parents=True, exist_ok=True)
        (folder / "prompts").mkdir(exist_ok=True)
        data = {"id": gid, "title": title, "description": "A short line", "status": status, "approvedBy": "Owner",
                "approvedOn": "2026-01-01", "reviewBy": "2099-01-01", "dataWarning": "Take care.",
                "icon": {"lucide": "eye", "markup": '<circle cx="12" cy="12" r="3"/>'},
                "steps": [{"id": "run", "title": "Run", "body": "steps/run.md",
                           "prompts": [{"file": "prompts/p.md", "title": "The prompt"}]}], **extra}
        (folder / "guide.json").write_text(json.dumps(data), encoding="utf-8")
        (folder / "steps/run.md").write_text(body, encoding="utf-8")
        (folder / "prompts/p.md").write_text(prompt, encoding="utf-8")

    def write(self) -> bool:
        return SYNC.write(self.app, self.skills)

    def cards(self) -> list[str]:
        return [c["id"] for c in json.loads((self.app / "home.json").read_text())["cards"]]

    def test_only_approved_guides_show(self):
        self.guide("draft", "A draft", status="draft")
        self.guide("tested", "A tested one", status="tested")
        self.write()
        self.assertEqual(self.cards(), ["first", "second"])
        self.assertEqual(sorted(p.name for p in (self.app / "guides").iterdir()), ["first", "second"])
        SYNC.check(self.app)

    def test_losing_approval_removes_the_guide(self):
        self.write()
        self.guide("second", "Second thing", status="tested")
        self.assertTrue(self.write())
        self.assertEqual(self.cards(), ["first"])
        self.assertFalse((self.app / "guides/second").exists() or (self.app / "content/second").exists())
        self.assertNotIn("guides/second", (self.app / "index.html").read_text())

    def test_no_approved_guide_changes_nothing(self):
        self.write()
        self.guide("first", "First thing", status="draft")
        self.guide("second", "Second thing", status="draft")
        with self.assertRaisesRegex(ValueError, "No guide is approved"):
            self.write()
        self.assertEqual(self.cards(), ["first", "second"])

    def test_second_run_changes_nothing_and_keeps_the_lock(self):
        self.write()
        with mock.patch.object(SYNC, "commit_of", return_value="later"):
            self.assertFalse(self.write())
        self.assertEqual((self.app / SYNC.LOCK).read_text(), "marin-skills abc123\n")

    def test_check_finds_hand_edits(self):
        self.write()
        for name in ("guides/first/index.html", "content/first/prompts/p.md", "home.json"):
            path = self.app / name
            original = path.read_text()
            path.write_text(original.replace("that", "other").replace("A short line", "Changed"))
            with self.subTest(name=name), self.assertRaises(ValueError):
                SYNC.check(self.app)
            path.write_text(original)
        SYNC.check(self.app)

    def test_text_is_escaped(self):
        self.guide("first", "First <b>", body="Say <b>hi</b> & [go](https://example.invalid/?a=1&b=2).\n"
                   .replace("Say <b>", "Say a <b>"))
        self.write()
        page = (self.app / "guides/first/index.html").read_text()
        self.assertIn("Do &lt;this&gt; &amp; that.", page)
        self.assertIn("Say a &lt;b&gt;hi&lt;/b&gt; &amp;", page)
        self.assertIn('<a href="https://example.invalid/?a=1&amp;b=2">go</a>', page)
        self.assertIn("First &lt;b&gt;", page)

    def test_a_named_guide_becomes_a_link(self):
        self.guide("first", "First thing", body="Use the Second thing guide next.\n")
        self.write()
        self.assertIn('the <a href="../second/">Second thing guide</a>', (self.app / "guides/first/index.html").read_text())

    def test_unsafe_input_stops_the_sync(self):
        cases = {
            "script link": {"body": "[x](javascript:alert(1))\n"},
            "raw block": {"body": "<script>x</script>\n"},
            "nested list": {"body": "- one\n  - two\n"},
            "include outside the skill": {"body": "<!-- include: ../secret.md -->\n"},
            "icon with a handler": {"icon": {"lucide": "eye", "markup": '<path d="M1 1" onload="x"/>'}},
            "step file outside": {"steps": [{"id": "run", "title": "Run", "body": "../run.md"}]},
            "shell id": {"steps": [{"id": "about", "title": "About", "body": "steps/run.md"}]},
        }
        for label, change in cases.items():
            self.guide("first", "First thing", **change)
            with self.subTest(label), self.assertRaises(ValueError):
                self.write()

    def test_a_linked_file_is_refused(self):
        secret = self.skills / "secret.md"
        secret.write_text("private")
        prompt = self.skills / "skill/guides/first/prompts/p.md"
        prompt.unlink()
        prompt.symlink_to(secret)
        with self.assertRaisesRegex(ValueError, "plain file"):
            self.write()


if __name__ == "__main__":
    unittest.main(verbosity=1)
