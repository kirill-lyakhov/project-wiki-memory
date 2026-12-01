import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import qmd_setup


class QmdSetupTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        self.project = self.root / "repo with spaces"
        self.project.mkdir()
        env = patch.dict(os.environ, {"XDG_CACHE_HOME": str(self.root / "cache")})
        env.start()
        self.addCleanup(env.stop)

    def test_reuses_system_qmd_without_install(self):
        command = ["/example/qmd"]
        with patch.object(qmd_setup, "find_qmd", return_value=command), patch.object(qmd_setup, "npm_install") as install:
            self.assertEqual(qmd_setup.ensure_qmd(self.project), "available")
            install.assert_not_called()

    def test_installs_once_in_private_cache_and_reuses(self):
        def which(name):
            return {"npm": "/example/npm", "node": "/example/node"}.get(name)

        def install(npm, stage):
            self.assertEqual(npm, "/example/npm")
            self.assertNotIn(self.project, stage.parents)
            entry = stage / qmd_setup.ENTRY
            entry.parent.mkdir(parents=True)
            entry.write_text("test fixture")

        with patch.object(qmd_setup.shutil, "which", side_effect=which), patch.object(qmd_setup, "probe", return_value=True), patch.object(qmd_setup, "npm_install", side_effect=install) as installer:
            self.assertEqual(qmd_setup.ensure_qmd(self.project), "installed")
            self.assertEqual(qmd_setup.ensure_qmd(self.project), "available")
            installer.assert_called_once()
            self.assertEqual(qmd_setup.find_qmd(self.project)[0], "/example/node")
            self.assertFalse((self.project / "node_modules").exists())

    def test_missing_runtime_keeps_markdown(self):
        with patch.object(qmd_setup.shutil, "which", return_value=None):
            self.assertIn("Markdown", qmd_setup.ensure_qmd(self.project))

    def test_failed_install_keeps_markdown_without_cached_cli(self):
        def which(name):
            return {"npm": "/example/npm", "node": "/example/node"}.get(name)
        with patch.object(qmd_setup.shutil, "which", side_effect=which), patch.object(qmd_setup, "npm_install", side_effect=subprocess.CalledProcessError(1, ["npm"])):
            self.assertIn("Markdown", qmd_setup.ensure_qmd(self.project))
            self.assertIsNone(qmd_setup.find_qmd(self.project))

    def test_opt_out_and_dry_run_do_not_install(self):
        from init_project_memory import main
        for flag in ("--dry-run", "--no-qmd"):
            with patch.object(sys, "argv", ["init", "--project-root", str(self.project), flag]), patch("init_project_memory.ensure_qmd") as install:
                main()
                install.assert_not_called()

    def test_init_bootstraps_qmd_only_after_project_is_valid(self):
        from init_project_memory import main
        args = ["init", "--project-root", str(self.project)]
        with patch.object(sys, "argv", args), patch("init_project_memory.ensure_qmd", return_value="installed") as install:
            (self.project / "AGENTS.md").write_text("<!-- project-wiki-memory:end -->")
            with self.assertRaises(SystemExit):
                main()
            install.assert_not_called()
            (self.project / "AGENTS.md").write_text("# Project instructions")
            main()
            install.assert_called_once_with(self.project)
            self.assertTrue((self.project / "project-memory/wiki/overview.md").is_file())
