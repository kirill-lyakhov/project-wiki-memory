#!/usr/bin/env python3
"""Retrieve note paths from one project's wiki; never index raw/ or other projects."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote

from qmd_setup import find_qmd


def collect(wiki):
    notes, linked = {}, False
    for folder, dirs, files in os.walk(wiki, followlinks=False):
        root = Path(folder)
        for name in list(dirs):
            if (root / name).is_symlink():
                linked = True
                dirs.remove(name)
        for name in files:
            path = root / name
            if path.is_symlink():
                linked = True
            elif path.suffix == ".md" and path.is_file():
                notes[path.relative_to(wiki).as_posix()] = path
            elif not path.is_file():
                linked = True
    return notes, linked


def qmd_search(executable, project, wiki, notes, query, limit):
    # Use isolated settings and data and a neutral cwd, never project .qmd.yml or
    # a user's shared collections, models, hooks, or remote endpoint overrides.
    base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    if not base.is_absolute() or base.resolve().is_relative_to(project):
        base = Path.home() / ".cache"
    key = hashlib.sha256(os.fsencode(project)).hexdigest()[:24]
    data = base / "project-wiki-memory" / key
    for p in (data.parent, data, data / "config", data / "cache"):
        if p.is_symlink():
            raise ValueError("linked QMD cache")
        p.mkdir(mode=0o700, parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith("QMD_")}
    env.update(XDG_CONFIG_HOME=str(data / "config"), XDG_CACHE_HOME=str(data / "cache"))

    def run(*args):
        return subprocess.run(
            [*executable, *args], env=env, cwd=data, check=True, timeout=12,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
        ).stdout

    marker = data / "initialized"
    if not marker.is_file():
        try:
            run("collection", "add", str(wiki), "--name", "wiki", "--mask", "**/*.md")
        except subprocess.CalledProcessError:
            # An interrupted first run may have created the collection already.
            run("collection", "show", "wiki")
        marker.touch()
    run("update")
    rows = json.loads(run("search", query, "-c", "wiki", "--json", "-n", str(limit)))
    if not isinstance(rows, list):
        raise ValueError("invalid QMD response")
    matches = []
    for row in rows:
        path = row.get("file", "")
        if not path.startswith("qmd://wiki/"):
            continue
        relpath = path[len("qmd://wiki/"):]
        if relpath not in notes:
            relpath = unquote(relpath)
        if relpath in notes and relpath not in matches:
            matches.append(relpath)
    return matches[:limit]


def local_search(notes, query, limit):
    phrase = query.casefold()
    terms = set(re.findall(r"\w+", phrase))
    ranked = []
    for name, path in notes.items():
        try:
            with path.open(encoding="utf-8", errors="replace") as stream:
                text = name.casefold() + "\n" + stream.read(1024 * 1024).casefold()
        except OSError:
            continue
        hits = sum(term in text for term in terms)
        if phrase in text or (terms and hits == len(terms)):
            ranked.append((phrase in text, hits, name))
    ranked.sort(key=lambda hit: (-hit[0], -hit[1], hit[2]))
    return [hit[2] for hit in ranked[:limit]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", required=True, type=Path)
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--no-qmd", action="store_true", help="Search Markdown directly.")
    parser.add_argument("query")
    opts = parser.parse_args()
    project = opts.project_root.resolve()
    wiki = project / "project-memory" / "wiki"
    query = opts.query.strip()
    if not 1 <= opts.limit <= 20 or not query or len(query) > 1024:
        parser.error("Use a nonempty query of at most 1024 characters and --limit 1–20.")
    if not wiki.is_dir() or wiki.resolve() != wiki:
        parser.error("A real project-memory/wiki directory is required.")
    notes, linked = collect(wiki)
    backend, fallback = "files", None
    names = []
    executable = find_qmd(project) if not opts.no_qmd and notes and not linked and not query.startswith("-") else None
    if executable:
        try:
            names = qmd_search(executable, project, wiki, notes, query, opts.limit)
            backend = "qmd"
        except (OSError, ValueError, subprocess.SubprocessError, AttributeError):
            fallback = "QMD unavailable or index refresh failed"
    if not names:
        local = local_search(notes, query, opts.limit)
        if local or backend != "qmd":
            names, backend = local, "files"
    output = {"backend": backend, "results": [
        {"path": notes[name].relative_to(project).as_posix()} for name in names
    ]}
    if fallback:
        output["fallback"] = fallback
    print(json.dumps(output, ensure_ascii=False))


if __name__ == "__main__":
    main()
