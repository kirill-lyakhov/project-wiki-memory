---
name: project-wiki-memory
description: Initialize or maintain Obsidian-ready project memory inside a repository; resume work from verified state, record project decisions, ingest sources, retrieve notes with optional local QMD search, or audit stale claims and broken links.
---

# Project Wiki Memory

Keep durable project knowledge in `project-memory/`, visible when the repository is opened as an Obsidian vault. Markdown notes are the memory; Bases is a view, and QMD is a replaceable index. Code, specs, issues, and approved design sources remain authoritative.

## Initialize or migrate

Use the bundled helper (paths are relative to this skill):

```bash
python3 scripts/init_project_memory.py --project-root /path/to/project --dry-run
python3 scripts/init_project_memory.py --project-root /path/to/project
```

Use Python 3.9 or newer. On macOS, if the shell’s `python3` points to a missing environment, use `/usr/bin/python3` instead. Check the correct repository before writing. The helper adds missing notes and one bounded block in its `AGENTS.md`. It preserves existing notes and unrelated instructions. If markers are malformed, stop and resolve them explicitly. For an existing vault, merge the new overview fields and decision links by hand rather than replacing notes. See [the schema](references/schema-template.md) and [page templates](references/page-templates.md).

Setup checks for an existing QMD. If absent, it attempts to install the pinned `@tobilu/qmd` package using Node.js 22+ and npm into a user-local cache. No sudo, global install, repo dependencies, shell-profile changes, embeddings, or MCP. If installation is blocked, keep the Markdown setup and report the fallback. `--dry-run` never installs; `--no-qmd` skips the check and install. Do not install Node.js or another package manager on the user's behalf just to enable search.

After setup, seed the overview from available canonical project files and verified facts. Put accepted decisions in decision notes only when evidence exists; label unknowns instead of guessing. If a teammate has not installed this skill, the generated `AGENTS.md` and `project-memory/schema.md` still contain the read/write rules. See [README.md](README.md) for sharing and setup.

## Resume or retrieve

1. Read `project-memory/wiki/overview.md` before resuming: goal, verified state, blockers, next action. Use `wiki/index.md` for routes, not as a second status summary. If the overview is missing or stale, check the project rather than filling gaps from guesses.
2. Open linked notes directly. For a discovery question, search only the current project's wiki:
   ```bash
   python3 scripts/search_project_memory.py --project-root /path/to/project --limit 5 "search terms"
   ```
   The helper reuses a system or locally cached QMD and updates an isolated project keyword index when available, with direct Markdown search as fallback. No embeddings, API, MCP, application launch, or repo changes. Pass `--no-qmd` for direct search. If the helper is unavailable, use `rg` in `project-memory/wiki/` or navigate from the index. Do not query another project's index or ingest the whole vault into context.
3. Search returns paths, not evidence. Open the selected files, verify current claims against the decision status or canonical source, and cite note paths or links. Do not update memory for a read-only query.

## Maintain

- Update the overview only when the verified state, goal, blocker, or next action changes. Link evidence and the existing task instead of keeping a second backlog.
- Record accepted decisions in `wiki/decisions/`: date, choice, why, rejected alternatives, and evidence. When replaced, mark the old note superseded and link to its replacement.
- For an authorized source, remember a link or place a permitted snapshot in `raw/` only when needed. Do not silently duplicate sensitive source material. Keep raw copies immutable; summarize claims in a source note with provenance. Update affected pages and routes only.
- Append one terse log entry per substantive write or audit that changes memory. Do not log routine reads, copy full chats or tool output, store credentials, or promote hypotheses as facts. Ask before filing a conversation insight that was not an accepted decision or an explicit memory request.
- Audit stale or unsupported claims, conflicting decisions, missing backlinks, and broken links. Record confirmed issues in the relevant maintenance note. Follow the schema for authorized deletions.

Use [page templates](references/page-templates.md) for note structure and [the project instruction block](references/agents-block-template.md) for the routing contract.
