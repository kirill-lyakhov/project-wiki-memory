import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
START = "<!-- project-wiki-memory:start -->"
END = "<!-- project-wiki-memory:end -->"


class MemoryTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "sample project"
        self.root.mkdir()
        self.agents = self.root / "AGENTS.md"

    def run_script(self, name, *args, **kwargs):
        return subprocess.run(
            [sys.executable, str(SCRIPTS / name), "--project-root", str(self.root), *args],
            text=True, capture_output=True, **kwargs,
        )

    def init(self, *args):
        return self.run_script("init_project_memory.py", *args)

    def test_bad_markers_do_not_write(self):
        for text in (END, START, END + "\n" + START, (START + "\n" + END + "\n") * 2):
            with self.subTest(text=text):
                self.agents.write_text(text)
                self.assertNotEqual(self.init().returncode, 0)
                self.assertEqual(self.agents.read_text(), text)
                self.assertFalse((self.root / "project-memory").exists())

    def test_preserves_existing_files_and_is_repeatable(self):
        self.agents.write_bytes(b"# Original\r\n\r\nKeep this.\r\n")
        first = self.init()
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertTrue(self.agents.read_bytes().startswith(b"# Original\r\n\r\nKeep this.\r\n"))
        before = self.agents.read_bytes()
        wiki = self.root / "project-memory/wiki"
        self.assertTrue((wiki / "decisions").is_dir())
        overview = wiki / "overview.md"
        self.assertIn("Next action", overview.read_text())
        overview.write_text("owner edits")
        self.assertIn("No changes needed", self.init().stdout)
        self.assertEqual(self.agents.read_bytes(), before)
        self.assertEqual(overview.read_text(), "owner edits")
        self.assertEqual(before.count(START.encode()), 1)

    def test_existing_marker_replaced_in_place_and_dry_run(self):
        self.agents.write_text(f"before\n{START}\nold\n{END}\nafter\n")
        before = self.agents.read_bytes()
        self.assertEqual(self.init("--dry-run").returncode, 0)
        self.assertEqual(self.agents.read_bytes(), before)
        self.assertFalse((self.root / "project-memory").exists())
        self.assertEqual(self.init().returncode, 0)
        self.assertTrue(self.agents.read_text().startswith("before\n" + START))
        self.assertTrue(self.agents.read_text().endswith(END + "\nafter\n"))

    def test_refuses_symlinked_destination(self):
        other = self.root.parent / "other"
        other.mkdir()
        (self.root / "project-memory").symlink_to(other, target_is_directory=True)
        self.assertNotEqual(self.init().returncode, 0)
        self.assertEqual(list(other.iterdir()), [])
        self.assertFalse(self.agents.exists())

    def search_fixture(self, qmd_available):
        self.assertEqual(self.init().returncode, 0)
        mem = self.root / "project-memory"
        wiki = mem / "wiki"
        path = wiki / "decisions/review.md"
        path.write_text("# Review\n\nПроверяем Playwright перед сдачей.\n")
        (mem / "raw/sources/private.md").write_text("Playwright: ЗАКРЫТЫЙ МАРКЕР")
        env = dict(os.environ, XDG_CACHE_HOME=str(self.root.parent / "cache"))
        if not qmd_available:
            env["PATH"] = "/usr/bin:/bin"
            (wiki / "external.md").symlink_to(mem / "raw/sources/private.md")
        def search(term):
            p = self.run_script("search_project_memory.py", term, env=env)
            self.assertEqual(p.returncode, 0, p.stderr)
            return json.loads(p.stdout)
        found = search("Проверяем")
        self.assertEqual(found["backend"], "qmd" if qmd_available else "files")
        self.assertEqual([x["path"] for x in found["results"]], ["project-memory/wiki/decisions/review.md"])
        self.assertEqual(search("МАРКЕР")["results"], [])
        path.write_text("Changed marker Zebra")
        self.assertEqual(search("Проверяем")["results"], [])
        self.assertEqual(len(search("Zebra")["results"]), 1)

    def test_fallback_is_scoped(self):
        self.search_fixture(False)

    def test_explicit_fallback(self):
        self.assertEqual(self.init().returncode, 0)
        note = self.root / "project-memory/wiki/decisions/x.md"
        note.write_text("A specific stamp")
        p = self.run_script("search_project_memory.py", "--no-qmd", "specific stamp")
        self.assertEqual(p.returncode, 0)
        self.assertEqual(json.loads(p.stdout), {"backend": "files", "results": [
            {"path": "project-memory/wiki/decisions/x.md"}
        ]})

    @unittest.skipUnless(shutil.which("qmd"), "qmd not installed")
    def test_named_cache_does_not_mix_projects(self):
        self.assertEqual(self.init().returncode, 0)
        note = self.root / "project-memory/wiki/decisions/x.md"
        note.write_text("ProjectZephyr")
        env = dict(os.environ, XDG_CACHE_HOME=str(self.root.parent / "cache"))
        first = self.run_script("search_project_memory.py", "ProjectZephyr", env=env)
        self.assertEqual(len(json.loads(first.stdout)["results"]), 1)
        self.root = self.root.parent / "other project"
        self.root.mkdir()
        self.assertEqual(self.init().returncode, 0)
        second = self.run_script("search_project_memory.py", "ProjectZephyr", env=env)
        self.assertEqual(json.loads(second.stdout), {"backend": "qmd", "results": []})

    @unittest.skipUnless(shutil.which("qmd"), "qmd not installed")
    def test_qmd_is_scoped_and_reads_latest_version(self):
        self.search_fixture(True)


if __name__ == "__main__":
    unittest.main()
