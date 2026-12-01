#!/usr/bin/env python3
"""Initialize an Obsidian-ready project memory vault."""

from __future__ import annotations

import argparse
import os
import stat
import tempfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from string import Template

from qmd_setup import ensure_qmd


SKILL_ROOT = Path(__file__).resolve().parents[1]
REFERENCES = SKILL_ROOT / "references"
START_MARKER = "<!-- project-wiki-memory:start -->"
END_MARKER = "<!-- project-wiki-memory:end -->"


@dataclass
class Action:
    kind: str
    path: Path
    detail: str


class Initializer:
    def __init__(self, project_root: Path, dry_run: bool = False) -> None:
        self.project_root = project_root.resolve()
        self.dry_run = dry_run
        self.actions: list[Action] = []
        self.today = date.today().isoformat()

    @property
    def vault(self) -> Path:
        return self.project_root / "project-memory"

    def record(self, kind: str, path: Path, detail: str) -> None:
        self.actions.append(Action(kind, path, detail))

    def mkdir(self, path: Path) -> None:
        if path.exists():
            return
        self.record("mkdir", path, "create directory")
        if not self.dry_run:
            path.mkdir(parents=True, exist_ok=True)

    def write_new(self, path: Path, content: str) -> None:
        if path.exists():
            return
        self.record("write", path, "create file")
        if not self.dry_run:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

    def read_template(self, name: str) -> str:
        return (REFERENCES / name).read_text(encoding="utf-8")

    def render(self, text: str) -> str:
        return (
            text.replace("{{date}}", self.today)
            .replace("{{project_name}}", self.project_root.name)
        )

    def directories(self) -> list[Path]:
        return [
            self.vault,
            self.vault / "raw",
            self.vault / "raw" / "sources",
            self.vault / "raw" / "assets",
            self.vault / "wiki",
            self.vault / "wiki" / "sources",
            self.vault / "wiki" / "entities",
            self.vault / "wiki" / "concepts",
            self.vault / "wiki" / "analyses",
            self.vault / "wiki" / "decisions",
        ]

    def init_dirs(self) -> None:
        for directory in self.directories():
            self.mkdir(directory)

    def base_view(self) -> str:
        return """filters:
  and:
    - 'file.ext == "md"'
    - 'file.inFolder("project-memory/wiki")'
properties:
  title:
    displayName: Title
  type:
    displayName: Type
  status:
    displayName: Status
  updated:
    displayName: Updated
  tags:
    displayName: Tags
  file.folder:
    displayName: Folder
  file.mtime:
    displayName: Modified
views:
  - type: table
    name: "All pages"
    order:
      - file.name
      - title
      - type
      - status
      - updated
      - tags
      - file.folder
  - type: table
    name: "Concepts"
    filters:
      and:
        - 'type == "concept"'
    order:
      - file.name
      - title
      - status
      - updated
      - tags
  - type: table
    name: "Sources"
    filters:
      and:
        - 'type == "source"'
    order:
      - file.name
      - title
      - source_type
      - source_path
      - updated
  - type: table
    name: "Decisions"
    filters:
      and:
        - 'type == "decision"'
    order:
      - title
      - status
      - updated
      - superseded_by
  - type: table
    name: "Maintenance"
    filters:
      or:
        - 'type == "questions"'
        - 'type == "contradictions"'
        - 'type == "log"'
    order:
      - file.name
      - title
      - type
      - updated
"""

    def frontmatter(self, page_type: str, title: str, tags: list[str]) -> str:
        tag_lines = "\n".join(f"  - {tag}" for tag in tags)
        return Template(
            """---
type: $page_type
title: "$title"
aliases: []
status: active
created: $today
updated: $today
tags:
$tag_lines
---
"""
        ).substitute(
            page_type=page_type,
            title=title,
            today=self.today,
            tag_lines=tag_lines,
        )

    def init_core_pages(self) -> None:
        schema = self.render(self.read_template("schema-template.md"))
        self.write_new(self.vault / "schema.md", schema)
        self.write_new(self.vault / "project-memory.base", self.base_view())

        pages = {
            self.vault / "wiki" / "index.md": self.frontmatter(
                "index", "Project Memory Index", ["project-memory/index"]
            )
            + """# Project Memory Index

## Overview

- [[overview]]

## Sources

Добавляйте source notes из `wiki/sources/`.

## Entities

Добавляйте entity pages из `wiki/entities/`.

## Concepts

Добавляйте concept pages из `wiki/concepts/`.

## Decisions

Link accepted decisions in `wiki/decisions/` here.

## Analyses

Добавляйте durable query results из `wiki/analyses/`.

## Obsidian Bases

- [[project-memory.base]]

## Maintenance

- [[questions]]
- [[contradictions]]
- [[log]]

## Optional Dataview

```dataview
TABLE type, status, updated
FROM "project-memory/wiki"
WHERE type
SORT updated DESC
```
""",
            self.vault / "wiki" / "overview.md": self.frontmatter(
                "overview", "Project Overview", ["project-memory/overview"]
            )
            + """# Project Overview

## Goal

Not yet recorded.

## Verified state

Not yet verified. Link the relevant artifact, test, issue, or commit.

## Blockers

Not yet checked.

## Next action

Identify the next concrete action from current project evidence.

## Important Links

- [[index]]
- [[questions]]
- [[contradictions]]
""",
            self.vault / "wiki" / "questions.md": self.frontmatter(
                "questions", "Open Questions", ["project-memory/questions"]
            )
            + """# Open Questions

## Active

## Answered
""",
            self.vault / "wiki" / "contradictions.md": self.frontmatter(
                "contradictions",
                "Contradictions and Stale Claims",
                ["project-memory/contradictions"],
            )
            + """# Contradictions and Stale Claims

## Active

## Resolved
""",
            self.vault / "wiki" / "log.md": self.frontmatter(
                "log", "Project Memory Log", ["project-memory/log"]
            )
            + f"""# Project Memory Log

## [{self.today}] bootstrap | Project memory initialized

- Created Obsidian-ready project memory vault.
""",
        }
        for path, content in pages.items():
            self.write_new(path, content)

    def planned_agents(self) -> tuple[Path, str | None, str]:
        path = self.project_root / "AGENTS.md"
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise SystemExit("AGENTS.md must be a regular file, not a symlink.")
        block = self.read_template("agents-block-template.md").strip()
        if not path.exists():
            return path, None, f"# Project Instructions\n\n{block}\n"
        current = path.read_bytes().decode("utf-8")
        newline = "\r\n" if "\r\n" in current else "\n"
        block = block.replace("\n", newline)
        counts = current.count(START_MARKER), current.count(END_MARKER)
        if counts == (0, 0):
            separator = "" if current.endswith("\n") else newline
            return path, current, current + separator + newline + block + newline
        if counts != (1, 1) or current.index(START_MARKER) > current.index(END_MARKER):
            raise SystemExit("Malformed Project Memory markers in AGENTS.md; no files written.")
        start = current.index(START_MARKER)
        end = current.index(END_MARKER) + len(END_MARKER)
        return path, current, current[:start] + block + current[end:]

    def validate_targets(self) -> None:
        for directory in self.directories():
            if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
                raise SystemExit(f"Unsafe project memory directory: {directory}")
        files = [self.vault / "schema.md", self.vault / "project-memory.base"]
        files.extend(self.vault / "wiki" / name for name in (
            "index.md", "overview.md", "questions.md", "contradictions.md", "log.md"
        ))
        for path in files:
            if path.is_symlink() or (path.exists() and not path.is_file()):
                raise SystemExit(f"Unsafe project memory file: {path}")

    def apply_agents(self, path: Path, current: str | None, new: str) -> None:
        if current == new:
            return
        self.record("update" if current is not None else "write", path, "set Project Memory block")
        if self.dry_run:
            return
        fd, tmp_name = tempfile.mkstemp(prefix=".project-memory-", dir=path.parent)
        tmp = Path(tmp_name)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(new.encode("utf-8"))
            if current is not None:
                tmp.chmod(stat.S_IMODE(path.stat().st_mode))
            # Refuse to overwrite an edit made after preflight.
            if path.is_symlink() or (path.read_bytes().decode("utf-8") if path.exists() else None) != current:
                raise SystemExit("AGENTS.md changed during initialization; retry after reviewing it.")
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)

    def run(self) -> list[Action]:
        if not self.project_root.exists():
            raise SystemExit(f"Project root does not exist: {self.project_root}")
        if not self.project_root.is_dir():
            raise SystemExit(f"Project root is not a directory: {self.project_root}")

        agents = self.planned_agents()
        self.validate_targets()
        self.init_dirs()
        self.init_core_pages()
        self.apply_agents(*agents)
        return self.actions


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Initialize Obsidian-ready project memory in project-memory/."
    )
    parser.add_argument(
        "--project-root",
        required=True,
        type=Path,
        help="Path to the project root where project-memory/ should be created.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show planned actions without writing files.",
    )
    parser.add_argument(
        "--no-qmd",
        action="store_true",
        help="Set up Markdown memory without checking or installing QMD.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    actions = Initializer(args.project_root, dry_run=args.dry_run).run()
    if not actions:
        print("No changes needed.")

    prefix = "Would " if args.dry_run else ""
    for action in actions:
        rel = action.path
        try:
            rel = action.path.relative_to(args.project_root.resolve())
        except ValueError:
            pass
        print(f"{prefix}{action.kind}: {rel} - {action.detail}")

    if not (args.dry_run or args.no_qmd):
        print(f"QMD: {ensure_qmd(args.project_root.resolve())}.")


if __name__ == "__main__":
    main()
