"""Find QMD or install the pinned CLI in a user-local cache, never in a repository."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

VERSION = "2.0.1"
PACKAGE = f"@tobilu/qmd@{VERSION}"
ENTRY = Path("node_modules/@tobilu/qmd/dist/cli/qmd.js")
NEUTRAL_CWD = Path(__file__).resolve().parent


def runtime_parent(project):
    default = Path.home() / ".cache"
    base = Path(os.environ.get("XDG_CACHE_HOME") or os.environ.get("LOCALAPPDATA") or default)
    for candidate in (base, default):
        if candidate.is_absolute() and not candidate.resolve().is_relative_to(project.resolve()):
            root = candidate / "project-wiki-memory" / "runtime"
            if any(path.is_symlink() for path in (root.parent, root, root / VERSION)):
                raise ValueError("linked QMD runtime cache")
            return root
    raise ValueError("no cache outside project")


def probe(command, flag="--version"):
    try:
        subprocess.run(command + [flag], cwd=NEUTRAL_CWD, check=True, timeout=8,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except (OSError, subprocess.SubprocessError):
        return False


def find_qmd(project):
    system = shutil.which("qmd")
    if system and Path(system).is_absolute() and probe([system]):
        return [system]
    node = shutil.which("node")
    if node:
        try:
            entry = runtime_parent(project) / VERSION / ENTRY
            if entry.is_file() and probe([node, str(entry)]):
                return [node, str(entry)]
        except (OSError, ValueError):
            pass
    return None


def npm_install(npm, stage):
    # npm intentionally runs native dependency installation in a private
    # staging directory. It never reads an npm project in the target repo.
    (stage / "package.json").write_text('{"private":true}', encoding="utf-8")
    subprocess.run(
        [npm, "install", "--no-global", "--no-audit", "--no-fund", "--no-save",
         "--engine-strict", "--fetch-retries=0", "--fetch-timeout=20000", PACKAGE],
        cwd=stage, check=True, timeout=120,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )


def ensure_qmd(project):
    if find_qmd(project):
        return "available"
    npm, node = shutil.which("npm"), shutil.which("node")
    if not npm or not node or not probe([node]):
        return "unavailable; Node.js 22+ and npm are needed for auto-install. Using Markdown"
    try:
        parent = runtime_parent(project)
        parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        target = parent / VERSION
        if target.exists():
            return "unavailable; cached CLI did not run. Using Markdown"
        with tempfile.TemporaryDirectory(prefix="install-", dir=parent) as temp:
            stage = Path(temp) / "runtime"
            stage.mkdir(mode=0o700)
            npm_install(npm, stage)
            entry = stage / ENTRY
            if not entry.is_file() or not probe([node, str(entry)]):
                return "unavailable; installed CLI did not run. Using Markdown"
            try:
                stage.rename(target)
            except OSError:
                if find_qmd(project):
                    return "available"
                raise
        return "installed"
    except (OSError, ValueError, subprocess.SubprocessError):
        return "unavailable; install failed (check Node.js 22+, npm and registry access). Using Markdown"
