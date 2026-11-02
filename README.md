# Project Wiki Template

A per-project knowledge base, kept up to date by an LLM (Claude Code) and read in Obsidian. It follows the "LLM Wiki" pattern:
- **You** drop raw material in, ask questions and steer.
- **Claude** maintains a structured, interlinked wiki on top of that material. It summarizes, cross-references, flags contradictions and keeps the index and log current.

Knowledge compounds instead of being re-derived from raw files on every question.

> Obsidian is the IDE, Claude is the programmer, the wiki is the codebase.

## Layout

| Path | Owner | What |
|---|---|---|
| `raw/` | you | Immutable sources: `meetings/`, `daily/`, `resources/`, `notes/`, `assets/` |
| `wiki/` | Claude | `index.md`, `log.md`, `overview.md` plus `sources/`, `phases/`, `topics/`, `entities/`, `decisions/`, `analyses/` |
| `CLAUDE.md` | both | The schema: conventions and workflows Claude follows. Evolve it as you go. |
| `.claude/commands/` | both | `/ingest`, `/query`, `/lint`, `/promote`, `/refactor` |
| `_templates/` | you | Meeting and daily note templates. `_templates/wiki/` holds the page skeletons Claude uses. |
| `scripts/` | — | `wiki_lint.py` (health check) and `setup-qmd.sh` (search index) |
| `Progress Board.md` | you | Kanban board |

## After cloning

1. Rename the folder to the project, e.g. `acme-data-platform`.
2. Run `scripts/setup-qmd.sh` (optionally passing a collection name). It registers `wiki/` with [qmd](https://github.com/tobi/qmd) and fills the `{{PROJECT}}` and `{{QMD_COLLECTION}}` placeholders in `CLAUDE.md` and the commands.
3. Open the folder as an Obsidian vault. Kanban, Excalidraw and Dataview are vendored, so turn on community plugins if Obsidian asks.
4. Ask Claude: *"fill in wiki/overview.md with me"* (goal, client, role, dates, scope).

## Daily use

| You do | Then run |
|---|---|
| Save a meeting note to `raw/meetings/`, clip an article to `raw/resources/`, paste a thread into `raw/notes/` | `/ingest pending` (or `/ingest raw/meetings/<file>.md`) |
| Have a question about the project | `/query <question>`. Good answers can be filed into `wiki/analyses/`. |
| Answer open questions, correct a fact, rename or merge pages | `/refactor <what changed>` (no arguments: Claude asks you the open questions) |
| Every week or so | `/lint` |
| Hit a milestone or finish the engagement | `/promote` drafts cross-project lessons into the global work KB (`~/Documents/Projects/.memory/raw/notes/`) after you confirm |

Useful commands:
```bash
python3 scripts/wiki_lint.py --pending     # what's not ingested yet (minus scripts/ingest-skip.txt)
python3 scripts/wiki_lint.py               # structural health check
grep "^## \[" wiki/log.md | tail -5        # recent activity
```

## Obsidian setup (preconfigured)
- New notes go to `raw/notes/` and attachments to `raw/assets/`.
- Templates use the `YYYY-MM-DD` date format.
- The graph view shows `wiki/` only, color-coded by page type.
- Plugins: Kanban, Excalidraw and Dataview. `overview.md` uses Dataview tables for recent changes and decisions.
- Tip: bind *Download attachments for current file* to a hotkey, so clipped images land in `raw/assets/`.
