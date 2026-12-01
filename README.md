# Project Wiki Memory

**Give Codex a project handoff that survives a fresh chat.** Project Wiki Memory keeps verified project status, decisions, and next steps in plain Markdown inside your repository. Obsidian is optional. Teammates can read and maintain the notes even without the skill.

```text
your-repo/
├── AGENTS.md                  # Managed block with read/write rules
└── project-memory/
    ├── schema.md              # The memory contract
    ├── project-memory.base    # Optional Obsidian view
    ├── raw/                   # Optional source snapshots
    └── wiki/
        ├── overview.md        # Start here on a fresh chat
        ├── index.md
        └── decisions/         # Accepted decisions and evidence
```

## Share and enable

1. Share this whole `project-wiki-memory` folder, not just `SKILL.md`. For a personal install, copy it into `$CODEX_HOME/skills/` (commonly `~/.codex/skills/`). For a repo-local Codex install, use `.agents/skills/project-wiki-memory/` at the repo root.
   For example, to install a personal copy on macOS or Linux:

   ```sh
   git clone https://github.com/kirill-lyakhov/project-wiki-memory.git "${CODEX_HOME:-$HOME/.codex}/skills/project-wiki-memory"
   ```

2. Open the target repository in Codex and ask:

   > Use $project-wiki-memory. Verify the repository root, run a dry run, then initialize memory. Preserve existing instructions and notes. Seed the overview with verified project facts and links. Check that a second initialization changes no repository files and that search finds a note. Do not commit or push.

## Terminal setup

From this skill's folder, with Python 3.9 or newer:

```sh
python3 scripts/init_project_memory.py --project-root /path/to/repo --dry-run
python3 scripts/init_project_memory.py --project-root /path/to/repo
python3 scripts/search_project_memory.py --project-root /path/to/repo "search terms"
```

Use `--no-qmd` with the initializer to skip installation or with search to force direct Markdown search. Setup reuses a working QMD when present. Otherwise it attempts to install the pinned [official QMD npm package](https://github.com/tobi/qmd/tree/v2.0.1) into a user-local cache (requires Node.js 22+, npm, registry access, and a supported native runtime). Installation leaves global packages, PATH, and repository dependencies alone. If QMD cannot be installed or run, memory and direct Markdown search still work. The first search builds an isolated index of this project's wiki, not raw sources. No embedding models or API keys are needed for keyword search.

## Read and write

- Start at `project-memory/wiki/overview.md`; use `project-memory/wiki/index.md` to navigate. Read only relevant notes and verify important claims against canonical project sources.
- Follow `project-memory/schema.md` to record evidence and accepted decisions, supersede old decisions, and log substantive memory changes. Do not store full chats, credentials or routine logs. Read-only work never updates notes.
- Only the managed block in `AGENTS.md` is updated. Existing notes are preserved. For an existing vault, review the generated contract and merge any schema differences manually.
- Before sharing or committing a project's memory, review included material and access rules. Share the skill folder alone if the recipient needs only the tooling.

## Checks

```sh
python3 -B -m unittest discover -s tests -v
```
